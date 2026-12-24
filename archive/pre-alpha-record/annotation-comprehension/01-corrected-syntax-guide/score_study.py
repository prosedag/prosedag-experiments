#!/usr/bin/env python3
"""Grade the guide study: sessions that call a nested node disconnected. Exploratory: no pass or fail rule was set before the runs."""
import argparse
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_scorer as ds  # noqa: E402


def fisher_two_sided(k1: int, n1: int, k2: int, n2: int) -> float:
    """Fisher's exact test on k1 of n1 against k2 of n2."""
    k = k1 + k2
    prob = {x: math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n1 + n2, k) for x in range(max(0, k - n2), min(n1, k) + 1)}
    return min(1.0, sum(p for p in prob.values() if p <= prob[k1] * (1 + 1e-7)))


def grade(study: Path, spec: dict) -> dict:
    """Every document is clean, so an entry that calls one of these nodes disconnected is false.
    `children` are nodes that belong to the paragraph above their list; `parents` are those paragraphs."""
    nodes = ds.load(study / "inputs/nodes_after_a_paragraph.json")
    raw = ds.load(study / "outputs/raw_results.json")["arms"]
    scored, arms = ds.score_arms(study, "find"), {}
    for arm, rows in scored.items():
        child = either = 0
        for rec in ds.final_sessions(raw[arm]):
            if not ds.is_scored(rec["session"]):
                continue
            variant = rec["session"]["variant"]
            document, _, _ = variant.partition("/")
            key = ds.load(study / "inputs/answer_keys" / f"{variant}.json")
            names = ds.Names(ds.load(study / "inputs/node_names" / f"{document}.json"), key)
            called = {n for e in ds.read_entries(rec["report_text"], names, key) if e.cls == "disconnected_node" for n in e.nodes}
            child += bool(called & set(nodes[document]["children"]))
            either += bool(called & set(nodes[document]["children"] + nodes[document]["parents"]))
        arms[arm] = {"n_items": len(rows), "primary_score": ds.share(len(rows) - child, len(rows)),
                     "sessions_misreading_a_nested_node": child, "sessions_misreading_a_nested_node_or_its_parent": either,
                     "false_entries": sum(r["false_entries"] for r in rows), "mean_recorded_cost_usd": ds.mean_cost(rows)}
    derived = {}
    for model in ("sonnet", "haiku"):
        for a, b, label in (("old_guide", "new_guide", "new_guide_vs_old_guide"), ("new_guide", "new_guide_new_prompt", "new_prompt_vs_new_guide")):
            x, y = arms[f"{model}_{a}"], arms[f"{model}_{b}"]
            p = fisher_two_sided(x["sessions_misreading_a_nested_node"], x["n_items"], y["sessions_misreading_a_nested_node"], y["n_items"])
            derived[f"{model}_fisher_p_{label}"] = float(f"{p:.3g}")
    return {"arms": arms, "verdict": "INCONCLUSIVE", "derived_metrics": derived}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--study-dir", required=True, type=Path)
    study = ap.parse_args().study_dir
    spec = ds.load(study / "study.json")
    out = {"schema_version": "0.1", "study_id": spec["study_id"], **grade(study, spec)}
    (study / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
