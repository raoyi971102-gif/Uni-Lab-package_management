"""Both JUnit entry points must reject the same unsupported execution evidence."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "unilab-offline-testing" / "scripts"


class JunitCompatibility(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        (self.work / "req.json").write_text('{"R1": ["::a"]}', encoding="utf-8")
        (self.work / "required.txt").write_text("a\n", encoding="utf-8")

    def cli(self, script, *args):
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", SCRIPTS / script, *args],
                                cwd=self.work, capture_output=True, timeout=20, encoding="utf-8")
        self.assertNotIn("private_test_marker", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def pair(self, xml):
        (self.work / "run.xml").write_text(xml, encoding="utf-8")
        return (self.cli("review_junit.py", "req.json", "run.xml"),
                self.cli("check_junit.py", "run.xml", "--required", "required.txt", "--exit-code", "0"))

    def test_testcase_attributes(self):
        for attrs, expected in [
            ('executed="false"', "SKIPPED"),
            ('status="passed" executed="0"', "SKIPPED"),
            ('skipped="yes"', "SKIPPED"),
            ('disabled="true"', "SKIPPED"),
            ('outcome="failed"', "FAIL"),
            ('result="failed" executed="false"', "FAIL"),
            ('result="notrun"', "SKIPPED"),
            ('outcome="private_test_marker"', "UNKNOWN"),
            ('unexpected="passed"', "UNKNOWN"),
        ]:
            with self.subTest(attributes=attrs):
                mapped, strict = self.pair(f'<testsuite tests="1"><testcase name="a" {attrs}/></testsuite>')
                self.assertEqual(mapped[0], 1)
                self.assertEqual(mapped[1]["requirements"][0]["cases"]["::a"], expected)
                self.assertEqual(mapped[1]["assessment_status"], "FAIL" if expected == "FAIL" else "BLOCKED")
                self.assertFalse(strict[1]["ok"])

    def test_invalid_suite_evidence(self):
        for attrs in ('result="failed"', 'executed="no"', 'disabled="1"', 'outcome="skipped"'):
            with self.subTest(attributes=attrs):
                mapped, strict = self.pair(f'<testsuite {attrs}><testcase name="a"/></testsuite>')
                self.assertEqual(mapped[0], 2)
                self.assertEqual(mapped[1]["assessment_status"], "NOT_ASSESSED")
                self.assertFalse(strict[1]["ok"])

    def test_explicitly_positive_namespaced_run(self):
        mapped, strict = self.pair(
            '<testsuites xmlns="urn:demo" disabled="0" tests="1"><testsuite name="s">'
            '<testcase name="a" status="run" result="completed" outcome="passed" '
            'executed="true" disabled="false" skipped="0" file="views.py" line="45"/>'
            '</testsuite></testsuites>')
        self.assertEqual(mapped[0], 0)
        self.assertEqual(mapped[1]["assessment_status"], "PASS")
        self.assertTrue(strict[1]["ok"])

    def test_outside_mapping_is_review_but_not_whole_run_success(self):
        mapped, strict = self.pair('<testsuite><testcase name="a"/><testcase name="b" outcome="failed"/></testsuite>')
        self.assertEqual(mapped[0], 0)
        self.assertEqual(mapped[1]["assessment_status"], "REVIEW")
        self.assertEqual(mapped[1]["unmapped_outcomes"], {"FAIL": 1})
        self.assertFalse(strict[1]["ok"])


if __name__ == "__main__":
    unittest.main()
