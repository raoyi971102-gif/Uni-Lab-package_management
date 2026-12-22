"""Offline catalog, isolated examples and validation. Does not install or publish skills."""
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


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def write(path, text):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text.rstrip("\r\n") + "\n")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复键")
    return obj


def catalog():
    rows = json.loads(read(ROOT / "catalog.json"), object_pairs_hook=unique)
    require(isinstance(rows, list) and rows, "清单必须是非空数组")
    seen = set()
    for row in rows:
        require(isinstance(row, dict) and row.keys() - {"aliases"} == {"name", "category", "samples"}, "清单字段错误")
        name = row["name"]
        require(isinstance(name, str) and re.fullmatch(r"unilab-[a-z0-9]+(?:-[a-z0-9]+)*", name)
                and len(name) <= 64 and name not in seen, f"名称无效或重复 {name}")
        seen.add(name)
        aliases = row.setdefault("aliases", [])
        require(isinstance(aliases, list), f"{name} 旧名需为数组")
        for alias in aliases:
            require(isinstance(alias, str) and re.fullmatch(r"unilab-[a-z0-9]+(?:-[a-z0-9]+)*", alias)
                    and alias not in seen, f"{name} 旧名重复或无效")
            seen.add(alias)
        require(isinstance(row["category"], str) and row["category"].strip()
                and isinstance(row["samples"], list) and row["samples"], f"{name} 缺少分类或样例")
        scripts = set()
        for case in row["samples"]:
            require(isinstance(case, dict) and {"script", "format", "args"} <= case.keys()
                    <= {"script", "format", "args", "report"}
                    and isinstance(case["script"], str) and re.fullmatch(r"[a-z_][a-z_0-9]*\.py", case["script"])
                    and case["script"] not in scripts and case["format"] in ("txt", "md", "json")
                    and isinstance(case["args"], list) and all(isinstance(x, str) for x in case["args"]),
                    f"{name} 演练项无效或重复")
            scripts.add(case["script"])
            if "report" in case:
                report = case["report"]
                require(case["format"] == "json" and isinstance(report, dict)
                        and report.keys() == {"exit", "assessment", "scope"}
                        and type(report["exit"]) is int and report["exit"] in (0, 1)
                        and all(isinstance(report[k], str) and report[k] for k in ("assessment", "scope")),
                        f"{name} 评审预期无效")
        folder = ROOT / name
        # The three UI strings in this repository are YAML double-quoted scalars.
        meta = read(folder / "agents/openai.yaml")
        ui = {}
        for key in ("display_name", "short_description", "default_prompt"):
            values = re.findall(r'^  ' + key + r': (".*")$', meta, flags=re.M)
            require(len(values) == 1, f"{name} 界面字段 {key} 缺失或重复")
            ui[key] = json.loads(values[0])
        require(ui["display_name"].strip() and 25 <= len(ui["short_description"]) <= 64
                and re.findall(r"\$([a-z0-9-]+)", ui["default_prompt"]) == [name],
                f"{name} 标题、短说明或默认提示词不合规")
        row.update(title=ui["display_name"], summary=ui["short_description"], keywords=aliases + sorted(scripts))
    return rows


def check_links(doc, boundary):
    for link in re.findall(r"\[[^\]\n]*\]\(([^)\n]*)\)", read(doc)):
        if link.startswith(("#", "https://", "http://")):
            continue
        dest = (doc.parent / unquote(link.split("#", 1)[0])).resolve()
        require(dest.is_relative_to(boundary) and dest.exists(), f"{doc} 无效相对链接 {link}")


def run(cmd, work, *, expected=0, data=None):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    res = subprocess.run(cmd, cwd=work, env=env, encoding="utf-8", capture_output=True,
                         timeout=180, input=data, stdin=subprocess.DEVNULL if data is None else None)
    if res.returncode != expected:
        raise ValueError(f"执行失败 {cmd[0]}，退出 {res.returncode}，预期 {expected}\n{res.stdout}\n{res.stderr}")
    return res.stdout


def check(rows, official=None):
    version = read(ROOT / "VERSION").strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "VERSION 应为三段数字")
    actual = {p.name for p in ROOT.iterdir() if p.is_dir() and
              (p.name.startswith("unilab-") or (p / "SKILL.md").is_file())}
    expected = {row["name"] for row in rows}
    require(actual == expected, f"清单与目录不一致 {sorted(actual ^ expected)}")
    guide = read(ROOT / "README.md")
    for doc in [ROOT / "README.md", *(ROOT / "docs").rglob("*.md")]:
        check_links(doc, ROOT)
    for row in rows:
        name = row["name"]
        folder = ROOT / name
        require(not folder.is_symlink() and folder.resolve() == folder, f"{name} 必须为本地目录")
        doc = read(folder / "SKILL.md")
        header = re.match(r"^---\nname: (.+)\ndescription: (.+)\n---\n", doc)
        require(header and header[1] == name and 15 <= len(header[2]) <= 1024 and
                not any(c in header[2] for c in "<>") and len(doc.splitlines()) <= 500,
                f"{name} 技能头或篇幅不合规")
        require(f"({name}/SKILL.md)" in guide, f"首页未收录 {name}")
        scripts = {c["script"] for c in row["samples"]}
        found = {p.name for p in (folder / "scripts").glob("*.py")}
        require(scripts == found, f"{name} 脚本与演练清单不一致 {sorted(scripts ^ found)}")
        for script in scripts:
            require("scripts/" + script in doc, f"{name} 入口缺少脚本说明 {script}")
        for file in folder.rglob("*"):
            require(not file.is_symlink() and file.resolve().is_relative_to(folder),
                    f"{name} 避免外部引用 {file.name}")
            if file.suffix == ".md":
                check_links(file, folder)
            if file.suffix == ".py":
                compile(read(file), str(file), "exec")
            if file.suffix == ".json":
                json.loads(read(file), object_pairs_hook=unique)
            if file.suffix == ".jsonl":
                for line in read(file).splitlines():
                    json.loads(line, object_pairs_hook=unique)
        if official:
            run([sys.executable, "-X", "utf8", "-B", official.resolve(), folder], ROOT)
    extra = "，含官方 quick_validate" if official else ""
    size = sum(len(row["samples"]) for row in rows)
    print(f"v{version} · {len(rows)} 个技能、{size} 个脚本的结构、语法与文档链接通过{extra}")


