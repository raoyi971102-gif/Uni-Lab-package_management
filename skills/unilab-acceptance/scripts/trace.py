"""Cross-check a local FAT/SAT trace matrix. This does not execute any tests."""
import argparse
import codecs
import csv
import hashlib
import html
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path, PureWindowsPath

STATES = ("未测", "阻塞", "未通过", "通过")
PLACEHOLDERS = {"", "-", "—", "todo", "tbd", "待定", "待填", "待补", "未填", "待填写",
                "未测", "无", "未知", "待确认", "null", "none", "n/a", "待补充", "待验证",
                "未执行", "未测试", "未验证", "未开始", "未进行", "待执行", "待测试", "待测",
                "未填写", "暂无", "待提供", "untested", "not run", "not tested", "not executed",
                "pending", "unknown"}
HEADERS = ("需求", "来源", "需求描述", "用例", "操作与前提", "预期", "申报",
           "实测", "执行人", "实测时间", "实测版本", "证据及 SHA-256", "复核", "待办")


def text(item, key, *, optional=False):
    value = item.get(key, "")
    if not isinstance(value, str) or "\x00" in value:
        raise ValueError(f"{key} 必须是文本")
    value = value.strip()
    if (value.casefold() in PLACEHOLDERS or
            re.fullmatch(r"[\s._\-–—…?？*＿/]+", value) or
            (key == "actual" and re.match(r"^(?:未执行|未测试|未验证|未测|待测)[，。 （(：:]", value))):
        if optional:
            return ""
        raise ValueError(f"缺少有效的 {key}")
    return value


