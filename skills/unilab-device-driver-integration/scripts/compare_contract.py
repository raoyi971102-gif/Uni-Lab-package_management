"""Compare direct Python @action and @property declarations without importing either file."""
import argparse
import ast
import csv
import json
from pathlib import Path


def decorator_name(expr):
    target = expr.func if isinstance(expr, ast.Call) else expr
    if isinstance(target, ast.Attribute):
        return target.attr
    if isinstance(target, ast.Name):
        return target.id
    return ""


def shape(node):
    """Structural comparison only. Never print default values or raw source."""
    return ast.dump(node) if node is not None else None


def signature(fn, kind):
    a = fn.args
    positional = [*a.posonlyargs, *a.args]
    if not positional or positional[0].arg != "self":
        raise ValueError(f"{fn.name}:{fn.lineno} 只支持带 self 的实例方法")
    params = [*positional, *a.kwonlyargs]
    defaults = [None] * (len(positional)-len(a.defaults)) + a.defaults + a.kw_defaults
    kinds = (["pos_only"]*len(a.posonlyargs) + ["regular"]*len(a.args)
             + ["kw_only"]*len(a.kwonlyargs))
    if a.vararg or a.kwarg or (kind == "property" and len(params) != 1):
        raise ValueError(f"{fn.name}:{fn.lineno} 参数需单独审查")
    return {
        "kind": kind,
        "async": isinstance(fn, ast.AsyncFunctionDef),
        "parameters": [(p.arg, k) for p, k in zip(params[1:], kinds[1:])],
        "annotations": [shape(p.annotation) for p in params[1:]],
        "defaults": [shape(item) for item in defaults[1:]],
        "return": shape(fn.returns),
    }


def extract(path, class_name):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name]
    if len(classes) != 1:
        raise ValueError(f"{class_name} 必须唯一匹配一个顶层类")
    members, lines, seen = {}, {}, set()
    for fn in classes[0].body:
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if fn.name in seen:
            raise ValueError(f"{fn.name}:{fn.lineno} 同名定义、重载或属性写入器需手工审查")
        seen.add(fn.name)
        tags = {decorator_name(d) for d in fn.decorator_list}
        kinds = tags & {"action", "property"}
        if not kinds:
            continue
        if len(kinds) != 1 or tags & {"staticmethod", "classmethod", "not_action"}:
            raise ValueError(f"{fn.name}:{fn.lineno} 装饰器不能明确判定")
        members[fn.name] = signature(fn, kinds.pop())
        lines[fn.name] = fn.lineno
    return members, lines


def compare(ref, candidate):
    expected, src = ref
    actual, dst = candidate
    if not expected:
        raise ValueError("基准类未找到直接声明的 @action 或 @property")
    issues = []
    for name in sorted(expected.keys() | actual.keys()):
        if name not in expected:
            diff = ["extra"]
        elif name not in actual:
            diff = ["missing"]
        else:
            a, b = expected[name], actual[name]
            diff = [key for key in a if a[key] != b[key]]
            if any(v["return"] is None or None in v["annotations"] for v in (a, b)):
                diff.append("untyped")
        if diff:
            issues.append(dict(member=name, reference_line=src.get(name),
                               candidate_line=dst.get(name), review=diff))
    return dict(scope="direct_declarations_only", reference_count=len(expected),
                candidate_count=len(actual), issues=issues)


def coverage(path, device_id, reference, candidate):
    """Catch omissions shared by both source files. Signature checks stay separate."""
    required = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        fields = rows.fieldnames or []
        if any(fields.count(k) != 1 for k in ("device_id", "类型", "英文名")):
            raise ValueError("标准表需要唯一的 device_id、类型、英文名 三列")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"标准表第 {rows.line_num} 行列数不一致")
            if (row["device_id"] or "").strip() != device_id:
                continue
            key = ((row["类型"] or "").strip(), (row["英文名"] or "").strip())
            if key[0] not in {"action", "property"} or not key[1].isidentifier() or key in required:
                raise ValueError(f"标准表第 {rows.line_num} 行接口无效或重复")
            required.add(key)
    if not required:
        raise ValueError("标准表未找到指定设备大类")

    def missing(contract):
        declared = {(info["kind"], name) for name, info in contract[0].items()}
        return [f"{kind}:{name}" for kind, name in sorted(required - declared)]

    return {"required_names": len(required), "missing_reference": missing(reference),
            "missing_candidate": missing(candidate)}


def emit(report, rc, decision, items, action, scope="DRIVER_DECLARATIONS"):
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
    parser.add_argument("reference", type=Path)
    parser.add_argument("reference_class")
    parser.add_argument("candidate", type=Path)
    parser.add_argument("candidate_class")
    parser.add_argument("--standard-csv", type=Path, help="同时检查标准大类的接口名称和种类")
    parser.add_argument("--device-id", help="标准表中的设备大类")
    args = parser.parse_args()
    if (args.standard_csv is None) != (args.device_id is None):
        return invalid("--standard-csv 与 --device-id 需要同时提供")
    try:
        reference = extract(args.reference, args.reference_class)
        candidate = extract(args.candidate, args.candidate_class)
        result = compare(reference, candidate)
        if args.standard_csv:
            result["csv_name_coverage"] = coverage(args.standard_csv, args.device_id,
                                                   reference, candidate)
    except (OSError, ValueError, SyntaxError, RecursionError, csv.Error) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    check = result.get("csv_name_coverage", {})
    items = sorted({kind for issue in result["issues"] for kind in issue["review"]})
    items.extend(k for k in ("missing_reference", "missing_candidate") if check.get(k))
    scope = "DRIVER_DECLARATIONS_AND_CSV_NAMES" if args.standard_csv else "DRIVER_DECLARATIONS"
    return emit(result, int(bool(items)), "REVIEW" if items else "PASS", items,
                "按源行审查差异和标准缺项，再判断兼容性。" if items else
                "单独验证运行时注册、返回语义和隔离用例。", scope)


if __name__ == "__main__":
    raise SystemExit(main())
