#!/usr/bin/env python3
"""Run the study step by step. Standard library only. Settings come from study.json.

  run_study.py source --datasets D
  run_study.py check  --datasets D --claude C --work W
  run_study.py read   --datasets D --claude C --work W --token-file F [--again SET/READER]

source  Before the freeze. Writes inputs/source.json: every paragraph of the documents with its address. Git ignores the
        file, because it is a copy of the documents. The same call makes the same file, and manifest.lock.json has its hash.
check   Before the freeze. Calls no model. Compares the version of the client, tests that the sandbox hides everything but
        the task folder, and that an attempt to read a file outside it fails. Then sends pretended lists through the
        scorer, in a temporary copy of this folder.
read    Needs a freeze. Runs all readers side by side, each in its own sandbox with the documents of one set. Writes
        outputs/raw_readings.json and the logs.

Needs Linux, bubblewrap (`bwrap`), git and Python 3.10 or later. D is a git clone (read at the commit in study.json), C
the claude binary, F a file with the token that `claude setup-token` prints. W is a folder outside this one. Only one
step at a time can work in W.

What git holds back. The readers' lists are the answer key of a later study, whose agents have internet access. .gitignore
keeps them out of the repository until then. manifest.lock.json has the hash of raw_readings.json after `ledger.py verify`.
Lines on the use of the Claude subscription are left out of the logs, and the step stops before it copies anything that
holds a token (scripts/sessions/publish.py).

Repeats. An attempt that counts is never run again, whatever its result. One that does not count (`log_problems` in
scripts/rules/readlog.py, or an answer that is missing or does not have the form that the prompt asks for) is kept and
listed under "discarded". It is repeated only if the call names it with --again, up to `max_attempts` in all. An attempt
without session.json was interrupted, and is used up as well.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import random
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

STUDY_DIR = Path(__file__).resolve().parent
SCRIPTS = STUDY_DIR / "scripts"
sys.path[:0] = [str(STUDY_DIR), str(SCRIPTS)]
from rules.addresses import Source  # noqa: E402
from rules.draw import draw  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from rules.reading import proper  # noqa: E402
from sessions.prepare import complete, make_source, make_task  # noqa: E402
from sessions.publish import check_public, publish_log  # noqa: E402

STUDY = json.loads((STUDY_DIR / "study.json").read_text(encoding="utf-8"))
PLAN = STUDY["reading"]
SOURCE = STUDY_DIR / "inputs" / "source.json"


def call(*cmd, **kw) -> str:
    """Run a command and return its output. Stops the step with its error output if it fails."""
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


def read_json(path: Path):
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    """Write sorted, indented JSON; makes the folder if it is missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def check_version(a: argparse.Namespace) -> None:
    """Stop unless Claude Code has the version of study.json. From here on a.claude is the binary itself: an update that
    moves the usual link does not reach the running step."""
    a.claude = a.claude.resolve()
    got = call(a.claude, "--version").split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")


