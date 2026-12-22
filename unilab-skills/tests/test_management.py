"""Black-box management skill tests. All writable repositories live in temporary dirs."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"


class WorkArea(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        self.env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(self.tmp / "gitconfig"),
                        GIT_TERMINAL_PROMPT="0")

    def cli(self, *cmd, code=0):
        result = subprocess.run(cmd, env=self.env, cwd=self.tmp, text=True,
                                encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def skill(self, name, script, *args, code=0):
        path = SKILLS / ("unilab-" + name) / "scripts" / (script + ".py")
        return self.cli(sys.executable, "-X", "utf8", "-B", str(path), *args, code=code)

    def dump(self, obj, name="in.json"):
        path = self.tmp / name
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8-sig")
        return path

    def git(self, root, *args, code=0):
        return self.cli("git", "-c", "user.name=Test", "-c", "user.email=test@localhost",
                        "-c", "core.autocrlf=false", "-c", "commit.gpgSign=false",
                        "-C", str(root), *args, code=code)

    def make_repo(self, label="示例 仓库"):
        repo = self.tmp / label
        repo.mkdir()
        self.git(repo, "init", "-q", "-b", "main")
        return repo

    def snap(self, repo, *args, code=0):
        return self.skill("git", "snapshot", "--repo", f"demo={repo}", *args, code=code)


class Snapshot(WorkArea):
    def test_initial_detached_and_escaping(self):
        repo = self.make_repo()
        item = repo / "[检查](README.md)"
        item.write_text("ok", encoding="utf-8")
        empty = json.loads(self.snap(repo))["repos"]["demo"]
        self.assertEqual((empty["head"], empty["branch"]), (None, "main"))
        self.assertNotIn("root", empty)
        self.assertEqual(empty["counts"]["untracked"], 1)
        self.assertIn(r"\[检查\](README.md)", self.snap(repo, "--format", "md"))
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "first")
        self.git(repo, "switch", "--detach", "-q")
        info = json.loads(self.snap(repo, "--paths"))["repos"]["demo"]
        self.assertIsNone(info["branch"])
        self.assertTrue(Path(info["root"]).samefile(repo))
        self.assertEqual(info["changes"], [])

    def test_rename_local_and_new_files_do_not_change_index(self):
        repo = self.make_repo()
        (repo / "原名.txt").write_text("sample\n", encoding="utf-8")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "file")
        self.git(repo, "mv", "原名.txt", "new name.txt")
        (repo / "new name.txt").write_text("local edits\n", encoding="utf-8")
        (repo / "未跟踪.txt").write_text("draft", encoding="utf-8")
        index = repo / ".git" / "index"
        before = index.read_bytes()
        info = json.loads(self.snap(repo))["repos"]["demo"]
        self.assertEqual(index.read_bytes(), before)
        self.assertEqual(info["counts"], dict(staged=1, unstaged=1, untracked=1, conflicted=0))
        self.assertIn({"path": "new name.txt", "from": "原名.txt", "xy": "RM"}, info["changes"])
        self.assertEqual((repo / "未跟踪.txt").read_text(encoding="utf-8"), "draft")

    def test_labels_roots_and_output_are_protected(self):
        repo, other = self.make_repo(), self.make_repo("second")
        sub = repo / "inner"
        sub.mkdir()
        self.snap(sub, code=2)
        self.snap(repo, "--repo", f"alias={repo}", code=2)
        self.snap(repo, "--repo", f"Demo={other}", code=2)
        out = self.tmp / "snapshot.json"
        self.snap(repo, "--repo", f"other={other}", "--out", out)
        previous = out.read_bytes()
        self.assertEqual(list(json.loads(previous)["repos"]), ["demo", "other"])
        self.snap(repo, "--out", out, code=2)
        self.assertEqual(previous, out.read_bytes())

    def test_merge_conflict_passes_through_to_handoff(self):
        repo = self.make_repo()
        f = repo / "list.txt"
        for branch in ("base", "next", "main"):
            if branch == "next":
                self.git(repo, "switch", "-qc", "next")
            elif branch == "main":
                self.git(repo, "switch", "-q", "main")
            f.write_text(branch + "\n", encoding="utf-8")
            self.git(repo, "add", ".")
            self.git(repo, "commit", "-qm", branch)
        self.git(repo, "merge", "next", "--no-edit", code=1)
        snap = json.loads(self.snap(repo))
        self.assertIn("MERGE_HEAD", snap["repos"]["demo"]["operations"])
        self.assertEqual(snap["repos"]["demo"]["counts"]["conflicted"], 1)
        path = self.tmp / "bundle"
        self.skill("handoff", "build", SKILLS / "unilab-handoff/examples/notes.json",
                   "--current", self.dump(snap), "--out-dir", path)
        report = (path / "REPOSITORIES.md").read_text(encoding="utf-8")
        self.assertIn("MERGE", report)
        self.assertIn("UU  list.txt", report)
        self.assertTrue((repo / ".git" / "MERGE_HEAD").exists())


class Handoff(WorkArea):
    def setUp(self):
        super().setUp()
        self.examples = SKILLS / "unilab-handoff/examples"
        self.notes = json.loads((self.examples / "notes.json").read_text(encoding="utf-8"))
        self.now = json.loads((self.examples / "now.json").read_text(encoding="utf-8"))
        self.out = self.tmp / "交接"

    def build(self, *args, code=0):
        return self.skill("handoff", "build", self.dump(self.notes), "--out-dir", self.out, *args, code=code)

    def report(self, name):
        return (self.out / (name + ".md")).read_text(encoding="utf-8")

    def test_from_four_roles_to_explicit_conflicts(self):
        self.build("--previous", self.examples / "before.json", "--current", self.examples / "now.json")
        self.assertEqual(len(list(self.out.rglob("*.md"))), 9)
        for role in self.notes["roles"]:
            self.assertIn(self.notes["roles"][role]["first_check"], self.report("prompts/" + role))
        entry = self.report("HANDOFF")
        for term in ("已知问题 · C-1", "部分", "不可读", "冲突", "待补证", "HEAD", "变更清单"):
            self.assertIn(term, entry)
        issues = self.report("KNOWN_ISSUES")
        self.assertEqual(issues.count("冲突待核"), 2)
        self.assertIn("C-2", issues)
        self.assertIn("构建 41", issues)
        self.assertIn("构建 42", issues)
        self.build(code=2)
        self.assertEqual(self.report("HANDOFF"), entry)

    def test_placeholder_evidence_stays_unverified(self):
        self.notes["items"][4]["evidence"] = ["待补", "TBD", "____"]
        self.build()
        self.assertIn("C-2 【完成声明 · 待补证】", self.report("PROJECT_STATUS"))

    def test_no_snapshot_and_missing_sources(self):
        self.notes["items"] = []
        self.build()
        self.assertIn("当前版本未知", self.report("HANDOFF"))
        self.assertIn("尚无可用事项", self.report("HANDOFF"))

    def test_reject_unsafe_roles_ambiguous_keys_and_missing_source(self):
        original = deepcopy(self.notes)
        for name in ("../evil", "CON", "fe", "lpt1"):
            self.notes = deepcopy(original)
            self.notes["roles"][name] = self.notes["roles"]["FE"]
            self.build(code=2)
        for key, value in (("source", "legacy"), ("source", "missing"), ("key", "C-1 ")):
            self.notes = deepcopy(original)
            self.notes["items"][1][key] = value
            self.build(code=2)
        self.assertFalse(self.out.exists())

    def test_git_comparison_does_not_disclose_absolute_paths(self):
        before = deepcopy(self.now)
        before["repos"]["client"]["root"] = "D:/confidential-one"
        current = self.now["repos"]["client"]
        current.update(root="D:/confidential-two", changes=[])
        current["counts"]["unstaged"] = 0
        self.build("--previous", self.dump(before, "prior.json"), "--current", self.dump(self.now, "current.json"))
        doc = self.report("REPOSITORIES")
        self.assertIn("工作树根目录", doc)
        self.assertIn("ui/list.ts", doc)
        self.assertNotIn("confidential", doc)

    def test_snapshots_cannot_claim_unknown_or_inconsistent_versions(self):
        for key, value in (("head", "HEAD"), ("changes", []), ("operations", None)):
            bad = deepcopy(self.now)
            bad["repos"]["client"][key] = value
            self.build("--current", self.dump(bad, "invalid.json"), code=2)
        self.build("--current", self.examples / "before.json", "--previous", self.examples / "now.json", code=2)
        self.assertFalse(self.out.exists())


class Planning(WorkArea):
    def setUp(self):
        super().setUp()
        self.data = json.loads((SKILLS / "unilab-parallel/examples/plan.json").read_text(encoding="utf-8"))

    def plan(self, tasks, slots="3", code=0):
        result = self.skill("parallel", "plan", self.dump({"tasks": tasks}), "--slots", slots,
                            "--format", "json", code=code)
        return json.loads(result) if not code else None

    def test_disjoint_tasks_can_run_and_blockers_propagate(self):
        result = self.plan(self.data["tasks"], "2")
        self.assertEqual(result["batches"], [["implement", "tests"], ["audit", "verify"], ["review"]])
        self.assertEqual(set(result["blocked"]), {"official", "extra"})
        self.assertEqual(result["overlaps"][0]["resource"], "package/ui/list")

    def test_case_separator_parent_and_component_boundaries(self):
        tasks = [{"id": str(i), "after": [], "deliverable": "交付", "reads": [], "writes": [k]}
                 for i, k in enumerate(("app/src", "App\\src\\List", "app/src2", "app"))]
        result = self.plan(tasks)
        self.assertEqual(result["batches"], [["0", "2"], ["1"], ["3"]])
        self.assertEqual(len(self.plan(tasks, "1")["batches"]), 4)
        tasks[0].update(writes=[], reads=["app/src"])
        tasks[1].update(writes=[], reads=["app"])
        self.assertEqual(self.plan(tasks[:2])["batches"], [["0", "1"]])

    def test_repeated_json_cannot_erase_limits(self):
        doc = self.tmp / "plan.json"
        doc.write_text('{"tasks":[],"tasks":' + json.dumps(self.data["tasks"]) + "}", encoding="utf-8")
        self.skill("parallel", "plan", doc, "--slots", "2", code=2)

    def test_invalid_scopes_cycles_and_unknown_dependencies(self):
        first, second = self.data["tasks"][:2]
        for value in ("proj/../data", "C:/app", "/abs", "proj/*", "proj/PRN.txt", "app/src."):
            self.plan([{**first, "writes": [value]}], code=2)
        self.plan([{**first, "after": ["tests"]}, {**second, "after": ["implement"]}], code=2)
        self.plan([{**first, "after": ["missing"]}], code=2)
        self.plan([first, first], code=2)
        self.plan([first], slots="0", code=2)


class Knowledge(WorkArea):
    def setUp(self):
        super().setUp()
        self.cards = self.tmp / "cards"
        shutil.copytree(SKILLS / "unilab-knowledge/examples/cards", self.cards)
        self.initial = self.cards / "troubleshooting/first.md"
        self.now = self.cards / "troubleshooting/selection.md"

    def search(self, *args, day="2026-04-20", code=0):
        result = self.skill("knowledge", "index", self.cards, "--as-of", day, "--format", "json",
                            *args, code=code)
        return json.loads(result)["matches"] if not code else None

    def test_history_future_hypotheses_and_review_due(self):
        self.assertEqual([c["id"] for c in self.search("--current", day="2026-04-01")], ["UI-001"])
        rows = self.search("--query", "刷新")
        self.assertEqual([r["status"] for r in rows], ["在期", "已由 UI-002 替代"])
        self.assertEqual([c["id"] for c in self.search("--current", day="2026-06-30")], ["UI-002"])
        self.assertEqual(self.search("--current", day="2026-07-01"), [])
        self.assertEqual(self.search("--query", "语言")[0]["status"], "待证假设")
        self.assertEqual(self.search("--query", "刷新", "--query", "固定")[0]["id"], "UI-001")
        self.assertNotIn("body", rows[0])

    def test_reject_duplicates_dangling_references_and_unsupported_claims(self):
        copy = self.cards / "duplicate.md"
        shutil.copyfile(self.initial, copy)
        self.search(code=2)
        copy.unlink()
        body = self.now.read_text(encoding="utf-8")
        for change in (body.replace("UI-001", "not_found"),
                       body.replace("2026-06-30", "2025-05-01"),
                       body.replace('["虚构回归报告 R42，条目 4、5"]', '["待补"]'),
                       body.replace('["虚构回归报告 R42，条目 4、5"]', "[]")):
            self.now.write_text(change, encoding="utf-8")
            self.search(code=2)

    def test_supersession_cycle_invalid_even_when_dates_match(self):
        raw = self.initial.read_text(encoding="utf-8").replace("2026-03-12", "2026-04-15")
        self.initial.write_text(raw.replace("title =", 'supersedes = ["UI-002"]\ntitle ='), encoding="utf-8")
        self.search(code=2)

    def test_relative_links_filtered_scope_and_no_overwrite(self):
        private = self.cards / ".private"
        private.mkdir()
        shutil.copyfile(self.initial, private / "other.md")
        target = self.cards / "index.md"
        self.skill("knowledge", "index", self.cards, "--out", target)
        text = target.read_text(encoding="utf-8")
        self.assertIn("(troubleshooting/first.md)", text)
        self.assertNotIn(str(self.cards), text)
        self.assertEqual(len(self.search()), 3)
        self.skill("knowledge", "index", self.cards, "--out", target, code=2)
        self.skill("knowledge", "index", self.cards, "--out", self.tmp / "out.md", code=2)


if __name__ == "__main__":
    unittest.main()
