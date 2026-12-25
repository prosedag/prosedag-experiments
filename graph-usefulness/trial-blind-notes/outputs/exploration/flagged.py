#!/usr/bin/env python3
"""Which notes would the real change have pointed to? Written after the sessions, and it decides nothing. Standard library only.

  flagged.py --clones G        -> flagged.json, next to this file

A section runs from one heading to the next. It is changed if the change left no section with the same heading and the same text.
by_link      the note's `ensured_by` stands in a changed section
by_its_rule  the rule of the note stands in a changed section
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(TRIAL / "scripts"))
from notes import load_cases, version  # noqa: E402


def headings(text: str) -> list[str]:
    """For each line, the heading that it stands under."""
    out, now, code = [], "", False
    for l in text.split("\n"):
        if l.lstrip().startswith("```"):
            code = not code
        elif not code and re.match(r"#+ ", l):
            now = l
        out.append(now)
    return out


def sections(text: str) -> dict[str, list[str]]:
    out = {}
    for l, h in zip(text.split("\n"), headings(text)):
        out.setdefault(h, []).append(l)
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--clones", type=lambda s: Path(s).resolve(), required=True)
    clones, out = p.parse_args().clones, {}
    rows = {r["case"]: r["notes"] for r in json.loads((HERE.parent / "notes.json").read_text(encoding="utf-8"))}
    for x in load_cases(TRIAL / "key"):
        old, new = (version(clones / x["repo"], c, x["folder"]) for c in (x["cause"] + "^", x["cause"]))
        changed = {(f, h) for f, t in old.items() if t != new.get(f) for h, s in sections(t).items() if sections(new.get(f, "")).get(h) != s}
        there = lambda f, lines: bool(f and lines) and (f, headings(old[f])[lines[0] - 1]) in changed
        notes = rows[x["id"]]
        out[x["id"]] = {"notes": len(notes), "by_link": [n["n"] for n in notes if (e := n.get("ensured_by")) and there(e["file"], e["lines"])],
                        "by_its_rule": [n["n"] for n in notes if there(x["file"], n["lines"])]}
    (HERE / "flagged.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
