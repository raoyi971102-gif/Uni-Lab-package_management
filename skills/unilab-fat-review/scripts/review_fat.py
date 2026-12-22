"""Reconcile a scoped FAT plan against one project's single-run CSV export."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

MATRIX_FIELDS = {"overall_outcome", "site_outcome", "interface_outcome",
                 "site_evidence", "interface_evidence"}
CLEAN = "RECORDED_PASS"
UNRESOLVED = {"NOT_RUN", "BLOCKED", "SKIPPED", "ABORTED", "MANUAL", "PARTIAL",
              "NOT_APPLICABLE", "PENDING", "DEFERRED"}
FAIL = {"FAILED", "FAIL", "ERROR"}


def read_csv(path):
    raw = path.read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    cols = reader.fieldnames or []
    if len(cols) != len(set(cols)) or not cols or "" in cols:
        raise ValueError("invalid or repeated header")
    rows = []
    for r in reader:
        if None in r or None in r.values():
            raise ValueError("malformed CSV row")
        rows.append((reader.line_num, {k: v.strip() for k, v in r.items()}))
    return set(cols), rows, hashlib.sha256(raw).hexdigest()


def classify(row, matrix):
    scope = [k for k in ("remaining", "deferred_scope") if row.get(k)]
    if matrix:
        total = row["overall_outcome"]
        parts = {p: row[p+"_outcome"] for p in ("site", "interface")}
        active = [p for p in parts if parts[p] != "NOT_APPLICABLE"]
        if any(parts[p] in FAIL for p in active):
            return "FAIL", scope + ["component_failure"]
        if not active or any(parts[p] != "PASS" for p in active):
            scope.append("check_components")
        if any(not valid(row[p+"_evidence"]) for p in active):
            scope.append("check_evidence")
    else:
        total = row["outcome"]
        if not valid(row["evidence"]):
            scope.append("check_evidence")
    if total in FAIL:
        return "FAIL", scope
    if total == "PASS":
        return ("REVIEW" if scope else CLEAN), scope
    return (total if total in UNRESOLVED else "UNKNOWN"), scope


def valid(value):
    return value.casefold() not in {"", "-", "n/a", "none", "null", "无", "暂无", "待补", "待确认"}


def review(plan, results, mode, device):
    cols, wanted, plan_hash = read_csv(plan)
    keys = cols & {"id", "case_id"}
    if len(keys) != 1:
        raise ValueError("plan needs exactly one of id or case_id")
    key = keys.pop()
    if not mode.strip() or not device.strip():
        raise ValueError("empty scope")
    if any(("device" in r and r["device"] != device) or
           ("mode" in r and r["mode"] != mode) for _, r in wanted):
        raise ValueError("plan scope differs: provide one explicit scope")
    ids = [r[key] for _, r in wanted]
    if not ids or "" in ids or len(set(ids)) != len(ids):
        raise ValueError("empty or duplicate plan ID")
    planned_runs = {r["run_id"] for _, r in wanted if "run_id" in cols}
    if "" in planned_runs or len(planned_runs) > 1:
        raise ValueError("plan must cover a single nonempty run_id")

    columns, rows, result_hash = read_csv(results)
    if not {"mode", "device", "case_id"} <= columns:
        raise ValueError("expected FAT results by device, mode and case_id")
    matrix = "overall_outcome" in columns
    if (matrix and "outcome" in columns) or (not matrix and columns & MATRIX_FIELDS):
        raise ValueError("mixed or incomplete FAT formats")
    if not (MATRIX_FIELDS if matrix else {"outcome", "evidence"}) <= columns:
        raise ValueError("unsupported report columns")
    grouped = defaultdict(list)
    run_ids = set()
    for line, row in rows:
        if not all(row[k] for k in ("mode", "device", "case_id")):
            raise ValueError("missing result identity")
        if (row["mode"], row["device"]) == (mode, device):
            if "run_id" in columns:
                run_ids.add(row["run_id"])
                if "" in run_ids or len(run_ids) > 1 or (planned_runs and run_ids != planned_runs):
                    raise ValueError("empty, mixed or mismatched run_id in scope")
            grouped[row["case_id"]].append((line, row))
    findings, exemptions = [], []
    for n, req in wanted:
        cid = req[key]
        matches = grouped.get(cid, [])
        checked = [classify(r, matrix) for _, r in matches]
        for line, row in matches:
            excluded = [k for k in ("site_outcome", "interface_outcome", "overall_outcome", "outcome")
                        if row.get(k) == "NOT_APPLICABLE"]
            if excluded:
                exemptions.append({"case_id": cid, "result_line": line, "fields": excluded})
        if not matches:
            state, flags = "MISSING", []
        elif len(matches) != 1:
            state = "FAIL" if any(x == "FAIL" for x, _ in checked) else "DUPLICATE"
            flags = ["multiple_rows"]
        else:
            state, flags = checked[0]
        findings.append({"case_id": cid, "plan_line": n, "result_lines": [i for i, _ in matches],
                         "status": state, "flags": flags})
    return {"scope": "records only; no release decision", "mode": mode, "device": device,
            "exemptions_to_check": exemptions, "run_id_recorded": bool(run_ids),
            "plan_sha256": plan_hash, "results_sha256": result_hash,
            "ignored_other_scope": len(rows) - sum(map(len, grouped.values())),
            "out_of_plan": sorted(set(grouped) - set(ids)),
            "counts": dict(Counter(r["status"] for r in findings)), "items": findings}


def emit(report, rc, decision, items, action, scope="FAT_RECORDS"):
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
    p.add_argument("plan", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("--device", required=True)
    p.add_argument("--mode", required=True)
    args = p.parse_args()
    try:
        result = review(args.plan, args.results, args.mode, args.device)
    except (ValueError, OSError, csv.Error) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    states = set(result["counts"])
    items = sorted(s.lower() for s in states if s != CLEAN)
    if result["out_of_plan"]:
        items.append("out_of_plan")
    if result["exemptions_to_check"]:
        items.append("exemptions_to_check")
    if not result["run_id_recorded"]:
        items.append("verify_run_from_export")
    if "FAIL" in states:
        decision, action = "FAIL", "保留原失败证据，按合同条款列整改和复验条件。"
    elif states & {"MISSING", "BLOCKED", "NOT_RUN", "ABORTED", "SKIPPED"}:
        decision, action = "BLOCKED", "补齐同轮、同设备的必测记录，另列延期与豁免依据。"
    elif items:
        decision, action = "REVIEW", "复核轮次、分项适用性和剩余范围，保留未决条款。"
    else:
        decision, action = "PASS", "仅记录核对通过。按合同复阅原证据和见证条件。"
    rc = int(bool(result["out_of_plan"]) or states != {CLEAN})
    return emit(result, rc, decision, items, action, "FAT_RECORDS/" + args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
