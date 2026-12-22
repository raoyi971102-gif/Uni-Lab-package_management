"""Prepare or verify SHA-256 hashes for an explicit file list in a local staging folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

PRIVATE = {"credentials", "id_rsa", "id_dsa", "id_ed25519", "id_ecdsa", "__pycache__",
           "node_modules", "venv", "secrets", "passwords", "tokens"}
DENY_EXT = {".key", ".pem", ".pfx", ".p12", ".kdbx", ".pyc", ".log", ".tmp"}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def local_path(name, directory):
    # Check the two operator-selected paths before opening any package files.
    if name.replace("\\", "/").startswith("//") or ".." in PureWindowsPath(name).parts:
        raise ValueError("choose a direct local path")
    path = Path(os.path.abspath(name))
    if str(path).startswith("\\\\"):
        raise ValueError("network paths are not accepted")
    for part in [*reversed(path.parents), path]:
        if linked(part.lstat()):
            raise ValueError("linked input path")
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError("wrong input type")
    return path


def validate_names(names):
    if not isinstance(names, list) or not names:
        raise ValueError("nonempty file list required")
    seen = {}
    for name in names:
        if not isinstance(name, str) or re.search(r'[\x00-\x1f\\:*?"<>|]', name):
            raise ValueError("invalid relative path")
        parts = name.split("/")
        for i, part in enumerate(parts, 1):
            if (not part or part.startswith(".") or part.endswith((" ", "."))
                    or PureWindowsPath(part).is_reserved() or part.casefold() in PRIVATE
                    or Path(part).suffix.lower() in DENY_EXT
                    or re.search(r"(^|[-_.])(passwords?|secrets?|credentials?|tokens?|private[-_]?key)([._-]|$)",
                                 part, flags=re.IGNORECASE)):
                raise ValueError("unsafe or private filename")
            prefix = "/".join(parts[:i])
            key = prefix.casefold()
            is_file = i == len(parts)
            if key in seen and (seen[key] != (prefix, is_file) or is_file):
                raise ValueError("duplicate, ambiguous or conflicting paths")
            seen[key] = (prefix, is_file)
    return {prefix for prefix, is_file in seen.values() if not is_file}


def check(args):
    root = local_path(args.root, True)
    spec_name = args.prepare if args.prepare is not None else args.manifest
    if spec_name == "-":
        document = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        spec = local_path(spec_name, False)
        if spec.is_relative_to(root):
            raise ValueError("keep list and manifest outside the packet")
        document = spec.read_text(encoding="utf-8-sig")
    data = json.loads(document, object_pairs_hook=unique)
    if args.prepare is not None:
        names = data
        expected = None
    else:
        if (not isinstance(data, dict) or set(data) != {"sha256"} or
                not isinstance(data["sha256"], dict)):
            raise ValueError("expected a sha256 file map")
        expected = data["sha256"]
        if not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                   for v in expected.values()):
            raise ValueError("invalid SHA-256 entry")
        names = list(expected)
    directories = validate_names(names)
    required = set(names)
    hashes, unexpected, unsafe = {}, [], []
    pending = [root]
    while pending:
        for entry in pending.pop().iterdir():
            rel = entry.relative_to(root).as_posix()
            info = entry.lstat()
            if linked(info):
                unsafe.append(rel)
            elif rel in directories and stat.S_ISDIR(info.st_mode):
                pending.append(entry)
            elif rel not in required:
                unexpected.append(rel)
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                unsafe.append(rel)
            else:
                with entry.open("rb") as f:
                    hashes[rel] = hashlib.file_digest(f, "sha256").hexdigest()
    issues = {"missing": sorted(required - set(hashes) - set(unsafe)),
              "unexpected": sorted(unexpected), "unsafe": sorted(unsafe),
              "changed": sorted(k for k in hashes if expected is not None and hashes[k] != expected[k])}
    if any(issues.values()):
        return 1, issues
    if expected is None:
        return 0, {"sha256": hashes}
    return 0, {"verified_files": len(hashes), "status": "MATCH"}


def emit(report, rc, decision, items, action, scope="DELIVERY_FILES"):
    """Keep the process exit code independent of the scope of the assessment."""
    report.update(execution_status="ERROR" if rc == 2 else "COMPLETED",
                  assessment_status=decision, evidence_scope=scope,
                  open_items=items, next_action=action)
    print(json.dumps(report, indent=2, sort_keys=True))
    return rc


def invalid(reason, **details):
    return emit({"error": reason, **details}, 2, "NOT_ASSESSED", ["invalid_input"],
                "核对参数、输入格式和适用范围后重试。")


class LocalParser(argparse.ArgumentParser):
    def error(self, message):
        raise SystemExit(invalid("invalid arguments, see --help"))


def main():
    parser = LocalParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("root", help="dedicated local staging directory")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", help="external JSON list of approved relative paths")
    group.add_argument("--manifest", help="previously reviewed JSON manifest, or - for stdin")
    args = parser.parse_args()
    try:
        rc, report = check(args)
    except (OSError, ValueError, RecursionError) as exc:
        return invalid(str(exc) if type(exc) is ValueError else type(exc).__name__)
    if args.prepare is not None and rc == 0:
        # The manifest is the input to --manifest. Keep it a pure SHA-256 map.
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    items = sorted(k for k in ("missing", "changed", "unsafe", "unexpected") if report.get(k))
    scope = "DELIVERY_ALLOWLIST" if args.prepare is not None else "DELIVERY_FILE_HASHES"
    return emit(report, rc, "FAIL" if rc else "PASS", items,
                "核实文件差异及清单版本，保留原始基准。" if rc else
                "仅文件一致。另行核实交付内容、验收结论和接收凭据。", scope)


if __name__ == "__main__":
    raise SystemExit(main())
