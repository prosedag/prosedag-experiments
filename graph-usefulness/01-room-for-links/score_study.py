#!/usr/bin/env python3
"""Sort the places that the readers named, count the hidden ones and give the verdict. Standard library only.

Reads study.json, inputs/source.json and outputs/raw_readings.json. Writes outputs/score.json, which holds numbers and
no place. `--list FILE` also writes every sorted place with its text to FILE, for a check by hand. That list is the
answer key of a later study.

The rules are in scripts/rules/: addresses.py, draw.py (which paragraphs), reading.py (which places count), search.py and
kinds.py (which kind a place is), readlog.py (when a session counts). All limits are in study.json.

Gates, for each document set:
  readers_valid        the paragraphs are those that the draw gives, there is a log for each reader in which `log_problems`
                       finds nothing, and each reader has an answer for each paragraph
  min_readers_overlap  places that both readers name, as a share of all places that either names
  min_places           places that both name
  hidden_share_limit   the lower end of the interval of the hidden share reaches the limit

State of a set. The interval holds 95 % of the shares that come out if as many paragraphs are drawn again from those that
were read, with their places, 10,000 times.
  invalid   one of the first three gates fails
  under     the whole interval is below the limit
  over      the whole interval is at or above the limit
  close     the limit lies inside the interval

Verdict, in this order:
  PASS           at least one set is over: there is room for links to find more. A later study uses the sets that are over
  FALSIFIED      both sets are under: a graph can find little that a search does not
  INCONCLUSIVE   anything else
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from rules.addresses import Source  # noqa: E402
from rules.draw import draw  # noqa: E402
from rules.kinds import KINDS, Sorter  # noqa: E402
from rules.readlog import log_problems  # noqa: E402
from rules.reading import needed, proper  # noqa: E402


def share(a: int, b: int) -> float | None:
    """a / b, rounded for the report; None if b is 0. Never compared with a limit."""
    return round(a / b, 4) if b else None


def interval(rows: list[tuple[int, int]], plan: dict, name: str) -> tuple[Fraction, Fraction] | None:
    """The interval of the hidden share. `rows` holds (hidden places, places) of each paragraph."""
    r = random.Random(f"{plan['seed']}/{name}")
    got = []
    for _ in range(plan["draws"]):
        some = r.choices(rows, k=len(rows)) if rows else []
        if total := sum(n for _, n in some):
            got.append(Fraction(sum(h for h, _ in some), total))
    if not got:
        return None
    got.sort()
    cut = int(len(got) * (1 - plan["level"]) / 2)
    return got[cut], got[-1 - cut]


def state(valid: bool, ends: tuple[Fraction, Fraction] | None, limit: Fraction) -> str:
    """Where the interval of a set lies; see the docstring of this file."""
    if not valid or ends is None:
        return "invalid"
    return "under" if ends[1] < limit else "over" if ends[0] >= limit else "close"


def verdict(states: list[str]) -> str:
    """The verdict from the states of all sets."""
    if "over" in states:
        return "PASS"
    return "FALSIFIED" if states and all(s == "under" for s in states) else "INCONCLUSIVE"


def sort_places(study: dict, name: str, source: Source, found: dict, paragraphs: dict[str, str]) -> list[dict]:
    """One row for each place that both readers name."""
    template = study["drawing"]["template_files"] if study["documents"]["sets"][name]["form"] == "proposal" else None
    sorter = Sorter(source, study["sorting"]["hits"], template)
    rows = []
    for pid, places in found["places"].items():
        for place, limits in sorted(places.items()):
            citing = paragraphs[pid]
            kind = sorter.kind(citing, place)
            rows.append({"id": pid, "paragraph": citing, "place": place, "limits": limits, "kind": kind,
                         "ranks": sorter.ranks(source.at[citing], place),
                         "notes": sorter.notes(citing, place) if kind == "hidden" else None})
    return rows


def score_set(study: dict, name: str, source: Source, reading: dict) -> tuple[dict, list[dict], dict]:
    """(report, rows, {gate: passed}) of one document set."""
    plan, limit = study["reading"], {k: Fraction(str(v)) for k, v in study["gates"].items()}
    planned = {i: p["address"] for i, p in draw(source, study["drawing"], name, study["documents"]["sets"][name]["form"] == "proposal").items()}
    paragraphs, readers = reading.get("paragraphs", {}), reading.get("readers", [])
    valid = (paragraphs == planned and len(readers) == plan["readers"]
             and not any(log_problems(r["log"], plan["model"]) for r in readers) and all(proper(r["answers"], set(planned)) for r in readers))
    found = needed(source, planned, [r["answers"] for r in readers] if valid else [])
    rows = sort_places(study, name, source, found, planned)
    both, apart = len(rows), sum(map(len, found["apart"].values()))
    count = {k: sum(r["kind"] == k for r in rows) for k in KINDS}
    each = [(sum(r["id"] == i and r["kind"] == "hidden" for r in rows), sum(r["id"] == i for r in rows)) for i in sorted(planned)]
    ends = interval(each, study["interval"], name)
    gates = {"readers_valid": valid, "min_readers_overlap": bool(both) and Fraction(both, both + apart) >= limit["min_readers_overlap"],
             "min_places": both >= limit["min_places"]}
    where = state(all(gates.values()), ends, limit["hidden_share_limit"])
    gates["hidden_share_limit"] = where == "over"
    hidden = [r for r in rows if r["kind"] == "hidden"]
    others = both - count["definition"]
    by_names = sum(r["kind"] in ("findable", "hidden") and r["ranks"][0] is None for r in rows)
    logs = [r["log"] for r in readers]
    return {
        "n_items": both, "primary_score": share(len(hidden), both), "state": where,
        "interval": [round(float(x), 4) for x in ends] if ends else None,
        "kinds": count, "hidden_without_definitions": share(len(hidden), others), "places_without_definitions": others,
        "paragraphs": len(planned), "paragraphs_with_a_place": sum(n > 0 for _, n in each), "paragraphs_with_a_hidden_place": sum(h > 0 for h, _ in each),
        "readers": {"both_name": both, "one_names": apart, "overlap": share(both, both + apart), "same_section_only": found["same_section_only"],
                    "addresses_that_do_not_exist": found["unknown_addresses"]},
        "if_defined_otherwise": {
            "hidden_from_the_search_with_names_alone": share(by_names, both),
            "hidden_and_not_in_the_same_wide_section": share(sum(not r["notes"]["in_the_same_wide_section"] for r in hidden), both),
            "hidden_and_no_rare_word_shared": share(sum(not r["notes"]["shares_a_rare_word"] for r in hidden), both),
            "hidden_from_both_sides": share(sum(not r["notes"]["found_from_the_other_side"] for r in hidden), both)},
        "sessions": [{k: l.get(k) for k in ("model", "seconds", "list_price_usd", "tokens", "turns", "answers_by_model")} for l in logs],
        "attempts_discarded": len(reading.get("discarded", [])),
    }, rows, gates


def score(study: dict, sources: dict, readings: dict) -> tuple[dict, dict[str, list[dict]]]:
    """(the content of outputs/score.json, {set: sorted places})."""
    arms, all_rows, gates = {}, {}, {}
    for name in study["arms"]:
        arms[name], all_rows[name], got = score_set(study, name, Source(sources[name]), readings.get(name, {}))
        gates |= {f"{name}_{g}_pass": ok for g, ok in got.items()}
    sessions = [s for a in arms.values() for s in a["sessions"]]
    metrics = {"sessions": len(sessions), "attempts_discarded": sum(a["attempts_discarded"] for a in arms.values()),
               "session_seconds_in_all": sum(s["seconds"] or 0 for s in sessions),
               "list_price_usd_in_all": round(sum(s["list_price_usd"] or 0 for s in sessions), 2)}
    for name, a in arms.items():
        ends = a["interval"]
        metrics |= {f"{name}_hidden": f"{a['kinds']['hidden']} of {a['n_items']}", f"{name}_interval": f"{ends[0]:.1%} to {ends[1]:.1%}" if ends else "none",
                    f"{name}_state": a["state"], f"{name}_readers_overlap": a["readers"]["overlap"]}
    return {"schema_version": study["schema_version"], "study_id": study["study_id"], "arms": arms, "gates": gates,
            "derived_metrics": metrics, "verdict": verdict([a["state"] for a in arms.values()])}, all_rows


def write_list(path: Path, sources: dict, rows: dict[str, list[dict]], readings: dict) -> None:
    """Every sorted place with both texts and the readers' reasons, for a check by hand."""
    out = []
    for name, some in rows.items():
        source = Source(sources[name])
        for r in some:
            why = [p["why"] for x in readings[name]["readers"] for p in x["answers"][r["id"]]
                   if source.exists(p["place"]) and (source.covers(p["place"], r["place"]) or source.covers(r["place"], p["place"])) and p.get("why")]
            text = source.at[r["place"]]["text"] if r["place"] in source.at and r["place"] not in source.sections else source.text(r["place"])
            out.append({"set": name, **r, "why": why, "paragraph_text": source.at[r["paragraph"]]["text"], "place_text": text})
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Score the study and write outputs/score.json.")
    p.add_argument("--study-dir", type=Path, required=True)
    p.add_argument("--list", type=Path, help="also write the sorted places with their texts to this file")
    a = p.parse_args()
    d = a.study_dir.resolve()
    load = lambda *x: json.loads(d.joinpath(*x).read_text(encoding="utf-8"))
    study, sources, readings = load("study.json"), load("inputs", "source.json"), load("outputs", "raw_readings.json")
    result, rows = score(study, sources, readings)
    (d / "outputs" / "score.json").write_text(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    if a.list:
        write_list(a.list, sources, rows, readings)
