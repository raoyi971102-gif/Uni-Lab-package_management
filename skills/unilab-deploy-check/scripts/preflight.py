"""Read-only comparisons for the running Python environment and local files."""
import argparse
import hashlib
import importlib.metadata
import json
import re
import struct
import sys
from pathlib import Path

ALLOWED = {"python_min", "python_before", "bits", "executable", "packages", "paths"}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def local_path(value, base):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError
    if value.replace("\\", "/").startswith("//") or "://" in value:
        raise ValueError
    path = Path(value)
    if path.anchor and not path.is_absolute():
        raise ValueError
    return (base / path).absolute()


def release(text):
    if not isinstance(text, str) or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", text):
        raise ValueError
    parts = tuple(int(n) for n in text.split("."))
    return parts + (0,) * (3 - len(parts))


def inspect_requirements(spec, base):
    if not isinstance(spec, dict) or not spec or set(spec) - ALLOWED:
        raise ValueError
    checks = []

    def add(check, expected, actual):
        checks.append(dict(check=check, expected=expected, actual=actual, ok=actual == expected))

    now = tuple(sys.version_info[:3])
    version = ".".join(map(str, now))
    if "python_min" in spec or "python_before" in spec:
        lower = release(spec["python_min"]) if "python_min" in spec else (0, 0, 0)
        upper = release(spec["python_before"]) if "python_before" in spec else None
        if upper is not None and lower >= upper:
            raise ValueError
        ok = now >= lower and (upper is None or now < upper)
        checks.append(dict(check="python", actual=version, minimum=spec.get("python_min"),
                           before=spec.get("python_before"), ok=ok))
    if "bits" in spec:
        if type(spec["bits"]) is not int or spec["bits"] not in (32, 64):
            raise ValueError
        add("bits", spec["bits"], struct.calcsize("P") * 8)
    if "executable" in spec:
        expected = local_path(spec["executable"], base)
        add("executable_matches", True, Path(sys.executable).absolute() == expected)

    packages = spec.get("packages", {})
    if not isinstance(packages, dict):
        raise ValueError
    seen = set()
    for name, pin in packages.items():
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name):
            raise ValueError
        key = re.sub(r"[-_.]+", "-", name.lower())
        if key in seen or not isinstance(pin, str) or not re.fullmatch(r"[0-9][A-Za-z0-9.!+_-]*", pin):
            raise ValueError
        seen.add(key)
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            installed = None
        add(f"package.{name}", pin, installed)

    files = spec.get("paths", [])
    if not isinstance(files, list):
        raise ValueError
    for index, entry in enumerate(files):
        if not isinstance(entry, dict) or set(entry) - {"path", "kind", "sha256"}:
            raise ValueError
        path = local_path(entry.get("path"), base)
        kind = entry.get("kind")
        if kind not in ("file", "directory"):
            raise ValueError
        try:
            found = "file" if path.is_file() else "directory" if path.is_dir() else "unavailable"
        except OSError:
            found = "unavailable"
        add(f"paths[{index}].kind", kind, found)
        if "sha256" in entry:
            digest = entry["sha256"]
            if kind != "file" or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                raise ValueError
            observed = None
            if found == "file":
                try:
                    with path.open("rb") as stream:
                        observed = hashlib.file_digest(stream, "sha256").hexdigest()
                except OSError:
                    pass
            add(f"paths[{index}].sha256", digest.lower(), observed)
    if not checks:
        raise ValueError
    return dict(ok=all(c["ok"] for c in checks), checks=checks)


def main():
    parser = argparse.ArgumentParser(description="只核对当前解释器、包元数据与本地文件")
    parser.add_argument("manifest", help="本地 UTF-8 JSON 清单")
    args = parser.parse_args()
    try:
        path = local_path(args.manifest, Path.cwd())
        spec = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        report = inspect_requirements(spec, path.parent)
    except (OSError, ValueError, RecursionError):
        parser.error("无法读取有效清单。请检查路径、编码、检查项、重复键和版本格式。")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
