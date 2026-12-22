"""Normalize timestamped software logs without copying free-form messages."""
import argparse
import heapq
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

STAMP = re.compile(
    r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d{1,6})?"
    r"(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?"
)
TEXT = re.compile(r"\[?(" + STAMP.pattern + r")\]?\s+(.*)")
LEVEL = re.compile(r"\[?(CRITICAL|FATAL|ERROR|WARN(?:ING)?|INFO|DEBUG|TRACE)\b", re.I)
TRACE = re.compile(r"(?:^|[\s,])trace_id=([^\s,;]+)")
ERRORS = {"ERROR", "FATAL", "CRITICAL"}
CATEGORIES = (
    ("memory", r"out of memory|memoryerror|\boom\b|内存不足"),
    ("access", r"permission denied|access denied|forbidden|无权|拒绝访问"),
    ("schema", r"validationerror|schema mismatch|类型不匹配|字段缺失"),
    ("missing_dependency", r"modulenotfounderror|importerror|cannot find module"),
    ("connection", r"connection (?:refused|reset)|econnreset|econnrefused|连接拒绝"),
    ("timeout", r"timed? ?out|timeout|超时"),
    ("not_found", r"filenotfounderror|no such file|未找到文件"),
)


def offset(text):
    if not re.fullmatch(r"[+-](?:[01]\d|2[0-3]):[0-5]\d", text):
        raise argparse.ArgumentTypeError("时区应为 +08:00 等固定偏移")
    delta = timedelta(hours=int(text[1:3]), minutes=int(text[4:]))
    return timezone(delta if text[0] == "+" else -delta)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError
        obj[key] = value
    return obj


def text_field(obj, primary, alias):
    value = obj.get(primary, obj.get(alias, ""))
    if not isinstance(value, str) or value != obj.get(alias, value):
        raise ValueError
    return value


def parse(line, default_zone):
    if line.startswith("{"):
        obj = json.loads(line, object_pairs_hook=unique_object)
        stamp = text_field(obj, "timestamp", "time")
        msg = text_field(obj, "message", "msg")
        level = str(obj.get("level", ""))
        trace = obj.get("trace_id")
        if trace is not None and not isinstance(trace, str):
            raise ValueError
    else:
        match = TEXT.fullmatch(line)
        if not match:
            raise ValueError
        stamp, msg = match.groups()
        found = LEVEL.match(msg)
        level = found[1] if found else ""
        traces = set(TRACE.findall(msg))
        if len(traces) > 1:
            raise ValueError
        trace = next(iter(traces), None)
    if not STAMP.fullmatch(stamp):
        raise ValueError
    dt = datetime.fromisoformat(stamp)
    if dt.tzinfo is None:
        if default_zone is None:
            raise ValueError
        dt = dt.replace(tzinfo=default_zone)
    utc = dt.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    found = LEVEL.fullmatch(level)
    level = found[1].upper() if found else "UNKNOWN"
    if level == "WARN":
        level = "WARNING"
    kind = next((name for name, p in CATEGORIES if re.search(p, msg, re.I)), "other")
    return utc, level, kind, trace


def records(files, zone, stats):
    aliases = {}
    for name, path in files.items():
        info = stats[name] = dict(events=0, unparsed=0, unrated=0, errors=0, first_error=None)
        with path.open(encoding="utf-8-sig") as stream:
            for line_no, raw in enumerate(stream, 1):
                if not raw.strip():
                    continue
                try:
                    utc, level, kind, trace = parse(raw.strip(), zone)
                except (ValueError, OverflowError, RecursionError):
                    info["unparsed"] += 1
                    continue
                # Only emit a controlled vocabulary. Raw IDs and text never enter the report.
                row = dict(utc=utc, source=name, line=line_no, level=level, category=kind)
                if isinstance(trace, str) and trace.strip() not in ("", "-"):
                    row["trace"] = aliases.setdefault(trace, f"T{len(aliases) + 1}")
                info["events"] += 1
                info["unrated"] += level == "UNKNOWN"
                if level in ERRORS:
                    info["errors"] += 1
                    first = info["first_error"]
                    if not first or utc < first["utc"]:
                        info["first_error"] = row
                yield row


def main():
    ap = argparse.ArgumentParser(description="只读提取各来源的首个显式错误和 UTC 事件序列")
    ap.add_argument("sources", nargs="+", metavar="ALIAS=FILE")
    ap.add_argument("--offset", type=offset, help="无时区记录的已知偏移，例如 +08:00")
    ap.add_argument("--limit", type=int, default=100, help="最多展示的事件数，完整统计不受影响")
    args = ap.parse_args()
    if args.limit < 1:
        ap.error("--limit 应大于零")
    files = {}
    for value in args.sources:
        label, sep, path = value.partition("=")
        if not sep or not path or not re.fullmatch(r"[a-zA-Z][\w-]{0,23}", label, re.ASCII):
            ap.error("使用脱敏短名和文件路径，如 ui=ui.txt")
        if label in files:
            ap.error("来源短名不能重复")
        files[label] = Path(path)
    stats = {}
    try:
        events = heapq.nsmallest(args.limit, records(files, args.offset, stats),
                                 key=lambda r: (r["utc"], r["source"], r["line"]))
    except (OSError, UnicodeError):
        ap.error("无法读取某个输入文件，请检查路径、权限和 UTF-8 编码")
    missing = any(s["unparsed"] or s["unrated"] or not s["events"] for s in stats.values())
    omitted = sum(s["events"] for s in stats.values()) - len(events)
    result = dict(complete_parse=not missing, sources=stats, events=events, omitted=omitted)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
