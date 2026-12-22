"""Offline CLI checks for the software delivery skills. No workspace files are written."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1]
ACCEPTANCE = SKILLS / "unilab-acceptance"
ISSUE = SKILLS / "unilab-issue"
DEMO = SKILLS / "unilab-demo"


def example(skill):
    return json.loads((skill / "assets" / "example.json").read_text(encoding="utf-8"))


class LocalCLI(unittest.TestCase):
    def cli(self, skill, cmd, *args, data=b"", expect=0):
        if isinstance(data, dict):
            data = json.dumps(data, ensure_ascii=False)
        if isinstance(data, str):
            data = data.encode("utf-8")
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", f"scripts/{cmd}.py", *args],
            cwd=skill, input=data, capture_output=True, timeout=20,
        )
        out = proc.stdout.decode("utf-8-sig")
        err = proc.stderr.decode("utf-8")
        self.assertEqual(proc.returncode, expect, msg=f"{cmd} {args}\n{err}\n{out[:400]}")
        if expect == 2:
            self.assertEqual(out, "")
            self.assertNotIn("Traceback", err)
        return out, err


class AcceptanceChecks(LocalCLI):
    def setUp(self):
        self.data = example(ACCEPTANCE)
        self.data["cases"] = self.data["cases"][:1]
        self.data["requirements"] = self.data["requirements"][:1]
        self.case = self.data["cases"][0]
        # For stdin, the evidence directory is the skill (working) directory.
        self.case["evidence"] = ["assets/demo-proof.txt"]

    def trace(self, *args, expect=0):
        return self.cli(ACCEPTANCE, "trace", "-", *args, data=self.data, expect=expect)[0]

    def test_sample_reports_unrun_test_and_shows_issue_and_signature_sections(self):
        out, _ = self.cli(ACCEPTANCE, "trace", "assets/example.json", "--lang", "bi",
                          "--check", expect=1)
        for text in ("C-02", "Not tested", "Schedule test", "Issue tracking",
                     "Owner and due date", "Review and signatures", "Signature", "Recipient"):
            self.assertIn(text, out)

    def test_sat_uses_design_only_when_site_run_is_missing(self):
        data = example(ACCEPTANCE)
        data.update(stage="SAT", build="site-demo", environment="虚构现场")
        fields = ("id", "requirements", "steps", "expected")
        data["cases"] = [{k: row[k] for k in fields} for row in data["cases"]]
        out, _ = self.cli(ACCEPTANCE, "trace", "-", "--check", "--lang", "bi", data=data, expect=1)
        self.assertIn("SAT", out)
        self.assertIn("0 of 2 requirements", out)
        for case in data["cases"]:
            self.assertIn(case["id"], out)
            self.assertIn(case["expected"], out)
        self.assertNotIn("demo-proof.txt", out)
        self.assertNotIn(" / Passed", out)
        self.assertIn("Not tested", out)

    def test_chinese_and_bilingual_preserve_user_text(self):
        self.case["actual"] = "自定义实测 — 任务甲 | 1"
        zh = self.trace("--check", "--lang", "zh")
        bi = self.trace("--check", "--lang", "bi")
        self.assertNotIn("Software acceptance draft", zh)
        self.assertIn("Records complete", bi)
        digest = hashlib.sha256((ACCEPTANCE / "assets/demo-proof.txt").read_bytes()).hexdigest()
        for output in (zh, bi):
            self.assertIn("签名", output)
            self.assertIn(digest, output)
            self.assertIn(r"自定义实测 — 任务甲 \| 1", output)
            self.assertNotIn("验收合格", output)

    def test_unsubstantiated_claims_are_not_reported_as_passing(self):
        variants = {"actual": "待补", "evidence": [], "version": "different",
                    "tester": "", "time": "2026-01-01T08:15:00"}
        original = self.case.copy()
        for field, value in variants.items():
            with self.subTest(field=field):
                self.case.update(original)
                self.case[field] = value
                out = self.trace("--check", "--lang", "bi", expect=1)
                self.assertIn("Incomplete submission", out)
                self.assertIn("Pending review", out)
                self.assertNotIn(" / Passed", out)
        self.case.update(original)
        self.case["evidence"].append("assets/no-such-attachment.txt")
        self.assertIn("证据不存在或为空", self.trace("--check", expect=1))

    def test_placeholders_cannot_substitute_for_executed_work(self):
        original = self.case.copy()
        for key, value in (("actual", "未执行"), ("actual", "未测试"), ("actual", "未测试（待补）"),
                           ("actual", "NOT RUN"), ("tester", "______"), ("tester", "——")):
            with self.subTest(key=key, value=value):
                self.case.update(original)
                self.case[key] = value
                result = self.trace("--check", "--lang", "bi", expect=1)
                self.assertIn("Pending review", result)
                self.assertNotIn(" / Passed", result)

    def test_evidence_cannot_be_blank_the_report_itself_or_an_identical_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "draft.json"
            (root / "blank.txt").write_bytes(b"  \r\n\t")
            (root / "blank16.txt").write_bytes("\u3000\n".encode("utf-16"))
            for name in ("blank.txt", "blank16.txt", "draft.json", "identical.json"):
                with self.subTest(name=name):
                    self.case["evidence"] = [name]
                    raw = json.dumps(self.data, indent=2, ensure_ascii=False).encode("utf-8-sig")
                    source.write_bytes(raw)
                    (root / "identical.json").write_bytes(raw)
                    out, _ = self.cli(ACCEPTANCE, "trace", str(source), "--check", "--lang", "bi", expect=1)
                    self.assertIn("Evidence missing, blank or identical to input", out)
                    self.assertNotIn(" / Passed", out)

    def test_uncovered_and_blocked_are_not_complete(self):
        self.data["requirements"].append({"id": "NEW", "text": "列表翻页", "source": "模拟条款"})
        self.case["status"] = "阻塞"
        self.case["actual"] = ""
        result = self.trace("--check", expect=1)
        for text in ("未覆盖", "补充用例", "阻塞", "补充阻塞原因"):
            self.assertIn(text, result)

    def test_csv_one_row_per_mapping_and_no_formula(self):
        self.data["requirements"].append({"id": "EXTRA", "text": "=1+2", "source": "@demo"})
        self.case["requirements"].append("EXTRA")
        rows = list(csv.DictReader(io.StringIO(self.trace("--format", "csv", "--check"))))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["文档性质"], "验收草稿")
        self.assertEqual(rows[1]["需求描述"], "'=1+2")
        self.assertEqual(rows[1]["来源"], "'@demo")
        self.assertEqual(rows[0]["用例"], rows[1]["用例"])

    def test_invalid_reference_duplicate_identifiers_and_unsafe_paths(self):
        for path in ("../bad.txt", "C:/fake-path.txt", "/bad", "//server/folder/f", "file:stream"):
            with self.subTest(path=path):
                self.case["evidence"] = [path]
                self.trace(expect=2)
        self.case["evidence"] = []
        self.case["requirements"] = ["MISSING"]
        self.trace(expect=2)
        self.case["requirements"] = ["R-01"]
        self.data["cases"].append(self.case.copy())
        self.trace(expect=2)

    def test_duplicates_in_json_fail_before_generation(self):
        _, err = self.cli(ACCEPTANCE, "trace", "-", data='{"build":1,"build":2}', expect=2)
        self.assertIn("重复字段", err)


class IssueChecks(LocalCLI):
    def test_example_check_is_counter_only_and_copy_is_idempotent(self):
        args = ("assets/example.txt", "--terms", "assets/terms.txt")
        out, err = self.cli(ISSUE, "redact", *args, "--check", expect=1)
        self.assertEqual(out, "")
        self.assertIn("自定义词", err)
        clean, _ = self.cli(ISSUE, "redact", *args)
        for value in ("演示团队甲", "192.0.2.8", "demo.invalid", "example.invalid", "Documents"):
            self.assertNotIn(value, clean + err)
        self.assertIn("总数 2", clean)
        again, _ = self.cli(ISSUE, "redact", "-", "--terms", "assets/terms.txt", data=clean)
        self.assertEqual(again, clean)
        checked, _ = self.cli(ISSUE, "redact", "-", "--check", data=clean)
        self.assertEqual(checked, "")

    def test_sensitive_fields_and_multiline_or_incomplete_key(self):
        data = ('{"access_token": "private-example"}\nAuthorization: Bearer private-example\n'
                "Cookie: name=private-example\n-----BEGIN TEST PRIVATE KEY-----\n"
                "private-example\n-----END TEST PRIVATE KEY-----\n可公开的定位线索\n"
                "-----BEGIN PRIVATE KEY-----\nprivate-example")
        out, err = self.cli(ISSUE, "redact", "-", data=data)
        self.assertNotIn("private-example", out + err)
        self.assertIn("可公开的定位线索", out)
        self.assertEqual(len(out.splitlines()), len(data.splitlines()))

    def test_private_and_account_keys_are_removed(self):
        data = ("private_key: sample-hidden\nAccountKey=sample-hidden\n"
                'endpoint=example;AccountKey=sample-hidden;route=synthetic\n'
                '{"privateKey":"sample-hidden"}\n正文可见\n')
        out, err = self.cli(ISSUE, "redact", "-", data=data)
        self.assertNotIn("sample-hidden", out + err)
        self.assertIn("正文可见", out)

    def test_wrapped_value_and_command_arguments(self):
        data = ('"secret_key":\n\n    "example-only-value"\n'
                "demo --password example-only-value\n正常消息\n")
        out, err = self.cli(ISSUE, "redact", "-", data=data)
        self.assertNotIn("example-only-value", out + err)
        self.assertIn("正常消息", out)
        self.assertEqual(len(out.splitlines()), len(data.splitlines()))

    def test_email_networks_and_local_paths(self):
        data = ("用户 test@example.invalid\n[2001:db8::3] /home/example/user.txt\n"
                "URL https://demo.invalid/image?q=abc\n"
                "审查路径 C:\\Users\\Example Name\\folder\\screenshot.png\n"
                "\\\\sample\\folder\\record.log\n")
        out, err = self.cli(ISSUE, "redact", "-", data=data)
        for value in ("example", "2001:db8", "demo.invalid", "q=abc", "folder", "record.log"):
            self.assertNotIn(value, (out + err).lower())
        self.assertIn("审查路径", out)

    def test_invalid_file_and_encoding_do_not_disclose_raw_data(self):
        for data in (b"unshareable\x00data", b"unshareable\xff"):
            _, err = self.cli(ISSUE, "redact", "-", data=data, expect=2)
            self.assertNotIn("unshareable", err)
        _, err = self.cli(ISSUE, "redact", "nonexistent-private-path", expect=2)
        self.assertNotIn("nonexistent-private-path", err)


class DemoChecks(LocalCLI):
    def setUp(self):
        self.data = example(DEMO)

    def story(self, fmt="md", expect=0):
        return self.cli(DEMO, "storyboard", "-", "--format", fmt, data=self.data, expect=expect)[0]

    def test_sample_outputs_keep_silent_outro_and_source(self):
        out, _ = self.cli(DEMO, "storyboard", "assets/example.json", "--format", "srt")
        self.assertEqual(out.count(" --> "), 3)
        self.assertIn("00:00:08,000 --> 00:00:13,000", out)
        self.assertNotIn("00:00:15,000", out)
        self.assertIn("00:00:15,000", self.story())
        self.assertIn("（停顿）", self.story("script"))
        self.assertIn("示意 · 虚构界面", self.story("slides"))

    def test_fractional_fps_and_cumulative_rounding(self):
        row = self.data["scenes"][0]
        self.data.update(target_frames=30, fps="30000/1001",
                         scenes=[dict(row, frames=1, start_frame=i) for i in range(30)])
        out = self.story("srt")
        self.assertEqual(out.count(" --> "), 30)
        self.assertIn("00:00:00,968 --> 00:00:01,001", out)
        self.data["fps"] = 48
        self.assertIn("00:00:00,604 --> 00:00:00,625", self.story("srt"))

    def test_overlaps_frame_mismatch_and_invalid_fps(self):
        self.data["scenes"][1]["start_frame"] -= 1
        self.story(expect=2)
        self.data["scenes"][1].pop("start_frame")
        self.data["target_frames"] += 1
        self.story(expect=2)
        self.data["target_frames"] -= 1
        for fps in (True, 0, 48.5, "1/0", "30000/0", 241):
            with self.subTest(fps=fps):
                self.data["fps"] = fps
                self.story(expect=2)

    def test_no_empty_or_malformed_captions(self):
        for scene in self.data["scenes"]:
            scene["subtitle"] = ""
            scene["narration"] = ""
        self.story("srt", expect=2)
        self.story("script", expect=2)
        for bad in ("一\n \n二", "时间 --> 时间", "字幕\n\n伪造", "<b>标记</b>"):
            with self.subTest(bad=bad):
                self.data["scenes"][0]["subtitle"] = bad
                self.story("srt", expect=2)


if __name__ == "__main__":
    unittest.main()
