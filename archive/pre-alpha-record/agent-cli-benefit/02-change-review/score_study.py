#!/usr/bin/env python3
"""Grade study 02: one edit, one seeded defect. Exploratory: no pass or fail rule was set before the run."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_scorer as ds  # noqa: E402


def summary(rows: list) -> dict:
    head, removed = ds.found_table(rows, ds.CHECKABLE), ds.found_table(rows, (ds.REMOVED,))
    harmless = [r for r in rows if r["type"] == "harmless-edit"]
    return {"n_items": len(rows), "primary_score": ds.share(sum(head.values()), len(head)),
            "headline_found": sum(head.values()), "headline_n": len(head),
            "removed_premise_found": sum(removed.values()), "removed_premise_n": len(removed),
            "harmless_edit_with_structural_false_report": sum(r["false_structural_entries"] > 0 for r in harmless),
            "harmless_edit_n": len(harmless),
            "false_entries_on_defective": sum(r["false_entries"] for r in rows if r["defects"]),
            "mean_recorded_cost_usd": ds.mean_cost(rows)}


def grade(study: Path, spec: dict) -> dict:
    rows = ds.score_arms(study, "change")
    c = ds.compare(*(ds.found_table(rows[a], ds.CHECKABLE) for a in ("sonnet_files_only", "sonnet_cli")))
    return {"arms": {a: summary(r) for a, r in rows.items()}, "verdict": "INCONCLUSIVE", "derived_metrics": {
        "recall_margin_cli_over_files": c["margin"], "mcnemar_p": c["mcnemar_p"], "pairs": c["pairs"],
        "found_by_cli_only": c["treatment_only"], "found_by_files_only": c["baseline_only"]}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--study-dir", required=True, type=Path)
    study = ap.parse_args().study_dir
    spec = ds.load(study / "study.json")
    out = {"schema_version": "0.1", "study_id": spec["study_id"], **grade(study, spec)}
    (study / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
