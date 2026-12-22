"""Changed-line maps should be review aids, not claims that code was reviewed."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/unilab-code-review"


class DiffMapping(unittest.TestCase):
    def run_map(self, patch, code=0):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "补丁.diff"
            path.write_text(patch, encoding="utf-8-sig")
            r = subprocess.run([sys.executable, "-X", "utf8", "-B", SKILL / "scripts/map_diff.py", path],
                               cwd=temp, capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return json.loads(r.stdout) if not code else None

    def test_example_without_leaking_code(self):
        result = self.run_map((SKILL / "examples/pagination.diff").read_text(encoding="utf-8"))
        self.assertFalse(result["reviewed"])
        self.assertNotIn("payload", str(result))
        self.assertEqual(result["files"][0]["hunks"],
                         [{"added": [[27, 27]], "deleted": [[27, 27]], "patch_line": 4}])

    def test_created_deleted_metadata_and_rename(self):
        result = self.run_map(
            "diff --git a/new b/new\nnew file mode 100644\n--- /dev/null\n+++ b/new\n"
            "@@ -0,0 +1,2 @@\n+hello\n+end\n\\ No newline at end of file\n"
            "diff --git a/old b/old\ndeleted file mode 100644\n--- a/old\n+++ /dev/null\n"
            "@@ -1 +0,0 @@\n-bye\n"
            "diff --git a/before b/after\nsimilarity index 100%\nrename from before\nrename to after\n"
            "diff --git a/a b/a\nBinary files a/a and b/a differ\n")
        files = result["files"]
        self.assertEqual(len(files), 4)
        self.assertEqual(files[0]["hunks"][0]["added"], [[1, 2]])
        self.assertEqual(files[1]["hunks"][0]["added"], [])
        self.assertEqual(files[1]["hunks"][0]["deleted"], [[1, 1]])
        self.assertEqual(files[2]["manual"], ["rename from before", "rename to after"])
        self.assertEqual(files[3]["hunks"], [])
        self.assertTrue(files[3]["manual"])

    def test_hunk_lines_that_resemble_headers_and_multiple_edits(self):
        result = self.run_map(
            "diff --git a/a b/a\n--- a/a\n+++ b/a\n"
            "@@ -5,3 +5,4 @@\n--- old\n+++ new\n context\n-old\n+new\n+next\n"
            "@@ -22 +23 @@\n-one\n+two\n")
        hunks = result["files"][0]["hunks"]
        self.assertEqual(hunks[0]["deleted"], [[5, 5], [7, 7]])
        self.assertEqual(hunks[0]["added"], [[5, 5], [7, 8]])
        self.assertEqual(hunks[1]["added"], [[23, 23]])

    def test_truncated_combined_and_malformed_rejected(self):
        head = "diff --git a/a b/a\n--- a/a\n+++ b/a\n"
        for patch in ("", "diff --cc a\n", head, head + "@@ -1 +1 @@\n-missing\n",
                      head + "@@ -1 +1 @@\n-a\n+b\n+extra\n",
                      head + "@@ -2,3 +1 @@\n x\n y\n z\n"):
            self.run_map(patch, 2)


if __name__ == "__main__":
    unittest.main()
