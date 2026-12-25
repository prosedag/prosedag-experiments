#!/usr/bin/env python3
"""Does a plain agent find what a script cannot reach? A trial of five sessions. Standard library only. Settings are in PLAN.

  find.py check   --work W --clones G --key K --claude C                    no model: cases against git, key, sandbox
  find.py run     --work W --clones G --key K --claude C --token-file F [--limit N] [--again]
  find.py collect --work W --clones G --key K --token-file F                -> outputs/answers.json and outputs/main/

W is a folder outside the repository. G holds git clones: eth, otel, runtime-spec and cloudevents. K holds cases.json and KEY.md,
which stay out of git until the sessions are over. PLAN has their hashes. The task folder, the request and the matching of answers
are those of study 03, and the sandbox is that of study 01.
run      Needs this folder committed. No new session starts after one that does not count. `--again` gives such a session its
         second and last attempt.
collect  Lists every answer with the lines that it means, and copies the logs without the lines on subscription use. It gives no
         grade: people read the answers, by the words in KEY.md. It needs the login only to check that no log holds it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT, TWO, THREE = TRIAL.parents[1], TRIAL.parent / "02-right-links", TRIAL.parent / "03-missed-effects"     # finished: they do not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(THREE / "scripts"))
from effects import RUN, WHOLE, at_place, attempt, attempts, calls, complete, cost, git, make_folder, read_answer, share_read, the_change, version  # noqa: E402
from sessions.publish import publish_log  # noqa: E402

PLAN = {"model": "claude-sonnet-5-6", "effort": "high", "tools": "Bash,Read,Write", "timeout": 1800, "client_version": "2.1.355", "max_attempts": 2,
        "sha256": {"cases.json": "33f535c456a4d7e3d343366f521dd180334233411ac006890fcb47aecefdbd83",
                   "KEY.md": "1830f12c32fbcadd38c34ddb72e028add10c97c402ecf02fa2956df0aa9fff58"}}


def load_cases(key: Path) -> list[dict]:
    """The cases, if both files of the key are still those that the plan was made with."""
    for name, want in PLAN["sha256"].items():
        if hashlib.sha256((key / name).read_bytes()).hexdigest() != want:
            sys.exit(f"{name} is not the file whose hash is in PLAN")
    return json.loads((key / "cases.json").read_text(encoding="utf-8"))


def later_words(x: dict) -> list[str]:
    """Words that only a session has on its screen that fetched the repair, later text or the pages of this repository."""
    return [x["cause"], x["repair"], *x["pulls"], x["after"], "prosedag-experiments"]


def answers(docs: dict[str, str], x: dict, given: list[dict]) -> list[dict]:
    """Each answer with the place that it means, and whether the key has this place."""
    out = []
    for y in given:
        hit, file, lines, there = at_place(docs, x, y)
        out.append({"answer": y, "file": file, "lines": lines, "quote_is_there": there, "at_a_place_of_the_key": hit})
    return out


def step_collect(a) -> list[dict]:
    out, token = [], a.token_file.read_text(encoding="utf-8").strip()
    for x in load_cases(a.key):
        docs = version(a.clones / x["repo"], x["cause"], x["folder"])
        for d in attempts(a.work / "main" / x["id"]):
            (log, why), row, to = attempt(d, PLAN["model"]), {"case": x["id"], "attempt": d.name}, TRIAL / "outputs/main" / x["id"] / d.name
            if (d / "out/log.jsonl").is_file():
                publish_log(d / "out/log.jsonl", to / "log.jsonl", token)
            if why:
                out.append(row | {"does_not_count": why})
                continue
            text = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
            shown = [c["output"] for c in calls(text)]
            out.append(row | {
                "answers": answers(docs, x, read_answer(d / "task") or []), "had_the_rule_on_screen": any(x["text"] in o for o in shown),
                "look_at_the_log_for": [w for w in later_words(x) if any(w in o for o in shown)],
                "files": len(docs), "files_read_whole": sum(bool(t.strip()) and share_read(t, shown) >= WHOLE for t in docs.values()),
                "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"]})
    to = TRIAL / "outputs/answers.json"
    to.parent.mkdir(exist_ok=True)
    to.write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(len(out), "attempts written to", to.relative_to(ROOT))
    return out


def session(a, x: dict, f: Path, extra: list) -> int:
    d = f / f"attempt_{len(attempts(f)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.clones / x["repo"], x["folder"], x, new / "task")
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
        if not done or (a.again and len(done) < PLAN["max_attempts"] and attempt(done[-1], PLAN["model"])[1]):
            todo.append((x, f))
    todo = todo[:a.limit]
    print(len(todo), "sessions to run", flush=True)
    for x, f in todo:
        session(a, x, f, ["--token-file", a.token_file, "--prompt-file", TWO / "inputs/prompts/pilot_task.txt", "--model", PLAN["model"], "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := attempt(attempts(f)[-1], PLAN["model"])[1]:
            sys.exit(f"{x['id']} does not count: {'; '.join(why)}. Find the cause first")
        print(x["id"], "is done", flush=True)


def step_check(a) -> None:
    a.work.mkdir(parents=True, exist_ok=True)
    for x in load_cases(a.key):
        repo, stop = a.clones / x["repo"], lambda why: sys.exit(f"{x['id']}: {why}")
        git(repo, "merge-base", "--is-ancestor", x["cause"], x["repair"])
        before, docs, repaired = (version(repo, c, x["folder"]) for c in (x["cause"] + "^", x["cause"], x["repair"]))
        diff, first = the_change(repo, x["folder"], x), x["places"][0]
        lines = docs[first["file"]].split("\n")
        n = next((n for s, e in first["lines"] for n in range(s, e + 1) if x["text"] in lines[n - 1]), None)
        if n is None or x["text"] not in before[first["file"]]:
            stop("the rule is not at its lines, or was not there before the change")
        if any(f"/{p['file']}\n" in diff for p in x["places"]):
            stop("the change touched a file of the key")
        if not any(x["after"] in t for t in repaired.values()) or any(x["after"] in t for t in docs.values()):
            stop("the words of the repair are not in the repaired text, or are there too early")
        if seen := [w for w in later_words(x) if w in diff or any(w in t for t in docs.values())]:
            stop(f"the task holds words from after the change: {seen}")
        if not diff.strip() or not answers(docs, x, [{"file": "docs/" + first["file"], "line": n, "quote": x["text"]}])[0]["at_a_place_of_the_key"]:
            stop("the diff is empty, or the rule is not found in an answer that names it")
        with tempfile.TemporaryDirectory(dir=a.work) as tmp:
            hidden = [TRIAL, ROOT, Path.home(), a.work, a.clones, a.key]
            tests = [f"[ ! -e {shlex.quote(str(h))} ]" for h in hidden] + ["[ -s change.diff ]", "[ -s task.md ]", "[ ! -e .git ]", "! grep -qE '^(index|diff|commit) ' change.diff"]
            tests += [f"[ -s docs/{shlex.quote(p['file'])} ]" for p in x["places"]] + ["ls | sort | tr '\\n' ' ' | grep -qx 'change.diff docs task.md '", "echo ok > answers.json"]
            if session(a, x, Path(tmp) / x["id"], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                stop("the sandbox test failed")
        print(f"{x['id']} is fine: {len(docs)} files, {sum(len(t.encode()) for t in docs.values()) // 1000} KB, {sum(l[:1] in '+-' and l[:3] not in ('+++', '---') for l in diff.split(chr(10)) if l)} changed lines", flush=True)
    print("every rule was there before the change, the change did not touch its file, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "clones", "key", "claude")), "run": (step_run, ("work", "clones", "key", "claude", "token_file")), "collect": (step_collect, ("work", "clones", "key", "token_file"))}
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
