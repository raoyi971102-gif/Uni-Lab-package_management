"""Local catalog, independent samples and validation. No install or network operations."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, text):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text.rstrip("\r\n") + "\n")


def catalog():
    rows = json.loads(read(ROOT / "catalog.json"))
    require(isinstance(rows, list) and rows, "清单必须是非空数组")
    seen = set()
    for row in rows:
        require(isinstance(row, dict) and row.keys() == {"name", "category", "script", "format", "args"},
                "清单字段错误")
        name = row["name"]
        require(isinstance(name, str) and re.fullmatch(r"unilab-[a-z0-9]+(?:-[a-z0-9]+)*", name)
                and len(name) <= 64 and name not in seen, f"名称无效或重复 {name}")
        seen.add(name)
        require(isinstance(row["category"], str) and row["category"].strip()
                and isinstance(row["script"], str) and re.fullmatch(r"[a-z_][a-z_0-9]*\.py", row["script"])
                and row["format"] in ("txt", "md", "json")
                and isinstance(row["args"], list) and all(isinstance(x, str) for x in row["args"]),
                f"{name} 清单项不合规")
        folder = SKILLS / name
        meta = read(folder / "agents/openai.yaml")
        # The library uses only two double-quoted UI fields from the YAML schema.
        match = re.fullmatch(r'interface:\n  display_name: (".*")\n  short_description: (".*")\n?', meta)
        require(match, f"{name} 界面信息不符合本库规范")
        title, desc = map(json.loads, match.groups())
        require(title.strip() and 25 <= len(desc) <= 64, f"{name} 标题或短描述不合规")
        row.update(title=title, summary=desc)
    return rows


def check_links(doc, boundary):
    for link in re.findall(r"\[[^\]\n]*\]\(([^)\n]*)\)", read(doc)):
        if link.startswith(("#", "https://", "http://")):
            continue
        dest = (doc.parent / unquote(link.split("#", 1)[0])).resolve()
        require(dest.is_relative_to(boundary) and dest.exists(), f"{doc.name} 无效相对链接 {link}")


def run(cmd, work):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    res = subprocess.run(cmd, cwd=work, env=env, encoding="utf-8", capture_output=True,
                         timeout=180, stdin=subprocess.DEVNULL)
    if res.returncode:
        raise ValueError(f"执行失败 {cmd[0]}，退出 {res.returncode}\n{res.stdout}\n{res.stderr}")
    return res.stdout


def check(rows, official=None):
    version = read(ROOT / "VERSION").strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "VERSION 应为三段数字")
    actual = {p.name for p in SKILLS.iterdir() if p.is_dir() and not p.name.startswith(".")}
    expected = {row["name"] for row in rows}
    require(actual == expected, f"清单与目录不一致 {sorted(actual ^ expected)}")
    guide = read(ROOT / "README.md")
    for doc in [ROOT / "README.md", *(ROOT / "docs").rglob("*.md")]:
        check_links(doc, ROOT)
    for row in rows:
        name = row["name"]
        folder = SKILLS / name
        doc = read(folder / "SKILL.md")
        header = re.match(r"^---\nname: (.+)\ndescription: (.+)\n---\n", doc)
        require(header and header[1] == name and 15 <= len(header[2]) <= 1024 and
                not any(c in header[2] for c in "<>") and len(doc.splitlines()) <= 500,
                f"{name} 技能头或篇幅不合规")
        require(f"(skills/{name}/SKILL.md)" in guide, f"首页未收录 {name}")
        require((folder / "scripts" / row["script"]).is_file() and "scripts/" + row["script"] in doc,
                f"{name} 找不到入口或使用说明")
        for file in folder.rglob("*"):
            require(not file.is_symlink() and file.resolve().is_relative_to(folder.resolve()),
                    f"{name} 避免外部引用 {file.name}")
            if file.suffix == ".md":
                check_links(file, folder)
            if file.suffix == ".py":
                compile(read(file), str(file), "exec")
            if file.suffix == ".json":
                json.loads(read(file))
            if file.suffix == ".jsonl":
                for line in read(file).splitlines():
                    json.loads(line)
        if official:
            run([sys.executable, "-X", "utf8", "-B", official.resolve(), folder], ROOT)
    extra = "，含官方 quick_validate" if official else ""
    print(f"v{version} · {len(rows)} 项结构、入口、语法与文档链接通过{extra}")


def example(row, out):
    name = row["name"]
    with TemporaryDirectory(prefix="unilab-example-") as tmp:
        work = Path(tmp) / "skill"
        shutil.copytree(SKILLS / name, work, ignore=shutil.ignore_patterns("out", "__pycache__"))
        cmd = [sys.executable, "-I", "-X", "utf8", "-B", "scripts/" + row["script"]]
        if name == "unilab-git":
            run(["git", "init", "-q", "-b", "main", "sample"], work)
            write(work / "sample" / "demo.txt", "示例未跟踪文件")
        value = run(cmd + row["args"], work)
        require(value.strip(), f"{name} 缺少演练输出")
        if row["format"] == "json":
            json.loads(value)
        if name == "unilab-handoff":
            shutil.copytree(work / "handoff", out / name)
            return name + "/HANDOFF.md"
        if name == "unilab-acceptance":
            (out / name).mkdir()
            shutil.copyfile(work / "assets/demo-proof.txt", out / name / "demo-proof.txt")
            write(out / name / "matrix.csv", run(cmd + row["args"] + ["--format", "csv"], work))
            target = name + "/FAT.md"
        elif name == "unilab-demo":
            (out / name).mkdir()
            for fmt, filename in (("srt", "demo.srt"), ("script", "script.md"), ("slides", "slides.md")):
                write(out / name / filename, run(cmd + row["args"] + ["--format", fmt], work))
            target = name + "/storyboard.md"
        elif name == "unilab-issue":
            (out / name).mkdir()
            shutil.copyfile(work / "assets/issue.md", out / name / "template.md")
            target = name + "/redacted.txt"
        elif name == "unilab-knowledge":
            shutil.copytree(work / "examples/cards", out / name)
            target = name + "/INDEX.md"
        else:
            target = name + "." + row["format"]
        write(out / target, value)
        return target


def preview(rows, dest):
    """Embed plain text, never execute a sample. Browsing needs no server."""
    items = []
    for row in rows:
        name = row["name"]
        source = SKILLS / name / "SKILL.md"
        base = dest / name
        main = dest / row["sample"]
        paths = [main]
        if base.is_dir():
            paths.extend(p for p in sorted(base.rglob("*")) if p.is_file() and p != main)
        examples = [{"path": p.relative_to(dest).as_posix(), "body": read(p)} for p in paths]
        prompt = (f"本次请先读取本地文件 {source}，按其中的方法{row['summary']}。"
                  "使用我指定的范围和材料，标明依据及未核项。不要安装技能。")
        items.append({"name": name, "title": row["title"].removeprefix("UniLab · "),
                      "category": row["category"], "summary": row["summary"], "source": source.as_uri(),
                      "prompt": prompt, "body": read(source), "examples": examples})
    payload = json.dumps({"version": read(ROOT / "VERSION").strip(), "items": items}, ensure_ascii=False)
    # Escape the HTML parser's script terminator even inside embedded JSON strings.
    payload = payload.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    template = read(ROOT / "tools/preview.html")
    require(template.count("@@LIBRARY@@") == 1, "离线预览模板缺少唯一数据入口")
    write(dest / "index.html", template.replace("@@LIBRARY@@", payload))


def examples(rows, out):
    check(rows)
    dest = out.resolve()
    require(not dest.is_relative_to(SKILLS), "演练结果请放在技能源码以外")
    dest.mkdir(parents=True, exist_ok=False)
    lines = ["# UniLab Skills 演练结果", "",
             "以下来自各技能自带的虚构样例，仅供核对输出格式。"
             "Git 示例使用新建临时工作树，版本和路径检查反映本次离线环境。", "",
             "| 分组 | 技能 | 输出 |", "|---|---|---|"]
    for row in rows:
        path = example(row, dest)
        row["sample"] = path
        require((dest / path).is_file(), f"{row['name']} 缺少结果")
        lines.append(f"| {row['category']} | {row['title']} | [{row['name']}]({path}) |")
    for page in dest.rglob("*.md"):
        check_links(page, dest)
    preview(rows, dest)
    lines.extend(["", "[打开离线检索与提示词预览](index.html)"])
    write(dest / "README.md", "\n".join(lines))
    check_links(dest / "README.md", dest)
    print(f"已独立演练 {len(rows)} 项，入口 {dest / 'index.html'}")


def main():
    p = argparse.ArgumentParser(description="本地管理 UniLab 技能库，不安装、不发布")
    sub = p.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="按名称或用途筛选")
    listing.add_argument("keyword", default="", nargs="?")
    verify = sub.add_parser("check", help="检查清单、入口、链接、语法，可附加回归测试")
    verify.add_argument("--official", type=Path, help="可信的本机 quick_validate.py 文件路径")
    verify.add_argument("--tests", action="store_true", help="同时执行完整离线测试")
    samples = sub.add_parser("examples", help="逐个复制到临时目录，离线生成演练结果")
    samples.add_argument("--out", required=True, type=Path, help="必须是新目录")
    args = p.parse_args()
    try:
        rows = catalog()
        if args.command == "list":
            for row in rows:
                line = "{category} · {name} · {title}\n  {summary}".format(**row)
                if args.keyword.casefold() in line.casefold():
                    print(line)
        elif args.command == "check":
            check(rows, args.official)
            if args.tests:
                print("运行离线回归测试", flush=True)
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", "-m", "unittest", "discover", "-s", "tests"],
                    cwd=ROOT, timeout=300)
                return result.returncode
        else:
            examples(rows, args.out)
    except (ValueError, OSError, SyntaxError, subprocess.TimeoutExpired) as exc:
        print(f"未完成 · {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
