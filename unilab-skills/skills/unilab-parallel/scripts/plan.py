"""Deterministic, non-executing dependency and read/write planner."""
import argparse
from graphlib import CycleError, TopologicalSorter
import html
import json
from pathlib import Path
import re
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    row = dict(pairs)
    require(len(row) == len(pairs), "计划中存在重复 JSON 字段")
    return row


def text(s):
    return isinstance(s, str) and s.strip() and s.isprintable()


def resource(path):
    require(text(path), "资源名不能为空")
    parts = path.replace("\\", "/").split("/")
    for part in parts:
        require(part and part == part.strip() and not part.endswith(".")
                and not re.search(r'[:*?"<>|\[\]]', part)
                and not re.match(r"(?i)^(con|prn|nul|aux|com[0-9]|lpt[0-9])(\.|$)", part),
                "使用逻辑工作树起始的相对路径，不能有点段、空段、保留名或通配符")
    return tuple(p.casefold() for p in parts)


def conflict(left, right):
    for writer, other in ((left, right), (right, left)):
        for a in writer["writes"]:
            for b in other["writes"] + other["reads"]:
                n = min(len(a), len(b))
                if a[:n] == b[:n]:
                    return "/".join(a[:n])
    return None


def validate(data):
    require(isinstance(data, dict) and set(data) == {"tasks"} and isinstance(data.get("tasks"), list) and data["tasks"],
            "需要非空 tasks 数组")
    tasks, seen = {}, set()
    for row in data["tasks"]:
        require(isinstance(row, dict) and set(row) <= {"id", "reads", "writes", "after", "deliverable", "hold"},
                "任务含未知字段或格式错误")
        tid = row.get("id")
        require(text(tid) and re.fullmatch(r"[\w.-]+", tid) and tid.casefold() not in seen,
                "任务编号不合法或重复")
        seen.add(tid.casefold())
        require(text(row.get("deliverable")) and ("hold" not in row or text(row["hold"])),
                f"{tid} 交付物或阻塞原因无效")
        for key in ("after", "reads", "writes"):
            require(isinstance(row.get(key), list) and all(text(v) for v in row[key]),
                    f"{tid} 的 {key} 必须为文本数组")
        require(len(row["after"]) == len(set(row["after"])), f"{tid} 依赖重复")
        tasks[tid] = {**row, **{k: list(map(resource, row[k])) for k in ("reads", "writes")}}
    for task in tasks.values():
        require(all(x in tasks for x in task["after"]), f"{task['id']} 存在未知依赖")
    try:
        order = list(TopologicalSorter({k: t["after"] for k, t in tasks.items()}).static_order())
    except CycleError as exc:
        raise ValueError("依赖成环 " + " → ".join(exc.args[1])) from exc
    return tasks, order


def plan(data, slots):
    require(slots > 0, "slots 至少为 1")
    tasks, order = validate(data)
    blocked = {}
    for key in order:
        task = tasks[key]
        reasons = [task["hold"]] if task.get("hold") else []
        reasons += ["等待 " + dep for dep in task["after"] if dep in blocked]
        if reasons:
            blocked[key] = reasons
    batches, done, overlaps = [], set(), []
    while len(blocked) + len(done) < len(tasks):
        batch = []
        for key, task in tasks.items():
            if key in done or key in blocked or not done.issuperset(task["after"]):
                continue
            for other in batch:
                shared = conflict(tasks[other], task)
                if shared:
                    overlaps.append(dict(batch=len(batches) + 1, chosen=other, deferred=key, resource=shared))
                    break
            else:
                if len(batch) < slots:
                    batch.append(key)
        require(batch, "无法继续安排，请检查依赖")
        batches.append(batch)
        done.update(batch)
    return dict(slots=slots, batches=batches, blocked=blocked, overlaps=overlaps,
                deliverables={k: t["deliverable"] for k, t in tasks.items()})


def md(result):
    lines = ["# 软件协作计划", "", f"每批最多 {result['slots']} 名执行者。计划尚未执行。", ""]
    for number, batch in enumerate(result["batches"], 1):
        lines += [f"## 第 {number} 批", ""]
        for key in batch:
            lines.append(f"- {key} · {result['deliverables'][key]}")
        lines.append("")
    lines += ["## 因读写冲突错开", ""]
    lines += ["- 第 {batch} 批已选 {chosen}，{deferred} 暂缓，共用 {resource}".format(**r)
              for r in result["overlaps"]] or ["- 无记录"]
    lines += ["", "## 受阻", ""]
    lines += [f"- {key} · {'、'.join(why)}" for key, why in result["blocked"].items()] or ["- 无"]
    return html.escape("\n".join(lines), quote=False).replace("[", r"\[")


def main():
    p = argparse.ArgumentParser(description="按声明的资源和依赖分批，不启动任务")
    p.add_argument("input", type=Path)
    p.add_argument("--slots", type=int, required=True)
    p.add_argument("--format", choices=("md", "json"), default="md")
    p.add_argument("--out", type=Path, help="新文件")
    a = p.parse_args()
    try:
        result = plan(json.loads(a.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique), a.slots)
        value = md(result) if a.format == "md" else json.dumps(result, ensure_ascii=False, indent=2)
        if a.out:
            with a.out.open("x", encoding="utf-8") as out:
                print(value, file=out)
        else:
            print(value)
    except (OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
