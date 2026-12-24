#!/usr/bin/env python3
"""Grade study 01: one seeded defect. Only the Sonnet main run decides the verdict."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_scorer as ds  # noqa: E402


def summary(rows: list) -> dict:
    head, every = ds.found_table(rows, ds.CHECKABLE, "large"), ds.found_table(rows, ds.CHECKABLE)
    removed = ds.found_table(rows, (ds.REMOVED,))
    clean = [r for r in rows if r["type"] == "clean"]
    nested = [d["found"] for r in rows for d in r["defects"] if d.get("through_nesting")]
    return {"n_items": len(rows), "primary_score": ds.share(sum(head.values()), len(head)),
            "headline_found": sum(head.values()), "headline_n": len(head),
            "all_documents_found": sum(every.values()), "all_documents_n": len(every),
            "nested_cycles_found": sum(nested), "nested_cycles_n": len(nested),
            "removed_premise_found": sum(removed.values()), "removed_premise_n": len(removed),
            "clean_with_false_report": sum(r["entries"] > 0 for r in clean), "clean_n": len(clean),
            "false_entries_on_defective": sum(r["false_entries"] for r in rows if r["defects"]),
            "mean_recorded_cost_usd": ds.mean_cost(rows)}


def grade(study: Path, spec: dict) -> dict:
    rows, g, eps = ds.score_arms(study, "find"), spec["gates"], 1e-9
    arms = {a: summary(r) for a, r in rows.items()}

    def headline(baseline: str, treatment: str) -> dict:
        return ds.compare(*(ds.found_table(rows[a], ds.CHECKABLE, "large") for a in (baseline, treatment)))

    main, shell = headline("sonnet_files_only", "sonnet_cli"), headline("sonnet_shell", "sonnet_cli")
    haiku = headline("haiku_files_only", "haiku_cli")
    witness = [d["valid_witness"] for r in rows["sonnet_cli"] if r["size"] == "large"
               for d in r["defects"] if d["found"] and d["defect"] in ds.CHECKABLE]
    files, cli = arms["sonnet_files_only"], arms["sonnet_cli"]
    gates = {
        "min_recall_margin_pass": main["margin"] >= g["min_recall_margin"] - eps and main["mcnemar_p"] < g["max_mcnemar_p"],
        "max_clean_false_report_excess_pass": cli["clean_with_false_report"] / cli["clean_n"]
        <= files["clean_with_false_report"] / files["clean_n"] + g["max_clean_false_report_excess"] + eps,
        "min_valid_witness_rate_pass": sum(witness) / len(witness) >= g["min_valid_witness_rate"] - eps,
        "max_removed_premise_deficit_pass": cli["removed_premise_found"] / cli["removed_premise_n"]
        >= files["removed_premise_found"] / files["removed_premise_n"] - g["max_removed_premise_deficit"] - eps}
    verdict = "PASS" if all(gates.values()) else ("PARTIAL" if gates["min_recall_margin_pass"] else "FALSIFIED")
    return {"arms": arms, "gates": gates, "verdict": verdict, "derived_metrics": {
        "sonnet_recall_margin_cli_over_files": main["margin"], "sonnet_mcnemar_p": main["mcnemar_p"], "sonnet_pairs": main["pairs"],
        "sonnet_cli_valid_witness_rate": ds.share(sum(witness), len(witness)),
        "sonnet_recall_margin_cli_over_shell": shell["margin"],
        "haiku_recall_margin_cli_over_files": haiku["margin"], "haiku_mcnemar_p": haiku["mcnemar_p"]}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--study-dir", required=True, type=Path)
    study = ap.parse_args().study_dir
    spec = ds.load(study / "study.json")
    out = {"schema_version": "0.1", "study_id": spec["study_id"], **grade(study, spec)}
    (study / "outputs/score.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
