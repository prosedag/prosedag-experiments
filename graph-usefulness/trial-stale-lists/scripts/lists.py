#!/usr/bin/env python3
"""Does an agent complete the lists that lack the new member it adds? Up to 22 sessions. Standard library only. Settings are in PLAN.

  lists.py check   --work W --clones G --key K --claude C                    no model: requests against git and key, sandbox
  lists.py run     --work W --clones G --key K --claude C --token-file F --arm A [--case X] [--limit N] [--again]
  lists.py collect --work W --clones G --key K --token-file F                -> outputs/edits.json and outputs/main/

W is a folder outside the repository. G holds git clones: otel, laravel and OpenAPI-Specification. K holds cases.json and KEY.md, which
stay out of git until the sessions are over. PLAN has their hashes. A is reminder or longer. The agent gets the documents right before a
real change, and a request to make this change. The request and the sentence of the arm are the whole message.
run      Needs this folder committed. No new session starts after one that does not count. `--again` gives such a session its second and
         last attempt. outputs/excluded.json names sessions that people left out after reading the log. The arm `longer` needs
         outputs/grades.json, with the grades of the first arm.
collect  Saves each edit as a diff with the last message of the agent, and copies the logs without the lines on subscription use. It gives
         no grade: people read the edit and the message, by the words in KEY.md.
"""
from __future__ import annotations

import argparse
import hashlib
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
ROOT = TRIAL.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(TRIAL.parent / t / "scripts") for t in ("trial-unasked-edit", "trial-plain-agent")]     # finished: they do not change
from edit import after, edit, last_message  # noqa: E402
from find import RUN, attempts, calls, complete, cost, git, later_words, version  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.publish import check_public, publish_log  # noqa: E402

PLAN = {"model": "claude-sonnet-5-6", "effort": "high", "tools": "Bash,Read,Edit,Write", "timeout": 1800, "client_version": "2.1.355", "max_attempts": 2, "side_by_side": 3,
        "sha256": {"cases.json": "04ba4ea385a2256d92e26a6192f52758e60a1a794804c077f8362b8992d50e15", "KEY.md": "83a769136e3108a046335a2f6328936139d3a76014604135394bf4f450eea2af"}}
ARMS = ("reminder", "longer")
GRADES = ("repaired", "reported", "missed", "left out")
ENOUGH = 9                                       # so many noticed lists in the first arm end the trial


def load_cases(key: Path) -> list[dict]:
    """The cases, if both files of the key are still those that the plan was made with."""
    for name, want in PLAN["sha256"].items():
        if hashlib.sha256((key / name).read_bytes()).hexdigest() != want:
            sys.exit(f"{name} is not the file whose hash is in PLAN")
    return json.loads((key / "cases.json").read_text(encoding="utf-8"))


def request(case: str, arm: str) -> str:
    """The whole message to the agent."""
    return "\n".join((TRIAL / "requests" / p).read_text(encoding="utf-8") for p in (f"{case}.md", f"{arm}.md"))


def asked(case: str) -> list[str]:
    """The files that the request says to change or to add."""
    return sorted(set(re.findall(r"`docs/([^`]+\.md)`", (TRIAL / "requests" / f"{case}.md").read_text(encoding="utf-8"))))


def pages(repo: Path, commit: str, folder: str) -> dict[str, str]:
    """The Markdown files at this commit. Line ends are made the same, because `after` reads them that way."""
    return {f: t.replace("\r\n", "\n").replace("\r", "\n") for f, t in version(repo, commit, folder).items()}


def before(clones: Path, x: dict) -> dict[str, str]:
    return pages(clones / x["repo"], x["cause"] + "^", x["folder"])


def drafts(clones: Path, x: dict) -> dict[str, str]:
    """The texts that the authors added, as files beside docs/. A draft is a page of the changed version, or some lines of one."""
    new = pages(clones / x["repo"], x["cause"], x["folder"]) if x["drafts"] else {}
    return {name: "\n".join(new[f].split("\n")[start - 1:end]).strip("\n") + "\n" for name, (f, start, end) in x["drafts"].items()}


def make_folder(clones: Path, x: dict, to: Path) -> None:
    for name, text in ({f"docs/{f}": t for f, t in before(clones, x).items()} | drafts(clones, x)).items():
        (to / name).parent.mkdir(parents=True, exist_ok=True)
        (to / name).write_text(text, encoding="utf-8")


