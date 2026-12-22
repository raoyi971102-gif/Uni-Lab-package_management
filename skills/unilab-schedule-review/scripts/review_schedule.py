"""Audit a static software build schedule. Never generate or change a schedule."""
import argparse
import json
import sys
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "JSON 对象有重复键")
    return data


def name(value):
    return isinstance(value, str) and bool(value) and value.strip() == value


def load(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict) and data.keys() == {"unit", "tasks"}
            and data["unit"] in ("ms", "s", "min") and isinstance(data["tasks"], list)
            and data["tasks"], "需要统一 unit (ms、s、min) 和非空 tasks")
    by_id = {}
    for i, task in enumerate(data["tasks"]):
        require(isinstance(task, dict) and task.keys() == {"id", "resource", "start", "end", "after"},
                f"tasks[{i}] 字段不全或有额外字段，不能混用单位")
        key, after = task["id"], task["after"]
        require(name(key) and key not in by_id and name(task["resource"]),
                f"tasks[{i}] 标识重复、为空或资源名无效")
        require(type(task["start"]) is int and type(task["end"]) is int and
                0 <= task["start"] < task["end"], f"{key} 起止必须是非负、递增的整数")
        require(isinstance(after, list) and all(map(name, after)) and len(set(after)) == len(after),
                f"{key} after 必须列出不重复的前置 ID")
        by_id[key] = task
    return data["unit"], by_id


def dependencies(by_id):
    graph = {}
    for key, task in by_id.items():
        graph[key] = []
        for parent in task["after"]:
            if parent not in by_id:
                yield {"kind": "missing_dependency", "id": key, "after": parent}
                continue
            graph[key].append(parent)
            gap = task["start"] - by_id[parent]["end"]
            if gap < 0:
                yield {"kind": "early_start", "id": key, "after": parent, "early_by": -gap}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        yield {"kind": "cycle", "path": exc.args[1]}


def resource_stats(tasks, span, issues):
    # Sorted start times make every active predecessor a real overlap.
    active = []
    busy = covered_to = 0
    for task in tasks:
        start, end = task["start"], task["end"]
        active = [prev for prev in active if prev["end"] > start]
        for prev in active:
            issues.append({"kind": "overlap", "resource": task["resource"],
                           "ids": [prev["id"], task["id"]], "start": start,
                           "end": min(prev["end"], end)})
        active.append(task)
        busy += max(0, end - max(start, covered_to))
        covered_to = max(covered_to, end)
    return {"tasks": len(tasks), "busy": busy, "idle": span - busy,
            "busy_pct": round(busy / span * 100, 2)}


def analyze(path, width):
    require(10 <= width <= 160, "--width 接受 10 到 160")
    unit, by_id = load(path)
    tasks = sorted(by_id.values(), key=lambda t: (t["start"], t["end"], t["id"]))
    first, last = tasks[0]["start"], max(t["end"] for t in tasks)
    span = last - first
    issues = list(dependencies(by_id))
    groups = defaultdict(list)
    timeline = []
    for task in tasks:
        groups[task["resource"]].append(task)
        left = (task["start"] - first) * width // span
        right = ((task["end"] - first) * width + span - 1) // span
        bar = "." * left + "#" * (right - left) + "." * (width - right)
        timeline.append({k: task[k] for k in ("id", "resource", "start", "end")} | {"bar": bar})
    resources = {key: resource_stats(groups[key], span, issues) for key in sorted(groups)}
    return {"status": "issues" if issues else "consistent", "unit": unit, "start": first,
            "end": last, "span": span, "count": len(tasks), "resources": resources,
            "issues": issues, "timeline": timeline}


def main():
    parser = argparse.ArgumentParser(description="离线检查软件构建任务的静态排程")
    parser.add_argument("schedule", type=Path)
    parser.add_argument("--width", default=40, type=int, help="每条时间线的宽度，10 到 160")
    args = parser.parse_args()
    try:
        result = analyze(args.schedule, args.width)
        output = json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f"输入无效：{exc}", file=sys.stderr)
        return 2
    print(output)
    return int(bool(result["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
