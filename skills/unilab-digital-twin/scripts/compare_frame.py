"""Compare two projections of one scene snapshot. Run offline, using Python 3.11+."""
import argparse
import json
from decimal import Decimal, DecimalException, localcontext
import sys
from pathlib import Path

SCALE = {"mm": 1, "cm": 10, "m": 1000}
AXES = ("x", "y", "z")


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("JSON 对象有重复键")
    return data


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_text(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def bounded(value):
    # Decimal places are bounded so subtraction and squaring stay exact.
    return (isinstance(value, Decimal) and value.is_finite()
            and value.adjusted() < 48 and value.as_tuple().exponent >= -48)


def as_number(value):
    if value == value.to_integral_value():
        return int(value)
    number = float(value)
    # Preserve long fractional coordinates in the report as decimal text.
    return number if Decimal(str(number)) == value else format(value, "f")


def parse(path, reference):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_int=Decimal, parse_float=Decimal, parse_constant=Decimal)
    keys = {"mode", "snapshot", "frame", "axes", "unit", "objects"}
    require(isinstance(data, dict) and set(data) == keys,
            "快照须且仅含 " + ", ".join(sorted(keys)))
    require(data["mode"] in ("live", "replay"), "mode 只接受 live 或 replay")
    require(all(is_text(data[k]) for k in ("snapshot", "frame")), "缺少快照标识或坐标系")
    require(is_text(data["unit"]) and data["unit"] in SCALE, "unit 应为 mm、cm 或 m")
    order = data["axes"]
    require(isinstance(order, list) and len(order) == 3 and
            all(isinstance(a, str) and a in ("x", "y", "z", "-x", "-y", "-z") for a in order)
            and {a[-1] for a in order} == set(AXES), "axes 必须为带可选负号的 x、y、z 排列")
    scale = SCALE[data["unit"]]
    require(isinstance(data["objects"], list), "objects 应为列表")
    require(not reference or data["objects"], "基准快照为空，无法验收")
    by_id = {}
    for n, item in enumerate(data["objects"]):
        require(isinstance(item, dict) and
                set(item) == {"id", "label", "state", "visible", "position"},
                f"objects[{n}] 字段不完整或含未知字段")
        key = item["id"]
        require(is_text(key) and key not in by_id, f"objects[{n}] 的 id 无效或重复")
        require(isinstance(item["label"], str) and is_text(item["state"])
                and type(item["visible"]) is bool, f"{key} 标签、状态或显隐字段无效")
        pos = item["position"]
        require(isinstance(pos, list) and len(pos) == 3 and
                all(map(bounded, pos)),
                f"{key} 坐标应为三个有限数，整数和小数部分各最多 48 位")
        xyz = {a[-1]: v * scale * (-1 if a.startswith("-") else 1) for a, v in zip(order, pos)}
        by_id[key] = {k: item[k] for k in ("label", "state", "visible")}
        by_id[key]["xyz_mm"] = [xyz[a] for a in AXES]
    return {k: data[k] for k in ("mode", "snapshot", "frame")}, by_id


def compare(reference, actual, tolerance):
    with localcontext() as ctx:
        # Up to 48 integer digits + 3 for unit conversion + 48 fractional
        # digits. Reserve enough precision for differences and squared sums.
        ctx.prec = 224
        return compare_exact(reference, actual, Decimal(tolerance))


def compare_exact(reference, actual, tolerance):
    require(bounded(tolerance) and tolerance >= 0, "容差应为非负有限数，整数和小数部分各最多 48 位")
    base, expected = parse(reference, True)
    observed, found = parse(actual, False)
    if base != observed:
        return {"status": "not_comparable", "expected": base, "actual": observed,
                "different_keys": [k for k in base if base[k] != observed[k]]}
    differences = []
    matching_ids = sorted(expected.keys() & found.keys())
    for key in matching_ids:
        a, b = expected[key], found[key]
        changes = {k: {"expected": a[k], "actual": b[k]} for k in ("label", "state", "visible")
                   if a[k] != b[k]}
        squared = sum((x - y) ** 2 for x, y in zip(a["xyz_mm"], b["xyz_mm"]))
        if squared > tolerance ** 2:
            distance = squared.sqrt()
            changes["position"] = {
                "expected_mm": list(map(as_number, a["xyz_mm"])),
                "actual_mm": list(map(as_number, b["xyz_mm"])),
                "distance_mm": (int(distance) if distance == distance.to_integral_value()
                                else float(distance)),
            }
        if changes:
            differences.append({"id": key, "changes": changes})
    return {"status": "different" if differences or expected.keys() != found.keys() else "match",
            **base, "tolerance_mm": as_number(tolerance), "compared": len(matching_ids),
            "missing": sorted(expected.keys() - found.keys()),
            "extra": sorted(found.keys() - expected.keys()), "differences": differences}


def main():
    parser = argparse.ArgumentParser(description="离线对齐同一场景快照的展示字段")
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--tolerance-mm", default="0", help="允许的三维欧氏距离，默认精确一致")
    args = parser.parse_args()
    try:
        result = compare(args.reference, args.actual, args.tolerance_mm)
    except (ValueError, OSError, OverflowError, RecursionError, DecimalException) as exc:
        print(f"输入无效：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    return int(result["status"] != "match")


if __name__ == "__main__":
    raise SystemExit(main())
