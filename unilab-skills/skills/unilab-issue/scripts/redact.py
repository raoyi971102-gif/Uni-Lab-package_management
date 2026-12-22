"""Preview a redacted copy of UTF-8 issue text, or report categories only."""
import argparse
from collections import Counter
from ipaddress import ip_address
from pathlib import Path
import re
import sys

PRIVATE_BEGIN = re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----", re.I)
PRIVATE_END = re.compile(r"-----END [^-]*PRIVATE KEY-----", re.I)
SECRET = re.compile(
    r"""(?ix)
    (?:authorization|cookie|password|passwd|pwd|secret(?:[-_ ]?key)?|token|
       (?:api|private|account|access|shared|session|client)[-_ ]?key|
       session[-_ ]?id|signature|credential|密码|密钥|令牌|口令)
    ["'\s]*[:=：]
    |--(?:password|api-key|token|secret)\s+\S+
    |\b(?:bearer|basic)\s+\S+
    |\b(?:sk-[\w-]{12,}|gh[pousr]_[\w-]{12,}|github_pat_[\w-]{12,})
    |\beyJ[\w-]+\.[\w-]+\.[\w-]+
    """
)
RULES = [
    ("链接", re.compile(r"(?:https?|wss?|ftp|file)://[^\s<>\"'，。；]+", re.I)),
    ("邮箱", re.compile(r"(?<![\w.+%-])[\w.+%-]+@[\w.-]+\.[\w-]+")),
    ("电话", re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d(?:[- ]?\d{4}){2}(?!\d)")),
    ("地址", re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")),
]
IPV6 = re.compile(r"(?<![\da-fA-F:])[\da-fA-F]*:[\da-fA-F:]+(?:%[\w.-]+)?(?![\da-fA-F:])")
# Absolute paths can include spaces. Omit the remainder to protect the full path.
PATH = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\[^\\]|/(?:home|Users|mnt|root|var|tmp)/).*", re.I)


def redact(raw, terms):
    counts = Counter()

    def mask(kind):
        def apply(match):
            counts[kind] += 1
            return f"【{kind}已隐藏】"
        return apply

    def ipv6(match):
        try:
            ip_address(match.group())
        except ValueError:
            return match.group()
        return mask("地址")(match)

    output = []
    private, next_value = False, False
    for line in raw.splitlines():
        if private or PRIVATE_BEGIN.search(line):
            next_value = False
            private = not PRIVATE_END.search(line)
            output.append(mask("密钥块")(None))
            continue
        if SECRET.search(line):
            next_value = bool(re.search(r"[:=：]\s*$", line))
            output.append(mask("敏感字段行")(None))
            continue
        if next_value:
            next_value = not line.strip()
            output.append(mask("敏感字段行")(None))
            continue
        for kind, pattern in RULES:
            line = pattern.sub(mask(kind), line)
        line = PATH.sub(mask("路径"), line)
        line = IPV6.sub(ipv6, line)
        for term in terms:
            line = term.sub(mask("自定义词"), line)
        output.append(line)
    return "\n".join(output) + ("\n" if raw.endswith(("\n", "\r")) else ""), counts


def decode(data):
    value = data.decode("utf-8-sig")
    if "\x00" in value:
        raise ValueError
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="本地 UTF-8 文本路径，或 - 从标准输入读取")
    parser.add_argument("--terms", help="本地 UTF-8 脱敏词表，每行一个字面值，忽略大小写")
    parser.add_argument("--check", action="store_true", help="只统计命中项，有命中时返回 1")
    args = parser.parse_args()
    try:
        raw = decode(sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes())
        terms = []
        if args.terms:
            lines = decode(Path(args.terms).read_bytes()).splitlines()
            values = {s.strip() for s in lines if s.strip()}
            if not values:
                raise ValueError
            terms = [re.compile(re.escape(s), re.I) for s in sorted(values, key=len, reverse=True)]
        clean, counts = redact(raw, terms)
        summary = "、".join(f"{name} {count}" for name, count in sorted(counts.items()))
        sys.stderr.buffer.write(f"命中统计为 {summary or '0'}。发布前请人工复核。\n".encode("utf-8"))
        if not args.check:
            sys.stdout.buffer.write(clean.encode("utf-8"))
        return int(args.check and bool(counts))
    except (OSError, ValueError):
        sys.stderr.buffer.write("无法处理。请检查文件、UTF-8 编码和词表内容。\n".encode("utf-8"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
