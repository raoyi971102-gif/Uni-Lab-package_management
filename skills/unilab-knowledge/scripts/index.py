"""Search dated, attributed Markdown knowledge cards without indexing raw archives."""
import argparse
from datetime import date
from graphlib import CycleError, TopologicalSorter
import html
import json
import os
from pathlib import Path
import re
import stat
import sys
import tomllib
from urllib.parse import quote


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def string(value):
    return isinstance(value, str) and value.strip() == value and value and value.isprintable()


def is_link(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0)
                                     & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def fail(exc):
    raise exc


def documents(root):
    require(root.is_dir() and not is_link(root), "明确指定普通卡片目录")
    for base, dirs, files in os.walk(root, onerror=fail):
        folder = Path(base)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not is_link(folder / d))
        for name in sorted(files):
            path = folder / name
            if (name.startswith(".") or path.suffix.lower() != ".md"
                    or is_link(path) or not path.is_file()):
                continue
            text = path.read_text(encoding="utf-8-sig")
            if text.split("\n", 1)[0].strip() != "+++":
                continue
            yield path.relative_to(root).as_posix(), text


def parse(path, text):
    parts = text.splitlines()
    try:
        end = parts.index("+++", 1)
        card = tomllib.loads("\n".join(parts[1:end]))
    except ValueError as exc:
        raise ValueError(f"{path} 元数据无效或未闭合") from exc
    body = "\n".join(parts[end + 1:]).strip()
    require(body, f"{path} 正文为空")
    for key in ("id", "title", "project", "scope", "state"):
        require(string(card.get(key)), f"{path} {key} 缺失或无效")
    require(re.fullmatch(r"[A-Za-z0-9][\w.-]*", card["id"]), f"{path} 编号格式无效")
    require(card["state"] in {"confirmed", "hypothesis", "retired"}, f"{path} 状态不明")
    for key in ("checked", "review_by"):
        require(type(card.get(key)) is date, f"{path} {key} 需要不带引号的日期")
    require(card["checked"] <= card["review_by"], f"{path} 日期顺序错误")
    for key in ("related", "supersedes"):
        card.setdefault(key, [])
    for key in ("tags", "evidence", "related", "supersedes"):
        items = card.get(key)
        require(isinstance(items, list) and all(string(i) for i in items)
                and len(items) == len(set(items)), f"{path} {key} 需要不重复的字符串数组")
    require(card["tags"], f"{path} 无标签")
    require(card["state"] == "hypothesis" or card["evidence"], f"{path} 缺少证据")
    require(all(e.casefold() not in {"待补", "待定", "无", "未知", "已验证", "tbd", "todo", "n/a", "none"}
                and not re.fullmatch(r"[\s._\-–—…?？*＿/]+", e) for e in card["evidence"]),
            f"{path} 证据包含占位内容")
    require(card["state"] == "confirmed" or not card["supersedes"], f"{path} 仅已确认条目可替代")
    return {**card, "path": path, "body": body}


def catalog(root):
    cards, ids, successors = {}, set(), {}
    for path, text in documents(root):
        card = parse(path, text)
        key = card["id"]
        require(key.casefold() not in ids, f"{path} 编号重复")
        cards[key] = card
        ids.add(key.casefold())
    for key, card in cards.items():
        for other in card["related"] + card["supersedes"]:
            require(other in cards and other != key, f"{key} 引用不存在或指向自身")
        for old in card["supersedes"]:
            require(old not in successors, f"{old} 同时有多个直接替代者")
            require(card["project"] == cards[old]["project"] and card["checked"] >= cards[old]["checked"],
                    f"{old} 替代条目项目或日期不匹配")
            successors[old] = key
    try:
        TopologicalSorter({k: v["supersedes"] for k, v in cards.items()}).prepare()
    except CycleError as exc:
        raise ValueError("替代关系成环") from exc
    return cards, successors


def search(root, as_of, queries, current):
    cards, successors = catalog(root)
    results = []
    for key, row in cards.items():
        successor = successors.get(key)
        if row["checked"] > as_of:
            state = "尚未到检查日"
        elif successor and cards[successor]["checked"] <= as_of:
            state = "已由 " + successor + " 替代"
        elif row["state"] == "retired":
            state = "已撤回"
        elif row["review_by"] < as_of:
            state = "到期复核" if row["state"] == "confirmed" else "假设待复核"
        elif row["state"] == "hypothesis":
            state = "待证假设"
        else:
            state = "在期"
        if current and state != "在期":
            continue
        match = "\n".join([key, row["title"], row["project"], row["scope"], row["body"],
                           *row["tags"]]).casefold()
        if not all(q.casefold() in match for q in queries):
            continue
        results.append({field: row[field] for field in
                        ("id", "title", "project", "scope", "tags", "path", "state", "related",
                         "checked", "review_by")} | {"status": state, "evidence_count": len(row["evidence"])})
    results.sort(key=lambda x: (x["status"] != "在期", -x["checked"].toordinal(), x["id"]))
    return {"as_of": as_of, "total": len(cards), "matches": results}


def safe(text):
    return re.sub(r"([\\`*_\[\]~|])", r"\\\1", html.escape(str(text), quote=False))


def markdown(result):
    lines = ["# 项目知识索引", "",
             f"按 {result['as_of']} 分类，共 {result['total']} 条，命中 {len(result['matches'])} 条。", ""]
    for row in result["matches"]:
        link = quote(row["path"], safe="/")
        lines += [f"## [{safe(row['id'])} · {safe(row['title'])}]({link})", "",
                  f"- {safe(row['status'])} · {safe(row['project'])} · {safe(row['scope'])}",
                  f"- 检查日 {row['checked']} · 复核日 {row['review_by']} · 依据 {row['evidence_count']} 项",
                  "- 标签 " + "、".join(map(safe, row["tags"])), ""]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="校验并检索指定目录中的知识卡片")
    p.add_argument("root", type=Path)
    p.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    p.add_argument("--query", action="append", default=[])
    p.add_argument("--current", action="store_true")
    p.add_argument("--format", choices=("md", "json"), default="md")
    p.add_argument("--out", type=Path, help="仅新建卡片根目录下的文件")
    args = p.parse_args()
    try:
        data = search(args.root, args.as_of, args.query, args.current)
        value = markdown(data) if args.format == "md" else json.dumps(
            data, ensure_ascii=False, indent=2, default=str)
        if args.out:
            require(args.out.parent.resolve() == args.root.resolve(), "索引文件应直接放在卡片根目录")
            with args.out.open("x", encoding="utf-8", newline="\n") as out:
                print(value, file=out)
        else:
            print(value)
    except (OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
