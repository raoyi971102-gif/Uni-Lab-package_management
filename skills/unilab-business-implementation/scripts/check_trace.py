"""Compare two recorded business traces without importing the application."""
import argparse
from collections import Counter
import json
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def canonical(value):
    # JSON true, 1 and 1.0 should not compare equal as they do in Python.
    return json.dumps(value, sort_keys=True, allow_nan=False)


def load_trace(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or set(data) != {"case_id", "steps"}:
        raise ValueError
    case, steps = data["case_id"], data["steps"]
    if not isinstance(case, str) or not case.strip() or not isinstance(steps, list) or not steps:
        raise ValueError
    by_id = {}
    for number, item in enumerate(steps, 1):
        if not isinstance(item, dict) or set(item) != {"id", "state", "effects"}:
            raise ValueError
        key = item["id"]
        if not isinstance(key, str) or not key.strip() or key in by_id:
            raise ValueError
        if not isinstance(item["state"], dict) or not isinstance(item["effects"], list):
            raise ValueError
        by_id[key] = number, canonical(item["state"]), list(map(canonical, item["effects"]))
    return case, by_id


def compare(expected, actual):
    problems = []
    if [k for k in expected if k in actual] != [k for k in actual if k in expected]:
        problems.append({"issue": "step_order"})
    for key, (i, state, effects) in expected.items():
        if key not in actual:
            problems.append({"expected_step": i, "issue": "missing_step"})
            continue
        j, seen, sent = actual[key]
        pos = {"expected_step": i, "actual_step": j}
        if state != seen:
            problems.append({**pos, "issue": "state_mismatch"})
        if effects != sent:
            want, got = Counter(effects), Counter(sent)
            missing, extra = (want - got).total(), (got - want).total()
            if missing or extra:
                problems.append({**pos, "issue": "effects_mismatch",
                                 "missing": missing, "extra": extra})
            else:
                problems.append({**pos, "issue": "effect_order"})
    for key, (j, _, _) in actual.items():
        if key not in expected:
            problems.append({"actual_step": j, "issue": "unexpected_step"})
    return problems


def emit(report, rc, decision, items, action, scope="RECORDED_STEPS"):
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
    parser.add_argument("expected", type=Path)
    parser.add_argument("actual", type=Path)
    args = parser.parse_args()
    source = "expected"
    try:
        case, expected = load_trace(args.expected)
        source = "actual"
        other, actual = load_trace(args.actual)
    except (OSError, ValueError, RecursionError):
        return invalid("invalid trace", status="INVALID", input=source)
    issues = compare(expected, actual) if case == other else [{"issue": "different_case"}]
    report = {"status": "MISMATCH" if issues else "MATCH", "expected_steps": len(expected),
              "actual_steps": len(actual), "issues": issues}
    items = sorted({x["issue"] for x in issues})
    if case != other:
        return emit(report, 1, "BLOCKED", items, "先对齐场景编号，不能跨场景判断业务结果。")
    return emit(report, int(bool(issues)), "FAIL" if issues else "PASS", items,
                "按步骤复核状态和新增效果，修复后复测。" if issues else
                "核实观测来源及各需求断言，保留本次场景和版本。")


if __name__ == "__main__":
    raise SystemExit(main())
