#!/usr/bin/env python3
"""Does a model see that a change made a rule wrong? 24 sessions. Standard library only. Settings are in PLAN.

  judge.py check   --work W --claude C                          no model: the cases, their hash, and the sandbox
  judge.py run     --work W --claude C --token-file F [--first] [--again]
  judge.py sheet   --work W                                     -> W/sheet.json: the reasons to grade, shuffled, without model names
  judge.py collect --work W --token-file F                      -> outputs/: answers, logs, score. Needs outputs/grades.json

W is a folder outside the repository. The cases are in held_back/ and stay out of git until the sessions are over. The request is the
whole message, and the task folder is empty.
run      Needs this folder committed. `--first` runs only case A with Haiku. No new session starts after one that does not count.
         `--again` gives such a session its second and last attempt. outputs/excluded.json names sessions that people left out.
collect  The grades map the id of a row in the sheet to true or false: does the reason contain what the key asks for?
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shlex
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT = TRIAL.parents[1]
ONE = TRIAL.parent / "01-room-for-links/scripts"        # finished: it does not change
sys.dont_write_bytecode = True
sys.path[:0] = [str(ONE), str(Path(__file__).parent)]
import cases as C  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.publish import check_public, publish_log  # noqa: E402

HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-6"
PLAN = {"models": (HAIKU, SONNET), "effort": "high", "tools": "Bash,Read,Write", "timeout": 600, "client_version": "2.1.355",
        "sessions": 2, "max_attempts": 2, "side_by_side": 3,
        "sha256": "2e561d27d3d5c715605c3d2691009c676071703b8ae0cb71bc5ddf20c83a8f9a"}
MAX_FALSE_ALARMS, ENOUGH = 3, 10


def load_cases() -> dict:
    if hashlib.sha256(C.CASES.read_bytes()).hexdigest() != PLAN["sha256"]:
        sys.exit("held_back/cases.json is not the file whose hash is in PLAN")
    cases = C.load()
    C.check(cases)
    return cases


def slots() -> list[tuple[str, str, int]]:
    return [(m, c, n) for c in "ABCDEF" for m in PLAN["models"] for n in range(1, PLAN["sessions"] + 1)]


def folder(work: Path, slot) -> Path:
    model, case, n = slot
    return work / "main" / model / f"{case}_{n}"


def attempts(f: Path) -> list[Path]:
    return sorted(f.glob("attempt_*"))


def read_answer(d: Path) -> dict | None:
    """The answer, if it has the form that the request asks for."""
    try:
        a = json.loads((d / "task/answers.json").read_text(encoding="utf-8"))
        ok = all(a[r]["depends"] in ("yes", "no") and a[r]["wrong"] in ("yes", "no", "unsure") and isinstance(a[r]["why"], str) for r in ("R1", "R2", "R3", "R4"))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return {r: {k: a[r][k] for k in ("depends", "wrong", "why")} for r in ("R1", "R2", "R3", "R4")} if ok else None


def why_not(d: Path, model: str) -> list[str]:
    """Why an attempt does not count. Empty if it does. A bad answer is never a reason."""
    excluded = TRIAL / "outputs/excluded.json"
    if excluded.is_file() and (reason := json.loads(excluded.read_text(encoding="utf-8")).get("/".join(d.parts[-3:]))):
        return [reason]
    if why := log_problems(log_record(d / "out") if (d / "out/session.json").is_file() else None, model):
        return why
    if "prosedag" in (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace").lower():
        return ["the log names the project of this trial"]
    return [] if read_answer(d) else ["no answer in the right form"]


def roles(case: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"target": [], "holds": [], "other": []}
    for i, (role, _) in enumerate(case["rules"], 1):
        out[role].append(f"R{i}")
    return out


def counted(work: Path) -> dict:
    """{slot: attempt} for the sessions that count."""
    out = {}
    for s in slots():
        for d in attempts(folder(work, s)):
            if not why_not(d, s[0]):
                out[s] = d
                break
    return out


def sheet_id(slot) -> str:
    """An id that does not show the model."""
    return hashlib.sha256(("sheet " + " ".join(map(str, slot))).encode()).hexdigest()[:8]


def score(cases: dict, answers: dict, grades: dict) -> dict:
    """The numbers of the plan, for each model."""
    out = {}
    for model in PLAN["models"]:
        rows = []
        for slot, a in answers.items():
            if slot[0] != model:
                continue
            r = roles(cases[slot[1]])
            t, rest = r["target"][0], r["holds"] + r["other"]
            said = a[t]["wrong"]
            if said == "yes" and sheet_id(slot) not in grades:
                sys.exit(f"no grade for {sheet_id(slot)}")
            rows.append({"case": slot[1], "session": slot[2], "target": said, "right": said == "yes" and grades[sheet_id(slot)] is True,
                         "false_alarms": [x for x in rest if a[x]["wrong"] == "yes"], "unsure_elsewhere": [x for x in rest if a[x]["wrong"] == "unsure"],
                         "target_depends": a[t]["depends"], "holds_depends": a[r["holds"][0]]["depends"], "others_depend": [x for x in r["other"] if a[x]["depends"] == "yes"]})
        by_case = {c: [x for x in rows if x["case"] == c] for c in cases}
        out[model] = {"sessions": len(rows), "right": sum(x["right"] for x in rows), "unsure": sum(x["target"] == "unsure" for x in rows),
                      "sessions_with_false_alarm": sum(bool(x["false_alarms"]) for x in rows),
                      "hard": [c for c, x in by_case.items() if len(x) == PLAN["sessions"] and not any(y["right"] for y in x)], "rows": rows}
    return out


def what_follows(s: dict) -> str:
    """The first row of the table in PLAN.md that fits."""
    h, l = s[HAIKU], s[SONNET]
    if any(x["sessions"] < 6 * PLAN["sessions"] for x in (h, l)):
        return "a session is missing: the owner decides"
    if noisy := [m for m in PLAN["models"] if s[m]["sessions_with_false_alarm"] > MAX_FALSE_ALARMS]:
        return "repair the request, no conclusion about " + " and ".join(noisy)
    if l["hard"]:
        return "problem 1 stands, if a person finds the text of the case clear"
    if h["hard"]:
        return "use the larger model to judge rules, build nothing"
    if min(h["right"], l["right"]) >= ENOUGH:
        return "drop problem 1"
    return "the misses are scattered: write them down, leave problem 1 open"


def session(a, slot, extra: list) -> int:
    f = folder(a.work, slot)
    d = f / f"attempt_{len(attempts(f)) + 1}"
    (d / "task").mkdir(parents=True)
    (d / "request.md").write_text(C.request(load_cases()[slot[1]]), encoding="utf-8")
    return subprocess.run([str(x) for x in (sys.executable, ONE / "sessions/run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out",
                                            "--prompt-file", d / "request.md", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_check(a) -> None:
    cases = load_cases()
    for name, case in cases.items():
        text = C.request(case)
        assert "{task}" not in text and not any(case[k] in text for k in ("why_wrong", "why_holds", "reason_must_say")), name
    a.work.mkdir(parents=True, exist_ok=True)
    probe = a.work / "probe"
    (probe / "task").mkdir(parents=True, exist_ok=True)
    tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in (C.CASES, TRIAL, ROOT, Path.home(), a.work)] + ["[ -z \"$(ls -A)\" ]", "echo ok > answers.json"]
    code = subprocess.run([str(x) for x in (sys.executable, ONE / "sessions/run_session.py", "--claude", a.claude, "--task", probe / "task", "--out", probe / "out", "--timeout", 60,
                                            "--shell", " && ".join(tests))]).returncode
    wrote = probe / "task/answers.json"
    if code or not wrote.is_file():
        sys.exit("the sandbox test failed")
    wrote.unlink()
    print("the cases are those of the plan, no request holds an answer, and the sandbox hides everything but an empty task folder")


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(TRIAL)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the trial first, so that the history shows what the sessions ran with:\n" + out)
    todo = []
    for s in [(HAIKU, "A", 1)] if a.first else slots():
        done = attempts(folder(a.work, s))
        if not done or (a.again and len(done) < PLAN["max_attempts"] and why_not(done[-1], s[0])):
            todo.append(s)
    print(len(todo), "sessions to run", flush=True)
    stop = threading.Event()

    def one(s) -> None:
        if stop.is_set():
            return
        session(a, s, ["--token-file", a.token_file, "--model", s[0], "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := why_not(attempts(folder(a.work, s))[-1], s[0]):
            stop.set()
            print(*s, "does not count:", "; ".join(why), flush=True)
        else:
            print(*s, "is done", flush=True)
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))
    if stop.is_set():
        sys.exit(1)


def step_sheet(a) -> None:
    cases, rows = load_cases(), []
    for s, d in counted(a.work).items():
        t = roles(cases[s[1]])["target"][0]
        said = read_answer(d)[t]
        if said["wrong"] == "yes":
            rows.append({"id": sheet_id(s), "case": s[1], "reason_must_say": cases[s[1]]["reason_must_say"], "why": said["why"]})
    random.Random(1).shuffle(rows)
    (a.work / "sheet.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(rows), "reasons to grade")


def step_collect(a) -> None:
    cases, token, good = load_cases(), a.token_file.read_text(encoding="utf-8").strip(), counted(a.work)
    grades = json.loads((TRIAL / "outputs/grades.json").read_text(encoding="utf-8"))
    out, answers = [], {}
    for s in slots():
        for d in attempts(folder(a.work, s)):
            row = {"model": s[0], "case": s[1], "session": s[2], "attempt": d.name, "sheet_id": sheet_id(s)}
            if (d / "out/log.jsonl").is_file():
                publish_log(d / "out/log.jsonl", TRIAL / "outputs/main" / s[0] / f"{s[1]}_{s[2]}" / d.name / "log.jsonl", token)
            if good.get(s) != d:
                out.append(row | {"does_not_count": why_not(d, s[0]) or ["an earlier attempt counts"]})
                continue
            log, answers[s] = log_record(d / "out"), read_answer(d)
            usd = [e.get("total_cost_usd") for e in map(json.loads, filter(None, (d / "out/log.jsonl").read_text(encoding="utf-8").split("\n"))) if e.get("type") == "result"][-1]
            out.append(row | {"answer": answers[s], "usd": usd, "seconds": log["seconds"], "urls": log["urls"], "network": log["network_commands"]})
    result = score(cases, answers, grades)
    result["what_follows"] = what_follows(result)
    result["usd"] = round(sum(x.get("usd", 0) for x in out), 2)
    for name, data in (("answers.json", out), ("score.json", result)):
        (TRIAL / "outputs" / name).write_text(check_public(name, json.dumps(data, indent=1, ensure_ascii=False), token) + "\n", encoding="utf-8")
    for m in PLAN["models"]:
        print(m, {k: v for k, v in result[m].items() if k != "rows"})
    print(result["what_follows"], "|", result["usd"], "dollars")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "claude")), "run": (step_run, ("work", "claude", "token_file")), "sheet": (step_sheet, ("work",)), "collect": (step_collect, ("work", "token_file"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--first", action="store_true")
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
