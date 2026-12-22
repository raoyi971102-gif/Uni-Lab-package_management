"""Inspect PLC CSV/TSV exports, optional previous version and explicit mapping. No network."""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path

ALIASES = {
    "name": ("变量名", "Name", "name"),
    "type": ("数据类型", "DataType", "data_type"),
    "node": ("NodeId", "node_id", "NodeID"),
    "symbol": ("EnglishName", "英文名"),
    "address": ("软元件地址", "地址", "Address"),
    "unit": ("单位", "unit", "Unit"),
    "access": ("读写属性", "读写", "Access", "AccessLevel"),
    "kind": ("NodeType", "节点类型"),
}
SCALAR = set(("BOOL BOOLEAN BYTE SBYTE SINT USINT WORD DWORD LWORD INT UINT DINT UDINT LINT "
              "ULINT INT16 UINT16 INT32 UINT32 INT64 UINT64 REAL LREAL FLOAT DOUBLE "
              "STRING WSTRING DATETIME DATE TIME").split())


def read_table(path):
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        codec = "utf-16"
    else:
        try:
            raw.decode("utf-8-sig")
            codec = "utf-8-sig"
        except UnicodeDecodeError:
            codec = "gb18030"
    text = raw.decode(codec)
    if not text.strip() or "\x00" in text:
        raise ValueError("encoding or empty file")
    first = text.splitlines()[0]
    sep = "\t" if first.count("\t") > first.count(",") else ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=sep, strict=True)
    header = [k.strip() for k in next(reader)]
    if header[-1:] == [""]:
        header.pop()
    if not header or not all(header) or len(header) != len(set(header)):
        raise ValueError("ambiguous header")
    data = []
    for row in reader:
        if not any(x.strip() for x in row):
            continue
        if len(row) == len(header)+1 and not row[-1].strip():
            row.pop()
        if len(row) != len(header):
            raise ValueError("column count")
        data.append((reader.line_num, dict(zip(header, map(str.strip, row)))))
    if not data:
        raise ValueError("empty table")
    return header, data, {"sha256": hashlib.sha256(raw).hexdigest(), "encoding": codec,
                          "delimiter": "tab" if sep == "\t" else "comma", "rows": len(data)}


def index(path):
    header, data, info = read_table(path)
    fields = {}
    for key, labels in ALIASES.items():
        found = [label for label in labels if label in header]
        if len(found) > 1 or (not found and key in {"name", "type"}):
            raise ValueError("ambiguous or missing column")
        if found:
            fields[key] = found[0]
    names, nodes, addresses = defaultdict(list), defaultdict(list), defaultdict(list)
    findings = []
    for line, row in data:
        item = {key: row[label] for key, label in fields.items()}
        name = item.pop("name")
        if name:
            names[name].append((line, item))
        else:
            findings.append({"line": line, "reason": "blank_name"})
        if item.get("node"):
            nodes[item["node"]].append(line)
        elif "node" in item:
            findings.append({"line": line, "reason": "blank_node"})
        if item.get("address"):
            addresses[item["address"]].append(line)
        if item["type"].upper() not in SCALAR:
            findings.append({"line": line, "reason": "non_scalar_or_unknown_type"})
        if "kind" in item and item["kind"].upper() != "VARIABLE":
            findings.append({"line": line, "reason": "node_kind_needs_review"})
    for key, members in names.items():
        if len(members) > 1:
            findings.append({"reason": "duplicate_name", "name": key,
                             "lines": [r[0] for r in members]})
    for lines in nodes.values():
        if len(lines) > 1:
            findings.append({"reason": "shared_node", "lines": lines})
    for lines in addresses.values():
        if len(lines) > 1:
            findings.append({"reason": "shared_address", "lines": lines})
    info.update(columns=fields, distinct_names=len(names), review=findings)
    return names, info


def diff(before, after):
    changes = []
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name, []), after.get(name, [])
        if len(old) > 1 or len(new) > 1:
            fields = ["ambiguous"]
        elif not old or not new:
            fields = ["added" if new else "removed"]
        else:
            a, b = old[0][1], new[0][1]
            fields = [k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
        if fields:
            changes.append({"name": name, "before": [r[0] for r in old],
                            "after": [r[0] for r in new], "fields": fields})
    return changes


def bindings(path, names):
    header, rows, info = read_table(path)
    required = {"logical_id", "variable", "data_type"}
    compared = {"data_type": "type", "node_id": "node", "unit": "unit", "access": "access",
                "address": "address", "symbol": "symbol"}
    if not required <= set(header):
        raise ValueError("mapping header")
    info["unchecked_columns"] = sorted(set(header) - required - set(compared))
    seen, reverse, checks = set(), defaultdict(list), []
    for line, r in rows:
        key, name = r["logical_id"], r["variable"]
        if key in seen or not all(r[k] for k in required):
            raise ValueError("mapping identity")
        seen.add(key)
        reverse[name].append(key)
        found, problems = names.get(name, []), []
        if len(found) != 1:
            problems.append("missing" if not found else "ambiguous")
        else:
            fields = found[0][1]
            for col, field in compared.items():
                if r.get(col) and r[col] != fields.get(field):
                    problems.append("check_" + field)
            if fields["type"].upper() not in SCALAR or fields.get("kind","VARIABLE").upper() != "VARIABLE":
                problems.append("review_shape")
        checks.append({"logical_id": key, "map_line": line,
                       "point_lines": [x[0] for x in found], "review": problems})
    info.update(bindings=checks, shared_variables=[ids for ids in reverse.values() if len(ids)>1])
    return info


def emit(report, rc, decision, items, action, scope="POINT_TABLE"):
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
    p = LocalParser(description=__doc__, allow_abbrev=False)
    p.add_argument("current", type=Path)
    p.add_argument("--before", type=Path)
    p.add_argument("--mapping", type=Path)
    args = p.parse_args()
    try:
        names, info = index(args.current)
        report = {"current": info}
        items = ["current.review"] if info["review"] else []
        if args.before:
            old, report["previous"] = index(args.before)
            report["changes"] = diff(old, names)
            if report["previous"]["review"]:
                items.append("previous.review")
            if report["changes"]:
                items.append("changes")
        if args.mapping:
            check = report["mapping"] = bindings(args.mapping, names)
            items.extend("mapping." + k for k in ("shared_variables", "unchecked_columns") if check[k])
            if any(x["review"] for x in check["bindings"]):
                items.append("mapping.bindings")
    except (ValueError, csv.Error, OSError, StopIteration) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    scope = "POINT_TABLE" + ("_DIFF" if args.before else "") + ("_BINDINGS" if args.mapping else "")
    return emit(report, int(bool(items)), "REVIEW" if items else "PASS", items,
                "按报告源行核实变更、歧义和未检查列。" if items else
                "保留表版本与已核对字段，单独确认现场语义。", scope)


if __name__ == "__main__":
    raise SystemExit(main())
