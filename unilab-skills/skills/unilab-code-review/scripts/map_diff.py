"""Report source ranges in a two-way Git patch without applying it or echoing code."""
import argparse
import json
from pathlib import Path
import re
import sys

HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?$")
NOTE = "\\ No newline at end of file"


def add(ranges, line):
    if ranges and ranges[-1][1] == line - 1:
        ranges[-1][1] = line
    else:
        ranges.append([line, line])


def hunk(lines, i):
    match = HUNK.fullmatch(lines[i])
    if not match:
        raise ValueError(f"补丁第 {i+1} 行不是普通双边差异块")
    a, m, b, n = match.groups()
    old, new = int(a), int(b)
    left, right = int(m or 1), int(n or 1)
    if (left and not old) or (right and not new):
        raise ValueError(f"补丁第 {i+1} 行起点不合法")
    changed = {"patch_line": i + 1, "deleted": [], "added": []}
    i += 1
    while left or right:
        if i >= len(lines) or lines[i][:1] not in (" ", "-", "+"):
            raise ValueError(f"补丁块不完整，检查第 {i+1} 行")
        sign = lines[i][0]
        if sign == "-":
            add(changed["deleted"], old)
        elif sign == "+":
            add(changed["added"], new)
        if sign != "+":
            old += 1
            left -= 1
        if sign != "-":
            new += 1
            right -= 1
        if left < 0 or right < 0:
            raise ValueError(f"补丁第 {i+1} 行超过声明行数")
        i += 1
        if i < len(lines) and lines[i] == NOTE:
            i += 1
    if not changed["deleted"] and not changed["added"]:
        raise ValueError("空差异块")
    return i, changed


def parse(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    files, i = [], 0
    while i < len(lines):
        if not lines[i].startswith("diff --git "):
            raise ValueError(f"补丁第 {i+1} 行需要 git diff 文件头")
        entry = {"header": lines[i], "hunks": [], "manual": []}
        i += 1
        while i < len(lines) and not lines[i].startswith("diff --git "):
            row = lines[i]
            if row.startswith("@@"):
                if "old_file" not in entry:
                    raise ValueError("差异块之前缺少文件路径")
                i, change = hunk(lines, i)
                entry["hunks"].append(change)
                continue
            if entry["hunks"]:
                raise ValueError(f"补丁第 {i+1} 行超出差异块")
            if row.startswith("--- "):
                if "old_file" in entry or i+1 >= len(lines) or not lines[i+1].startswith("+++ "):
                    raise ValueError("补丁路径对缺失或重复")
                entry.update(old_file=row[4:].rstrip("\t"), new_file=lines[i+1][4:].rstrip("\t"))
                i += 2
                continue
            if row.startswith(("old mode ", "new mode ", "new file mode ", "deleted file mode ",
                               "rename from ", "rename to ", "copy from ", "copy to ", "Binary files ")):
                entry["manual"].append(row)
            elif not row.startswith(("index ", "similarity index ", "dissimilarity index ")):
                raise ValueError(f"补丁第 {i+1} 行格式不支持，请检查来源")
            i += 1
        if not entry["hunks"] and ("old_file" in entry or not entry["manual"]):
            raise ValueError("补丁缺少差异块或可解释的文件元数据")
        files.append(entry)
    if not files:
        raise ValueError("补丁为空，核实比较基线和范围")
    return files


def main():
    p = argparse.ArgumentParser(description="从 Git 双边补丁读取变动行范围，仅建立审查索引")
    p.add_argument("patch", type=Path, help="UTF-8 Git diff，不支持着色、联合差异或二进制正文")
    args = p.parse_args()
    try:
        files = parse(args.patch.read_text(encoding="utf-8-sig"))
        print(json.dumps({"files": files, "reviewed": False}, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
