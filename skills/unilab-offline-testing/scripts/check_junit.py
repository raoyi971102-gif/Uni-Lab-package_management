"""Audit a fresh JUnit report against explicit test IDs. Never run a test command."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


# JUnit dialects differ. Only trust common metadata and explicit positive states.
METADATA = {
    "name", "classname", "file", "line", "time", "timestamp", "hostname", "id", "package",
    "url", "assertions", "type_param", "value_param", "duration", "version",
}
SUITE_TOTALS = {"tests", "errors", "failures", "skipped", "disabled"}
PASS_VALUES = {
    "status": {"run", "pass", "passed", "success"},
    "result": {"completed", "pass", "passed", "success"},
    "outcome": {"pass", "passed", "success"},
    "executed": {"true", "1", "yes"},
    "disabled": {"false", "0", "no"},
    "skipped": {"false", "0", "no"},
}


def attributes_ok(node):
    for key, raw in node.attrib.items():
        if key in METADATA or (node.tag != "testcase" and key in SUITE_TOTALS):
            continue
        if raw.strip().lower() not in PASS_VALUES.get(key, ()):
            return False
    return True


def required_ids(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    ids = [s.strip() for s in lines if s.strip() and not s.lstrip().startswith("#")]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError
    return ids


def parse_report(path):
    text = path.read_text(encoding="utf-8-sig")
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
        raise ValueError
    root = ET.fromstring(text)
    for item in root.iter():
        item.tag = item.tag.rsplit("}", 1)[-1]
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError
    return root


def audit(root, planned, runner_exit):
    cases = {}
    problems = set()
    if runner_exit:
        problems.add("runner_failed")

    def visit(node):
        counts = Counter()
        if not attributes_ok(node):
            problems.add("unsupported_suite_status")
        for child in node:
            if child.tag in {"testsuite", "testsuites"}:
                counts.update(visit(child))
                continue
            if child.tag != "testcase":
                if child.tag not in {"properties", "system-out", "system-err"}:
                    problems.add("unsupported_suite_elements")
                continue
            name = child.get("name", "").strip()
            group = child.get("classname", "").strip()
            if not name:
                raise ValueError
            ident = f"{group}::{name}" if group else name
            if ident in cases:
                problems.add("duplicate_case_id")
            marks = {item.tag for item in child}
            state = next((s for s in ("error", "failure", "skipped") if s in marks), "passed")
            known_attrs = attributes_ok(child)
            unknown_marks = marks - {"error", "failure", "skipped", "properties", "system-out", "system-err"}
            if not known_attrs:
                problems.add("unsupported_case_status")
            if unknown_marks:
                problems.add("unsupported_case_elements")
            if state == "passed" and (not known_attrs or unknown_marks):
                state = "unknown"
            cases[ident] = state
            counts[state] += 1
        for key, actual in (("tests", sum(counts.values())), ("failures", counts["failure"]),
                            ("errors", counts["error"]), ("skipped", counts["skipped"]),
                            ("disabled", 0)):
            if key not in node.attrib:
                continue
            raw = node.get(key).strip().lower()
            if key in {"skipped", "disabled"} and raw in {"true", "false", "yes", "no"}:
                if raw not in PASS_VALUES[key] or actual:
                    problems.add("unsupported_suite_status")
            elif not re.fullmatch("[0-9]+", raw) or int(raw) != actual:
                problems.add("suite_count_mismatch")
        return counts

    total = visit(root)
    if not total:
        problems.add("empty_report")
    if sum(total.values()) != len(root.findall(".//testcase")):
        problems.add("unsupported_nesting")
    if any(state != "passed" for state in total):
        problems.add("nonpassing_case")
    missing = [ident for ident in planned if ident not in cases]
    if missing:
        problems.add("missing_required_case")
    return dict(ok=not problems, runner_exit=runner_exit, issues=sorted(problems),
                counts=dict(total), required={i: cases.get(i, "missing") for i in planned})


def main():
    p = argparse.ArgumentParser(description="核查本次离线回归是否覆盖约定用例并通过")
    p.add_argument("report", type=Path, help="本次运行生成的 JUnit XML")
    p.add_argument("--required", type=Path, required=True, help="运行前确定的必测 ID 文件")
    p.add_argument("--exit-code", type=int, required=True, help="测试进程的原始退出码")
    args = p.parse_args()
    try:
        report = audit(parse_report(args.report), required_ids(args.required), args.exit_code)
    except (OSError, ValueError, RecursionError, ET.ParseError):
        p.error("需提供 UTF-8 的有效 JUnit XML 和非空、无重复的用例清单。不支持 DTD 或实体声明")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
