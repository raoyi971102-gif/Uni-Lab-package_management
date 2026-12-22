"""Compare a documented sender schema to a receiver schema in one direction."""
import argparse
import json
import sys
from pathlib import Path

TYPES = ("string", "integer", "number", "boolean", "object", "array")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "JSON 对象有重复键")
    return data


def text(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def load(path, receiver):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    keys = {"interface", "direction", "revision", "fields"}
    if receiver:
        keys.add("unknown_fields")
    require(isinstance(data, dict) and data.keys() == keys,
            f"{path.name} 顶层应包括且只包括 " + ", ".join(sorted(keys)))
    require(text(data["interface"]) and text(data["revision"])
            and data["direction"] in ("request", "response"), f"{path.name} 接口标识、版本或方向无效")
    if receiver:
        require(data["unknown_fields"] in ("ignore", "reject"), "unknown_fields 只接受 ignore 或 reject")
    require(isinstance(data["fields"], dict) and data["fields"], f"{path.name} fields 必须是非空对象")
    base = {"type", "required", "nullable", "unit"}
    for key, field in data["fields"].items():
        require(text(key) and isinstance(field, dict) and base <= field.keys() <= base | {"enum"},
                f"{path.name} {key} 字段定义不完整或有未知属性")
        require(field["type"] in TYPES and type(field["required"]) is bool
                and type(field["nullable"]) is bool
                and (field["unit"] is None or text(field["unit"])), f"{key} 类型、必选、可空或单位无效")
        if "enum" in field:
            values = field["enum"]
            require(field["type"] == "string" and isinstance(values, list) and values
                    and all(isinstance(v, str) for v in values) and len(set(values)) == len(values),
                    f"{key} enum 仅支持非空且无重复的字符串列表")
    return data


def compare(sender, receiver):
    source, dest = load(sender, False), load(receiver, True)
    context = {side: {k: data[k] for k in ("interface", "direction", "revision")}
               for side, data in (("sender", source), ("receiver", dest))}
    mismatches = [k for k in ("interface", "direction") if source[k] != dest[k]]
    if mismatches:
        return {**context, "status": "not_comparable", "different_keys": mismatches}

    outgoing, accepted = source["fields"], dest["fields"]
    issues, notes = [], []

    def record(key, kind, a, b, breaking):
        (issues if breaking else notes).append({"field": key, "kind": kind, "sender": a, "receiver": b})

    for key in sorted(outgoing.keys() | accepted.keys()):
        a, b = outgoing.get(key), accepted.get(key)
        if a is None:
            record(key, "missing", None, b, b["required"])
            continue
        if b is None:
            record(key, "unknown_field", a, dest["unknown_fields"], dest["unknown_fields"] == "reject")
            continue
        if a["type"] != b["type"]:
            widening = a["type"] == "integer" and b["type"] == "number"
            record(key, "type", a["type"], b["type"], not widening)
        for prop, breaking in (("required", b["required"]), ("nullable", a["nullable"]), ("unit", True)):
            if a[prop] != b[prop]:
                record(key, prop, a[prop], b[prop], breaking)
        if a["type"] == b["type"] == "string":
            emitted = set(a.get("enum", []))
            allowed = set(b.get("enum", []))
            if emitted != allowed:
                breaking = bool(allowed and (not emitted or emitted - allowed))
                record(key, "enum", sorted(emitted) or None, sorted(allowed) or None, breaking)
    shared = len(outgoing.keys() & accepted.keys())
    if not shared:
        notes.append({"kind": "no_shared_fields", "reason": "无共同字段，核对消息范围及字段路径映射"})
    status = "issues" if issues else ("compatible_in_scope" if shared else "needs_review")
    return {**context, "status": status, "shared": shared, "issues": issues, "notes": notes}


def main():
    parser = argparse.ArgumentParser(description="离线比较同一报文发送方与接收方文档")
    parser.add_argument("sender", type=Path)
    parser.add_argument("receiver", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.sender, args.receiver)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        print(f"输入无效：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "compatible_in_scope")


if __name__ == "__main__":
    raise SystemExit(main())
