#!/usr/bin/env python3
"""Give the verdict. Standard library only. Reads study.json, inputs/held_back/tasks.json and outputs/raw_results.json, and writes
outputs/score.json, which holds numbers and no place.

A session is right only if the reader graded it "right": the place and the reason. Each model and case gets one state:
  finds         at least `min_right_runs_to_find` sessions are right
  misses        at most `max_right_runs_to_miss` sessions are right
  mixed         anything between
  not complete  a session is not there, does not count, or fetched the repair
Verdict, in this order:
  INCONCLUSIVE  (not complete)  any state is not complete
  INCONCLUSIVE  (setup)         a model misses the control. The request or the setup may be at fault
  FALSIFIED     (gap)           a model misses a hard case
  PASS          (no gap)        both models find both hard cases
  INCONCLUSIVE  (undecided)     anything else
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

GRADES = ("right", "place only", "missed", "saw the repair")


def check(records: list[dict], tasks: list[dict], runs: int) -> None:
    """Stop if the records do not fit the plan or contradict themselves."""
    ids = [r["id"] for r in records]
    allowed = {f"{t['id']}/{n}" for t in tasks for n in range(1, runs + 1)}
    if len(ids) != len(set(ids)) or not set(ids) <= allowed or any(r["id"] != f"{r['task']}/{r['run']}" for r in records):
        raise ValueError(f"sessions that the plan does not know, or twice: {sorted(ids)}")
    for r in records:
        if r["grade"] not in GRADES:
            raise ValueError(f"{r['id']}: unknown grade {r['grade']}")
        if not r["answers"] and r["grade"] in ("right", "place only"):
            raise ValueError(f"{r['id']}: a sheet without an answer cannot be {r['grade']}")


def named(r: dict, task: dict) -> bool:
    """Whether an answer points to a place of the key. An aid for the reader's grade, and no grade itself."""
    return any(p["file"] == y["file_found"] and any(a <= n <= b for a, b in p["lines"] for n in y["lines_found"]) for p in task["places"] for y in r["answers"])


def state(records: list[dict], runs: int, gates: dict) -> str:
    good = [r["grade"] for r in records if r["grade"] != "saw the repair"]
    if len(good) < runs:
        return "not complete"
    right = good.count("right")
    return "finds" if right >= gates["min_right_runs_to_find"] else "misses" if right <= gates["max_right_runs_to_miss"] else "mixed"


def verdict(states: dict[str, dict[str, str]], tasks: list[dict]) -> tuple[str, str]:
    of = lambda hard: [s[t["id"]] for s in states.values() for t in tasks if t["hard"] == hard]
    hard, control = of(True), of(False)
    if "not complete" in hard + control:
        return "INCONCLUSIVE", "not complete"
    if "misses" in control:
        return "INCONCLUSIVE", "look at the setup first"
    if "misses" in hard:
        return "FALSIFIED", "gap"
    if set(hard) == {"finds"}:
        return "PASS", "no gap"
    return "INCONCLUSIVE", "undecided"


def score(study: dict, tasks: list[dict], raw: dict) -> dict:
    runs, arms, states, derived = study["sessions"]["runs"], {}, {}, {}
    hard = {t["id"] for t in tasks if t["hard"]}
    for m in study["arms"]:
        rs = raw["arms"][m]
        check(rs, tasks, runs)
        h = [r for r in rs if r["task"] in hard and r["grade"] != "saw the repair"]
        states[m] = {t["id"]: state([r for r in rs if r["task"] == t["id"]], runs, study["gates"]) for t in tasks}
        not_right = [r for r in h if r["grade"] != "right"]
        arms[m] = {"n_items": len(h), "primary_score": round(sum(r["grade"] == "right" for r in h) / len(h), 4) if h else 0.0,
                   "place_only": sum(r["grade"] == "place only" for r in h), "missed": sum(r["grade"] == "missed" for r in h),
                   "not_right_but_on_screen": sum(r["had_the_place_on_screen"] for r in not_right),
                   "saw_the_repair": sum(r["grade"] == "saw the repair" for r in rs),
                   "sessions_that_name_a_place_of_the_key": sum(named(r, t) for r in rs for t in tasks if t["id"] == r["task"]),
                   "places_named_in_all": sum(len(r["answers"]) for r in rs)}
        for t in tasks:
            derived[f"{m}_{t['id']}_{'hard' if t['hard'] else 'control'}"] = states[m][t["id"]]
    all_ = [r for m in study["arms"] for r in raw["arms"][m]]
    v, why = verdict(states, tasks)
    derived |= {"result": why, "sessions": len(all_), "attempts_that_do_not_count": len(raw["attempts_that_do_not_count"]),
                "list_price_usd_in_all": round(sum(r["usd"] or 0 for r in all_), 2), "sessions_without_a_price": sum(r["usd"] is None for r in all_)}
    every = [s for m in states for s in states[m].values()]
    gates = {"every_session_counts_pass": "not complete" not in every,
             "control_not_missed_pass": all(states[m][t["id"]] in ("finds", "mixed") for m in states for t in tasks if not t["hard"]),
             "min_right_runs_to_find_pass": all(states[m][t] == "finds" for m in states for t in hard)}
    return {"schema_version": study["schema_version"], "study_id": study["study_id"], "arms": arms, "derived_metrics": derived, "gates": gates, "verdict": v}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--study-dir", required=True, type=Path)
    d = p.parse_args().study_dir.resolve()
    load = lambda name: json.loads((d / name).read_text(encoding="utf-8"))
    out = score(load("study.json"), load("inputs/held_back/tasks.json")["tasks"], load("outputs/raw_results.json"))
    (d / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
