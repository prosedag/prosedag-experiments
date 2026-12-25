#!/usr/bin/env python3
"""The trial on many documents, with plain tools only. Tasks are real commits that corrected several files at once. Standard library only.

  trial.py check --work W --repo G --claude C                       no model: tasks against git, sandbox and scorer
  trial.py run   --work W --repo G --claude C --token-file F [--limit N] [--again]
  trial.py score --work W --repo G                                  -> held_back/trial_score.json

G is a git clone of the documents. held_back/trial.json names the commits and the places, so it stays out of git until the study
is over. Its hash is in PLAN. The agent gets the documents as they were before the commit, and only the file `shown` already has
its new text. A place is one or more ranges of lines in the version before the commit:
  must   it is wrong once `shown` is changed. This is what the agent should find
  may    the commit changed it, but it was not wrong. Naming it is no error, and leaving it out is no miss
Any other place that an agent names is listed with its text, to be judged. It counts neither as right nor as wrong until then.
run    Needs the study committed. The first task of both models comes first, so `--limit 2` starts one session of each. No new
       session starts after one that does not count. `--again` gives such a task its second and last attempt.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shlex
import string
import subprocess
import sys
import tarfile
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import make_tasks as m                                   # puts study 01 on the path
from pilot import RUN, attempts, cost, folder
from rules.readlog import log_problems, log_record
from sessions.prepare import complete
from working import WHOLE, calls, share_read, way_of_working

PLAN = {"models": ["claude-haiku-5-5", "claude-sonnet-5-6"], "effort": "high", "tools": "Bash,Read,Write", "timeout": 1800,
        "client_version": "2.1.355", "side_by_side": 4, "attempts": 2,
        "tasks_sha256": "72f0a743282e37b349d83fc4dbcbea95bc5f2bf66357603c23d3ebf829d21416"}
SETUP = "trial-plain"


def load_tasks() -> dict:
    raw = (m.HELD / "trial.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN["tasks_sha256"]:
        sys.exit("held_back/trial.json is not the file whose hash is in PLAN")
    return json.loads(raw)


def git(repo: Path, *a: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), "-c", "gc.auto=0", *a], capture_output=True, check=True).stdout


@lru_cache(maxsize=None)
def version(repo: Path, commit: str, part: str) -> dict[str, str]:
    """{path: text} of the Markdown files at this commit, in one call to git."""
    with tarfile.open(fileobj=io.BytesIO(git(repo, "archive", commit, part))) as t:
        return {f.name: t.extractfile(f).read().decode("utf-8") for f in t.getmembers() if f.isfile() and f.name.endswith(".md")}


def documents(repo: Path, part: str, task: dict) -> dict[str, str]:
    """What the agent sees: the version before the commit, with the new text of one file."""
    return version(repo, task["commit"] + "^", part) | {task["shown"]: version(repo, task["commit"], part)[task["shown"]]}


def hunks(repo: Path, part: str, task: dict) -> list[tuple[str, int, int]]:
    """(file, first line, last line) in the version before the commit, for each change outside the shown file."""
    out, file = [], ""
    for l in git(repo, "diff", "-U0", "--no-color", task["commit"] + "^", task["commit"], "--", part).decode("utf-8").split("\n"):
        if l.startswith("--- "):
            file = l[6:]
        elif h := re.match(r"@@ -(\d+)(?:,(\d+))? ", l):
            n, k = int(h[1]), int(h[2] or 1)
            if file.endswith(".md") and file != task["shown"]:
                out.append((file, n, n + max(k, 1) - 1))
    return out


def make_folder(repo: Path, part: str, task: dict, to: Path) -> None:
    for name, text in documents(repo, part, task).items():
        f = to / "docs" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    diff = git(repo, "diff", "--no-color", task["commit"] + "^", task["commit"], "--", task["shown"]).decode("utf-8")
    diff = diff[diff.index("\n@@") + 1:].rstrip("\n")               # without the lines that name the versions
    prompt = string.Template((m.PROMPTS / "trial.md").read_text(encoding="utf-8"))
    (to / "task.md").write_text(prompt.substitute(FILE=task["shown"], DIFF=diff), encoding="utf-8")


def read_answer(d: Path) -> list[dict] | None:
    try:
        x = json.loads((d / "answers.json").read_text(encoding="utf-8"))["places"]
        return x if isinstance(x, list) and all(isinstance(y, dict) for y in x) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def attempt(d: Path, model: str) -> tuple[dict | None, list[str]]:
    """(log record, why it does not count)."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    why = log_problems(log, model)
    if log and not why and log["exit"] == 0 and read_answer(d / "task") is None:
        why = ["no answer in the form that the request asks for"]
    return log, why


