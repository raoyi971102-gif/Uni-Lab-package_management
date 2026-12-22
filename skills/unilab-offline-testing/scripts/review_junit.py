"""Summarise only the offline requirements explicitly mapped to one JUnit run."""

import argparse
from collections import Counter
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

# Isolated Python (-I) omits the script directory. Read the sibling policy only.
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from check_junit import attributes_ok
finally:
    sys.path.pop(0)


def read_local(path):
    path = Path(path)
    if path.drive.startswith("\\\\") or path.resolve().drive.startswith("\\\\"):
        raise ValueError("仅接受本地文件")
    return path.read_bytes()


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("需求 ID 重复")
        result[key] = value
    return result


def read_mapping(data):
    mapping = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("需要非空的需求映射对象")
    for req, keys in mapping.items():
        if not req.strip() or not isinstance(keys, list) or not keys:
            raise ValueError("每个需求必须有标识和至少一个用例")
        if not all(isinstance(k, str) and "::" in k and k.partition("::")[2].strip()
                   for k in keys):
            raise ValueError("用例标识必须为 classname::name")
        if len(keys) != len(set(keys)):
            raise ValueError("同一需求内不能重复列出相同用例")
    return mapping


def tag(node):
    return node.tag.rsplit("}", 1)[-1]


def case_state(case):
    children = {tag(item) for item in case}
    flags = {case.get(k, "").strip().lower() for k in ("status", "result", "outcome")}
    if children & {"failure", "error"} or flags & {"failed", "failure", "error"}:
        return "FAIL"
    if ("skipped" in children or flags & {"skipped", "disabled", "notrun", "ignored"}
            or case.get("executed", "").strip().lower() in {"false", "no", "0"}
            or any(case.get(k, "").strip().lower() in {"true", "yes", "1"}
                   for k in ("skipped", "disabled"))):
        return "SKIPPED"
    if children - {"system-out", "system-err", "properties"} or not attributes_ok(case):
        return "UNKNOWN"
    return "PASS"


def review(mapping_bytes, xml_bytes):
    mapping = read_mapping(mapping_bytes)
    xml = xml_bytes.decode("utf-8-sig")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
        raise ValueError("只支持不含 DTD 和实体声明的 UTF-8 JUnit 文件")
    root = ET.fromstring(xml)
    for element in root.iter():
        element.tag = tag(element)
    if tag(root) not in {"testsuite", "testsuites"}:
        raise ValueError("需要 JUnit testsuite 或 testsuites")
    cases = {}
    suites = [root]
    while suites:
        suite = suites.pop()
        if (not attributes_ok(suite) or suite.get("disabled", "0").strip().lower()
                not in {"0", "false", "no"}):
            raise ValueError("报告含不受支持的套件执行状态，需先核对运行完整性")
        if any(tag(n) in {"failure", "error", "skipped"} for n in suite):
            raise ValueError("报告含套件级异常，需先核对运行完整性")
        nested = [n for n in suite if tag(n) in {"testsuite", "testsuites"}]
        suites.extend(nested)
        if any(k in suite.attrib for k in ("tests", "failures", "errors", "skipped")):
            tests = [n for n in suite.iter() if tag(n) == "testcase"]
            for field, child in (("tests", None), ("failures", "failure"),
                                 ("errors", "error"), ("skipped", "skipped")):
                expected = suite.get(field)
                if expected is None:
                    continue
                actual = sum(child is None or any(tag(c) == child for c in t) for t in tests)
                if not expected.isdecimal() or int(expected) != actual:
                    raise ValueError("套件计数与用例明细不一致，请核对报告格式或完整性")
        for case in suite:
            if tag(case) != "testcase":
                continue
            key = case.get("classname", "") + "::" + case.get("name", "")
            cases.setdefault(key, []).append(case_state(case))

    rows = []
    for req, keys in mapping.items():
        evidence = {}
        for key in keys:
            states = cases.get(key, [])
            evidence[key] = (states[0] if len(states) == 1
                             else "DUPLICATE" if states else "MISSING")
        if any("FAIL" in cases.get(k, []) for k in keys):
            decision = "FAIL"
        elif set(evidence.values()) == {"PASS"}:
            decision = "PASS"
        else:
            decision = "BLOCKED"
        rows.append({"id": req, "status": decision, "cases": evidence})

    scope = {key for keys in mapping.values() for key in keys}
    unmapped = Counter(s for k, states in cases.items() if k not in scope for s in states)
    return {
        "scope": "mapped offline cases only; no hardware acceptance",
        "mapping_sha256": hashlib.sha256(mapping_bytes).hexdigest(),
        "junit_sha256": hashlib.sha256(xml_bytes).hexdigest(),
        "unmapped_case_count": unmapped.total(),
        "unmapped_outcomes": dict(unmapped),
        "requirements": rows,
    }


def emit(report, rc, decision, items, action, scope="MAPPED_JUNIT"):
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
    parser.add_argument("mapping", help="需求映射 JSON")
    parser.add_argument("junit", help="单次离线测试的 JUnit XML")
    args = parser.parse_args()
    try:
        report = review(read_local(args.mapping), read_local(args.junit))
    except (OSError, UnicodeError, ET.ParseError, json.JSONDecodeError, RecursionError) as exc:
        return invalid(type(exc).__name__)
    except ValueError as exc:
        return invalid(str(exc))
    states = {row["status"] for row in report["requirements"]}
    items = sorted({"mapped_" + s.lower() for s in states if s != "PASS"})
    items += sorted("unmapped_" + s.lower() for s in report["unmapped_outcomes"] if s != "PASS")
    if "FAIL" in states:
        decision, action = "FAIL", "定位失败断言，保留首次失败证据后再回归。"
    elif "BLOCKED" in states:
        decision, action = "BLOCKED", "查明缺失、重复、跳过或结果不明的用例，并复核映射外异常。"
    elif items:
        decision, action = "REVIEW", "映射内通过。先解释未映射的异常，再判断整轮软件结果。"
    else:
        decision, action = "PASS", "另核对测试进程退出码、未覆盖需求及实际运行版本。"
    return emit(report, int(states != {"PASS"}), decision, items, action)


if __name__ == "__main__":
    raise SystemExit(main())