def sample_output(name, case, work, out):
    script = case["script"]
    cmd = [sys.executable, "-I", "-X", "utf8", "-B", work / "scripts" / script]
    if "report" in case:
        expected = case["report"]
        data = None
        if script == "verify_delivery.py":
            data = run(cmd + ["packet", "--prepare", "allowlist.json"], work / "references")
        value = run(cmd + case["args"], work / "references", expected=expected["exit"], data=data)
        report = json.loads(value)
        require(report.get("execution_status") == "COMPLETED"
                and report.get("assessment_status") == expected["assessment"]
                and report.get("evidence_scope") == expected["scope"], f"{name} 评审示例偏离预期")
        (out / name).mkdir(exist_ok=True)
        target = f"{name}/{Path(script).stem}.json"
        write(out / target, value)
        return target
    if name == "unilab-git":
        run(["git", "init", "-q", "-b", "main", "sample"], work)
        write(work / "sample" / "demo.txt", "示例未跟踪文件")
    value = run(cmd + case["args"], work)
    require(value.strip(), f"{name} 缺少演练输出")
    if case["format"] == "json":
        json.loads(value)
    if name == "unilab-handoff":
        shutil.copytree(work / "handoff", out / name)
        return name + "/HANDOFF.md"
    if name == "unilab-acceptance":
        (out / name).mkdir(exist_ok=True)
        shutil.copyfile(work / "assets/demo-proof.txt", out / name / "demo-proof.txt")
        write(out / name / "matrix.csv", run(cmd + case["args"] + ["--format", "csv"], work))
        target = name + "/FAT.md"
    elif name == "unilab-demo":
        (out / name).mkdir()
        for fmt, filename in (("srt", "demo.srt"), ("script", "script.md"), ("slides", "slides.md")):
            write(out / name / filename, run(cmd + case["args"] + ["--format", fmt], work))
        target = name + "/storyboard.md"
    elif name == "unilab-issue":
        (out / name).mkdir()
        shutil.copyfile(work / "assets/issue.md", out / name / "template.md")
        target = name + "/redacted.txt"
    elif name == "unilab-knowledge":
        shutil.copytree(work / "examples/cards", out / name)
        target = name + "/INDEX.md"
    else:
        target = name + "." + case["format"]
    write(out / target, value)
    return target


def example(row, out):
    name = row["name"]
    with TemporaryDirectory(prefix="unilab-example-") as tmp:
        work = Path(tmp) / "skill"
        shutil.copytree(ROOT / name, work, ignore=shutil.ignore_patterns("out", "__pycache__"))
        return [sample_output(name, case, work, out) for case in row["samples"]]


def preview(rows, dest):
    """Embed plain text, never execute a sample. Browsing needs no server."""
    items = []
    for row in rows:
        name = row["name"]
        source = ROOT / name / "SKILL.md"
        base = dest / name
        paths = list(row["outputs"])
        if base.is_dir():
            paths.extend(p for p in sorted(base.rglob("*")) if p.is_file() and p not in paths)
        examples = [{"path": p.relative_to(dest).as_posix(), "body": read(p)} for p in paths]
        prompt = (f"本次请先读取本地文件 {source}，按其中的方法{row['summary']}。"
                  "使用我指定的范围和材料，标明依据及未核项。不要安装技能。")
        items.append({"name": name, "title": row["title"].removeprefix("UniLab · ").removeprefix("UniLab "),
                      "category": row["category"], "summary": row["summary"], "source": source.as_uri(),
                      "keywords": row["keywords"], "aliases": row["aliases"],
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
    require(not any(dest.is_relative_to(ROOT / r["name"]) for r in rows), "演练结果请放在技能源码以外")
    dest.mkdir(parents=True, exist_ok=False)
    lines = ["# UniLab Skills 演练结果", "",
             "以下来自各技能自带的虚构样例，仅供核对输出格式。"
             "Git 示例使用新建临时工作树，版本和路径检查反映本次离线环境。", "",
             "| 分组 | 技能 | 输出 |", "|---|---|---|"]
    for row in rows:
        paths = example(row, dest)
        row["outputs"] = [dest / path for path in paths]
        require(all(f.is_file() for f in row["outputs"]), f"{row['name']} 缺少结果")
        links = [f"[{case['script']}]({path})" for case, path in zip(row["samples"], paths, strict=True)]
        lines.append(f"| {row['category']} | {row['title']} | {' · '.join(links)} |")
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
    listing = sub.add_parser("list", help="按名称、旧名、脚本或用途筛选")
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
                search = " ".join([line, *row["keywords"]]).casefold()
                if all(word in search for word in args.keyword.casefold().split()):
                    tail = "  (旧名 " + "、".join(row["aliases"]) + ")" if row["aliases"] else ""
                    print(line + tail)
        elif args.command == "check":
            check(rows, args.official)
            if args.tests:
                selection = json.loads(run([sys.executable, "-X", "utf8", "-B",
                                            "tests/check_routing.py"], ROOT))
                print(f"选型清单和 {selection['cases']} 道题结构有效，运行离线回归测试", flush=True)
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
