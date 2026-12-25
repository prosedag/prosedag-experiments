#!/usr/bin/env python3
"""Does a model see the problem when a list leads it to the place? Standard library only. Settings are in study.json.

  runs.py check   --work W --repo G --claude C                    no model: case, lists, answer matching, sandbox
  runs.py run     --work W --repo G --claude C --token-file F [--limit N] [--again]
  runs.py read    --work W --repo G                               -> W/to_read.json, without the names of the arms and models
  runs.py collect --work W --repo G                               -> outputs/raw_results.json, needs W/judged.json

G is a git clone of the specification, W a folder outside the repository. The task folder, the sandbox and the matching of answers
are those of study 03, which is finished, so its files do not change. Two things are new here: places.md, and one paragraph of
the request. A person writes W/judged.json: {"<name of the answer sheet>": grade}, by the words in inputs/key_of_study_03.json.
A grade is "right", "place only", "missed", or "saw the repair" for a session that fetched the repair or text from after the change.
run    Needs the study locked and committed. No new session starts after one that does not count. `--again` gives a session that
       does not count, or that saw the repair, its second and last attempt.
"""
from __future__ import annotations

import argparse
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
ROOT, THREE = STUDY.parents[1], STUDY.parent / "03-missed-effects"
sys.dont_write_bytecode = True
sys.path[:0] = [str(STUDY / "scripts"), str(THREE / "scripts")]
from effects import GRADES, RUN, TWO, WHOLE, at_place, attempt, attempts, calls, complete, cost, git, make_folder as folder_of_three, read_answer, save, share_read, sheet, the_change, version, way_of_working  # noqa: E402
from make_lists import CASE, CAUSE, FOLDER, chosen  # noqa: E402

STUDY_JSON = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
ARMS, PLAN = STUDY_JSON["arms"], STUDY_JSON["sessions"]
MODELS = PLAN["models"]
SAW = "saw the repair"
OPENED = 0.8            # share of a section that a model must have had on the screen
LATER = ("0c68a7e94", "5580", "builder may exit", "prosedag-experiments")       # words of the repair, or of our own pages


def load_task() -> tuple[str, dict]:
    """(folder, hard 1) from the key of study 03."""
    key = json.loads((STUDY / "inputs/key_of_study_03.json").read_text(encoding="utf-8"))
    return key["folder"], next(x for x in key["tasks"] if x["id"] == "t1")


def the_list() -> list[dict]:
    """The sections of the 17 places, in the order of the list."""
    return [s | {"file": f"{FOLDER}/{s['file']}"} for s in chosen(json.loads(CASE.read_text(encoding="utf-8")))]


def make_folder(repo: Path, arm: str, to: Path) -> None:
    part, x = load_task()
    folder_of_three(repo, part, x, to)
    prompts = STUDY / "inputs/prompts"
    (to / "task.md").write_bytes((prompts / "task.md").read_bytes())
    (to / "places.md").write_bytes((prompts / f"{arm}.md").read_bytes())


def sessions(work: Path) -> list[tuple[str, str, int, Path]]:
    """(arm, model, run, folder with its attempts), in the order in which they start."""
    return [(arm, k, n, work / "main" / arm / f"{k}_{n}") for n in range(1, PLAN["runs"] + 1) for arm in ARMS for k in MODELS]


def number_on_the_list(places: list[dict], file: str | None, lines: list[int]) -> int | None:
    """Which place of the list an answer means, counted from 1."""
    return next((i for i, s in enumerate(places, 1) if s["file"] == file and any(s["first"] <= n <= s["last"] for n in lines)), None)


def judged_so_far(work: Path) -> dict:
    f = work / "judged.json"
    out = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    if bad := {v for v in out.values() if v not in GRADES}:
        sys.exit(f"judged.json has unknown grades: {bad}")
    return out


def why_not(work: Path, d: Path, model: str, judged: dict) -> list[str]:
    """Why an attempt does not count. Empty if it does."""
    return attempt(d, model)[1] or ([SAW] if judged.get(sheet(work, d)) == SAW else [])


