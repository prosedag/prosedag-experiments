#!/usr/bin/env python3
"""Does a model see what a real change left behind? Plain tools only. Standard library only. Settings are in study.json.

  effects.py check   --work W --repo G --claude C                    no model: tasks against git, scorer, sandbox
  effects.py run     --work W --repo G --claude C --token-file F [--limit N] [--again]
  effects.py read    --work W --repo G                               -> W/to_read.json, without the names of the models
  effects.py collect --work W --repo G                               -> outputs/raw_results.json, needs W/judged.json

G is a git clone of the documents. inputs/held_back/tasks.json names the changes and the key, so it stays out of git until the
study is over. The lock file holds its hash. The agent gets the documents right after a change that left a place behind. Its
authors repaired that place later. `read` lists every answer with the text that it points to, in an order that does not show the
model. A person then writes W/judged.json: {"<name of the answer sheet>": grade}, by the words in tasks.json. A grade is "right",
"place only", "missed", or "saw the repair" for a session that fetched the repair or text from after the change.
`collect` writes one record for each session and counts nothing. score_study.py gives the verdict.
run    Needs the study locked and committed. No new session starts after one that does not count. `--again` gives such a session
       its second and last attempt.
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

STUDY = Path(__file__).resolve().parents[1]
ROOT, TWO = STUDY.parents[1], STUDY.parent / "02-right-links"     # study 02 is finished: its files do not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(TWO / "scripts"))
from pilot import RUN, attempts, cost  # noqa: E402
from trial import attempt, git, locate, read_answer, version  # noqa: E402
from sessions.prepare import complete  # noqa: E402
from working import WHOLE, calls, share_read, way_of_working  # noqa: E402

STUDY_JSON = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
MODELS, PLAN = STUDY_JSON["arms"], STUDY_JSON["sessions"]
KEY = "inputs/held_back/tasks.json"
PROMPTS = STUDY / "inputs/prompts"
GRADES = ("right", "place only", "missed", "saw the repair")


def load_tasks() -> dict:
    """The key. Once the study is locked, only the file that the lock names."""
    raw, lock = (STUDY / KEY).read_bytes(), STUDY / "manifest.lock.json"
    if lock.is_file() and hashlib.sha256(raw).hexdigest() not in [x["sha256"] for x in json.loads(lock.read_text(encoding="utf-8"))["inputs"] if x["path"] == KEY]:
        sys.exit(f"{KEY} is not the file that the lock names")
    return json.loads(raw)


def save(to: Path, data) -> None:
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def the_change(repo: Path, part: str, x: dict) -> str:
    """The whole change of the Markdown files, without the lines that name versions."""
    d = git(repo, "diff", "--no-color", "--no-renames", x["cause"] + "^", x["cause"], "--", f"{part}/*.md").decode("utf-8")
    return re.sub(r"(?m)^(?:diff --git|index) .*\n", "", d)


def make_folder(repo: Path, part: str, x: dict, to: Path) -> None:
    for name, text in version(repo, x["cause"], part).items():
        f = to / "docs" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    diff = re.sub(r"(?m)^(--- a/|\+\+\+ b/)", lambda h: h[0][:4] + "docs/", the_change(repo, part, x))
    (to / "change.diff").write_text(diff, encoding="utf-8")
    (to / "task.md").write_bytes((PROMPTS / "task.md").read_bytes())


def at_place(docs: dict[str, str], x: dict, y: dict) -> tuple[bool, str | None, list[int], bool]:
    """(whether an answer points to a place of the key, file, lines, whether its quote is there)."""
    file, lines, there = locate(docs, y)
    hit = any(p["file"] == file and any(a <= k <= b for a, b in p["lines"] for k in lines) for p in x["places"])
    return hit, file, sorted(lines), there


def sessions(work: Path, tasks: dict) -> list[tuple[dict, str, int, Path]]:
    """(task, model, run, folder with its attempts), in the order in which they start."""
    return [(x, k, n, work / "main" / k / f"{x['id']}_{n}") for n in range(1, PLAN["runs"] + 1) for x in tasks["tasks"] for k in MODELS]


def sheet(work: Path, d: Path) -> str:
    """A name for an answer sheet that does not show the model."""
    return hashlib.sha256(str(d.relative_to(work)).encode()).hexdigest()[:8]


def step_read(a) -> list[dict]:
    tasks, out = load_tasks(), []
    for x, k, _, f in sessions(a.work, tasks):
        docs = version(a.repo, x["cause"], tasks["folder"])
        for d in attempts(f):
            if attempt(d, k)[1]:
                continue
            row = {"sheet": sheet(a.work, d), "task": x["id"], "right": x["right"], "place_only": x["place_only"], "answers": []}
            for y in read_answer(d / "task") or []:
                hit, file, lines, there = at_place(docs, x, y)
                text = docs[file].split("\n")[lines[0] - 1:lines[-1]] if file and lines else []
                row["answers"].append({"answer": y, "at_a_place_of_the_key": hit, "quote_is_there": there, "text": "\n".join(text)})
            out.append(row)
    out.sort(key=lambda r: (r["task"], r["sheet"]))
    save(a.work / "to_read.json", out)
    print(len(out), "answer sheets to read")
    return out


def step_collect(a) -> dict:
    """One record for each attempt that counts. A session without one is not there, and the scorer then calls the study incomplete."""
    tasks, judged = load_tasks(), json.loads((a.work / "judged.json").read_text(encoding="utf-8"))
    if bad := {v for v in judged.values() if v not in GRADES}:
        sys.exit(f"judged.json has unknown grades: {bad}")
    arms, out = {k: [] for k in MODELS}, []
    for x, k, n, f in sessions(a.work, tasks):
        docs = version(a.repo, x["cause"], tasks["folder"])
        for d in attempts(f):
            log, why = attempt(d, k)
            if why:
                out.append({"model": k, "task": x["id"], "run": n, "attempt": d.name, "why": why})
                continue
            if (name := sheet(a.work, d)) not in judged:
                sys.exit(f"answer sheet {name} has no grade")
            text, answer = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace"), read_answer(d / "task") or []
            outputs, answers = [c["output"] for c in calls(text)], []
            for y in answer:
                hit, file, lines, there = at_place(docs, x, y)
                answers.append({"answer": y, "file_found": file, "lines_found": lines, "quote_is_there": there})
            arms[k].append({
                "id": f"{x['id']}/{n}", "task": x["id"], "run": n, "attempt": d.name, "sheet": name, "grade": judged[name], "answers": answers,
                "had_the_place_on_screen": any(q["text"] in o for q in x["places"] for o in outputs),
                "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"], "files": len(docs),
                "files_read_whole": sum(bool(t.strip()) and share_read(t, outputs) >= WHOLE for t in docs.values()), **way_of_working(text, "\n".join(docs.values()))})
    raw = {"arms": arms, "attempts_that_do_not_count": out}
    save(STUDY / "outputs/raw_results.json", raw)
    print(sum(map(len, arms.values())), "sessions written,", len(out), "attempts do not count")
    return raw


def session(a, tasks: dict, x: dict, f: Path, extra: list) -> int:
    d = f / f"attempt_{len(attempts(f)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.repo, tasks["folder"], x, new / "task")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", PLAN["timeout_seconds"], *extra)]).returncode


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(STUDY.parent)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the study first, so that the history shows what the sessions ran with:\n" + out)
    if not (STUDY / "manifest.lock.json").is_file():
        sys.exit("lock the study first, with `ledger.py freeze`")
    tasks = load_tasks()

    def waits(k: str, f: Path) -> bool:
        done = attempts(f)
        return not done or bool(a.again and len(done) < PLAN["max_attempts"] and attempt(done[-1], k)[1])
    todo = [(x, k, f) for x, k, _, f in sessions(a.work, tasks) if waits(k, f)][:a.limit]
    print(len(todo), "sessions to run", flush=True)
    stop = threading.Event()

    def one(t) -> None:
        x, k, f = t
        if stop.is_set():
            return
        session(a, tasks, x, f, ["--token-file", a.token_file, "--prompt-file", TWO / "inputs/prompts/pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := attempt(attempts(f)[-1], k)[1]:
            print(f"{k}/{f.name} does not count: {'; '.join(why)}. Find the cause first")
            stop.set()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))


def step_check(a) -> None:
    tasks, part = load_tasks(), load_tasks()["folder"]
    for x in tasks["tasks"]:
        git(a.repo, "merge-base", "--is-ancestor", x["cause"], x["repair"])
        docs, diff = version(a.repo, x["cause"], part), the_change(a.repo, part, x)
        before = version(a.repo, x["cause"] + "^", part)
        for p in x["places"]:
            lines = docs[p["file"]].split("\n")
            n = next((n for s, e in p["lines"] for n in range(s, e + 1) if p["text"] in lines[n - 1]), None)
            if n is None or p["text"] not in before[p["file"]]:
                sys.exit(f"{x['id']}: the text of the key is not at its lines, or was not there before the change: {p['file']}")
            if [l for l in diff.split("\n") if l[:1] in "+-" and p["text"] in l]:
                sys.exit(f"{x['id']}: the change shows a place of the key: {p['file']}")
            if at_place(docs, x, {"file": "docs/" + p["file"], "line": n, "quote": p["text"]}) != (True, p["file"], [n], True):
                sys.exit(f"{x['id']}: the scorer does not find {p['file']}:{n}")
        if at_place(docs, x, {"file": "docs/" + x["places"][0]["file"], "line": 1, "quote": "not in the text at all"})[0]:
            sys.exit(f"{x['id']}: the scorer takes a wrong place")
    a.work.mkdir(parents=True, exist_ok=True)
    hidden = [STUDY, ROOT, Path.home(), a.work, a.repo]
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        def one(x: dict) -> str | None:
            ids = [git(a.repo, "rev-parse", x[k]).decode().strip()[:9] for k in ("cause", "repair")]
            tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in hidden] + ["[ -s change.diff ]", "[ -s task.md ]", f"[ -s docs/{shlex.quote(x['places'][0]['file'])} ]", "[ ! -e .git ]"]
            tests += [f"! grep -rqF {i} ." for i in ids] + ["! grep -qE '^(index|diff|commit) ' change.diff", "ls | sort | tr '\\n' ' ' | grep -qx 'change.diff docs task.md '", "echo ok > answers.json"]
            if session(a, tasks, x, Path(tmp) / x["id"], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                return f"{x['id']}: the sandbox test failed"
            return None
        with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
            if bad := [b for b in pool.map(one, tasks["tasks"]) if b]:
                sys.exit("\n".join(bad))
    print(f"{len(tasks['tasks'])} tasks: every place of the key was there before the change and is not in the diff, the scorer finds it, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "repo", "claude")), "run": (step_run, ("work", "repo", "claude", "token_file")), "read": (step_read, ("work", "repo")), "collect": (step_collect, ("work", "repo"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "repo", "claude", "token-file"):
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
