"""Check previously captured UI observations offline, with no browser access."""
import argparse
from decimal import Decimal
import json
import math
import re
import sys
from pathlib import Path

CONTEXT = {"id", "page", "browser", "locale", "action", "viewport", "zoom_pct"}
METRICS = {"labels", "page_overflow_px", "rows", "scroll_x_px", "memory_mib"}
RULES = {"max_page_overflow_px": "page_overflow_px", "rows": "rows",
         "max_scroll_delta_px": "scroll_x_px", "max_memory_growth_mib": "memory_mib"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "JSON 对象有重复键")
    return data


def text(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def missing_evidence(value):
    label = value.strip().casefold()
    placeholders = {"待补", "待补充", "待提供", "待填", "待填写", "待核", "待定", "待确认",
                    "未填写", "未提供", "未测", "未验证", "暂无", "无", "无证据", "未知",
                    "todo", "tbd", "n/a", "na", "none", "null", "unknown", "pending"}
    return label in placeholders or not label or re.fullmatch(r"[-–—_.…?？\s]+", label) is not None


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def delta(before, after):
    # Subpixel positions and sampled MiB often include a decimal fraction.
    # Subtract those decimal readings before comparing with the stated limit.
    if type(before) is int and type(after) is int:
        return after - before
    return float(Decimal(str(after)) - Decimal(str(before)))


def labels(data):
    require(isinstance(data, dict) and
            all(text(k) and isinstance(v, str) for k, v in data.items()),
            "labels 应为标识到文字的映射")


def check_case(case, seen):
    require(isinstance(case, dict) and CONTEXT | {"expected"} <= case.keys()
            and case.keys() <= CONTEXT | {"expected", "observed", "evidence"},
            "用例上下文字段不全或有未知字段")
    require(all(text(case[k]) for k in CONTEXT - {"viewport", "zoom_pct"}), "用例上下文应为非空文本")
    key = case["id"]
    require(key not in seen, f"用例 ID 重复 {key}")
    seen.add(key)
    require(isinstance(case["viewport"], list) and len(case["viewport"]) == 2
            and all(type(v) is int and v > 0 for v in case["viewport"])
            and number(case["zoom_pct"]) and case["zoom_pct"] > 0, f"{key} 视口或缩放无效")
    rules, obs, evidence = case["expected"], case.get("observed", {}), case.get("evidence", [])
    require(isinstance(rules, dict) and rules and rules.keys() <= RULES.keys() | {"labels"},
            f"{key} 需要至少一个已知的验收项")
    require(isinstance(obs, dict) and obs.keys() <= METRICS, f"{key} 观察字段无效")
    require(isinstance(evidence, list) and all(isinstance(v, str) for v in evidence),
            f"{key} 证据应为文本列表")
    absent = ["evidence"] if not evidence or any(map(missing_evidence, evidence)) else []
    problems = []
    readings = {}
    if "labels" in rules:
        labels(rules["labels"])
        require(rules["labels"], f"{key} 未给出期望文案")
    labels(obs.get("labels", {}))
    for field, expected in rules.get("labels", {}).items():
        if field not in obs.get("labels", {}):
            absent.append("labels." + field)
        elif obs["labels"][field] != expected:
            problems.append({"metric": "labels." + field, "expected": expected,
                             "actual": obs["labels"][field]})

    for rule, metric in RULES.items():
        if rule in rules:
            limit = rules[rule]
            require(number(limit) and limit >= 0 and (rule != "rows" or type(limit) is int),
                    f"{key} {rule} 阈值无效")
            if metric not in obs:
                absent.append(metric)
                continue
        if metric not in obs:
            continue
        value = obs[metric]
        if metric == "scroll_x_px":
            require(isinstance(value, list) and len(value) == 2 and all(map(number, value)),
                    f"{key} scroll_x_px 需要前后两次横向滚动读数")
            value = abs(delta(value[0], value[-1]))
        elif metric == "memory_mib":
            require(isinstance(value, dict) and value.keys() == {"scope", "interval_s", "samples"}
                    and text(value["scope"]) and number(value["interval_s"]) and value["interval_s"] > 0
                    and isinstance(value["samples"], list) and len(value["samples"]) >= 3
                    and all(number(v) and v >= 0 for v in value["samples"]), f"{key} 内存采样记录无效")
            samples = value["samples"]
            value = delta(samples[0], samples[-1])
        else:
            require(number(value) and value >= 0 and (metric != "rows" or type(value) is int),
                    f"{key} {metric} 读数无效")
        require(number(value), f"{key} {metric} 计算溢出")
        if rule in rules:
            readings[rule] = value
            if (value != limit if rule == "rows" else value > limit):
                problems.append({"metric": rule, "expected": limit, "actual": value})
    status = "failed" if problems else ("unverified" if absent else "passed")
    return {"id": key, "status": status, "evidence": evidence, "readings": readings,
            "issues": problems, "missing": absent}


def analyze(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict) and data.keys() == {"build", "cases"} and text(data["build"])
            and isinstance(data["cases"], list) and data["cases"], "需要 build 和非空 cases")
    seen = set()
    results = [check_case(case, seen) for case in data["cases"]]
    return {"build": data["build"], "cases": results}


def main():
    parser = argparse.ArgumentParser(description="离线核对已采集的前端验收记录")
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    try:
        result = analyze(args.capture)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f"输入无效：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return int(any(row["status"] != "passed" for row in result["cases"]))


if __name__ == "__main__":
    raise SystemExit(main())
