#!/usr/bin/env python3
"""What do the models remember of the change? One session for each model, without documents. Standard library only.

  memory.py run --work W --claude C --token-file F      runs the sessions that are missing, side by side
  memory.py score --work W                              counts, without the names of the sections

W is a folder outside the repository. The only tool is Write, so a session cannot look anything up. The key is in held_back/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT = TRIAL.parents[1]
ONE = TRIAL.parent / "01-room-for-links/scripts"        # finished: it does not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(ONE))
from rules.readlog import log_problems, log_record  # noqa: E402

MODELS, ENOUGH = ("claude-haiku-5-5", "claude-sonnet-5-6"), 6
KEY_SHA256 = "0d7ea4e2721a6e65651f419f4462cea06cb9552a3dfac4b3a97dc77afa52e681"


def number(text: str) -> str:
    """The number of a section, without the paragraph: "§ 99.1(a)" gives "99.1"."""
    m = re.search(r"\d+\.\d+", str(text))
    return m.group() if m else str(text)


def count(sections: list[dict], key: set[str]) -> dict:
    """How many sections of the key an answer names. A section that is named twice counts once, as remembered if one entry says so."""
    said: dict[str, str] = {}
    for x in sections:
        n = number(x["section"])
        said[n] = "remember" if "remember" in (x.get("how"), said.get(n)) else "infer"
    right = [n for n in said if n in key]
    return {"right": len(right), "right_remembered": sum(said[n] == "remember" for n in right), "of": len(key), "others": len(said) - len(right), "main_sessions": len(right) < ENOUGH}


def run(a) -> None:
    def one(model: str) -> None:
        d = a.work / "memory" / model
        if (d / "out/session.json").is_file():
            return
        (d / "task").mkdir(parents=True, exist_ok=True)
        subprocess.run([str(x) for x in (sys.executable, ONE / "sessions/run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--prompt-file", TRIAL / "memory_check.md",
                                         "--timeout", 600, "--token-file", a.token_file, "--model", model, "--effort", "high", "--tools", "Write")])
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, MODELS))


def score(a) -> None:
    raw = (TRIAL / "held_back/key.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != KEY_SHA256:
        sys.exit("held_back/key.json is not the file whose hash is here")
    key = {p["section"] for p in json.loads(raw)["places"]}
    for model in MODELS:
        d = a.work / "memory" / model
        log = log_record(d / "out")
        try:
            sections = json.loads((d / "task/answers.json").read_text(encoding="utf-8"))["sections"]
        except (OSError, ValueError, KeyError):
            sections = None
        why = log_problems(log, model) + ([] if set(log["tool_calls"]) <= {"Write"} else ["another tool was used"]) + ([] if sections is not None else ["no answer in the right form"])
        print(model, {"does_not_count": why} if why else count(sections, key), log["list_price_usd"], "dollars")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("run", "score"))
    for n in ("work", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    x = p.parse_args()
    if not x.work or (x.step == "run" and not (x.claude and x.token_file)):
        p.error("an argument is missing")
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    {"run": run, "score": score}[x.step](x)