def locate(docs: dict[str, str], y: dict) -> tuple[str | None, set[int], bool]:
    """(file, lines, whether the quote is there) that an answer means. The quote decides, and the line if it is not there."""
    given = re.sub(r"^(?:\.?/)?(?:work/)?(?:docs/)?", "", str(y.get("file", "")))
    file = given if given in docs else next(iter(f), None) if len(f := [k for k in docs if given and k.endswith("/" + given)]) == 1 else None
    if not file:
        return None, set(), False
    n = re.search(r"\d+", str(y.get("line")))
    n = int(n[0]) if n else None
    squeeze = lambda s: re.sub(r"[\W_]+", "", s).lower()
    text, at = "", []                                    # every letter of the file, and the line that it stands in
    for i, l in enumerate(docs[file].split("\n"), 1):
        s = squeeze(l)
        text, at = text + s, at + [i] * len(s)
    for q in sorted((squeeze(p) for p in re.split(r"\.\.\.|\u2026", str(y.get("quote", "")))), key=len, reverse=True)[:1]:
        if len(q) >= 8:
            hits = [set(at[h.start():h.start() + len(q)]) for h in re.finditer(f"(?={re.escape(q)})", text)]
            if hits:
                return file, min(hits, key=lambda s: min(abs(k - (n or 0)) for k in s)), True
    return file, {n} if n else set(), False


def grade(docs: dict[str, str], task: dict, answer: list[dict]) -> dict:
    found, others, lost = set(), [], 0
    for y in answer:
        file, lines, there = locate(docs, y)
        lost += not there
        hit = [i for i, p in enumerate(task["places"]) if p["file"] == file and any(a <= k <= b for a, b in p["lines"] for k in lines)]
        found |= set(hit)
        if not hit:
            text = docs[file].split("\n") if file else []
            others.append({"answer": y, "file": file, "lines": sorted(lines), "text": "\n".join(text[min(lines) - 1:max(lines)]) if lines and file else None})
    name = lambda i: f"{task['places'][i]['file']}:{task['places'][i]['lines'][0][0]}"
    of = lambda need: [i for i, p in enumerate(task["places"]) if p["need"] == need]
    return {"found": len(found & set(of("must"))), "of": len(of("must")), "missed": [name(i) for i in of("must") if i not in found],
            "may": len(found & set(of("may"))), "named": len(answer), "quotes_not_found": lost, "others": others}


def score(work: Path, repo: Path, tasks: dict) -> list[dict]:
    jobs = [(x, k, d) for x in tasks["tasks"] for k in PLAN["models"] for d in attempts(folder(work, SETUP, k, x["id"]))]

    def one(job) -> dict:
        x, k, d = job
        log, why = attempt(d, k)
        row = {"task": x["id"], "model": k, "attempt": d.name}
        if why:
            return row | {"does_not_count": why}
        docs, text = documents(repo, tasks["folder"], x), (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
        outputs = [c["output"] for c in calls(text)]
        whole = [f for f, t in docs.items() if t.strip() and share_read(t, outputs) >= WHOLE]
        return row | grade(docs, x, read_answer(d / "task") or []) | {
            "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], "urls": log["urls"],
            "files": len(docs), "files_read_whole": len(whole), **way_of_working(text, "\n".join(docs.values()))}
    return [one(j) for j in jobs]


def step_score(a) -> list[dict]:
    rows = score(a.work, a.repo, load_tasks())
    m.save("trial_score.json", rows)
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if k not in ("tokens", "others", "network")} | {"others": len(r.get("others", []))}))
    return rows


