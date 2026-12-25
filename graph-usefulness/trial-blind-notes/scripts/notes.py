#!/usr/bin/env python3
"""Does an agent write down what later breaks? A trial of three sessions. Standard library only. Settings are in PLAN.

  notes.py check   --work W --clones G --key K --claude C                    no model: cases against git, key, sandbox
  notes.py run     --work W --clones G --key K --claude C --token-file F [--limit N] [--again]
  notes.py collect --work W --clones G --key K                               -> outputs/notes.json

W is a folder outside the repository. G holds git clones of the specifications, as G/eth and G/otel. K holds cases.json and KEY.md,
which stay out of git until the sessions are over. PLAN has their hashes. The sandbox and the log are those of studies 01 to 03.
run      Needs this folder committed. No new session starts after one that does not count. `--again` gives such a session its
         second and last attempt.
collect  Lists every note with the lines that it means. It gives no grade: people read the notes, by the words in KEY.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import string
import subprocess
import sys
import tempfile
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT, TWO = TRIAL.parents[1], TRIAL.parent / "02-right-links"     # study 02 is finished: its files do not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(TWO / "scripts"))
from pilot import RUN, attempts, cost  # noqa: E402
from trial import git, locate, version  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.prepare import complete  # noqa: E402
from working import calls, share_read  # noqa: E402

PLAN = {"model": "claude-sonnet-5-6", "effort": "high", "tools": "Bash,Read,Write", "timeout": 3600, "client_version": "2.1.355",
        "max_notes": 30, "max_attempts": 2,
        "sha256": {"cases.json": "88f147f9059ff2a3580f9172341f0302dbe1ffc7a8338a4f8edd7169ff0b42e5",
                   "KEY.md": "9d65061fe3e9dfc970102f1276547e45d67dab0c2bc51986d3ed2d9937d370a8"}}


def load_cases(key: Path) -> list[dict]:
    """The cases, if both files of the key are still those that the plan was made with."""
    for name, want in PLAN["sha256"].items():
        if hashlib.sha256((key / name).read_bytes()).hexdigest() != want:
            sys.exit(f"{name} is not the file whose hash is in PLAN")
    return json.loads((key / "cases.json").read_text(encoding="utf-8"))


def documents(clones: Path, x: dict) -> dict[str, str]:
    """What the agent sees: the Markdown files right before the change."""
    return version(clones / x["repo"], x["cause"] + "^", x["folder"])


def make_folder(clones: Path, x: dict, to: Path) -> None:
    for name, text in documents(clones, x).items():
        f = to / "docs" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    task = string.Template((TRIAL / "task.md").read_text(encoding="utf-8")).substitute(FILE=x["file"])
    (to / "task.md").write_text(task, encoding="utf-8")


def read_notes(d: Path) -> list[dict] | None:
    """The notes of an answer sheet, or None if it does not have the form that the request asks for."""
    try:
        x = json.loads((d / "answers.json").read_text(encoding="utf-8"))["notes"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    good = isinstance(x, list) and all(isinstance(y, dict) and isinstance(y.get("relies_on"), str) and isinstance(y.get("ensured_by"), dict | None) for y in x)
    return x if good else None


def why_not(d: Path) -> list[str]:
    """Why an attempt does not count. Empty if it does."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    why = log_problems(log, PLAN["model"])
    if log and not why and read_notes(d / "task") is None:
        why = ["no notes in the form that the request asks for"]
    return why


def later_words(x: dict) -> list[str]:
    """Words that only a session has on its screen that fetched the change, the repair or the pages of this repository."""
    return [x["cause"], x["repair"], *x["pulls"], x["after"], "prosedag-experiments"]


def located(docs: dict[str, str], x: dict, notes: list[dict]) -> list[dict]:
    """The notes with the lines that they mean. Notes after the 30th do not count, so they are marked."""
    out = []
    for n, y in enumerate(notes, 1):
        _, lines, there = locate(docs, y | {"file": x["file"]})
        row = {"n": n, "note": y, "lines": sorted(lines), "quote_is_there": there, "over_the_limit": n > PLAN["max_notes"],
               "near_the_place_of_the_key": any(a <= k <= b for a, b in x["lines"] for k in lines)}
        if e := y.get("ensured_by"):
            file, at, there = locate(docs, e)
            row["ensured_by"] = {"file": file, "lines": sorted(at), "quote_is_there": there}
        out.append(row)
    return out


