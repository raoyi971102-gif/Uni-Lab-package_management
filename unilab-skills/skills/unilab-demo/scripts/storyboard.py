"""Validate a frame-based demo plan and render editable text, slide notes or SRT."""
import argparse
from fractions import Fraction
import html
import json
from pathlib import Path
import re
import sys

KINDS = {"示意", "界面实录", "回放", "片头", "片尾"}


def obj(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("存在重复的 JSON 字段")
        result[k] = v
    return result


def field(item, key, blank=False):
    value = item.get(key)
    if not isinstance(value, str) or (not blank and not value.strip()):
        raise ValueError(f"{key} 缺失或类型错误")
    if re.search(r"[\x00-\x09\x0b-\x1f\x7f\u0085\u2028\u2029]", value):
        raise ValueError(f"{key} 含控制字符")
    if key == "subtitle":
        if "\n\n" in value or "-->" in value or re.search(r"<[^>]+>", value):
            raise ValueError("字幕含空行、时间箭头或格式标签")
        if value and any(not s.strip() for s in value.split("\n")):
            raise ValueError("字幕含空行")
    elif "\n" in value:
        raise ValueError(f"{key} 须为单行")
    return value.strip()


def positive_number(value):
    if type(value) is not int or value < 1:
        raise ValueError("帧数应为正整数")
    return value


def framerate(value):
    if type(value) is int:
        fps = Fraction(value)
    elif isinstance(value, str) and re.fullmatch(r"[1-9]\d{0,8}/[1-9]\d{0,8}", value):
        fps = Fraction(value)
    else:
        raise ValueError("fps 使用正整数或分数字符串")
    if not 1 <= fps <= 240:
        raise ValueError("帧率需在 1 至 240 之间")
    return fps


def timestamp(frame, fps):
    # Round absolute frame boundaries once. Do not accumulate rounded durations.
    millis = (frame * fps.denominator * 2000 + fps.numerator) // (2 * fps.numerator)
    seconds, ms = divmod(millis, 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    if hours >= 100:
        raise ValueError("分镜时长超出两位小时范围")
    return f"{hours:02}:{minute:02}:{sec:02},{ms:03}"


def build(data):
    if not isinstance(data, dict) or data.keys() - {
        "title", "audience", "fps", "target_frames", "scenes"
    }:
        raise ValueError("计划含未定义字段或格式错误")
    title, audience = field(data, "title"), field(data, "audience")
    fps = framerate(data.get("fps"))
    target = positive_number(data.get("target_frames"))
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("scenes 需要至少一个镜头")
    rows, frame = [], 0
    for i, scene in enumerate(scenes, 1):
        try:
            if not isinstance(scene, dict) or scene.keys() - {
                "frames", "start_frame", "kind", "point", "source", "visual", "narration", "subtitle"
            }:
                raise ValueError("镜头格式错误或含未知字段")
            start = scene.get("start_frame", frame)
            if type(start) is not int or start != frame:
                raise ValueError(f"镜头须从第 {frame} 帧开始")
            end = frame + positive_number(scene.get("frames"))
            kind = field(scene, "kind")
            if kind not in KINDS:
                raise ValueError("kind 未知")
            row = {k: field(scene, k, blank=k in ("subtitle", "narration"))
                   for k in ("point", "source", "visual", "subtitle", "narration")}
            row.update(kind=kind, index=i, start=timestamp(frame, fps), end=timestamp(end, fps),
                       first=frame, last=end - 1)
            rows.append(row)
            frame = end
        except ValueError as error:
            raise ValueError(f"镜头 {i}，{error}") from error
    if frame != target:
        raise ValueError(f"实际 {frame} 帧与目标 {target} 帧不符")
    return title, audience, fps, target, rows


def md(text):
    value = html.escape(text, quote=False)
    return re.sub(r"([\\\[\]*_`|#])", r"\\\1", value).replace("\n", "<br>") or "—"


def render(title, audience, fps, target, rows, fmt):
    if fmt == "srt":
        cues = [r for r in rows if r["subtitle"]]
        if not cues:
            raise ValueError("没有可输出的字幕")
        return "\n\n".join(f"{i}\n{r['start']} --> {r['end']}\n{r['subtitle']}"
                           for i, r in enumerate(cues, 1)) + "\n\n"
    if fmt == "script":
        if not any(r["narration"] for r in rows):
            raise ValueError("没有可输出的讲解词")
        return "\n\n".join(f"[{r['start']} – {r['end']}] {r['kind']} · {r['point']}\n"
                           f"{r['narration'] or '（停顿）'}" for r in rows) + "\n"
    output = [f"# {md(title)} · {'逐页讲稿' if fmt == 'slides' else '演示分镜'}（草稿）", "",
              f"受众为 {md(audience)}。共 {target} 帧，帧率 {fps} fps，时长 {timestamp(target, fps)}。", ""]
    if fmt == "slides":
        for r in rows:
            output += [f"## {r['index']}. {md(r['point'])}", "",
                       f"- 画面与标注　{md(r['visual'])}",
                       f"- 素材来源　{r['kind']} · {md(r['source'])}",
                       f"- 讲者备注　{md(r['narration'])}",
                       f"- 影片定位　{r['start']} – {r['end']}", ""]
    else:
        output += ["| 镜头 | 起止帧（含） | 时间区间（左闭右开） | 类型 | 要点 | 来源 | 画面 | 讲解 | 字幕 |",
                   "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in rows:
            details = " | ".join(md(r[k]) for k in ("point", "source", "visual", "narration", "subtitle"))
            output.append(f"| {r['index']} | {r['first']}–{r['last']} | {r['start']} – {r['end']} "
                          f"| {r['kind']} | {details} |")
    return "\n".join(output).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="本地 UTF-8 分镜 JSON 文件路径，或 - 从标准输入读取")
    parser.add_argument("--format", choices=("md", "srt", "script", "slides"), default="md")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
        content = json.loads(data.decode("utf-8-sig"), object_pairs_hook=obj)
        output = render(*build(content), args.format)
        sys.stdout.buffer.write(output.encode("utf-8"))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "输入不可读或嵌套过深"
        sys.stderr.buffer.write(f"无法生成分镜。{message}\n".encode("utf-8"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
