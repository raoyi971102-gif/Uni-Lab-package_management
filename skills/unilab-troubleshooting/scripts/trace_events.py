"""Summarize one local JSONL or CSV event file without printing payloads or raw IDs."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path

LABELS = set(("REQUEST SUBMIT ACCEPTED ACK START PROGRESS COMPLETE COMPLETED FINISH "
              "CANCEL_REQUESTED CANCELLED TIMEOUT FAILED ERROR SUCCESS PASS FAIL BLOCKED "
              "RETRY PROTOCOL_PASS PROTOCOL_FAIL CONNECT DISCONNECT READ WRITE "
              "RECEIVED EMITTED DELIVERED SKIPPED UNKNOWN OFFLINE ALARM IDLE").split())


class LogFormatError(ValueError):
    """A fixed diagnostic that cannot echo user log data."""


def no_duplicates(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise LogFormatError("duplicate key")
    return obj


def events(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            reader = csv.DictReader(stream, strict=True)
            fields = reader.fieldnames or []
            if len(set(fields)) != len(fields) or not fields or "" in fields:
                raise LogFormatError("CSV header")
            for row in reader:
                if None in row or None in row.values():
                    raise LogFormatError("CSV row")
                yield reader.line_num, row
        else:
            for line, text in enumerate(stream, 1):
                if text.strip():
                    row = json.loads(text, object_pairs_hook=no_duplicates)
                    if not isinstance(row, dict):
                        raise LogFormatError("JSON object required")
                    yield line, row


def field(row, key):
    value = row.get(key)
    if value is None:
        return ""
    if type(value) not in (str, int):
        raise LogFormatError("unsupported field type")
    return str(value)


def timeline(args):
    groups, previous, owners = {}, {}, {}
    entries, alerts = [], []
    last_time = aware = None
    skipped = 0
    for n, row in events(args.log):
        if any(value is not None and field(row, key) != value
               for key, value in (("device", args.device), ("mode", args.mode),
                                  (args.key, args.match))):
            skipped += 1
            continue
        stamp = field(row, "timestamp") or field(row, "time")
        if len(stamp) < 16 or stamp[10] not in {"T", " "}:
            raise LogFormatError("ISO datetime required")
        instant = datetime.fromisoformat(stamp)
        if aware is not None and aware != (instant.tzinfo is not None):
            raise LogFormatError("mixed timezone presence")
        aware = instant.tzinfo is not None
        if last_time is not None and instant < last_time:
            alerts.append({"line": n, "review": "time_reversed"})
        last_time = instant
        marker = next((field(row, k).strip().upper() for k in ("stage", "operation", "outcome", "kind")
                       if row.get(k)), "")
        item = {"line": n, "event": marker if marker in LABELS else "OTHER"}
        ref = field(row, args.key)
        if ref.strip():
            identity = (field(row, "run_id"), field(row, "mode"), field(row, "device"), ref)
            group = groups.setdefault(identity, len(groups)+1)
            item["group"] = group
            if group in previous:
                item["gap_ms"] = round((instant - previous[group]).total_seconds()*1000, 3)
            previous[group] = instant
            task = field(row, "task_id")
            if task.strip() and owners.setdefault(group, task) != task:
                alerts.append({"line": n, "review": "same_key_different_task"})
        else:
            item["group"] = None
        entries.append(item)
    if not entries:
        raise LogFormatError("no records in scope")
    return {"scope": "single file in recorded order", "timezone_explicit": aware,
            "groups": len(groups), "unlinked": sum(r["group"] is None for r in entries),
            "filtered_out": skipped, "review": alerts, "events": entries}


def emit(report, rc, decision, items, action, scope="EVENT_CORRELATION"):
    """Keep the process exit code independent of the scope of the assessment."""
    report.update(execution_status="ERROR" if rc == 2 else "COMPLETED",
                  assessment_status=decision, evidence_scope=scope,
                  open_items=items, next_action=action)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return rc


def invalid(reason, **details):
    return emit({"error": reason, **details}, 2, "NOT_ASSESSED", ["invalid_input"],
                "核对参数、输入格式和适用范围后重试。")


class LocalParser(argparse.ArgumentParser):
    def error(self, message):
        raise SystemExit(invalid("invalid arguments, see --help"))


def main():
    p = LocalParser(description=__doc__, allow_abbrev=False)
    p.add_argument("log", type=Path)
    p.add_argument("--key", default="message_id", choices=["message_id","request_id","task_id","trace_id"])
    p.add_argument("--match", help="exact, non-sensitive correlation ID")
    p.add_argument("--device")
    p.add_argument("--mode")
    args = p.parse_args()
    try:
        result = timeline(args)
    except (OSError, ValueError, RecursionError, OverflowError, csv.Error) as exc:
        return invalid(str(exc) if isinstance(exc, LogFormatError) else type(exc).__name__)
    items = sorted({row["review"] for row in result["review"]})
    if result["unlinked"]:
        items.append("unlinked")
    return emit(result, int(bool(items)), "REVIEW" if items else "PASS", items,
                "先核对来源时钟、关联键与任务边界，再复盘异常。" if items else
                "仅完成记录关联。结合成功对照定位首个异常点，未判断根因。")


if __name__ == "__main__":
    raise SystemExit(main())