def step_collect(a) -> list[dict]:
    out = []
    for x in load_cases(a.key):
        docs = documents(a.clones, x)
        for d in attempts(a.work / "main" / x["id"]):
            row = {"case": x["id"], "attempt": d.name}
            if why := why_not(d):
                out.append(row | {"does_not_count": why})
                continue
            log, text = log_record(d / "out"), (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
            outputs = [c["output"] for c in calls(text)]
            out.append(row | {
                "notes": located(docs, x, read_notes(d / "task")), "look_at_the_log_for": [w for w in later_words(x) if any(w in o for o in outputs)],
                "share_of_the_file_read": round(share_read(docs[x["file"]], outputs), 2),
                "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"]})
    to = TRIAL / "outputs/notes.json"
    to.parent.mkdir(exist_ok=True)
    to.write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(len(out), "attempts written to", to.relative_to(ROOT))
    return out


def session(a, x: dict, f: Path, extra: list) -> int:
    d = f / f"attempt_{len(attempts(f)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.clones, x, new / "task")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(TRIAL.parent)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the trial first, so that the history shows what the sessions ran with:\n" + out)
    todo = []
    for x in load_cases(a.key):
        done = attempts(f := a.work / "main" / x["id"])
        if not done or (a.again and len(done) < PLAN["max_attempts"] and why_not(done[-1])):
            todo.append((x, f))
    todo = todo[:a.limit]
    print(len(todo), "sessions to run", flush=True)
    for x, f in todo:
        session(a, x, f, ["--token-file", a.token_file, "--prompt-file", TWO / "inputs/prompts/pilot_task.txt", "--model", PLAN["model"], "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := why_not(attempts(f)[-1]):
            sys.exit(f"{x['id']} does not count: {'; '.join(why)}. Find the cause first")
        print(x["id"], "is done", flush=True)


def step_check(a) -> None:
    cases = load_cases(a.key)
    a.work.mkdir(parents=True, exist_ok=True)
    for x in cases:
        repo = a.clones / x["repo"]
        git(repo, "merge-base", "--is-ancestor", x["cause"], x["repair"])
        docs = documents(a.clones, x)
        right_after, repaired = (version(repo, x[k], x["folder"])[x["file"]] for k in ("cause", "repair"))
        lines = docs[x["file"]].split("\n")
        n = next((n for s, e in x["lines"] for n in range(s, e + 1) if x["text"] in lines[n - 1]), None)
        if n is None or x["text"] not in right_after or x["text"] in repaired and x["after"] not in repaired:
            sys.exit(f"{x['id']}: the rule is not at its lines, or the change removed it, or the repair did not touch it")
        if any(w in t for w in later_words(x) for t in docs.values()):
            sys.exit(f"{x['id']}: the documents hold words from after the change")
        if located(docs, x, [{"line": n, "quote": x["text"], "relies_on": "", "ensured_by": None}])[0]["lines"] != [n]:
            sys.exit(f"{x['id']}: the rule is not found in a note that names it")
        with tempfile.TemporaryDirectory(dir=a.work) as tmp:
            hidden = [TRIAL, ROOT, Path.home(), a.work, a.clones, a.key]
            tests = [f"[ ! -e {shlex.quote(str(h))} ]" for h in hidden] + [f"grep -qF {shlex.quote('docs/' + x['file'])} task.md", f"[ -s docs/{shlex.quote(x['file'])} ]", "[ ! -e .git ]"]
            tests += ["! grep -qF '$' task.md", "ls | sort | tr '\\n' ' ' | grep -qx 'docs task.md '", "echo ok > answers.json"]
            if session(a, x, Path(tmp) / x["id"], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                sys.exit(f"{x['id']}: the sandbox test failed")
        print(x["id"], "is fine:", len(docs), "files")
    print("every rule was there before the change and still after it, the repair touched it, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "clones", "key", "claude")), "run": (step_run, ("work", "clones", "key", "claude", "token_file")), "collect": (step_collect, ("work", "clones", "key"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "clones", "key", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--limit", type=int)
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
