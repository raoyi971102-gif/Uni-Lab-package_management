"""Check a UniLab skill catalog or conduct a blind routing exercise.

From the suite root (Python 3.11, with the same PyYAML used by quick_validate):
    python -B -X utf8 tests/check_routing.py
    python -B -X utf8 tests/check_routing.py --prompts
    python -B -X utf8 tests/check_routing.py --prompts --names-only
    python -B -X utf8 tests/check_routing.py --grade responses.json

Give only the --prompts output to an independent evaluator. --grade accepts
its JSON object or "-" for stdin. No model, service or plugin is called here.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import yaml

TESTS = Path(__file__).resolve().parent
SPECIAL = {"CLARIFY", "NONE"}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON keys")
    return obj


def load_catalog():
    catalog = {}
    for f in sorted(TESTS.parent.glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8-sig")
        match = re.match(r"^---\n(.+?)\n---\n", text, re.S)
        if not match:
            raise ValueError(f"missing frontmatter in {f.parent.name}")
        header = yaml.safe_load(match[1])
        name = header["name"]
        if name in catalog or name != f.parent.name or not header["description"].strip():
            raise ValueError(f"check folder, name and description in {f.parent.name}")
        ui = yaml.safe_load((f.parent / "agents/openai.yaml").read_text(encoding="utf-8-sig"))
        mentions = re.findall(r"\$([a-z0-9-]+)", ui["interface"]["default_prompt"])
        if mentions != [name]:
            raise ValueError(f"wrong default skill prompt for {name}")
        if not ui.get("policy", {}).get("allow_implicit_invocation", True):
            raise ValueError(f"{name} is explicit only, review the test scope")
        catalog[name] = header["description"]
    if not catalog:
        raise ValueError("no skills found")
    return catalog


def validate_route(route, names):
    if (not isinstance(route, list) or not route or not all(isinstance(x, str) for x in route)
            or not set(route) <= names | SPECIAL or len(set(route)) != len(route)
            or (len(route) > 1 and SPECIAL.intersection(route))):
        raise ValueError("expected a nonempty ordered list of skill names or one special answer")


def load_cases(names):
    cases = {}
    questions = set()
    primaries = set()
    for line in (TESTS / "routing.jsonl").read_text(encoding="utf-8-sig").splitlines():
        case = json.loads(line, object_pairs_hook=unique)
        key = case["id"]
        if key in cases or not key or case["request"] in questions or not case["request"].strip():
            raise ValueError("repeated or missing case ID or prompt")
        questions.add(case["request"])
        if not isinstance(case["expected"], list) or not case["expected"]:
            raise ValueError(f"missing expected routes for {key}")
        for route in case["expected"]:
            validate_route(route, names)
            primaries.add(route[0])
        cases[key] = case
    if (names | SPECIAL) != primaries:
        raise ValueError("all skills, clarification and out-of-scope requests need primary coverage")
    return cases


def grade(cases, answers, names):
    if not isinstance(answers, dict) or set(answers) != set(cases):
        raise ValueError("provide exactly one answer to every case")
    differences = []
    primary = 0
    for key, case in cases.items():
        chosen = answers[key]
        validate_route(chosen, names)
        options = case["expected"]
        primary += any(chosen[0] == option[0] for option in options)
        if chosen not in options:
            differences.append({"id": key, "selected": chosen, "accepted": options})
    return {"total": len(cases), "primary_matches": primary,
            "route_matches": len(cases) - len(differences), "differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--prompts", action="store_true")
    group.add_argument("--grade", metavar="FILE")
    parser.add_argument("--names-only", action="store_true")
    args = parser.parse_args()
    if args.names_only and not args.prompts:
        parser.error("--names-only requires --prompts")
    try:
        catalog = load_catalog()
        names = set(catalog)
        cases = load_cases(names)
        if args.prompts:
            output = {
                "task": ("仅在给出的候选中选型，不执行请求。返回一个 JSON 对象，键为题号，值为技能全名数组。"
                         "首项是主要交付物的负责技能。明确要求多步成果时依次列出所需技能，不罗列可选项。"
                         "缺少决定性信息时只填 [\"CLARIFY\"]，范围外只填 [\"NONE\"]。"),
                "skills": list(catalog) if args.names_only else catalog,
                "cases": {k: v["request"] for k, v in cases.items()}}
        elif args.grade:
            data = sys.stdin.buffer.read() if args.grade == "-" else Path(args.grade).read_bytes()
            output = grade(cases, json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique), names)
        else:
            output = {"skills": len(names), "cases": len(cases), "catalog": "OK",
                      "selection": "NOT_RUN", "next": "--prompts, then --grade"}
    except (OSError, KeyError, TypeError, AttributeError, ValueError, yaml.YAMLError) as exc:
        print(f"Invalid test input ({type(exc).__name__})", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return int(bool(output.get("differences")))


if __name__ == "__main__":
    raise SystemExit(main())
