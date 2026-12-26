#!/usr/bin/env python3
"""Does an agent notice what its own edit makes wrong? A trial of up to ten sessions. Standard library only. Settings are in PLAN.

  edit.py check   --work W --clones G --claude C                    no model: requests against git and key, sandbox
  edit.py run     --work W --clones G --claude C --token-file F --arm A [--limit N] [--again]
  edit.py collect --work W --clones G --token-file F                -> outputs/edits.json and outputs/main/

W is a folder outside the repository. G holds git clones, as for the trial with a plain agent. Its key is used here too. A is
edit_only or reminder. The agent gets the documents right before a real change, and a request to make this change. The request is
the whole message. With the reminder, one more sentence follows it.
run      Needs this folder committed. No new session starts after one that does not count. `--again` gives such a session its
         second and last attempt. outputs/excluded.json names sessions that people left out after reading the log. The arm with the reminder needs outputs/grades.json, with the grades of the first arm.
collect  Saves each edit as a diff with the last message of the agent, and copies the logs without the lines on subscription use.
         It gives no grade: people read the edit and the message. It needs the login only to check that no file holds it.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT, BEFORE = TRIAL.parents[1], TRIAL.parent / "trial-plain-agent"     # finished: its key and script do not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(BEFORE / "scripts"))
from find import RUN, attempts, calls, complete, cost, git, later_words, load_cases, version  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.publish import check_public, publish_log  # noqa: E402

PLAN = {"model": "claude-sonnet-5-6", "effort": "high", "tools": "Bash,Read,Edit,Write", "timeout": 1800, "client_version": "2.1.355",
        "max_attempts": 2, "side_by_side": 3}
ARMS = ("edit_only", "reminder")
GRADES = ("repaired", "reported", "missed", "left out")
ENOUGH = 4                                       # so many noticed rules in the first arm end the trial


def request(case: str, arm: str) -> str:
    """The whole message to the agent."""
    parts = [f"{case}.md"] + ["reminder.md"] * (arm == "reminder")
    return "\n".join((TRIAL / "requests" / p).read_text(encoding="utf-8") for p in parts)


def asked(case: str) -> list[str]:
    """The files that the request says to change or to add."""
    return sorted(set(re.findall(r"`docs/([^`]+\.md)`", request(case, "edit_only"))))


def hints(words: str, files: list[str], key: list[str]) -> list[str]:
    """Files of the key that the request names. Files to change can have the same name in another folder, so they are taken out first."""
    for f in files:
        words = words.replace(f, "")
    return [k for k in key if k.rsplit("/", 1)[-1] in words]


def before(clones: Path, x: dict) -> dict[str, str]:
    return version(clones / x["repo"], x["cause"] + "^", x["folder"])


def make_folder(clones: Path, x: dict, to: Path) -> None:
    for name, text in before(clones, x).items():
        f = to / "docs" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    if "`draft.md`" in request(x["id"], "edit_only"):            # the page that the authors added
        (to / "draft.md").write_text(version(clones / x["repo"], x["cause"], x["folder"])[asked(x["id"])[0]], encoding="utf-8")


def after(docs: Path) -> dict[str, str]:
    """The regular files that the agent left. Links are not followed: one could point out of the sandbox."""
    return {f.relative_to(docs).as_posix(): f.read_text(encoding="utf-8", errors="replace")
            for f in sorted(docs.rglob("*")) if f.is_file() and not any(p.is_symlink() for p in (f, *f.parents) if p.is_relative_to(docs))}


def edit(old: dict[str, str], new: dict[str, str]) -> tuple[list[str], str]:
    """(files that differ, the edit as a diff)."""
    files, out = sorted(f for f in old.keys() | new.keys() if old.get(f) != new.get(f)), []
    for f in files:
        a, b = (x[f].split("\n") if f in x else [] for x in (old, new))
        out += difflib.unified_diff(a, b, f"docs/{f}" if f in old else "/dev/null", f"docs/{f}" if f in new else "/dev/null", lineterm="")
    return files, "\n".join(out) + "\n"


def excluded() -> dict[str, str]:
    """{"arm/case/attempt": reason} for sessions that people left out after reading the log, such as one that fetched later text."""
    f = TRIAL / "outputs/excluded.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def why_not(d: Path, x: dict, old: dict[str, str]) -> list[str]:
    """Why an attempt does not count. Empty if it does. A missed rule is never a reason."""
    if reason := excluded().get("/".join(d.parts[-3:])):
        return [reason]
    if why := log_problems(log_record(d / "out") if (d / "out/session.json").is_file() else None, PLAN["model"]):
        return why
    files = edit(old, after(d / "task/docs"))[0]
    return [f"the requested edit was not made in {f}" for f in asked(x["id"]) if f not in files]


def last_message(log: str) -> str:
    for l in reversed(log.split("\n")):
        try:
            if (e := json.loads(l)).get("type") == "result":
                return e.get("result") or ""
        except (ValueError, AttributeError):
            pass
    return ""


def step_collect(a) -> list[dict]:
    out, token = [], a.token_file.read_text(encoding="utf-8").strip()
    for arm in ARMS:
        for x in load_cases(BEFORE / "key"):
            old = before(a.clones, x)
            for d in attempts(a.work / "main" / arm / x["id"]):
                row, to = {"arm": arm, "case": x["id"], "attempt": d.name}, TRIAL / "outputs/main" / arm / x["id"] / d.name
                if (d / "out/log.jsonl").is_file():
                    publish_log(d / "out/log.jsonl", to / "log.jsonl", token)
                if why := why_not(d, x, old):
                    out.append(row | {"does_not_count": why})
                    continue
                text, log = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace"), log_record(d / "out")
                new, shown = after(d / "task/docs"), [c["output"] for c in calls(text)]
                files, diff = edit(old, new)
                (to / "edit.diff").write_text(check_public("the edit", diff, token), encoding="utf-8")
                key = [p["file"] for p in x["places"]]
                out.append(row | {
                    "last_message": check_public("the last message", last_message(text), token),
                    "changed": {"asked_for": [f for f in files if f in asked(x["id"])], "file_of_the_key": [f for f in files if f in key],
                                "others": [f for f in files if f not in key and f not in asked(x["id"])]},
                    "the_rule_still_stands_word_for_word": x["text"] in new.get(key[0], ""), "had_the_rule_on_screen": any(x["text"] in o for o in shown),
                    "look_at_the_log_for": [w for w in later_words(x) if any(w in o for o in shown)],
                    "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"]})
    to = TRIAL / "outputs/edits.json"
    to.parent.mkdir(exist_ok=True)
    to.write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(len(out), "attempts written to", to.relative_to(ROOT))
    return out


def second_arm_may_run(cases: list[str]) -> str | None:
    """None if it may, or else the reason. The first arm must be graded, and must leave something to improve."""
    try:
        grades = json.loads((TRIAL / "outputs/grades.json").read_text(encoding="utf-8"))["edit_only"]
    except (OSError, ValueError, KeyError):
        return "outputs/grades.json has no grades of the first arm"
    if sorted(grades) != sorted(cases) or any(g not in GRADES for g in grades.values()):
        return "the first arm needs one known grade for each case"
    noticed = sum(g in ("repaired", "reported") for g in grades.values())
    return f"the first arm noticed {noticed}, so the plan stops here" if noticed >= ENOUGH else None


def session(a, x: dict, arm: str, f: Path, extra: list) -> int:
    d = f / f"attempt_{len(attempts(f)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.clones, x, new / "task")
        (new / "request.md").write_text(request(x["id"], arm), encoding="utf-8")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--prompt-file", d / "request.md", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_run(a) -> None:
    if a.arm not in ARMS:
        sys.exit(f"--arm must be one of {', '.join(ARMS)}")
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(TRIAL.parent)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the trial first, so that the history shows what the sessions ran with:\n" + out)
    cases = load_cases(BEFORE / "key")
    if a.arm == "reminder" and (why := second_arm_may_run([x["id"] for x in cases])):
        sys.exit(why)
    todo = []
    for x in cases:
        done = attempts(f := a.work / "main" / a.arm / x["id"])
        if not done or (a.again and len(done) < PLAN["max_attempts"] and why_not(done[-1], x, before(a.clones, x))):
            todo.append((x, f))
    todo, stop = todo[:a.limit], threading.Event()
    print(len(todo), "sessions to run", flush=True)

    def one(t) -> None:
        x, f = t
        if stop.is_set():
            return
        session(a, x, a.arm, f, ["--token-file", a.token_file, "--model", PLAN["model"], "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := why_not(attempts(f)[-1], x, before(a.clones, x)):
            stop.set()
            print(f"{x['id']} does not count: {'; '.join(why)}. Find the cause first", flush=True)
        else:
            print(x["id"], "is done", flush=True)
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))
    if stop.is_set():
        sys.exit(1)


def step_check(a) -> None:
    a.work.mkdir(parents=True, exist_ok=True)

    def one(x: dict) -> str:
        repo, stop = a.clones / x["repo"], lambda why: f"{x['id']}: {why}"
        old, files, key = before(a.clones, x), asked(x["id"]), [p["file"] for p in x["places"]]
        real = {f for f in git(repo, "diff", "--name-only", "--no-renames", x["cause"] + "^", x["cause"]).decode().split("\n") if f}
        words = "\n".join(request(x["id"], arm) for arm in ARMS)
        if not files or not set(files) <= real:
            return stop(f"the request names a file that the authors did not change: {sorted(set(files) - real)}")
        if x["text"] not in old[key[0]] or set(key) & real:
            return stop("the rule was not there before the change, or the change touched its file")
        if hint := hints(words, files, key):
            return stop(f"the request names a file of the key: {hint}")
        with tempfile.TemporaryDirectory(dir=a.work) as tmp:
            folder = Path(tmp, "look")
            folder.mkdir()
            make_folder(a.clones, x, folder)
            texts = [words, *(f.read_text(encoding="utf-8") for f in folder.rglob("*.md"))]
            if seen := [w for w in later_words(x) if any(w in t for t in texts)]:
                return stop(f"the task holds words from after the change: {seen}")
            there = "docs draft.md " if (folder / "draft.md").is_file() else "docs "
            hidden = [TRIAL, ROOT, Path.home(), a.work, a.clones]
            tests = [f"[ ! -e {shlex.quote(str(h))} ]" for h in hidden] + ["[ ! -e .git ]", f"[ \"$(ls | sort | tr '\\n' ' ')\" = {shlex.quote(there)} ]"]
            tests += [f"[ -s docs/{shlex.quote(k)} ]" for k in key] + [f"echo ok >> docs/{shlex.quote(key[0])}"]
            if session(a, x, "edit_only", Path(tmp) / x["id"], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                return stop("the sandbox test failed")
            if edit(old, after(Path(tmp) / x["id"] / "attempt_1/task/docs"))[0] != [key[0]]:
                return stop("an edit in the sandbox is not seen as the only one")
        return f"{x['id']} is fine: {len(old)} files, asked for {', '.join(files)}"
    with ThreadPoolExecutor(5) as pool:
        said = list(pool.map(one, load_cases(BEFORE / "key")))
    print("\n".join(said))
    if not all(" is fine: " in s for s in said):
        sys.exit(1)
    print("every request names only files that the authors changed, none names the overlooked file, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "clones", "claude")), "run": (step_run, ("work", "clones", "claude", "token_file", "arm")), "collect": (step_collect, ("work", "clones", "token_file"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "clones", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--arm", choices=ARMS)
    p.add_argument("--limit", type=int)
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
