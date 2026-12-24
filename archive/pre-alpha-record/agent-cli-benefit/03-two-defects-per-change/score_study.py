#!/usr/bin/env python3
"""Grade study 03: one edit, two seeded defects. Exploratory: no pass or fail rule was set before the runs."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_scorer as ds  # noqa: E402


def every_defect(rows: list) -> dict:
    return {r["variant"]: all(d["found"] for d in r["defects"]) for r in rows if r["defects"]}


def summary(rows: list) -> dict:
    found, edits = ds.found_table(rows, ds.CHECKABLE), every_defect(rows)
    nested = [d["found"] for r in rows for d in r["defects"] if d.get("through_nesting")]
    harmless = [r for r in rows if r["type"] == "harmless-edit"]
    return {"n_items": len(rows), "primary_score": ds.share(sum(found.values()), len(found)),
            "defects_found": sum(found.values()), "defects_n": len(found),
            "edits_with_every_defect_found": sum(edits.values()), "edits_n": len(edits),
            "nested_cycles_found": sum(nested), "nested_cycles_n": len(nested),
            "harmless_edit_with_structural_false_report": sum(r["false_structural_entries"] > 0 for r in harmless),
            "harmless_edit_n": len(harmless),
            "false_entries_on_defective": sum(r["false_entries"] for r in rows if r["defects"]),
            "mean_recorded_cost_usd": ds.mean_cost(rows)}


def grade(study: Path, spec: dict) -> dict:
    rows, derived = ds.score_arms(study, "change"), {}
    for model in ("sonnet", "haiku"):
        files, cli = rows[f"{model}_files_only"], rows[f"{model}_cli"]
        for label, table in (("defects", lambda r: ds.found_table(r, ds.CHECKABLE)), ("edits", every_defect)):
            c = ds.compare(table(files), table(cli))
            derived[f"{model}_{label}_margin_cli_over_files"] = c["margin"]
            derived[f"{model}_{label}_mcnemar_p"] = c["mcnemar_p"]
    return {"arms": {a: summary(r) for a, r in rows.items()}, "verdict": "INCONCLUSIVE", "derived_metrics": derived}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--study-dir", required=True, type=Path)
    study = ap.parse_args().study_dir
    spec = ds.load(study / "study.json")
    out = {"schema_version": "0.1", "study_id": spec["study_id"], **grade(study, spec)}
    (study / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
