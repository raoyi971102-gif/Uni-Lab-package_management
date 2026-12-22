"""Run 'python -B -X utf8 tests/test_reports.py' from the suite root. Offline only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Skill, script, built-in inputs, exit code, expected decision, scope.
EXAMPLES = [
    ("protocol-review", "check_coverage", ["requirements.csv", "review.csv"],
     1, "REVIEW", "REQUIREMENT_REVIEW"),
    ("business-implementation", "check_trace", ["N-01.expected.json", "N-01.actual.json"],
     0, "PASS", "RECORDED_STEPS"),
    ("device-driver-integration", "compare_contract",
     ["sensor_example.py.txt", "StandardSensor", "sensor_example.py.txt", "CompatibleSensor"],
     0, "PASS", "DRIVER_DECLARATIONS"),
    ("plc-mapping", "inspect_points", ["current.csv", "--before", "previous.csv", "--mapping", "bindings.csv"],
     1, "REVIEW", "POINT_TABLE_DIFF_BINDINGS"),
    ("offline-testing", "review_junit", ["requirements.json", "results.xml"],
     1, "BLOCKED", "MAPPED_JUNIT"),
    ("acceptance", "review_fat", ["plan.csv", "acceptance_matrix.csv", "--mode", "SIMULATION", "--device", "room_A"],
     1, "BLOCKED", "FAT_RECORDS/SIMULATION"),
    ("station-design", "check_bindings", ["station.json", "consumer.py.txt"],
     1, "REVIEW", "SUBSCRIPTION_IDS"),
    ("troubleshooting", "trace_events", ["events.jsonl"],
     1, "REVIEW", "EVENT_CORRELATION"),
    ("capability-audit", "audit_catalog",
     ["catalog.csv", "--evidence", "evidence.csv", "--scope", "HARDWARE", "--capability", "status"],
     1, "BLOCKED", "EVIDENCE_LEDGER/HARDWARE"),
    ("delivery", "verify_delivery", ["packet", "--manifest", "-"],
     0, "PASS", "DELIVERY_FILE_HASHES"),
]


def skill(number):
    return ROOT / ("unilab-" + EXAMPLES[number - 1][0])


def execute(number, *args, data=None):
    script = skill(number) / "scripts" / (EXAMPLES[number - 1][1] + ".py")
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", script, *args],
                          cwd=skill(number) / "references", input=data, capture_output=True, timeout=20)


class ReportContract(unittest.TestCase):
    def review(self, number, code, decision, *args, data=None):
        process = execute(number, *args, data=data)
        self.assertEqual(process.returncode, code, (process.stdout, process.stderr))
        self.assertNotIn(b"private_test_marker", process.stdout + process.stderr)
        obj = json.loads(process.stdout)
        self.assertEqual(obj["execution_status"], "ERROR" if code == 2 else "COMPLETED")
        self.assertEqual(obj["assessment_status"], decision)
        self.assertIsInstance(obj["open_items"], list)
        self.assertEqual(bool(obj["open_items"]), decision != "PASS")
        self.assertTrue(all(isinstance(x, str) and x for x in obj["open_items"]))
        for field in ("evidence_scope", "next_action"):
            self.assertIsInstance(obj[field], str)
            self.assertTrue(obj[field].strip())
        return obj

    def test_scoped_examples(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        recorded = {(item["name"], case["script"]): (case["args"], case["report"]["exit"],
                    case["report"]["assessment"], case["report"]["scope"])
                    for item in catalog for case in item["samples"] if "report" in case}
        expected = {("unilab-" + name, script + ".py"): (args, code, decision, scope)
                    for name, script, args, code, decision, scope in EXAMPLES}
        self.assertEqual(recorded, expected)
        for i, (name, _, argv, code, decision, scope) in enumerate(EXAMPLES, 1):
            with self.subTest(name=name):
                data = None
                if i == 10:
                    prepared = execute(i, "packet", "--prepare", "allowlist.json")
                    self.assertEqual(prepared.returncode, 0)
                    self.assertEqual(set(json.loads(prepared.stdout)), {"sha256"})
                    data = prepared.stdout
                report = self.review(i, code, decision, *argv, data=data)
                self.assertEqual(report["evidence_scope"], scope)

    def test_invalid_invocation(self):
        for i in range(1, len(EXAMPLES) + 1):
            with self.subTest(skill=skill(i).name):
                report = self.review(i, 2, "NOT_ASSESSED")
                self.assertEqual(report["open_items"], ["invalid_input"])

    def test_reviewed_requirement_is_still_open(self):
        with tempfile.TemporaryDirectory() as d:
            req, audit = Path(d) / "plan.csv", Path(d) / "audit.csv"
            req.write_text("id,title\nP1,档案查询\n", encoding="utf-8")
            audit.write_text("id,assessment,source,reason,owner,close_when\n"
                             "P1,明确不支持,手册,private_test_marker,厂商,补充依据\n", encoding="utf-8")
            report = self.review(1, 0, "REVIEW", req, audit)
            self.assertEqual(report["open_ids"], ["P1"])

    def test_mapped_and_unmapped_failures_are_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            req, xml = Path(d) / "map.json", Path(d) / "run.xml"
            req.write_text('{"N1":["demo::one"]}', encoding="utf-8")
            ok = '<testcase classname="demo" name="one"/>'
            failure = '<testcase classname="demo" name="two"><failure>private_test_marker</failure></testcase>'
            xml.write_text("<testsuite>" + ok + failure + "</testsuite>", encoding="utf-8")
            report = self.review(5, 0, "REVIEW", req, xml)
            self.assertEqual(report["requirements"][0]["status"], "PASS")
            self.assertEqual(report["unmapped_outcomes"], {"FAIL": 1})
            self.assertIn("unmapped_fail", report["open_items"])
            req.write_text('{"N1":["demo::two"]}', encoding="utf-8")
            report = self.review(5, 1, "FAIL", req, xml)
            self.assertIn("mapped_fail", report["open_items"])

    def test_inventory_without_supporting_records(self):
        with tempfile.TemporaryDirectory() as d:
            catalog = Path(d) / "model.csv"
            catalog.write_text("厂商,型号,注册ID,UniLabOS版本,设备软件或固件版本\nDemo,A,id,1,2\n",
                               encoding="utf-8")
            report = self.review(9, 0, "NOT_ASSESSED", catalog)
            self.assertEqual(report["counts"], {"INVENTORY_ONLY": 1})
            self.assertIn("evidence_not_checked", report["open_items"])

    def test_exemptions_and_missing_run_ids(self):
        with tempfile.TemporaryDirectory() as d:
            plan, matrix = Path(d) / "plan.csv", Path(d) / "results.csv"
            plan.write_text("id\nA1\n", encoding="utf-8")
            argv = (plan, matrix, "--mode", "SIMULATION", "--device", "room")
            header = ("mode,device,case_id,site_outcome,interface_outcome,overall_outcome,"
                      "site_evidence,interface_evidence")
            row = "SIMULATION,room,A1,NOT_APPLICABLE,PASS,PASS,,proof"
            matrix.write_text(header + "\n" + row + "\n", encoding="utf-8")
            report = self.review(6, 0, "REVIEW", *argv)
            self.assertEqual(report["counts"], {"RECORDED_PASS": 1})
            self.assertEqual(set(report["open_items"]), {"exemptions_to_check", "verify_run_from_export"})
            matrix.write_text(header + ",run_id\n" + row + ",R1\n", encoding="utf-8")
            self.assertEqual(self.review(6, 0, "REVIEW", *argv)["open_items"], ["exemptions_to_check"])
            matrix.write_text(header + ",run_id\nSIMULATION,room,A1,PASS,PASS,PASS,s,i,R1\n",
                              encoding="utf-8")
            self.assertEqual(self.review(6, 0, "PASS", *argv)["evidence_scope"], "FAT_RECORDS/SIMULATION")

    def test_manifest_changed(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "packet"
            folder.mkdir()
            sample = folder / "data.csv"
            sample.write_text("original", encoding="utf-8")
            manifest = execute(10, folder, "--prepare", "-", data=b'["data.csv"]')
            self.assertEqual(manifest.returncode, 0)
            sample.write_text("private_test_marker", encoding="utf-8")
            report = self.review(10, 1, "FAIL", folder, "--manifest", "-", data=manifest.stdout)
            self.assertEqual(report["changed"], ["data.csv"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
