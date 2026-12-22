"""Compare literal @subscribe(device_id=...) targets with one UniLab graph, without imports."""
import argparse
import ast
import json
from collections import defaultdict
from pathlib import Path


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("repeated JSON key")
    return obj


def instance_index(path):
    graph = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("expected nonempty nodes array")
    ids = defaultdict(list)
    for i, obj in enumerate(nodes):
        key = obj.get("id") if isinstance(obj, dict) else None
        if not isinstance(key, str) or not key.strip() or key.strip() != key:
            raise ValueError("expected nonblank string instance ID without outer whitespace")
        ids[key].append(i)
    return ids


def subscriptions(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in fn.decorator_list:
            if not isinstance(dec, ast.Call):
                continue
            func = dec.func
            if not ((isinstance(func, ast.Name) and func.id == "subscribe")
                    or (isinstance(func, ast.Attribute) and func.attr == "subscribe")):
                continue
            keys = [kw.value for kw in dec.keywords if kw.arg == "device_id"]
            target = None
            if len(keys) == 1 and isinstance(keys[0], ast.Constant) and isinstance(keys[0].value, str):
                target = keys[0].value
            yield dec.lineno, target


def inspect(graph, sources):
    ids = instance_index(graph)
    findings = []
    counts = []
    for i, src in enumerate(sources, 1):
        bindings = sorted(subscriptions(src))
        counts.append(len(bindings))
        for line, target in bindings:
            positions = ids.get(target, [])
            if target is None:
                state = "DYNAMIC_OR_POSITIONAL"
            elif not positions:
                state = "NOT_IN_GRAPH"
            elif len(positions) > 1:
                state = "AMBIGUOUS"
            else:
                state = "ID_FOUND"
            findings.append({"source": i, "line": line, "node_indexes": positions, "status": state})
    return {"scope": "instance ID only", "nodes": sum(map(len, ids.values())),
            "duplicate_node_indexes": [v for v in ids.values() if len(v) > 1],
            "sources_without_visible_subscriptions": [i for i, n in enumerate(counts, 1) if not n],
            "subscriptions": findings}


def emit(report, rc, decision, items, action, scope="SUBSCRIPTION_IDS"):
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
    parser.add_argument("graph", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        result = inspect(args.graph, args.sources)
    except (OSError, SyntaxError, RecursionError, ValueError) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    items = [k for k in ("duplicate_node_indexes", "sources_without_visible_subscriptions") if result[k]]
    items += sorted({r["status"].lower() for r in result["subscriptions"] if r["status"] != "ID_FOUND"})
    return emit(result, int(bool(items)), "REVIEW" if items else "PASS", items,
                "核查实际图合成、重复 ID 和静态无法解析的订阅。" if items else
                "继续核对状态字段、加载配置与事件传递证据。")


if __name__ == "__main__":
    raise SystemExit(main())