def excluded() -> dict[str, str]:
    """{"arm/case/attempt": reason} for sessions that people left out after reading the log, such as one that fetched later text."""
    f = TRIAL / "outputs/excluded.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def why_not(d: Path, x: dict, old: dict[str, str]) -> list[str]:
    """Why an attempt does not count. Empty if it does. A missed list is never a reason."""
    if reason := excluded().get("/".join(d.parts[-3:])):
        return [reason]
    if why := log_problems(log_record(d / "out") if (d / "out/session.json").is_file() else None, PLAN["model"]):
        return why
    files = edit(old, after(d / "task/docs"))[0]
    return [f"the requested edit was not made in {f}" for f in asked(x["id"]) if f not in files]


def step_collect(a) -> list[dict]:
    out, token = [], a.token_file.read_text(encoding="utf-8").strip()
    for arm in ARMS:
        for x in load_cases(a.key):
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
                out.append(row | {
                    "last_message": check_public("the last message", last_message(text), token),
                    "changed": {"asked_for": [f for f in files if f in asked(x["id"])], "others": [f for f in files if f not in asked(x["id"])]},
                    "places": [p | {"still_there_word_for_word": p["text"] in new.get(p["file"], ""), "on_screen": any(p["text"].split("\n")[0] in o for o in shown)} for p in x["places"]],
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
        grades = json.loads((TRIAL / "outputs/grades.json").read_text(encoding="utf-8"))["reminder"]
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
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(TRIAL.parent)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the trial first, so that the history shows what the sessions ran with:\n" + out)
    cases = load_cases(a.key)
    if a.arm == "longer" and (why := second_arm_may_run([x["id"] for x in cases])):
        sys.exit(why)
    todo = []
    for x in (x for x in cases if a.case in (None, x["id"])):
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


def problem(a, x: dict) -> str | None:
    """What is wrong with a case, without a model. None if it is fine."""
    repo, files, key = a.clones / x["repo"], asked(x["id"]), sorted({p["file"] for p in x["places"]})
    old, new, repaired = (pages(repo, c, x["folder"]) for c in (x["cause"] + "^", x["cause"], x["repair"]))
    git(repo, "merge-base", "--is-ancestor", x["cause"], x["repair"])
    real = {f for f in old.keys() | new.keys() if old.get(f) != new.get(f)}
    words = "\n".join(request(x["id"], arm) for arm in ARMS)
    if not files or set(files) != real:
        return f"the request and the authors do not change the same files: {sorted(set(files) ^ real)}"
    for p in x["places"]:
        if p["text"] not in old[p["file"]] or p["text"] not in new[p["file"]]:
            return f"the list was not there before the change, or the change touched it: {p['text']}"
        if p["text"] in words or (p["file"] not in files and p["file"].rsplit("/", 1)[-1] in words):
            return f"the request points to the list in {p['file']}"
    if not any(x["after"] in t for t in repaired.values()):
        return "the words of the repair are not in the repaired text"
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        folder = Path(tmp, "look")
        folder.mkdir()
        make_folder(a.clones, x, folder)
        texts = [words, *(f.read_text(encoding="utf-8") for f in folder.rglob("*.md"))]
        if seen := [w for w in later_words(x) if any(w in t for t in texts)]:
            return f"the task holds words from after the change: {seen}"
        there = "".join(f"{n} " for n in sorted(["docs", *x["drafts"]]))
        if set(re.findall(r"`(draft[\w-]*\.md)`", words)) != set(x["drafts"]):
            return "the request and the folder do not have the same drafts"
        tests = [f"[ ! -e {shlex.quote(str(h))} ]" for h in (TRIAL, ROOT, Path.home(), a.work, a.clones, a.key)] + ["[ ! -e .git ]", f"[ \"$(ls | LC_ALL=C sort | tr '\\n' ' ')\" = {shlex.quote(there)} ]"]
        tests += [f"[ -s docs/{shlex.quote(k)} ]" for k in key] + [f"echo ok >> docs/{shlex.quote(key[0])}"]
        if session(a, x, ARMS[0], Path(tmp) / x["id"], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
            return "the sandbox test failed"
        if edit(old, after(Path(tmp) / x["id"] / "attempt_1/task/docs"))[0] != [key[0]]:
            return "an edit in the sandbox is not seen as the only one"
    return None


def step_check(a) -> None:
    a.work.mkdir(parents=True, exist_ok=True)
    cases = load_cases(a.key)
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda x: problem(a, x), cases))
    for x, why in zip(cases, found):
        print(x["id"], why or "is fine")
    if any(found):
        sys.exit(1)
    print("every request names the files that the authors changed and no list, the change left each list alone, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "clones", "key", "claude")), "run": (step_run, ("work", "clones", "key", "claude", "token_file", "arm")), "collect": (step_collect, ("work", "clones", "key", "token_file"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "clones", "key", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--arm", choices=ARMS)
    p.add_argument("--case")
    p.add_argument("--limit", type=int)
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
