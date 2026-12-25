#!/usr/bin/env python3
"""Counts made after the verdict, to explain it. They decide nothing. Standard library only. Writes what_if.json beside this file.

For each graph: the list after each step; whether the graph leads to the place if one link is added; and whether it does if the
whole new sections of the change are connected, which the study leaves out.
"""
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
STUDY = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY))
import score_study as sc  # noqa: E402

case = json.loads((STUDY / "inputs/case.json").read_text(encoding="utf-8"))
raw = json.loads((STUDY / "outputs/raw_results.json").read_text(encoding="utf-8"))
secs, later = case["before"]["sections"], case["after"]["sections"]
changed_lines = {tuple(x) for x in case["before"]["changed_lines"]}
changed = {i for i, s in enumerate(secs) if s["changed"]}
number = {(s["file"], s["heading"]): i for i, s in enumerate(secs)}
key = lambda j: (later[j]["file"], later[j]["heading"])
use_new = {number[key(j)] for i, j in case["after"]["uses"] if key(i) not in number and key(j) in number}
place = case["places"][sc.DECIDES]["before"]

out = {}
for record in raw["arms"]["graph"]:
    graph = record["graph"]
    lines = {n: {tuple(x) for x in v["holds"]} for n, v in graph["nodes"].items()}
    inside = {n: {sc.section_at(secs, *x) for x in v} - {None} for n, v in lines.items()}
    node = lambda heading: next(n for n in lines if (lambda s: (s["file"], s["first"]) in lines[n])(next(s for s in secs if s["heading"] == heading)))
    the_place = next(n for n in lines if (place["file"], place["lines"][0]) in lines[n])
    active, leaving, parent = node("New `is_active_builder`"), node("Modified `process_voluntary_exit`"), node("New `apply_parent_execution_payload`")
    gaps = changed - {i for v in inside.values() for i in v}
    starts, steps = {n for n in lines if lines[n] & changed_lines}, sc.moves(graph)
    dist = sc.walk(starts, steps)

    def with_link(a: str, b: str) -> dict:
        g = copy.deepcopy(graph)
        g["edges"].append([a, b, "depends_on"])
        return {k: v for k, v in sc.follow(case, g, sc.DECIDES).items() if k in ("found", "steps", "sections", "kb")}

    wired = {n: set(v) for n, v in steps.items()} | {"new": {n for n in lines if inside[n] & use_new}}
    out[record["id"]] = {
        "share_of_sections_with_a_node": round(len({i for v in inside.values() for i in v}) / len(secs), 2),
        "list_after_steps": {str(k): sc.size(secs, ({i for n, d in dist.items() if d <= k for i in inside[n]} - changed) | gaps) for k in (1, 2, 3)},
        "place_cites": sorted(b for a, b, _ in graph["edges"] if a == the_place),
        "if_the_place_cites_the_changed_parent_payload_rule": with_link(the_place, parent),
        "if_active_builder_cites_the_removed_way_to_leave": with_link(active, leaving) | {"circle": [leaving, active] in [e[:2] for e in graph["edges"]]},
        "new_sections_connected": "reached" if the_place in sc.walk(starts | {"new"}, wired) else "not reached"}
(Path(__file__).parent / "what_if.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
