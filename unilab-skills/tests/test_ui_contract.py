"""Offline CLI checks for the four display and software contract skills."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = {
    "digital-twin": "compare_frame.py",
    "fe-check": "check_ui.py",
    "schedule-review": "review_schedule.py",
    "protocol-review": "compare_contract.py",
}


class OfflineCLI(unittest.TestCase):
    skill = ""

    @property
    def folder(self):
        return ROOT / "skills" / ("unilab-" + self.skill)

    def asset(self, name):
        return json.loads((self.folder / "assets" / (name + ".json")).read_text(encoding="utf-8"))

    def check(self, *args, code=0):
        cmd = [sys.executable, "-X", "utf8", "-B", "scripts/" + COMMANDS[self.skill]]
        with tempfile.TemporaryDirectory() as temp:
            for i, arg in enumerate(args):
                if isinstance(arg, (dict, bytes)):
                    path = Path(temp) / f"输入-{i}.json"
                    data = arg if isinstance(arg, bytes) else json.dumps(arg, ensure_ascii=False).encode("utf-8")
                    path.write_bytes(data)
                    arg = str(path)
                cmd.append(arg)
            result = subprocess.run(cmd, cwd=self.folder, capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(code, result.returncode, result.stderr + result.stdout)
        if code == 2:
            self.assertEqual("", result.stdout)
            self.assertTrue(result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual("", result.stderr)
        return json.loads(result.stdout)


class FrameCLI(OfflineCLI):
    skill = "digital-twin"
    ref = "assets/reference.json"

    def test_signed_axes_units_and_stable_ids(self):
        result = self.check(self.ref, "assets/display.json")
        self.assertEqual(("match", 2), (result["status"], result["compared"]))

    def test_mismatched_context_stops_comparison(self):
        actual = self.asset("display")
        actual.update(mode="live", frame="other", snapshot="new")
        result = self.check(self.ref, actual, code=1)
        self.assertEqual("not_comparable", result["status"])
        self.assertEqual({"mode", "snapshot", "frame"}, set(result["different_keys"]))
        self.assertNotIn("differences", result)

    def test_missing_extra_and_changed(self):
        data = self.asset("display")
        data["objects"][0]["id"] = "node-C"
        data["objects"][1].update(label="错误", visible=False, state="changed", position=[0, 0, 0])
        result = self.check(self.ref, data, code=1)
        self.assertEqual(["node-B"], result["missing"])
        self.assertEqual(["node-C"], result["extra"])
        self.assertEqual("node-A", result["differences"][0]["id"])
        self.assertEqual({"label", "state", "visible", "position"}, set(result["differences"][0]["changes"]))

    def test_distance_threshold(self):
        actual = self.asset("reference")
        actual["objects"][0]["position"] = [103, -196, 300]
        self.check(self.ref, actual, "--tolerance-mm", "5")
        result = self.check(self.ref, actual, "--tolerance-mm", "4.99", code=1)
        self.assertEqual(5, result["differences"][0]["changes"]["position"]["distance_mm"])

    def test_exact_decimal_units_and_large_integer_mismatch(self):
        reference, actual = self.asset("reference"), self.asset("reference")
        reference["objects"] = [reference["objects"][0]]
        actual["objects"] = [actual["objects"][0]]
        for mm, converted, unit in ((1001, 1.001, "m"), (0.7, 0.07, "cm")):
            with self.subTest(mm=mm):
                reference["objects"][0]["position"] = [mm, 0, 0]
                actual["objects"][0]["position"] = [converted, 0, 0]
                actual["unit"] = unit
                self.assertEqual("match", self.check(reference, actual)["status"])
        actual["unit"] = "mm"
        reference["objects"][0]["position"] = [2**53, 0, 0]
        actual["objects"][0]["position"] = [2**53 + 1, 0, 0]
        result = self.check(reference, actual, code=1)
        diff = result["differences"][0]["changes"]["position"]
        self.assertEqual(1, diff["distance_mm"])
        self.assertEqual(2**53 + 1, diff["actual_mm"][0])
        self.check(reference, actual, "--tolerance-mm", "1")
        self.check(reference, actual, "--tolerance-mm", "0.9999999999999999", code=1)

    def test_nonfinite_and_out_of_range_values(self):
        data = self.asset("display")
        for value in (True, 10**48, 1e-49, float("inf")):
            with self.subTest(value=value):
                data["objects"][0]["position"] = [value, 1, 2]
                self.check(self.ref, data, code=2)
        self.check(self.ref, self.ref, "--tolerance-mm", "NaN", code=2)

    def test_duplicate_id_and_bad_axes_rejected(self):
        data = self.asset("display")
        data["objects"].append(data["objects"][0])
        self.check(self.ref, data, code=2)
        self.check(self.ref, self.asset("display") | {"axes": ["x", "-x", "z"]}, code=2)


class FrontendCLI(OfflineCLI):
    skill = "fe-check"

    def test_evidence_scope(self):
        result = self.check("assets/example.json")
        self.assertEqual(["passed", "passed"], [c["status"] for c in result["cases"]])
        self.assertEqual(12, result["cases"][0]["readings"]["max_memory_growth_mib"])

    def test_ui_regressions(self):
        data = self.asset("example")
        obs = data["cases"][0]["observed"]
        obs.update(rows=13, scroll_x_px=[120, 0], page_overflow_px=4)
        obs["labels"]["filter"] = "Filter"
        obs["memory_mib"]["samples"][-1] = 240
        result = self.check(data, code=1)["cases"][0]
        self.assertEqual("failed", result["status"])
        self.assertEqual({"labels.filter", "rows", "max_scroll_delta_px",
                          "max_page_overflow_px", "max_memory_growth_mib"},
                         {i["metric"] for i in result["issues"]})

    def test_unobserved_is_not_a_pass(self):
        data = self.asset("example")
        del data["cases"][0]["evidence"]
        del data["cases"][0]["observed"]["memory_mib"]
        del data["cases"][0]["observed"]["labels"]["title"]
        result = self.check(data, code=1)["cases"][0]
        self.assertEqual("unverified", result["status"])
        self.assertEqual({"evidence", "memory_mib", "labels.title"}, set(result["missing"]))

    def test_fractional_measurements_exactly_at_limit(self):
        data = self.asset("example")
        case = data["cases"][0]
        case["expected"].update(max_memory_growth_mib=0.1, max_scroll_delta_px=0.3)
        case["observed"]["memory_mib"]["samples"] = [100.1, 110, 100.2]
        case["observed"]["scroll_x_px"] = [0.1, 0.4]
        readings = self.check(data)["cases"][0]["readings"]
        self.assertEqual(0.1, readings["max_memory_growth_mib"])
        self.assertEqual(0.3, readings["max_scroll_delta_px"])
        case["observed"]["scroll_x_px"] = [0.1, 0.4001]
        self.check(data, code=1)

    def test_placeholders_are_not_evidence(self):
        data = self.asset("example")
        for entries in (["待补"], ["-"], ["TBD"], ["   "], ["截图 1", "待提供"]):
            with self.subTest(entries=entries):
                data["cases"][0]["evidence"] = entries
                result = self.check(data, code=1)["cases"][0]
                self.assertEqual("unverified", result["status"])
                self.assertEqual(["evidence"], result["missing"])

    def test_ids_disallow_outer_whitespace(self):
        data = self.asset("example")
        data["cases"][0]["id"] = "A"
        data["cases"][1]["id"] = "A "
        self.check(data, code=2)

    def test_empty_rules_or_bad_samples(self):
        data = self.asset("example")
        data["cases"][0]["observed"]["memory_mib"]["samples"] = [True, 12, 13]
        self.check(data, code=2)
        data = self.asset("example")
        data["cases"][1]["expected"] = {}
        self.check(data, code=2)


class ScheduleCLI(OfflineCLI):
    skill = "schedule-review"

    def test_boundary_and_distinct_resources(self):
        result = self.check("assets/build.json", "--width", "16")
        self.assertEqual(("consistent", 16), (result["status"], result["span"]))
        self.assertEqual(75, result["resources"]["runner-a"]["busy_pct"])
        self.assertEqual(8, result["resources"]["runner-b"]["idle"])
        self.assertEqual("##..............", result["timeline"][0]["bar"])

    def test_nested_windows_busy_union_and_intersections(self):
        tasks = [{"id": key, "resource": "cpu", "start": start, "end": end, "after": []}
                 for key, start, end in (("a", 0, 20), ("b", 2, 7), ("c", 4, 8), ("d", 8, 14))]
        result = self.check({"unit": "ms", "tasks": tasks}, code=1)
        self.assertEqual(20, result["resources"]["cpu"]["busy"])
        self.assertEqual({("a", "b"), ("a", "c"), ("b", "c"), ("a", "d")},
                         {tuple(x["ids"]) for x in result["issues"]})
        self.assertEqual((4, 7), next((x["start"], x["end"]) for x in result["issues"]
                                    if x["ids"] == ["b", "c"]))

    def test_missing_dependency_cycle_and_timing(self):
        data = self.asset("build")
        data["tasks"][0]["after"] = ["compile", "missing"]
        data["tasks"][1]["start"] = 11
        result = self.check(data, code=1)
        self.assertEqual({"missing_dependency", "cycle", "early_start", "overlap"},
                         {i["kind"] for i in result["issues"]})

    def test_mixed_units_or_reversed_interval(self):
        data = self.asset("build")
        data["tasks"][0]["unit"] = "ms"
        self.check(data, code=2)
        data = self.asset("build")
        data["tasks"][1]["end"] = 10
        self.check(data, code=2)


class ContractCLI(OfflineCLI):
    skill = "protocol-review"

    def test_subset_and_number_widening(self):
        result = self.check("assets/sender.json", "assets/receiver.json")
        self.assertEqual("compatible_in_scope", result["status"])
        self.assertEqual({"enum", "type"}, {item["kind"] for item in result["notes"]})

    def test_sender_guarantees_vs_receiver_requirements(self):
        sender, receiver = self.asset("sender"), self.asset("receiver")
        sender["fields"]["$.duration"].update(type="string", unit="s")
        sender["fields"]["$.result"]["enum"].append("broken")
        receiver["fields"]["$.branch"].update(required=True, nullable=False)
        result = self.check(sender, receiver, code=1)
        self.assertEqual({"required", "nullable", "enum", "unit", "type"},
                         {item["kind"] for item in result["issues"]})

    def test_absent_extra_and_unbounded_enum(self):
        sender, receiver = self.asset("sender"), self.asset("receiver")
        del sender["fields"]["$.buildId"]
        del sender["fields"]["$.result"]["enum"]
        del receiver["fields"]["$.branch"]
        result = self.check(sender, receiver, code=1)
        self.assertEqual({"missing", "enum"}, {item["kind"] for item in result["issues"]})
        self.assertIn("unknown_field", {item["kind"] for item in result["notes"]})
        receiver["unknown_fields"] = "reject"
        result = self.check(sender, receiver, code=1)
        self.assertIn("unknown_field", {item["kind"] for item in result["issues"]})

    def test_disjoint_fields_require_review_even_with_permissive_receiver(self):
        sender, receiver = self.asset("sender"), self.asset("receiver")
        receiver["fields"] = {"$.optional": receiver["fields"]["$.branch"]}
        result = self.check(sender, receiver, code=1)
        self.assertEqual("needs_review", result["status"])
        self.assertEqual(0, result["shared"])
        self.assertIn("no_shared_fields", {i["kind"] for i in result["notes"]})
        receiver["unknown_fields"] = "reject"
        self.assertEqual("issues", self.check(sender, receiver, code=1)["status"])

    def test_wrong_direction_or_duplicate_key(self):
        receiver = self.asset("receiver") | {"direction": "request"}
        result = self.check("assets/sender.json", receiver, code=1)
        self.assertEqual("not_comparable", result["status"])
        self.assertEqual(["direction"], result["different_keys"])
        self.check(b'{"fields": {}, "fields": {}}', receiver, code=2)


if __name__ == "__main__":
    unittest.main()