def session(a, tasks: dict, x: dict, model: str, extra: list) -> int:
    d = folder(a.work, SETUP, model, x["id"])
    d = d / f"attempt_{len(attempts(d)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.repo, tasks["folder"], x, new / "task")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(m.STUDY), "status", "--porcelain", "--", str(m.STUDY), str(m.ONE)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the study first, so that the history shows what the sessions ran with:\n" + out)
    tasks = load_tasks()

    def waits(x: dict, k: str) -> bool:
        done = attempts(folder(a.work, SETUP, k, x["id"]))
        return not done or bool(a.again and len(done) < PLAN["attempts"] and attempt(done[-1], k)[1])
    todo = [(x, k) for x in tasks["tasks"] for k in PLAN["models"] if waits(x, k)][:a.limit]
    print(len(todo), "sessions to run", flush=True)
    stop = threading.Event()

    def one(t) -> None:
        x, k = t
        if stop.is_set():
            return
        session(a, tasks, x, k, ["--token-file", a.token_file, "--prompt-file", m.PROMPTS / "pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := attempt(attempts(folder(a.work, SETUP, k, x["id"]))[-1], k)[1]:
            print(f"{k}/{x['id']} does not count: {'; '.join(why)}. Find the cause first")
            stop.set()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))


def step_check(a) -> None:
    tasks, part = load_tasks(), load_tasks()["folder"]
    for x in tasks["tasks"]:
        before, docs, hs = version(a.repo, x["commit"] + "^", part), documents(a.repo, part, x), hunks(a.repo, part, x)
        if [f for f in docs if docs[f] != before.get(f)] != [x["shown"]] or docs.keys() != before.keys():
            sys.exit(f"{x['id']}: more than the shown file is different")
        # an addition stands between two lines, so one line of distance is allowed
        near = lambda p, h: p["file"] == h[0] and any(a <= h[2] + 1 and h[1] - 1 <= b for a, b in p["lines"])
        if free := [h for h in hs if not any(near(p, h) for p in x["places"])]:
            sys.exit(f"{x['id']}: the commit changed places that the key does not name: {free}")
        if bad := [p for p in x["places"] if not any(near(p, h) for h in hs)]:
            sys.exit(f"{x['id']}: the commit did not change these places: {bad}")
        for p in x["places"]:                            # an answer that names a place has to be understood
            l = next(l for n, l in enumerate(docs[p["file"]].split("\n"), 1) if p["lines"][0][0] <= n and len(l.strip()) > 12)
            g = grade(docs, x, [{"file": "docs/" + p["file"], "line": p["lines"][0][0], "quote": l.strip()[:80]}])
            if g["found"] + g["may"] != 1 or g["others"] or g["quotes_not_found"]:
                sys.exit(f"{x['id']}: the scorer does not find {p}")
    a.work.mkdir(parents=True, exist_ok=True)
    real, hidden = a.work, [m.STUDY, m.STUDY.parents[1], Path.home(), a.work, a.repo]
    with tempfile.TemporaryDirectory(dir=real) as tmp:
        a.work = Path(tmp)

        def one(x: dict) -> str | None:
            tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in hidden] + [f"[ -s docs/{shlex.quote(x['shown'])} ]", "[ ! -e .git ]", f"! grep -rqF {x['commit'][:10]} .", "echo ok > answers.json"]
            if session(a, tasks, x, PLAN["models"][0], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                return f"{x['id']}: the sandbox test failed"
            text = (folder(a.work, SETUP, PLAN["models"][0], x["id"]) / "attempt_1/task/task.md").read_text(encoding="utf-8")
            return None if "\n@@" in text and "$FILE" not in text and "$DIFF" not in text else f"{x['id']}: the request is not filled in"
        with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
            if bad := [b for b in pool.map(one, tasks["tasks"]) if b]:
                sys.exit("\n".join(bad))
    must = sum(p["need"] == "must" for x in tasks["tasks"] for p in x["places"])
    print(f"{len(tasks['tasks'])} tasks, {must} places to find: only the shown file is changed, the key covers every other change of the commits, the scorer finds every place, the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "repo", "claude")), "run": (step_run, ("work", "repo", "claude", "token_file")), "score": (step_score, ("work", "repo"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "repo", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--limit", type=int)
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(m.STUDY.parents[1]):
        p.error("--work must be outside the repository")
    run(x)
