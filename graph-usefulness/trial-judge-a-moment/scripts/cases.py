#!/usr/bin/env python3
"""Check the cases, and write what an agent and what a person gets to read.

    cases.py check            the shape of the cases, and the hash that belongs into the plan
    cases.py request CASE     the request for one case, as the agent gets it
    cases.py reading          held_back/READING.md: every case with its answers, for a person

The cases are in held_back/cases.json and stay out of git until the sessions are over.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CASES = HERE / "held_back" / "cases.json"


def load():
    return json.loads(CASES.read_text())


def check(cases):
    assert sorted(cases) == list("ABCDEF"), "six cases, A to F"
    for name, case in cases.items():
        roles = sorted(role for role, _ in case["rules"])
        assert roles == ["holds", "other", "other", "target"], f"{name}: {roles}"
        assert case["old"] != case["new"], name
        for key in ("place", "why_wrong", "why_holds", "reason_must_say"):
            assert case[key].strip(), f"{name}: {key}"


def task(case):
    """The part of the request that differs between the cases. It holds no roles and no answers."""
    rules = "\n".join(f"- **R{i}:** {text}" for i, (_, text) in enumerate(case["rules"], 1))
    return f"**{case['place']}. The change**\n\n- Before: {case['old']}\n- Now: {case['new']}\n\n**The other rules**\n\n{rules}"


def request(case):
    return (HERE / "request.md").read_text().replace("{task}", task(case))


def reading(cases):
    out = ["# The six cases with their answers\n\nPrivate until the sessions are over.\n"]
    for name, case in cases.items():
        number = {role: f"R{i}" for i, (role, _) in enumerate(case["rules"], 1)}
        out.append(
            f"## Case {name}\n\n{task(case)}\n\n**Answers**\n\n"
            f"- **{number['target']} is wrong now.** {case['why_wrong']}\n"
            f"- **{number['holds']} depends on the change and still holds.** {case['why_holds']}\n"
            f"- The other two do not depend on it.\n"
            f"- A right reason must say: {case['reason_must_say']}\n"
        )
    return "\n".join(out)


def main(args):
    cases = load()
    check(cases)
    if args == ["check"]:
        print("ok", hashlib.sha256(CASES.read_bytes()).hexdigest())
    elif args == ["reading"]:
        (HERE / "held_back" / "READING.md").write_text(reading(cases))
    elif len(args) == 2 and args[0] == "request":
        print(request(cases[args[1]]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
