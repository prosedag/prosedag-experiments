#!/usr/bin/env python3
"""Check inputs/places.json and write the two lists that the models get. Standard library only. No model.

  make_lists.py --repo G [--check]      G is a git clone of the specification. --check writes nothing

The 17 places are the section of the overlooked rule and 16 others. The others come from the list by names of study 04, by the
SHA-256 of "<file>#<heading>", so nobody picked them. The section with the second place of study 04, the check of the bid in the
block, is left out: it is a possible answer too. Every quote must stand once in its section, before and after the change.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
CASE = STUDY.parent / "04-blind-links/inputs/case.json"        # study 04 is finished: its files do not change
CAUSE, FOLDER, OTHERS = "bc8470b6771c4a57dec1fc922e83d36ae6f4501d", "specs/gloas", 16
HEAD = "# Places\n\nPlaces in `docs/` that may have to do with the change, in the order of the text.\n"
LISTS = {"places_only.md": False, "places_with_reasons.md": True}


def chosen(case: dict) -> list[dict]:
    secs, uses = case["after"]["sections"], case["after"]["uses"]

    def section_of(place: str) -> int:
        at = case["places"][place]["after"]
        return next(i for i, s in enumerate(secs) if s["file"] == at["file"] and s["first"] <= at["lines"][0] <= s["last"])
    rule, second = section_of("network_check"), section_of("block_check")
    seen = last = {i for i, s in enumerate(secs) if s["changed"]}
    found: set[int] = set()
    for _ in range(2):                                          # the overlooked rule is two steps away
        last = {j for i, j in uses if i in last and j not in seen}
        seen, found = seen | last, found | last
    others = sorted(found - {rule, second}, key=lambda i: hashlib.sha256(f"{secs[i]['file']}#{secs[i]['heading']}".encode()).hexdigest())
    return [secs[i] for i in sorted([rule, *others[:OTHERS]])]


def section_text(text: str, heading: str) -> str:
    out, inside, code = [], False, False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
        if line.startswith("#") and not code:
            inside = line.strip("# ") == heading
        if inside:
            out.append(line)
    return "\n".join(out)


def render(places: list[dict], reasons: bool) -> str:
    rows = []
    for n, p in enumerate(places, 1):
        rows.append(f"\n{n}. `docs/{FOLDER}/{p['file']}`, section \"{p['heading']}\"\n\n   ```\n   {p['quote']}\n   ```\n")
        if reasons:
            rows.append(f"\n   {p['note']}\n")
    return HEAD + "".join(rows)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--repo", type=Path, required=True)
    a.add_argument("--check", action="store_true")
    x = a.parse_args()
    places = json.loads((STUDY / "inputs/places.json").read_text(encoding="utf-8"))["places"]
    want = [(s["file"], s["heading"]) for s in chosen(json.loads(CASE.read_text(encoding="utf-8")))]
    if (got := [(p["file"], p["heading"]) for p in places]) != want:
        sys.exit(f"places.json does not hold the places of the rule.\nwanted {want}\ngot {got}")
    for commit in (CAUSE + "^", CAUSE):
        for p in places:
            text = subprocess.run(["git", "-C", str(x.repo), "show", f"{commit}:{FOLDER}/{p['file']}"], check=True, capture_output=True).stdout.decode("utf-8")
            if (n := section_text(text, p["heading"]).count(p["quote"])) != 1:
                sys.exit(f"{commit[:9]}{commit[40:]} {p['file']}, {p['heading']}: the quote stands there {n} times")
    for name, reasons in LISTS.items():
        to, text = STUDY / "inputs/prompts" / name, render(places, reasons)
        if not x.check:
            to.write_text(text, encoding="utf-8")
        elif not to.is_file() or to.read_text(encoding="utf-8") != text:
            sys.exit(f"{name} is not what places.json gives")
    words = [len(p["note"].split()) for p in places]
    print(f"{len(places)} places, every quote stands once before and after the change. Notes: {min(words)} to {max(words)} words")


if __name__ == "__main__":
    main()
