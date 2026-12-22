"""Check local UniLab catalog identities and match a scoped, manually reviewed evidence ledger."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ID = ("厂商", "型号", "注册ID")
VERSIONS = ("UniLabOS版本", "设备软件或固件版本")
EVIDENCE_ID = ("vendor", "model", "registry_id")
EVIDENCE_VERSION = ("platform", "firmware")
LEDGER = EVIDENCE_ID + EVIDENCE_VERSION + ("capability", "scope", "source", "verdict")
SCOPES = ("DOCUMENT", "CODE", "SIMULATION", "HARDWARE", "DELIVERY")
UNKNOWN = {"", "-", "--", "?", "待补", "待确认", "未知", "暂无", "未核实", "待核实",
           "none", "null", "unknown", "tbd", "n/a", "na", "未填写"}


def known(value):
    return value.strip().lower() not in UNKNOWN


def table(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not set(required).issubset(fields) or len(set(fields)) != len(fields) or "" in fields:
            raise ValueError("missing or duplicate columns")
        records = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"wrong column count near line {reader.line_num}")
            records.append((reader.line_num, {k: v.strip() for k, v in row.items()}))
        if not records:
            raise ValueError("empty table")
        return records


def values(row, fields):
    return tuple(row.get(key, "") for key in fields)


def audit(args):
    catalog = table(args.catalog, ID)
    identities = Counter(values(r, ID) for _, r in catalog)
    registry = defaultdict(set)
    for identity in identities:
        if all(map(known, identity)):
            registry[identity[2]].add(identity[:2])
    ledger = defaultdict(list)
    outside = 0
    if args.evidence:
        for n, row in table(args.evidence, LEDGER):
            if (row["scope"] not in SCOPES or row["verdict"] not in {"SUPPORT", "CONTRADICT", "UNCLEAR"}
                    or not all(known(row[key]) for key in LEDGER)):
                raise ValueError(f"incomplete or invalid evidence near line {n}")
            key = values(row, EVIDENCE_ID)
            if (row["scope"], row["capability"]) != (args.scope, args.capability) or key not in identities:
                outside += 1
                continue
            ledger[key].append((n, values(row, EVIDENCE_VERSION), row["verdict"]))
    rows = []
    for n, model in catalog:
        key, versions = values(model, ID), values(model, VERSIONS)
        gaps = [k for k in ID + VERSIONS if not known(model.get(k, ""))]
        flags = []
        if identities[key] > 1:
            flags.append("repeated_identity")
        if len(registry[key[2]]) > 1:
            flags.append("shared_registry")
        matched = [(line, result) for line, version, result in ledger[key] if version == versions]
        results = {result for _, result in matched}
        if not all(map(known, key)):
            status = "INCOMPLETE_IDENTITY"
        elif not args.evidence:
            status = "INVENTORY_ONLY"
        elif not all(map(known, versions)):
            status = "UNKNOWN_VERSION"
        elif not matched:
            status = "OTHER_VERSION" if ledger[key] else "NO_MATCH"
        elif "SUPPORT" in results and "CONTRADICT" in results:
            status = "CONFLICT"
        elif "CONTRADICT" in results:
            status = "COUNTEREVIDENCE"
        elif "UNCLEAR" in results:
            status = "REVIEW"
        else:
            status = "SUPPORT_RECORDED"
        rows.append({"line": n, "status": status, "missing": gaps, "flags": flags,
                     "evidence_lines": [line for line, _ in matched]})
    return {"scope": args.scope or "inventory only", "catalog_rows": len(rows),
            "counts": dict(Counter(r["status"] for r in rows)),
            "ledger_outside_identity_or_scope": outside,
            "flagged_rows": sum(bool(r["flags"] or r["missing"]) for r in rows), "rows": rows}


def emit(report, rc, decision, items, action, scope="CATALOG"):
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
    p.add_argument("catalog", type=Path)
    p.add_argument("--evidence", type=Path)
    p.add_argument("--scope", choices=SCOPES)
    p.add_argument("--capability")
    args = p.parse_args()
    if any(x is not None for x in (args.evidence, args.scope, args.capability)):
        if not (args.evidence and args.scope and args.capability and known(args.capability)):
            return invalid("provide --evidence, --scope and --capability together")
    try:
        result = audit(args)
    except (OSError, ValueError, csv.Error) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    states = set(result["counts"])
    items = sorted(s.lower() for s in states - {"INVENTORY_ONLY", "SUPPORT_RECORDED"})
    items.extend(sorted({f for row in result["rows"] for f in row["flags"]}))
    if any(row["missing"] for row in result["rows"]):
        items.append("missing_metadata")
    rc = int(bool(items))
    if not args.evidence:
        return emit(result, rc, "NOT_ASSESSED", items + ["evidence_not_checked"],
                    "仅检查登记信息。补齐身份和版本，按单项能力核对直接证据。")
    if "COUNTEREVIDENCE" in states:
        decision, action = "FAIL", "标出明确反证涉及的型号和版本，收窄承诺范围。"
    elif states & {"UNKNOWN_VERSION", "INCOMPLETE_IDENTITY", "OTHER_VERSION", "NO_MATCH"}:
        decision, action = "BLOCKED", "逐行补齐身份及同版本、同范围的证据，并单列反证和冲突。"
    elif items:
        decision, action = "REVIEW", "复核重名、共用注册、证据冲突和待定项。"
    else:
        decision, action = "PASS", "仅表示复核表有匹配的支持记录，承诺前复阅原始材料。"
    return emit(result, rc, decision, items, action, "EVIDENCE_LEDGER/" + args.scope)


if __name__ == "__main__":
    raise SystemExit(main())
