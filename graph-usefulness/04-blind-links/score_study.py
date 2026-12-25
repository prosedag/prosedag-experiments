#!/usr/bin/env python3
"""Count the lists and give the verdict. Standard library only. Reads study.json, inputs/case.json and outputs/raw_results.json,
and writes outputs/score.json.

names  From the changed sections of the new text, one step goes to every section that uses a name defined there. The limits in
       study.json are half of this list, up to the section of the place. The scorer stops if they are not.
graph  From every node that holds a changed line of the old text, one step goes to each node that cites this one, to the node that
       it is nested in, and from an exception to the rule that it limits. The list holds every section with a node that is at most
       as many steps from a start as the place, without the changed sections, but with the changed sections that have no node.

Three things count for a graph, all for the place `network_check`:
  right         it reaches the place within both limits by a shortest path that has to do with the real reason
  near          it reaches the place within both limits on any path; or its list within the limits holds only the section of the
                place; or a path has to do with the real reason, and only the list is too long
  nothing       none of these
A path has to do with the real reason if the judge says so and says of each of its links that the text supports it.
Verdict, in this order:
  PASS          at least `min_graphs_to_pass` graphs are right
  INCONCLUSIVE  a graph is not there, or a graph that reaches the place has no usable answer of the judge
  PARTIAL       at least one graph is right or near
  FALSIFIED     anything else
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

DECIDES, KB = "network_check", 1000


def walk(starts: set, steps: dict) -> dict:
    """Node -> number of steps from the nearest start."""
    dist, front, d = {n: 0 for n in starts}, sorted(starts), 0
    while front:
        d += 1
        front = sorted({m for n in front for m in steps.get(n, ()) if m not in dist})
        dist |= {m: d for m in front}
    return dist


def section_at(secs: list[dict], file: str, line: int) -> int | None:
    return next((i for i, s in enumerate(secs) if s["file"] == file and s["first"] <= line <= s["last"]), None)


def size(secs: list[dict], got: set[int]) -> dict:
    return {"sections": len(got), "kb": round(sum(secs[i]["bytes"] for i in got) / KB, 3)}


# ---- the list by names ----------------------------------------------------------------

def list_by_names(case: dict, place: str) -> dict:
    """Steps and list for a place, in the text after the change."""
    secs, p, steps = case["after"]["sections"], case["places"][place]["after"], defaultdict(set)
    for i, j in case["after"]["uses"]:
        steps[i].add(j)
    changed = {i for i, s in enumerate(secs) if s["changed"]}
    dist, target = walk(changed, steps), section_at(secs, p["file"], p["lines"][0])
    if target not in dist:
        return {"steps": None}
    got = {i for i, d in dist.items() if d <= dist[target]} - changed
    return {"steps": dist[target], **size(secs, got)}


def limits(case: dict) -> dict:
    """Half of the list by names, rounded down to whole sections and whole KB."""
    n = list_by_names(case, DECIDES)
    return {"max_sections": n["sections"] // 2, "max_kb": int(n["kb"] / 2)}


# ---- the list of a graph --------------------------------------------------------------

def moves(graph: dict) -> dict[str, dict[str, set[str]]]:
    """node -> next node -> why. A link [a, b, relation] means that a cites b."""
    out: dict = defaultdict(lambda: defaultdict(set))
    for a, b, rel in graph["edges"]:
        if a in graph["nodes"] and b in graph["nodes"] and a != b:
            out[b][a].add(rel)
            if rel == "qualifies":
                out[a][b].add("is limited by")
    for n, x in graph["nodes"].items():
        if x["parent"] in graph["nodes"] and x["parent"] != n:
            out[n][x["parent"]].add("holds")
    return out


def turned(steps: dict) -> dict[str, set[str]]:
    out: dict = defaultdict(set)
    for a, to in steps.items():
        for b in to:
            out[b].add(a)
    return out


def shortest_paths(steps: dict, dist: dict, ends: set[str], most: int) -> tuple[list[list[str]], int]:
    """The paths from a start to the nearest end, in a fixed order, at most `most` of them, and how many there are."""
    if not (ends := {e for e in ends if dist.get(e)}):
        return [], 0
    d, back = min(dist[e] for e in ends), turned(steps)
    out, n = [], 0
    stack = [[e] for e in sorted(ends, reverse=True) if dist[e] == d]
    while stack:
        p = stack.pop()
        if dist[p[0]] == 0:
            n += 1
            if len(out) < most:
                out.append(p)
            continue
        stack += [[b, *p] for b in sorted(back[p[0]], reverse=True) if dist.get(b) == dist[p[0]] - 1]
    return out, n


def follow(case: dict, graph: dict, place: str, most: int = 10) -> dict:
    """Whether and how a graph leads to a place, and the list by then."""
    secs, p = case["before"]["sections"], case["places"][place]["before"]
    where = {n: {(f, l) for f, l in x["holds"]} for n, x in graph["nodes"].items()}
    in_secs = {n: {section_at(secs, f, l) for f, l in at} - {None} for n, at in where.items()}
    changed_lines = {tuple(x) for x in case["before"]["changed_lines"]}
    changed = {i for i, s in enumerate(secs) if s["changed"]}
    gaps = changed - {i for s in in_secs.values() for i in s}
    steps, lines = moves(graph), {(p["file"], l) for l in range(p["lines"][0], p["lines"][1] + 1)}
    starts, ends = {n for n in where if where[n] & changed_lines}, {n for n in where if where[n] & lines}
    dist, target = walk(starts, steps), section_at(secs, p["file"], p["lines"][0])

    def up_to(d: int, of: dict) -> dict:
        got = {i for n, k in of.items() if k <= d for i in in_secs[n]}
        return size(secs, (got - changed) | gaps)

    either = walk(starts, {n: set(steps.get(n, ())) | turned(steps).get(n, set()) for n in graph["nodes"]})
    both_ways = min((either[e] for e in ends if either.get(e)), default=None)
    out = {"starts": len(starts), "changed_sections_without_a_node": len(gaps),
           "both_ways": {"steps": both_ways, **(up_to(both_ways, either) if both_ways else {})}}
    paths, n = shortest_paths(steps, dist, ends, most)
    if paths:
        d = len(paths[0]) - 1
        return out | {"found": "the lines", "steps": d, **up_to(d, dist), "paths": paths, "number_of_paths": n}
    near = min((k for x, k in dist.items() if k and target in in_secs[x]), default=None)
    against = walk(starts, turned(steps))
    why = ("no node holds the lines" if not ends else "the change and the place are in one node" if ends & starts else
           "only against the direction" if any(e in against for e in ends) else "no path")
    if near:
        return out | {"found": "only the section", "why": why, "steps": near, **up_to(near, dist)}
    return out | {"found": "nothing", "why": why}


# ---- the verdict ----------------------------------------------------------------------

def right_path(paths: list[list[str]], judged: dict | None) -> bool | None:
    """Whether one path has to do with the real reason, and the text supports each of its links. None without a usable answer."""
    if not paths:
        return False
    if not judged:
        return None
    for i, p in enumerate(paths, 1):
        if judged["paths"][f"p{i}"]["answer"] == "yes" and all(judged["links"][f"{a} | {b}"]["answer"] == "yes" for a, b in zip(p, p[1:])):
            return True
    return False


def grade(f: dict, reason: bool | None, gates: dict) -> str:
    within = f["found"] != "nothing" and f["sections"] <= gates["max_sections"] and f["kb"] <= gates["max_kb"]
    if f["found"] == "the lines" and reason is None:
        return "not judged"
    if f["found"] == "the lines" and within and reason:
        return "right"
    return "near" if within or reason else "nothing"


def verdict(grades: list[str], planned: int, gates: dict) -> str:
    if grades.count("right") >= gates["min_graphs_to_pass"]:
        return "PASS"
    if len(grades) < planned or "not judged" in grades:
        return "INCONCLUSIVE"
    return "PARTIAL" if {"right", "near"} & set(grades) else "FALSIFIED"


def score(study: dict, case: dict, raw: dict) -> dict:
    gates, planned = study["gates"], study["sessions"]["repeats"]
    if limits(case) != {k: gates[k] for k in ("max_sections", "max_kb")}:
        raise ValueError(f"the limits in study.json are not half of the list by names: {limits(case)}")
    records = raw["arms"]["graph"]
    ids = [r["id"] for r in records]
    if len(set(ids)) != len(ids) or not set(ids) <= {str(i) for i in range(1, planned + 1)}:
        raise ValueError(f"graphs that the plan does not know, or twice: {ids}")
    grades, derived = [], {}
    for r in records:
        for place in sorted(case["places"]):
            f = follow(case, r["graph"], place, study["judging"]["max_paths"])
            key = f"graph_{r['id']}_{place}"
            derived[key] = {k: v for k, v in f.items() if k != "paths"}
            if place == DECIDES:
                reason = right_path(f.get("paths", []), r.get("judged"))
                grades.append(grade(f, reason, gates))
                derived[key] |= {"grade": grades[-1], "a_path_has_the_real_reason": reason}
        derived[f"graph_{r['id']}_nodes"] = len(r["graph"]["nodes"])
        derived[f"graph_{r['id']}_links"] = len(r["graph"]["edges"])
    names = {k: list_by_names(case, k) for k in sorted(case["places"])}
    derived |= {f"names_{k}": v for k, v in names.items()}
    derived |= {"grades": grades, "attempts_that_do_not_count": len(raw["attempts_that_do_not_count"])}
    v = verdict(grades, planned, gates)
    return {"schema_version": study["schema_version"], "study_id": study["study_id"], "verdict": v, "derived_metrics": derived,
            "arms": {"names": {"n_items": 1, "primary_score": 0.0, **names[DECIDES]},
                     "graph": {"n_items": len(grades), "primary_score": round(grades.count("right") / planned, 4)}},
            "gates": {"every_graph_there_and_judged_pass": len(grades) == planned and "not judged" not in grades,
                      "min_graphs_to_pass_pass": v == "PASS"}}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--study-dir", required=True, type=Path)
    d = p.parse_args().study_dir.resolve()
    load = lambda name: json.loads((d / name).read_text(encoding="utf-8"))
    out = score(load("study.json"), load("inputs/case.json"), load("outputs/raw_results.json"))
    (d / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
