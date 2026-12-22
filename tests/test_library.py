"""Validate the root catalog, isolated exports, and offline preview at release time."""
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Library(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))

    def cli(self, *args, root=ROOT, code=0):
        result = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", "-B", root / "tools/library.py", *args],
            cwd=self.tmp, timeout=120, encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if not code else result.stderr

    def test_catalog_matches_sources_and_keyword_search(self):
        names = {r["name"] for r in self.catalog}
        self.assertEqual(names, {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")})
        self.assertEqual(len(names), len(self.catalog))
        self.assertEqual(len(self.cli("list").splitlines()), len(names) * 2)
        result = self.cli("list", "HANDOFF")
        self.assertIn("unilab-handoff", result)
        self.assertNotIn("unilab-debug", result)
        self.assertIn("unilab-acceptance", self.cli("list", "证据"))
        self.assertIn("通过", self.cli("check"))

    def test_document_and_directory_drift(self):
        repo = self.tmp / "library"
        for folder in ("skills", "docs", "tools"):
            shutil.copytree(ROOT / folder, repo / folder)
        for file in ("README.md", "VERSION", "catalog.json"):
            shutil.copyfile(ROOT / file, repo / file)
        (repo / "skills" / "additional").mkdir()
        self.assertIn("清单与目录不一致", self.cli("check", root=repo, code=2))
        (repo / "skills" / "additional").rmdir()
        guide = repo / "skills/unilab-git/SKILL.md"
        with guide.open("a", encoding="utf-8") as out:
            out.write("\n[跨目录](../../README.md)\n")
        self.assertIn("无效相对链接", self.cli("check", root=repo, code=2))

    def test_isolated_outputs_and_offline_index(self):
        dest = self.tmp / "演练 01"
        self.cli("examples", "--out", dest)
        html = (dest / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("@@LIBRARY@@", html)
        match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(match)
        self.assertNotIn("<", match[1])
        data = json.loads(match[1])
        rows = data["items"]
        self.assertEqual(data["version"], (ROOT / "VERSION").read_text(encoding="utf-8").strip())
        self.assertEqual([r["name"] for r in rows], [r["name"] for r in self.catalog])
        for row in rows:
            source = ROOT / "skills" / row["name"] / "SKILL.md"
            self.assertEqual(row["body"], source.read_text(encoding="utf-8"))
            self.assertIn(str(source), row["prompt"])
            self.assertEqual(row["source"], source.as_uri())
            self.assertGreater(len(row["examples"]), 0)
            for sample in row["examples"]:
                file = dest / sample["path"]
                self.assertTrue(file.resolve().is_relative_to(dest.resolve()))
                self.assertEqual(sample["body"], file.read_text(encoding="utf-8"))
        self.assertEqual(len(list((dest / "unilab-handoff").rglob("*.md"))), 9)
        self.assertIn("冲突", (dest / "unilab-handoff/HANDOFF.md").read_text(encoding="utf-8"))
        summary = (dest / "unilab-acceptance/FAT.md").read_text(encoding="utf-8")
        self.assertIn("未测 / Not tested", summary)
        proof = (dest / "unilab-acceptance/demo-proof.txt").read_bytes()
        self.assertIn(hashlib.sha256(proof).hexdigest(), summary)
        with (dest / "unilab-acceptance/matrix.csv").open(encoding="utf-8-sig", newline="") as f:
            matrix = list(csv.reader(f))
        self.assertEqual(len(matrix), 3)
        self.assertEqual(len({len(line) for line in matrix}), 1)
        self.assertIn("00:00:13,000", (dest / "unilab-demo/demo.srt").read_text(encoding="utf-8"))
        self.assertIn("demo.txt", (dest / "unilab-git.md").read_text(encoding="utf-8"))
        self.assertIn("已隐藏", (dest / "unilab-issue/redacted.txt").read_text(encoding="utf-8"))
        self.assertNotIn(str(self.tmp), html)
        self.cli("examples", "--out", dest, code=2)
        self.assertEqual(html, (dest / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