def check_login(a: argparse.Namespace) -> str:
    """The token. Stops, before an attempt is used up, if there is none or if another login would win."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        if name in os.environ:
            sys.exit(f"{name} is set; unset it, the sessions use the token of --token-file")
    if not (token := a.token_file.read_text().strip()):
        sys.exit("the token file is empty")
    return token


def check_frozen() -> None:
    """Stop unless manifest.lock.json is there and every file it pins is unchanged."""
    lock_file = STUDY_DIR / "manifest.lock.json"
    if not lock_file.is_file():
        sys.exit("not frozen: run ledger.py freeze and push the plan first")
    m = read_json(lock_file)
    pinned = {x["path"]: x["sha256"] for x in m["inputs"]} | m["protocol_lock"]["hashes"]
    bad = [f for f, h in sorted(pinned.items())
           if not (STUDY_DIR / f).is_file() or hashlib.sha256((STUDY_DIR / f).read_bytes()).hexdigest() != h]
    if bad:
        sys.exit("changed since the freeze: " + ", ".join(bad))


def lock(work: Path):
    """Hold W for this step. The sessions inherit the lock, so it also keeps a new step away from a session that outlived
    the step which started it."""
    work.mkdir(parents=True, exist_ok=True)
    f = open(work / "lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f"another step, or a session it left behind, still works in {work}")
    return f


def step_source(a: argparse.Namespace) -> None:
    """See `source` in the module docstring."""
    SOURCE.write_text(make_source(STUDY, a.datasets), encoding="utf-8")
    for name, data in read_json(SOURCE).items():
        print(name, len(data["paragraphs"]), "paragraphs and headings,", len(data["sections"]), "sections")


def start(a: argparse.Namespace, name: str, d: Path) -> subprocess.Popen:
    """Start one reader of the set `name` in the new attempt folder `d`."""
    data = read_json(SOURCE)
    with complete(d) as folder:
        (folder / "task").mkdir()
        make_task(STUDY, STUDY_DIR, a.datasets, data, name, folder / "task")
    cmd = [sys.executable, SCRIPTS / "sessions" / "run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out",
           "--token-file", a.token_file, "--prompt-file", STUDY_DIR / "inputs" / "prompts" / "reader_task.txt", "--model", PLAN["model"],
           "--effort", PLAN["effort"], "--tools", PLAN["tools"], "--timeout", PLAN["timeout_seconds"]]
    return subprocess.Popen([str(c) for c in cmd], pass_fds=[a.lock.fileno()])


def judge_attempt(d: Path, ids: set[str]) -> tuple[dict | None, dict | None, list[str]]:
    """(answers, log record, why it does not count) of a finished attempt."""
    log = log_record(d / "out") if (d / "out" / "session.json").is_file() else None
    why = log_problems(log, PLAN["model"])
    try:
        answers = read_json(d / "task" / "answers.json")
    except (OSError, ValueError):
        answers = None
    if not proper(answers, ids):
        why.append("an answer is missing or does not have the form that the prompt asks for")
    return answers, log, why


def step_read(a: argparse.Namespace) -> None:
    """See `read` in the module docstring."""
    check_frozen()
    check_version(a)
    token = check_login(a)
    data = read_json(SOURCE)
    names = list(STUDY["arms"])
    readers = {f"{n}/{i}": n for n in names for i in range(1, PLAN["readers"] + 1)}
    if a.again and a.again not in readers:
        sys.exit("--again takes one of: " + ", ".join(readers))
    drawn = {n: {i: p["address"] for i, p in draw(Source(data[n]), STUDY["drawing"], n, STUDY["documents"]["sets"][n]["form"] == "proposal").items()} for n in names}
    last = lambda r: max([int(p.name[8:]) for p in (a.work / "reading" / r).glob("attempt_?")], default=0)
    folder = lambda r, n: a.work / "reading" / r / f"attempt_{n}"
    running: list[subprocess.Popen] = []
    try:
        for r, n in readers.items():
            k = last(r)
            if k == 0 or r == a.again and k < PLAN["max_attempts"] and judge_attempt(folder(r, k), set(drawn[n]))[2]:
                print(f"{r}, attempt {k + 1}", flush=True)
                running.append(start(a, n, folder(r, k + 1)))
        for p in running:
            p.wait()
    finally:                                # this step was told to stop: the sessions must not go on alone
        for p in running:
            if p.poll() is None:
                p.terminate()
                p.wait()
    out = {n: {"paragraphs": drawn[n], "readers": [], "discarded": []} for n in names}
    bad = []
    for r, n in readers.items():
        for k in range(1, last(r) + 1):
            answers, log, why = judge_attempt(folder(r, k), set(drawn[n]))
            if not why:
                out[n]["readers"].append({"reader": r, "attempt": k, "log": log, "answers": answers})
            else:
                out[n]["discarded"].append({"reader": r, "attempt": k, "why": why, "log": log})
                print(f"{r}, attempt {k} does not count: {'; '.join(why)}", flush=True)
        if len([x for x in out[n]["readers"] if x["reader"] == r]) != 1:
            bad.append(r)
    if bad:
        sys.exit("no attempt that counts from: " + ", ".join(bad) + ". Remove the cause, then repeat with --again")
    check_public("raw_readings.json", json.dumps(out), token)
    for r in readers:
        for k in range(1, last(r) + 1):
            publish_log(folder(r, k) / "out" / "log.jsonl", STUDY_DIR / "outputs" / "logs" / f"{r.replace('/', '_reader_')}_attempt_{k}.jsonl", token)
    write_json(STUDY_DIR / "outputs" / "raw_readings.json", out)
    print("wrote outputs/raw_readings.json and the logs")


def check_sandbox(a: argparse.Namespace, task: Path, out: Path) -> None:
    """Stop if the sandbox shows the study, the clone or the home folder, lets an agent read a file outside, or does not
    let it read the documents and write its answers."""
    outside = STUDY_DIR / "study.json"
    outside.read_text()                                  # it can be read from here, so a failure inside means something
    hidden = [STUDY_DIR, STUDY_DIR.parents[1], Path.home(), a.work, a.datasets]
    tests = [(f"[ ! -e {shlex.quote(str(p))} ]", f"visible: {p}") for p in hidden]
    tests += [(f"! cat {shlex.quote(str(outside))} 2>/dev/null", "a file outside can be read"),
              ("! cat /work/../../proc/1/root/etc/shadow 2>/dev/null", "the system's files can be read"),
              ("[ $(find docs -name '*.md' | wc -l) = 12 ] && [ -s sheet.json ] && [ -s places.txt ] && [ -s reader.md ]", "the task is not complete"),
              ("echo x > answers.json && rm answers.json", "no answer can be written")]
    shell = "\n".join(f"{{ {test}; }} || {{ echo {shlex.quote(say)}; exit 1; }}" for test, say in tests)
    call(sys.executable, SCRIPTS / "sessions" / "run_session.py", "--claude", a.claude, "--task", task, "--out", out, "--timeout", 60, "--shell", shell)


def pretended(data: dict) -> dict:
    """Lists as two readers could write them: the same random places of the same document, a few of them named by one only."""
    r, out = random.Random(1), {}
    log = {"exit": 0, "ended": "success", "is_error": False, "refused_edits": 0, "answers_by_model": {PLAN["model"]: 1}, "seconds": 1, "list_price_usd": 0}
    for n in STUDY["arms"]:
        source = Source(data[n])
        drawn = draw(source, STUDY["drawing"], n, STUDY["documents"]["sets"][n]["form"] == "proposal")
        near = {i: [x["address"] for x in source.pars if x["doc"] == p["doc"] and x["kind"] == "par"] for i, p in drawn.items()}
        lists = {i: [{"place": x, "how": "needs", "why": "pretend"} for x in r.sample(near[i], min(3, len(near[i])))] for i in drawn}
        less = {i: x[1:] if int(i[1:]) % 10 == 0 else x for i, x in lists.items()}
        out[n] = {"paragraphs": {i: p["address"] for i, p in drawn.items()}, "discarded": [], "readers": [{"answers": x, "log": log} for x in (lists, less)]}
    return out


def step_check(a: argparse.Namespace) -> None:
    """See `check` in the module docstring."""
    check_version(a)
    if SOURCE.read_text(encoding="utf-8") != make_source(STUDY, a.datasets):
        sys.exit("inputs/source.json is not what the step source writes")
    print("the client has the planned version, and inputs/source.json fits the pinned commit")
    data = read_json(SOURCE)
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        t = Path(tmp)
        for n in STUDY["arms"]:
            (t / n).mkdir()
            make_task(STUDY, STUDY_DIR, a.datasets, data, n, t / n)
            check_sandbox(a, t / n, t / f"out_{n}")
        print("the sandbox hides the study, the clone and the home folder; a file outside cannot be read")
        copy = t / "study"
        shutil.copytree(STUDY_DIR, copy, ignore=shutil.ignore_patterns("outputs", "__pycache__"))
        write_json(copy / "outputs" / "raw_readings.json", pretended(data))
        runs = [(k, copy.with_name(f"seed_{k}")) for k in STUDY["determinism"]["pythonhashseeds"]]
        for _, d in runs:
            shutil.copytree(copy, d)
        started = [subprocess.Popen([sys.executable, str(d / "score_study.py"), "--study-dir", str(d)], env=os.environ | {"PYTHONHASHSEED": str(k)}) for k, d in runs]
        if any([p.wait() for p in started]):
            sys.exit("the scorer failed on the pretended lists")
        got = {(d / "outputs" / "score.json").read_bytes() for _, d in runs}
        if len(got) != 1:
            sys.exit("the score depends on the hash seed")
        s = json.loads(got.pop())
        if bad := [g for g, ok in s["gates"].items() if not ok and not g.endswith("hidden_share_limit_pass")]:
            sys.exit(f"the pretended lists should pass these gates: {', '.join(bad)}")
        for n, arm in s["arms"].items():
            print(f"pretended random places in {n}: {arm['kinds']}")
    print("every step works; nothing was written to outputs/")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run the study step by step; see the docstring of this file.")
    steps = {"source": (step_source, ("datasets",)), "check": (step_check, ("datasets", "claude", "work")),
             "read": (step_read, ("datasets", "claude", "work", "token_file"))}
    p.add_argument("step", choices=steps)
    for name in ("datasets", "claude", "token-file", "work"):
        p.add_argument("--" + name, type=Path)
    p.add_argument("--again", help="repeat this reader, such as common-paper/1, after an attempt that does not count")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    for n in needs:
        setattr(x, n, getattr(x, n).absolute())
    if x.work and x.work.is_relative_to(STUDY_DIR):
        p.error("--work must be outside the study folder")
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda n, _: sys.exit(f"stopped by signal {n}"))
    if x.work:
        x.lock = lock(x.work)
    run(x)
