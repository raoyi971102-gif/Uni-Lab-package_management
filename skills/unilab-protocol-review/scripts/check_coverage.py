"""Check that a vendor review accounts for an independent requirement list."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

DECISIONS = {"满足", "有条件满足", "部分满足", "明确不支持", "资料不足", "证据冲突"}


def rows(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or set(columns) - set(headers):
            raise ValueError("columns")
        for r in reader:
            if None in r or None in r.values() or not r["id"].strip():
                raise ValueError("row")
            yield reader.line_num, {k: r[k].strip() for k in columns}


def review(plan, completed):
    required = {}
    for line, r in rows(plan, ["id", "title"]):
        if r["id"] in required or not r["title"]:
            raise ValueError("plan")
        required[r["id"]] = line
    if not required:
        raise ValueError("empty plan")
    counts, partial, closed = Counter(), [], set()
    fields = ["id", "assessment", "source", "reason", "owner", "close_when"]
    for line, r in rows(completed, fields):
        key = r["id"]
        counts[key] += 1
        missing = [k for k in ("source", "reason") if not r[k]]
        if r["assessment"] not in DECISIONS:
            missing.append("assessment")
        if r["assessment"] != "满足":
            missing.extend(k for k in ("owner", "close_when") if not r[k])
        if missing:
            partial.append({"id": key, "line": line, "check": missing})
        elif r["assessment"] == "满足":
            closed.add(key)
    return {
        "scope": "review coverage only",
        "missing": [k for k in required if k not in counts],
        "unknown": [k for k in counts if k not in required],
        "duplicates": [k for k in counts if counts[k] > 1],
        "incomplete": partial,
        "open_ids": [k for k in required if k not in closed or counts[k] != 1],
    }


def emit(report, rc, decision, items, action, scope="REQUIREMENT_REVIEW"):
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
    parser = LocalParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", type=Path)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()
    try:
        report = review(args.plan, args.review)
    except (OSError, ValueError, csv.Error):
        return invalid("check encoding, columns, requirement IDs and rows")
    gaps = [k for k in ("missing", "unknown", "duplicates", "incomplete") if report[k]]
    items = gaps + (["open_ids"] if report["open_ids"] else [])
    action = ("先补齐漏评、重复或缺依据的行，再复核未决要求。" if gaps else
              "按 open_ids 核实限制、责任人和关闭条件。" if items else
              "保留厂商原文与版本，另查实际实现和验证记录。")
    return emit(report, int(bool(gaps)), "REVIEW" if items else "PASS", items, action)


if __name__ == "__main__":
    raise SystemExit(main())