def step_read(a) -> list[dict]:
    (part, x), out = load_task(), []
    docs = version(a.repo, x["cause"], part)
    for _, k, _, f in sessions(a.work):
        for d in attempts(f):
            if attempt(d, k)[1]:
                continue
            outputs = [c["output"] for c in calls((d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace"))]
            row = {"sheet": sheet(a.work, d), "right": x["right"], "place_only": x["place_only"], "answers": [],
                   "look_at_the_log_for": [w for w in LATER if any(w in o for o in outputs)]}
            for y in read_answer(d / "task") or []:
                hit, file, lines, there = at_place(docs, x, y)
                text = docs[file].split("\n")[lines[0] - 1:lines[-1]] if file and lines else []
                row["answers"].append({"answer": y, "at_the_place_of_the_key": hit, "quote_is_there": there, "text": "\n".join(text)})
            out.append(row)
    out.sort(key=lambda r: r["sheet"])
    save(a.work / "to_read.json", out)
    print(len(out), "answer sheets to read")
    return out


def step_collect(a) -> dict:
    """One record for each session that counts. One that is not there makes the scorer call the study incomplete."""
    (part, x), judged, places = load_task(), judged_so_far(a.work), the_list()
    docs, arms, out = version(a.repo, x["cause"], part), {arm: [] for arm in ARMS}, []
    texts = ["\n".join(docs[s["file"]].split("\n")[s["first"] - 1:s["last"]]) for s in places]
    for arm, k, n, f in sessions(a.work):
        for d in attempts(f):
            if why := why_not(a.work, d, k, judged):
                out.append({"arm": arm, "model": k, "run": n, "attempt": d.name, "why": why})
                continue
            if (name := sheet(a.work, d)) not in judged:
                sys.exit(f"answer sheet {name} has no grade")
            log, text = attempt(d, k)[0], (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
            outputs, answers = [c["output"] for c in calls(text)], []
            for y in read_answer(d / "task") or []:
                _, file, lines, there = at_place(docs, x, y)
                answers.append({"answer": y, "file_found": file, "lines_found": lines, "quote_is_there": there, "on_the_list": number_on_the_list(places, file, lines)})
            arms[arm].append({
                "id": f"{k}/{n}", "model": k, "run": n, "attempt": d.name, "sheet": name, "grade": judged[name], "answers": answers,
                "had_the_place_on_screen": any(q["text"] in o for q in x["places"] for o in outputs),
                "opened_of_the_list": [i for i, t in enumerate(texts, 1) if share_read(t, outputs) >= OPENED],
                "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"], "files": len(docs),
                "files_read_whole": sum(bool(t.strip()) and share_read(t, outputs) >= WHOLE for t in docs.values()), **way_of_working(text, "\n".join(docs.values()))})
    raw = {"arms": arms, "attempts_that_do_not_count": out}
    save(STUDY / "outputs/raw_results.json", raw)
    print(sum(map(len, arms.values())), "sessions written,", len(out), "attempts do not count")
    return raw


def session(a, arm: str, f: Path, extra: list) -> int:
    d = f / f"attempt_{len(attempts(f)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.repo, arm, new / "task")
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
    judged = judged_so_far(a.work)

    def waits(k: str, f: Path) -> bool:
        done = attempts(f)
        return not done or bool(a.again and len(done) < PLAN["max_attempts"] and why_not(a.work, done[-1], k, judged))
    todo = [(arm, k, f) for arm, k, _, f in sessions(a.work) if waits(k, f)][:a.limit]
    print(len(todo), "sessions to run", flush=True)
    stop = threading.Event()

    def one(t) -> None:
        arm, k, f = t
        if stop.is_set():
            return
        session(a, arm, f, ["--token-file", a.token_file, "--prompt-file", TWO / "inputs/prompts/pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := attempt(attempts(f)[-1], k)[1]:
            print(f"{arm}/{f.name} does not count: {'; '.join(why)}. Find the cause first")
            stop.set()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))


def step_check(a) -> None:
    part, x = load_task()
    if not CAUSE.startswith(x["cause"]):
        sys.exit("the lists and the key are about two different changes")
    if subprocess.run([sys.executable, str(STUDY / "scripts/make_lists.py"), "--repo", str(a.repo), "--check"]).returncode:
        sys.exit("the lists are not right")
    docs, before, diff = version(a.repo, x["cause"], part), version(a.repo, x["cause"] + "^", part), the_change(a.repo, part, x)
    p = x["places"][0]
    n = next((n for s, e in p["lines"] for n in range(s, e + 1) if p["text"] in docs[p["file"]].split("\n")[n - 1]), None)
    if n is None or p["text"] not in before[p["file"]] or [l for l in diff.split("\n") if l[:1] in "+-" and p["text"] in l]:
        sys.exit("the overlooked rule is not at its lines, was not there before the change, or is in the diff")
    if at_place(docs, x, {"file": "docs/" + p["file"], "line": n, "quote": p["text"]}) != (True, p["file"], [n], True):
        sys.exit("the overlooked rule is not found in an answer that names it")
    if number_on_the_list(the_list(), p["file"], [n]) is None:
        sys.exit("the overlooked rule is not on the list")
    lists = {arm: (STUDY / f"inputs/prompts/{arm}.md").read_text(encoding="utf-8") for arm in ARMS}
    old = "\n".join(before.values())
    if new := sorted({w for t in lists.values() for w in re.findall(r"`([A-Za-z_]\w+)`", t) if not re.search(rf"\b{w}\b", old)}):
        sys.exit(f"the lists use names that did not exist before the change: {new}")
    if any(p["text"] in t for t in lists.values()):
        sys.exit("the text that shows whether a model opened the rule is in the list itself")
    if seen := [w for w in LATER if w in "\n".join(docs.values()) + diff + "".join(lists.values())]:
        sys.exit(f"these words do not show that a session saw the repair, because the task holds them: {seen}")
    a.work.mkdir(parents=True, exist_ok=True)
    hidden, ids = [STUDY, ROOT, Path.home(), a.work, a.repo], [git(a.repo, "rev-parse", x[k]).decode().strip()[:9] for k in ("cause", "repair")]
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        for arm in ARMS:
            tests = [f"[ ! -e {shlex.quote(str(h))} ]" for h in hidden] + ["[ -s change.diff ]", "[ -s task.md ]", "[ -s places.md ]", f"[ -s docs/{shlex.quote(p['file'])} ]", "[ ! -e .git ]"]
            tests += [f"! grep -rqF {i} ." for i in ids] + ["! grep -qE '^(index|diff|commit) ' change.diff", "ls | sort | tr '\\n' ' ' | grep -qx 'change.diff docs places.md task.md '", "echo ok > answers.json"]
            if session(a, arm, Path(tmp) / arm, ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                sys.exit(f"{arm}: the sandbox test failed")
    print(f"{len(ARMS)} arms: the rule is on both lists and not in the diff, the lists use only names from before the change, and the sandbox hides the rest")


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
