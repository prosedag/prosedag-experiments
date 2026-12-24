#!/usr/bin/env python3
"""Join the judge's answers to outputs/raw_judgements.json. Standard library only.

  --secret   from judge_sheet.py: which arm, session and link stands behind each item
  --answers  the judge's files: {"L001": {"answer": "yes", "reason": "..."}, ...}, one for each batch
  --judges   from run_study.py: which model answered each batch, with tokens and time

Every item needs exactly one answer, yes, no or unclear. Anything else stops the script with a list
of the items, and nothing is written. Answers are copied, never counted or changed. Counting is the
scorer's work.
"""
import argparse
import json
import sys
from pathlib import Path

ANSWERS = ("yes", "no", "unclear")


def merge(secret: list[dict], answers: list[dict]) -> dict:
    """{"links": [...], "planted": [...]}. Raises ValueError with all items that lack a proper answer."""
    judge, wrong = {}, []
    for batch in answers:
        wrong += [f"{i}: answered in two batches" for i in batch if i in judge]
        judge |= batch
    ids = {x["id"] for x in secret}
    wrong += [f"{i}: not on the sheet" for i in sorted(set(judge) - ids)]
    out: dict = {"links": [], "planted": []}
    for x in secret:
        a = judge.get(x["id"])
        a = a if isinstance(a, dict) else {}
        if a.get("answer") not in ANSWERS:
            wrong.append(f"{x['id']}: judge's answer is {a.get('answer')!r}")
        r = {k: x[k] for k in ("id", "arm", "session", "link")}
        r |= {"judge": a.get("answer"), "reason": a.get("reason", "")}
        if x["planted"]:
            r["kind"] = x["planted"]
        out["planted" if x["planted"] else "links"].append(r)
    if wrong:
        raise ValueError("\n".join(wrong))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Write outputs/raw_judgements.json.")
    p.add_argument("--secret", type=Path, required=True)
    p.add_argument("--answers", type=Path, nargs="+", required=True)
    p.add_argument("--judges", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    load = lambda f: json.loads(f.read_text(encoding="utf-8"))
    try:
        got = merge(load(a.secret), [load(f) for f in a.answers])
    except ValueError as e:
        sys.exit(f"nothing written:\n{e}")
    got |= load(a.judges)
    a.out.write_text(json.dumps(got, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(len(got["links"]), "links and", len(got["planted"]), "planted ones ->", a.out)
