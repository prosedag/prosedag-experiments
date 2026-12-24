#!/usr/bin/env python3
"""Draw the paragraphs for the readers. Standard library only.

Writes to --to:
  sheet.json    what a reader gets: place and text of each paragraph, and the paragraphs above it
  places.txt    every address of the source with the start of its text, so that both readers name places
                in the same way
  drawn.json    {id: file, line and address}, for the scorer

Drawn at random from all labelled or unlabelled paragraphs inside a section that have at least
`min_chars` characters. Headings and tables are left out. Numbers and seed are in study.json["reading"].
The same input always gives the same sheet. The sessions have no part in it.
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rules.structure import read  # noqa: E402


def draw(plan: dict, source: Path) -> tuple[list[dict], list[str], dict]:
    """The sheet, the lines of places.txt, and what stands behind each id."""
    pars = [p for p in read(source)[0] if p.section and p.kind in ("par", "heading")]
    at = {(p.file, p.line): p for p in pars}
    pool = [p for p in pars if p.kind == "par" and len(p.text) >= plan["min_chars"]]
    rows = [(f"R{i:02}", p) for i, p in enumerate(random.Random(f"{plan['seed']}/reading").sample(pool, plan["paragraphs"]), 1)]
    first: dict[str, str] = {}
    for p in pars:
        first.setdefault(p.address, p.text.lstrip("# ")[:100])
    sheet = [{"id": i, "place": p.address, "text": p.text, "stands_under": [at[p.file, n].text for n in sorted(set(p.under))]} for i, p in rows]
    return sheet, [f"{a}\t{t}" for a, t in first.items()], {i: {"file": p.file, "line": p.line, "address": p.address} for i, p in rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Draw the paragraphs for the readers.")
    p.add_argument("--study-dir", type=Path, required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True)
    a = p.parse_args()
    sheet, places, drawn = draw(json.loads((a.study_dir / "study.json").read_text(encoding="utf-8"))["reading"], a.source)
    a.to.mkdir(parents=True, exist_ok=True)
    for name, data in (("sheet.json", sheet), ("drawn.json", drawn)):
        (a.to / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (a.to / "places.txt").write_text("\n".join(places) + "\n", encoding="utf-8")
    print(len(sheet), "paragraphs for the readers")
