"""Offline black-box coverage for the engineering skill examples and failure paths."""
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ScriptTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args, expect=0):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", "scripts/" + self.script, *map(str, args)],
            cwd=ROOT / self.skill, capture_output=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(proc.returncode, expect, (proc.stdout, proc.stderr))
        self.assertNotIn("Traceback", proc.stderr)
        if expect == 2:
            self.assertFalse(proc.stdout)
            return proc.stderr
        return json.loads(proc.stdout)


class LogTests(ScriptTest):
    skill = "unilab-troubleshooting"
    script = "timeline.py"

    def test_merge_by_utc_instead_of_file_order(self):
        report = self.run_cli("view=examples/view.txt", "query=examples/query.jsonl")
        events = report["events"]
        self.assertEqual([e["source"] for e in events], ["view", "query", "query", "view"])
        self.assertEqual([e["category"] for e in events], ["other", "schema", "other", "timeout"])
        self.assertEqual({e["trace"] for e in events}, {"T1"})
        self.assertEqual(report["sources"]["query"]["first_error"], events[1])

    def test_no_raw_ids_or_messages_and_first_error_outside_window(self):
        path = self.write("private.txt",
                          "2026-04-01T03:11:12Z ERROR trace_id=hidden-id password=secret\n"
                          "2026-04-01T03:11:10Z INFO trace_id=other-hidden-id token=private\n"
                          "2026-04-01T03:11:11Z ERROR trace_id=hidden-id Permission denied\n")
        report = self.run_cli(f"ui={path}", "--limit", 1)
        for value in ("hidden-id", "secret", "password", "private", "token"):
            self.assertNotIn(value, json.dumps(report))
        self.assertEqual(report["omitted"], 2)
        self.assertEqual(report["events"][0]["line"], 2)
        first = report["sources"]["ui"]["first_error"]
        self.assertEqual((first["line"], first["category"]), (3, "access"))
        self.assertNotEqual(first["trace"], report["events"][0]["trace"])

    def test_local_time_needs_known_offset(self):
        path = self.write("local.txt", "2026-04-01 00:00:05 WARN reply pending")
        report = self.run_cli(f"svc={path}", expect=1)
        self.assertEqual(report["sources"]["svc"]["unparsed"], 1)
        report = self.run_cli(f"svc={path}", "--offset", "+08:00")
        self.assertEqual(report["events"][0]["utc"], "2026-03-31T16:00:05.000000Z")
        self.assertEqual(report["events"][0]["level"], "WARNING")

    def test_malformed_unknown_and_empty(self):
        path = self.write("service.log", '{"time":"2026-01-01T00:00:00Z","level":"SECRET"}\nbad\n')
        blank = self.write("blank.log", "")
        report = self.run_cli(f"svc={path}", f"cache={blank}", expect=1)
        self.assertFalse(report["complete_parse"])
        self.assertEqual(report["sources"]["svc"]["unrated"], 1)
        self.assertEqual(report["sources"]["svc"]["unparsed"], 1)
        self.assertNotIn("SECRET", json.dumps(report))
        self.assertEqual(report["sources"]["cache"]["events"], 0)

    def test_ambiguous_log_lines_cannot_hide_an_error(self):
        path = self.write("mixed.jsonl", "\n".join([
            '{"time":"2026-05-06T10:12:30Z","level":"ERROR","level":"INFO","msg":"timeout"}',
            '{"time":"2026-05-06T10:12:31Z","level":"INFO","data":{"key":1,"key":2}}',
            '{"time":"2026-05-06T10:12:32Z","timestamp":"2026-05-06T10:12:55Z","level":"INFO"}',
            '{"time":"2026-05-06T10:12:33Z","level":"INFO","msg":"ok","message":"error"}',
            '2026-05-06T10:12:34Z INFO trace_id=first trace_id=second',
            '{"time":"2026-05-06T10:12:35Z","level":"ERROR","message":"ValidationError"}',
        ]))
        report = self.run_cli(f"svc={path}", expect=1)
        self.assertFalse(report["complete_parse"])
        self.assertEqual(report["sources"]["svc"]["unparsed"], 5)
        self.assertEqual(report["sources"]["svc"]["first_error"]["line"], 6)
        self.assertEqual(len(report["events"]), 1)

    def test_duplicate_source_and_missing_file(self):
        self.run_cli("ui=examples/view.txt", "ui=examples/query.jsonl", expect=2)
        error = self.run_cli(f"ui={self.folder / 'secret-name.txt'}", expect=2)
        self.assertNotIn("secret-name", error)


