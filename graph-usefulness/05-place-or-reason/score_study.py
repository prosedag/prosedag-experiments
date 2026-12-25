#!/usr/bin/env python3
"""Give the verdict. Standard library only. Reads study.json, inputs/key_of_study_03.json and outputs/raw_results.json, and
writes outputs/score.json.

A session is right only if the reader graded it "right": the place and the reason. An arm helps if at least `min_right_to_help`
of its sessions are right, and does not help if at most `max_right_to_not_help` are. Verdict, in this order:
  INCONCLUSIVE  (not complete)              a session is not there
  PARTIAL       (the place is enough)       places_only helps
  PASS          (the reason helps)          places_only does not help, and places_with_reasons does
  FALSIFIED     (neither helps)             neither helps
  INCONCLUSIVE  (undecided)                 anything else
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

GRADES = ("right", "place only", "missed")
PLACES, REASONS = "places_only", "places_with_reasons"


def check(records: list[dict], models: list[str], runs: int) -> None:
    """Stop if the records do not fit the plan or contradict themselves."""
    ids = [r["id"] for r in records]
    allowed = {f"{m}/{n}" for m in models for n in range(1, runs + 1)}
    if len(ids) != len(set(ids)) or not set(ids) <= allowed or any(r["id"] != f"{r['model']}/{r['run']}" for r in records):
        raise ValueError(f"sessions that the plan does not know, or twice: {sorted(ids)}")
    for r in records:
        if r["grade"] not in GRADES:
            raise ValueError(f"{r['id']}: unknown grade {r['grade']}")
        if not r["answers"] and r["grade"] != "missed":
            raise ValueError(f"{r['id']}: a sheet without an answer cannot be {r['grade']}")


def at_rule(y: dict, places: list[dict]) -> bool:
    """Whether an answer points to the overlooked rule. An aid, and no grade itself."""
    return any(p["file"] == y["file_found"] and any(a <= n <= b for a, b in p["lines"] for n in y["lines_found"]) for p in places)


def verdict(right: dict[str, int], complete: bool, gates: dict) -> tuple[str, str]:
    helps = {a: n >= gates["min_right_to_help"] for a, n in right.items()}
    not_ = {a: n <= gates["max_right_to_not_help"] for a, n in right.items()}
    if not complete:
        return "INCONCLUSIVE", "not complete"
    if helps[PLACES]:
        return "PARTIAL", "the place is enough"
    if not_[PLACES] and helps[REASONS]:
        return "PASS", "the reason helps"
    if not_[PLACES] and not_[REASONS]:
        return "FALSIFIED", "neither helps"
    return "INCONCLUSIVE", "undecided"


def score(study: dict, places: list[dict], raw: dict) -> dict:
    models, runs, gates = study["sessions"]["models"], study["sessions"]["runs"], study["gates"]
    if set(study["arms"]) != {PLACES, REASONS} or set(raw["arms"]) != {PLACES, REASONS}:
        raise ValueError("the arms are not the two of the plan")
    arms, right, derived = {}, {}, {}
    for arm in study["arms"]:
        rs = raw["arms"][arm]
        check(rs, models, runs)
        right[arm] = sum(r["grade"] == "right" for r in rs)
        arms[arm] = {"n_items": len(rs), "primary_score": round(right[arm] / len(rs), 4) if rs else 0.0, "right": right[arm],
                     "place_only": sum(r["grade"] == "place only" for r in rs), "missed": sum(r["grade"] == "missed" for r in rs),
                     "had_the_place_on_screen": sum(r["had_the_place_on_screen"] for r in rs),
                     "sessions_that_name_the_overlooked_rule": sum(any(at_rule(y, places) for y in r["answers"]) for r in rs),
                     "answers_in_all": sum(len(r["answers"]) for r in rs),
                     "answers_at_another_place_of_the_list": sum(y["on_the_list"] is not None and not at_rule(y, places) for r in rs for y in r["answers"])}
        for m in models:
            derived[f"{arm}_{m}_right"] = sum(r["grade"] == "right" for r in rs if r["model"] == m)
    complete = all(len(raw["arms"][a]) == len(models) * runs for a in study["arms"])
    v, why = verdict(right, complete, gates)
    all_ = [r for a in study["arms"] for r in raw["arms"][a]]
    derived |= {"result": why, "sessions": len(all_), "attempts_that_do_not_count": len(raw["attempts_that_do_not_count"]),
                "list_price_usd_in_all": round(sum(r["usd"] or 0 for r in all_), 2), "sessions_without_a_price": sum(r["usd"] is None for r in all_)}
    return {"schema_version": study["schema_version"], "study_id": study["study_id"], "arms": arms, "derived_metrics": derived,
            "gates": {"every_session_counts_pass": complete, "places_only_helps_pass": right[PLACES] >= gates["min_right_to_help"],
                      "places_with_reasons_helps_pass": right[REASONS] >= gates["min_right_to_help"]}, "verdict": v}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--study-dir", required=True, type=Path)
    d = p.parse_args().study_dir.resolve()
    load = lambda name: json.loads((d / name).read_text(encoding="utf-8"))
    places = next(t["places"] for t in load("inputs/key_of_study_03.json")["tasks"] if t["id"] == "t1")
    out = score(load("study.json"), places, load("outputs/raw_results.json"))
    (d / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
