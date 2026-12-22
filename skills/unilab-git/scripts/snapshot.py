"""Explicit worktree inventory, local and read-only. No fetch or shell expansion."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def git(root, *args):
    env = {k: v for k, v in os.environ.items()
           if k.upper() not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                                "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY"}}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
         "-c", "core.untrackedCache=false", "-C", str(root), *args],
        capture_output=True, env=env, timeout=90, stdin=subprocess.DEVNULL,
    )
    if result.returncode:
        raise ValueError(f"不能读取 {root.name} 的 {args[0]}，检查 Git 安装、仓库和访问权限")
    return result.stdout.decode("utf-8").rstrip("\n")


def inspect(root, paths):
    if not root.is_dir() or not Path(git(root, "rev-parse", "--show-toplevel")).samefile(root):
        raise ValueError(f"{root.name} 不是工作树根目录")
    parts = iter(git(root, "status", "--porcelain=v2", "--branch", "-z",
                     "--untracked-files=all", "--ignore-submodules=none").split("\0"))
    info, changes = {}, []
    totals = dict(staged=0, unstaged=0, untracked=0, conflicted=0)
    for row in parts:
        if not row:
            continue
        kind = row[0]
        if kind == "#":
            key, _, value = row[2:].partition(" ")
            info[key] = value
            continue
        if kind == "?":
            totals["untracked"] += 1
            changes.append({"path": row[2:], "xy": "??"})
            continue
        if kind not in {"1", "2", "u"}:
            raise ValueError("无法识别的 Git 状态记录")
        cols = row.split(" ", {"1": 8, "2": 9, "u": 10}[kind])
        xy = cols[1]
        item = {"path": cols[-1], "xy": xy}
        if kind == "2":
            item["from"] = next(parts, None)
            if not item["from"]:
                raise ValueError("重命名信息不完整")
        if cols[2].startswith("S"):
            item["submodule"] = cols[2]
        if kind == "u":
            totals["conflicted"] += 1
        else:
            totals["staged"] += int(xy[0] != ".")
            totals["unstaged"] += int(xy[1] != ".")
        changes.append(item)
    commit, branch = info["branch.oid"], info["branch.head"]
    ahead = behind = None
    ab = re.fullmatch(r"\+(\d+) -(\d+)", info.get("branch.ab", ""))
    if ab:
        ahead, behind = map(int, ab.groups())
    gitdir = Path(git(root, "rev-parse", "--absolute-git-dir"))
    active = [name for name in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
                                "rebase-merge", "rebase-apply", "BISECT_START", "sequencer")
              if (gitdir / name).exists()]
    return {
        **({"root": str(root)} if paths else {}),
        "head": None if commit == "(initial)" else commit,
        "branch": None if branch == "(detached)" else branch,
        "upstream": info.get("branch.upstream"),
        "ahead": ahead, "behind": behind, "operations": active,
        "counts": totals, "changes": changes,
    }


def safe(text):
    value = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    value = re.sub(r"([\\`|*_\[\]~])", r"\\\1", value)
    return value.replace("\r", r"\r").replace("\n", r"\n")


def markdown(snap):
    lines = ["# 本地版本盘点", "", snap["captured_at"] + " · 未联网刷新上游", "",
             "| 工作树 | 分支 | HEAD | 本地上游 | 领先 / 落后 | 暂存 / 未暂存 / 未跟踪 / 冲突 | 进行中 |",
             "|---|---|---|---|---|---|---|"]
    details = []
    for key, row in snap["repos"].items():
        head = (row["head"] or "未提交")[:12]
        branch = row["branch"] or "分离状态"
        ab = "待核" if row["ahead"] is None else f"{row['ahead']} / {row['behind']}"
        cols = [key, branch, head, row["upstream"] or "未设置", ab,
                " / ".join(map(str, row["counts"].values())), ", ".join(row["operations"]) or "无"]
        lines.append("| " + " | ".join(map(safe, cols)) + " |")
        if row["changes"] or row.get("root"):
            details += ["", f"## {safe(key)}", ""]
        if row.get("root"):
            details.append("目录 " + safe(row["root"]))
        for f in row["changes"]:
            old = safe(f["from"]) + " → " if "from" in f else ""
            details.append(f"- {f['xy']}  {old}{safe(f['path'])}")
    return "\n".join(lines + details)


def main():
    p = argparse.ArgumentParser(description="按标签盘点明确指定的 Git 工作树，不获取远端")
    p.add_argument("--repo", action="append", required=True, metavar="LABEL=ROOT")
    p.add_argument("--paths", action="store_true", help="附绝对路径，仅限本地使用")
    p.add_argument("--format", choices=["json", "md"], default="json")
    p.add_argument("--out", type=Path, help="仅新建，不覆盖")
    args = p.parse_args()
    repos, roots = {}, set()
    try:
        for spec in args.repo:
            name, _, directory = spec.partition("=")
            if not directory.strip() or not re.fullmatch(r"[\w.-]+", name):
                raise ValueError("--repo 需要 标签=工作树根目录")
            root = Path(directory).resolve(strict=True)
            if name.casefold() in {x.casefold() for x in repos} or root in roots:
                raise ValueError("不要重复标签或工作树目录")
            repos[name] = inspect(root, args.paths)
            roots.add(root)
        snap = {"schema": "unilab-git/v1", "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "repos": repos}
        result = markdown(snap) if args.format == "md" else json.dumps(snap, indent=2, ensure_ascii=False)
        if args.out:
            with args.out.open("x", encoding="utf-8") as out:
                print(result, file=out)
        else:
            print(result)
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