class JunitTests(ScriptTest):
    skill = "unilab-offline-testing"
    script = "check_junit.py"

    def audit(self, xml, runner=0, expect=1, ids="demo"):
        return self.run_cli(self.write("run.xml", xml), "--required", self.write("plan.txt", ids),
                            "--exit-code", runner, expect=expect)

    def test_positive_and_skipped_example(self):
        opts = ["--required", "examples/required.txt", "--exit-code", 0]
        report = self.run_cli("examples/pass.xml", *opts)
        self.assertEqual(report["counts"], {"passed": 2})
        missed = self.run_cli("examples/missed.xml", *opts, expect=1)
        self.assertEqual(set(missed["required"].values()), {"skipped", "missing"})
        self.assertIn("missing_required_case", missed["issues"])

    def test_nested_namespace_and_failed_process(self):
        xml = ('<testsuites xmlns="urn:demo" tests="1"><testsuite><testcase name="demo"/>'
               '</testsuite></testsuites>')
        self.assertTrue(self.audit(xml, expect=0)["ok"])
        self.assertEqual(self.audit(xml, runner=7)["issues"], ["runner_failed"])

    def test_empty_duplicate_inconsistent_and_failure(self):
        for xml, issue in [
            ("<testsuite/>", "empty_report"),
            ('<testsuite><testcase name="demo"/><testcase name="demo"/></testsuite>', "duplicate_case_id"),
            ('<testsuite tests="2"><testcase name="demo"/></testsuite>', "suite_count_mismatch"),
            ('<testsuite><testcase name="demo"><failure/></testcase></testsuite>', "nonpassing_case"),
            ('<testsuite><testcase name="demo" result="skipped"/></testsuite>', "unsupported_case_status"),
            ('<testsuite><testcase name="demo"><retry/></testcase></testsuite>', "unsupported_case_elements"),
            ('<testsuite><error/><testcase name="demo"/></testsuite>', "unsupported_suite_elements"),
        ]:
            with self.subTest(issue=issue):
                self.assertIn(issue, self.audit(xml)["issues"])

    def test_attribute_only_skips_and_failures_do_not_pass(self):
        for attrs in ('executed="false"', 'skipped="true"', 'disabled="true"', 'outcome="failed"',
                      'result="notrun"', 'status="passed" executed="0"', 'unexpected="unknown"'):
            with self.subTest(attrs=attrs):
                xml = f'<testsuite tests="1"><testcase name="demo" {attrs}/></testsuite>'
                report = self.audit(xml)
                self.assertFalse(report["ok"])
                self.assertNotEqual(report["required"]["demo"], "passed")
        for attrs in ('result="failed"', 'outcome="skipped"', 'executed="false"', 'disabled="true"'):
            with self.subTest(suite=attrs):
                xml = f'<testsuite {attrs}><testcase name="demo"/></testsuite>'
                self.assertFalse(self.audit(xml)["ok"])

    def test_explicit_positive_metadata_still_passes(self):
        xml = ('<testsuites tests="1" disabled="0"><testsuite name="example" errors="0" time="0.1">'
               '<testcase name="demo" time="0.1" status="run" result="completed" outcome="passed" '
               'executed="true" disabled="false" skipped="0" file="views.py" line="45"/>'
               '</testsuite></testsuites>')
        self.assertTrue(self.audit(xml, expect=0)["ok"])

    def test_invalid_files_are_not_success(self):
        for xml in ("<!DOCTYPE testsuite><testsuite/>", "<not-junit/>", "<bad"):
            self.audit(xml, expect=2)
        for ids in ("# no tests", "demo\ndemo"):
            self.audit("<testsuite/>", ids=ids, expect=2)


class PreflightTests(ScriptTest):
    skill = "unilab-deploy-check"
    script = "preflight.py"

    def inspect(self, manifest, expect=0):
        path = self.write("requirements.json", json.dumps(manifest))
        return self.run_cli(path, expect=expect)

    def test_examples(self):
        self.assertTrue(self.run_cli("examples/check.json")["ok"])
        failed = self.run_cli("examples/incomplete.json", expect=1)
        self.assertEqual(failed["checks"][0]["actual"], "unavailable")

    def test_environment_and_relative_file_digest(self):
        document = self.write("release.txt", "演示 release")
        digest = hashlib.sha256(document.read_bytes()).hexdigest()
        spec = {"bits": struct.calcsize("P") * 8, "executable": sys.executable,
                "python_min": ".".join(map(str, sys.version_info[:2])),
                "paths": [{"path": document.name, "kind": "file", "sha256": digest}]}
        report = self.inspect(spec)
        self.assertTrue(report["ok"])
        self.assertNotIn(sys.executable, str(report))
        self.write(document.name, "changed")
        failed = self.inspect(spec, expect=1)
        self.assertEqual([c["check"] for c in failed["checks"] if not c["ok"]], ["paths[0].sha256"])
        self.assertEqual(document.read_text(encoding="utf-8"), "changed")

    def test_mismatched_version_executable_and_missing_package(self):
        spec = {"python_before": ".".join(map(str, sys.version_info[:2])),
                "executable": "./missing/python.exe", "packages": {"missing-demo-lib-xyz-729": "1.0.0"}}
        result = self.inspect(spec, expect=1)
        self.assertTrue(all(not check["ok"] for check in result["checks"]))
        self.assertIsNone(result["checks"][-1]["actual"])

    def test_bad_manifest_is_rejected(self):
        for manifest in [{}, {"paths": []}, {"python_min": "3.11", "python_before": "3.10"},
                         {"paths": [{"path": "//demo/remote", "kind": "file"}]},
                         {"packages": {"demo": ">=1.0"}}, {"install": "demo"}, {"bits": 12}]:
            with self.subTest(manifest=manifest):
                self.inspect(manifest, expect=2)
        self.run_cli(self.write("duplicate.json", '{"bits": 32, "bits": 64}'), expect=2)


if __name__ == "__main__":
    unittest.main()