def unique_object(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("JSON 存在重复字段")
        row[key] = value
    return row


def records(raw, kind, valid_fields):
    if not isinstance(raw, list):
        raise ValueError(f"{kind} 必须是列表")
    result = {}
    for item in raw:
        if not isinstance(item, dict) or item.keys() - valid_fields:
            raise ValueError(f"{kind} 存在非对象或未定义字段")
        uid = text(item, "id")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", uid) or uid in result:
            raise ValueError(f"{kind} 的 id 格式错误或重复")
        result[uid] = item
    return result


def evidence_hash(root, filename, input_digest):
    path = Path(filename)
    win = PureWindowsPath(filename)
    if win.anchor or win.is_reserved() or ".." in win.parts or ":" in filename or "\\" in filename:
        raise ValueError("证据必须是目录内的相对路径，目录分隔符使用 /")
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ValueError("证据路径越出受检目录")
    if not target.is_file() or target.stat().st_size == 0:
        return None
    # Stream large recordings. Detect blank text, including common UTF-8/16/32 log files.
    digest = hashlib.sha256()
    meaningful = False
    with target.open("rb") as handle:
        prefix = handle.read(4)
        handle.seek(0)
        encoding = "utf-8-sig"
        if prefix.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
            encoding = "utf-32"
        elif prefix.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            encoding = "utf-16"
        decoder = codecs.getincrementaldecoder(encoding)(errors="replace")
        for block in iter(lambda: handle.read(131072), b""):
            digest.update(block)
            if not meaningful:
                meaningful = bool(decoder.decode(block).replace("\x00", "").strip())
    value = digest.hexdigest()
    return value if meaningful and value != input_digest else None


def check_case(item, root, build, input_digest):
    state = item.get("status", "未测")
    if not isinstance(state, str) or state not in STATES:
        raise ValueError("status 只能为 " + "、".join(STATES))
    meta = [text(item, k, optional=True) for k in ("actual", "tester", "time", "version")]
    actual, tester, when, version = meta
    evidence = item.get("evidence", [])
    if not isinstance(evidence, list) or any(
        not isinstance(f, str) or not f.strip() or f.strip() != f or "\x00" in f for f in evidence
    ):
        raise ValueError("evidence 须为本地相对路径组成的列表")
    issues, links = [], []
    for filename in dict.fromkeys(evidence):
        digest = evidence_hash(root, filename, input_digest)
        if not digest:
            issues.append("证据不存在或为空白，或与输入完全相同")
        links.append(f"{filename} [{digest or '缺件'}]")
    if state in ("通过", "未通过"):
        if actual.casefold() in {"", "通过", "未通过", "成功", "正常", "ok", "pass", "fail"}:
            issues.append("缺少可核对的实测值")
        if not tester:
            issues.append("缺少执行人")
        try:
            timestamp = datetime.fromisoformat(when)
            if timestamp.utcoffset() is None:
                raise ValueError
        except ValueError:
            issues.append("缺少带时区的有效时间")
        if version != build:
            issues.append("实测版本缺失或与交付版本不符")
        if not evidence:
            issues.append("缺少证据")
    elif state == "阻塞" and not actual:
        issues.append("补充阻塞原因")
    elif state == "未测":
        issues.append("安排验证")
    if state == "未通过":
        issues.append("记录缺陷与复测安排")
    if state == "通过":
        reviewed = "待核" if issues else "记录齐备"
        if issues:
            state = "申报缺项"
    else:
        reviewed = state
    return (text(item, "steps"), text(item, "expected"), state, *meta, "、".join(links),
            reviewed, "、".join(dict.fromkeys(issues)))


def trace(data, root, input_digest):
    if not isinstance(data, dict) or data.keys() - {
        "project", "stage", "build", "environment", "requirements", "cases"
    }:
        raise ValueError("顶层应为约定字段组成的对象")
    stage = text(data, "stage")
    if stage not in ("FAT", "SAT"):
        raise ValueError("每份记录只接受一个阶段 FAT 或 SAT")
    build = text(data, "build")
    title = (text(data, "project"), stage, build, text(data, "environment"))
    reqs = records(data.get("requirements"), "requirements", {"id", "source", "text"})
    if not reqs:
        raise ValueError("不得使用空需求清单")
    cases = records(data.get("cases"), "cases", {
        "id", "requirements", "steps", "expected", "status",
        "actual", "tester", "time", "version", "evidence"
    })
    by_req = {uid: [] for uid in reqs}
    for uid, item in cases.items():
        refs = item.get("requirements")
        if (not isinstance(refs, list) or not refs or
                not all(isinstance(r, str) and r in reqs for r in refs) or len(set(refs)) != len(refs)):
            raise ValueError(f"用例 {uid} 没有关联需求、引用重复或需求不存在")
        row = (uid, *check_case(item, root, build, input_digest))
        for ref in refs:
            by_req[ref].append(row)
    rows, ready = [], 0
    for uid, req in reqs.items():
        prefix = (uid, text(req, "source"), text(req, "text"))
        matches = by_req[uid]
        if not matches:
            rows.append((*prefix, *([""] * (len(HEADERS) - 5)), "未覆盖", "补充用例"))
        else:
            rows.extend((*prefix, *match) for match in matches)
            ready += int(all(m[-2] == "记录齐备" for m in matches))
    return title, rows, ready, len(reqs), len(cases)


def md(value):
    rendered = re.sub(r"\s+", " ", html.escape(value, quote=False))
    return re.sub(r"([\\\[\]*_`|])", r"\\\1", rendered) or "—"


def csv_value(value):
    # Avoid turning untrusted requirement text into a spreadsheet formula.
    return "'" + value if value.lstrip("\ufeff \r\n\t").startswith(("=", "+", "-", "@")) else value


EN = {
    "验收草稿": "Acceptance draft", "项目": "Project", "阶段": "Stage",
    "交付版本": "Build", "环境": "Environment", "文档性质": "Document type",
    "需求": "Requirement", "来源": "Source", "需求描述": "Requirement text",
    "用例": "Test case", "操作与前提": "Preconditions and steps", "预期": "Expected result",
    "申报": "Reported status", "实测": "Observed result", "执行人": "Tester",
    "实测时间": "Test time", "实测版本": "Tested build", "证据及 SHA-256": "Evidence and SHA-256",
    "复核": "Record check", "待办": "Follow-up",
    "未测": "Not tested", "阻塞": "Blocked", "未通过": "Failed", "通过": "Passed",
    "申报缺项": "Incomplete submission", "待核": "Pending review",
    "记录齐备": "Records complete", "未覆盖": "Uncovered", "补充用例": "Add a test case",
    "证据不存在或为空白，或与输入完全相同": "Evidence missing, blank or identical to input", "缺少可核对的实测值": "Observed result missing",
    "缺少执行人": "Tester missing", "缺少带时区的有效时间": "Valid timestamp with time zone missing",
    "实测版本缺失或与交付版本不符": "Tested build missing or inconsistent",
    "缺少证据": "Evidence missing", "补充阻塞原因": "Explain blocker",
    "安排验证": "Schedule test", "记录缺陷与复测安排": "Log defect and plan retest",
    "软件验收草稿": "Software acceptance draft", "问题追踪": "Issue tracking",
    "问题编号": "Issue ID", "责任人及期限": "Owner and due date",
    "复测版本及记录": "Retest build and record", "关闭依据": "Closure evidence",
    "复核与签字": "Review and signatures", "合同条款及判定条件": "Agreed criteria and clauses",
    "复核意见与结论": "Review findings and decision",
    "角色": "Role", "签名": "Signature", "日期": "Date",
    "交付方": "Supplier", "接收方": "Recipient", "复核人": "Reviewer",
}


def table(headers, rows):
    output = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    output.extend("| " + " | ".join(map(md, row)) + " |" for row in rows)
    return output


def render(title, rows, ready, total, count, fmt, lang):
    def label(value):
        return f"{value} / {EN[value]}" if value and lang == "bi" else value

    def labels(*fields):
        return [label(f) for f in fields]

    # Only translate the fixed vocabulary generated here. User observations stay verbatim.
    localized = []
    for original in rows:
        row = list(original)
        for key in ("申报", "复核"):
            index = HEADERS.index(key)
            row[index] = label(row[index])
        row[-1] = "、".join(label(s) for s in row[-1].split("、"))
        localized.append(row)
    if fmt == "csv":
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(labels("文档性质", "项目", "阶段", "交付版本", "环境", *HEADERS))
        for row in localized:
            writer.writerow([csv_value(v) for v in (label("验收草稿"), *title, *row)])
        return output.getvalue()

    project, stage, build, env = map(md, title)
    lines = [f"# {project} · {stage} {label('软件验收草稿')}", "",
             f"{label('交付版本')} {build} · {label('环境')} {env}", "",
             f"共 {count} 个用例，在 {total} 条需求中有 {ready} 条的全部用例记录齐备。",
             "本表只核对记录和附件，未判定证据内容、实际合格性或签收状态。"]
    if lang == "bi":
        lines += ["", f"{count} test cases. All linked records are complete for {ready} of {total} requirements.",
                  "This check does not assess evidence content, compliance or sign-off.",
                  "User input is retained in its original language."]
    lines += ["", *table(labels(*HEADERS), localized), "", "## " + label("问题追踪"), ""]
    pending = [(r[0], r[3], r[-1] or r[-2], "", "", "", "")
               for r, source in zip(localized, rows) if source[-2] != "记录齐备"]
    lines += table(labels("需求", "用例", "待办", "问题编号", "责任人及期限", "复测版本及记录", "关闭依据"),
                   pending or [("",) * 7])
    lines += ["", "## " + label("复核与签字"), "", label("合同条款及判定条件") + " ______", "",
              label("复核意见与结论") + " ______", ""]
    lines += table(labels("角色", "签名", "日期"),
                   [(role, "", "") for role in labels("交付方", "接收方", "复核人")])
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="本地 UTF-8 JSON 路径，或 - 从标准输入读取")
    p.add_argument("--format", choices=("md", "csv"), default="md")
    p.add_argument("--lang", choices=("zh", "bi"), default="zh", help="中文或中英双语固定标签")
    p.add_argument("--check", action="store_true", help="非全部齐备时返回 1，仍输出草稿")
    args = p.parse_args()
    try:
        if args.input == "-":
            raw, root = sys.stdin.buffer.read(), Path.cwd().resolve()
        else:
            src = Path(args.input).resolve(strict=True)
            raw, root = src.read_bytes(), src.parent
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
        result = trace(data, root, hashlib.sha256(raw).hexdigest())
        out = render(*result, args.format, args.lang)
        sys.stdout.buffer.write(out.encode("utf-8-sig" if args.format == "csv" else "utf-8"))
        return int(args.check and result[2] != result[3])
    except (OSError, RuntimeError, ValueError) as exc:
        reason = "文件读取失败" if isinstance(exc, (OSError, RuntimeError)) else str(exc)
        print(f"无法生成验收矩阵。{reason}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
