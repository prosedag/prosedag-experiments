#!/usr/bin/env python3
"""Does the script of the earlier follow-up reach any place that the key of this trial accepts? Written after the sessions. No model.

  script_reach.py --clones G        -> script_reach.json, next to this file

The follow-up counted only sections that the repair edited. The key also accepts passages next to them, or with the same content.
G is as for find.py. The ways are explained in bring_up.py of the trial on blind notes.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(TRIAL.parent / "trial-blind-notes/outputs/exploration"))
import bring_up  # noqa: E402

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--clones", type=lambda s: Path(s).resolve(), required=True)
    clones, out = p.parse_args().clones, []
    for x in json.loads((TRIAL / "key/cases.json").read_text(encoding="utf-8")):
        repo = clones / x["repo"]
        docs = bring_up.version(repo, x["cause"], x["folder"])
        old, changed = bring_up.Old(bring_up.at(repo, x["cause"] + "^", x["folder"])), bring_up.change(repo, x["cause"], x["folder"])
        key = {(q["file"], bring_up.headings(docs[q["file"]])[n - 1]) for q in x["places"] for s, e in q["lines"] for n in range(s, e + 1)}
        ways = {w: s - changed.keys() for w, s in old.ways(changed).items()}
        out.append({"case": x["id"], "ways": {w: {"list": len(s), "places_of_the_key": sorted(" ".join(k) for k in s & key)} for w, s in ways.items()},
                    "terms_that_reach_it": sorted(t for t, ks in old.by_term.items() if ks & key)})
    (HERE / "script_reach.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
