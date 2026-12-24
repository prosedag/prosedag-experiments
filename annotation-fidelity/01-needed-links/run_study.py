#!/usr/bin/env python3
"""Run the study step by step. Standard library only. Settings come from study.json.

  run_study.py check    --datasets D --prosedag P --tool T --claude C --work W
  run_study.py sessions --datasets D --prosedag P --tool T --claude C --work W --token-file F
  run_study.py read     --datasets D --claude C --work W --token-file F
  run_study.py judge    --datasets D --claude C --work W --token-file F

check     Before the freeze. Calls no model. Compares versions and tests that the sandbox hides the
          answer key and the home folder. Then sends a stand-in copy (tests/pretend_copy.py) through
          every later step as if it were the sessions, in a temporary copy of this folder.
sessions  Needs a freeze. Runs the agent session. Writes outputs/raw_results.json, the annotated copy to
          outputs/annotated/ and the full log to outputs/logs/.
read      After the session. Draws the paragraphs. Each reader lists what they depend on, in a sandbox with
          the source documents and no graph. Writes outputs/raw_readings.json and the logs.
judge     After the session. Draws links of the graph and lets the judge answer in batches, each in a
          sandbox with only judge.md and its part of the sheet. Writes outputs/raw_judgements.json and the logs.

Needs Linux, bubblewrap (`bwrap`), git and Python 3.10 or later. D and P are git clones (read at the
commits in study.json), C the claude binary, F a file with the token that `claude setup-token` prints.
T is a Python environment with prosedag. The sandbox shows it under another path, so make it with
`uv venv --relocatable`. W is a folder outside this one: agents write there, and the ledger would take
any script of theirs for a part of the study. Only one step at a time can work in W.

What goes to outputs/ is public. Lines on the use of the Claude subscription are left out of the logs,
and a step stops before it copies anything that holds a token (scripts/sessions/publish.py).

Repeats. An attempt that does not count (`problems` in scripts/rules/readlog.py) is kept, listed under
"discarded" in raw_results.json and repeated, up to study.json["sessions"]["max_attempts"] in all, the
first one included. The step stops after such an attempt, so that its cause, such as a usage limit, can
be removed first. Call the step again to go on. An attempt that counts is never run again, whatever its
result. An attempt folder without session.json was interrupted, and is used up as well. The same holds
for each reader and each batch of the judge. These are also repeated if an answer is missing or does not
have the form that the prompt asks for.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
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
from judging.merge_judgements import ANSWERS  # noqa: E402
from rules.readlog import log_problems, log_record, problems  # noqa: E402
from sessions.prepare import complete, make_task, write_documents  # noqa: E402
from rules.reading import proper  # noqa: E402
from sessions.publish import check_public, plain_copy, publish_log  # noqa: E402

STUDY = json.loads((STUDY_DIR / "study.json").read_text(encoding="utf-8"))
MARKED = STUDY["marked_arm"]


def call(*cmd, **kw) -> str:
    """Run a command and return its output. Stops the study with its error output if it fails."""
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


def write_json(path: Path, data) -> None:
    """Write sorted, indented JSON; makes the folder if it is missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path: Path):
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def check_versions(a: argparse.Namespace) -> None:
    """Stop unless Claude Code, and prosedag if the step uses it, have the versions of study.json. From here on
    a.claude is the binary itself: an update that moves the usual link does not reach the running step."""
    a.claude = a.claude.resolve()
    found = [("claude", call(a.claude, "--version").split()[0], STUDY["sessions"]["client_version"])]
    if a.tool:
        code = "from importlib.metadata import version; print(version('prosedag'))"
        found.append(("prosedag", call(a.tool / "bin" / "python", "-I", "-c", code), STUDY["tool"]["version"]))
    for name, got, want in found:
        if got != want:
            sys.exit(f"{name} is {got}, the plan says {want}")


def check_login(a: argparse.Namespace) -> str:
    """The token. Stops, before an attempt is used up, if there is none or if another login would win."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        if name in os.environ:
            sys.exit(f"{name} is set; unset it, the sessions use the token of --token-file")
    if not (token := a.token_file.read_text().strip()):
        sys.exit(f"{a.token_file} is empty")
    return token


def lock(work: Path):
    """Hold W for this step. run_session.py inherits the lock, so it also keeps a new step away from a session
    that outlived the step which started it."""
    work.mkdir(parents=True, exist_ok=True)
    f = open(work / "lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f"another step, or a session it left behind, still works in {work}")
    return f


def check_frozen() -> None:
    """Stop unless manifest.lock.json is there and every file it pins is unchanged."""
    lock = STUDY_DIR / "manifest.lock.json"
    if not lock.is_file():
        sys.exit("not frozen: run ledger.py freeze and push the plan first")
    m = read_json(lock)
    pinned = {x["path"]: x["sha256"] for x in m["inputs"]} | m["protocol_lock"]["hashes"]
    bad = [f for f, h in sorted(pinned.items())
           if not (STUDY_DIR / f).is_file() or hashlib.sha256((STUDY_DIR / f).read_bytes()).hexdigest() != h]
    if bad:
        sys.exit("changed since the freeze: " + ", ".join(bad))


def sandbox(a: argparse.Namespace, task: Path, out: Path, plan: dict, prompt: Path, tool: bool) -> None:
    """Run one agent session with the settings of `plan`; how it ended is in out/session.json."""
    cmd = [sys.executable, SCRIPTS / "sessions" / "run_session.py", "--claude", a.claude, "--task", task, "--out", out,
           "--token-file", a.token_file, "--prompt-file", prompt, "--model", plan["model"], "--effort", plan["effort"],
           "--tools", plan["tools"], "--timeout", plan["timeout_seconds"], *(["--tool", a.tool] if tool else [])]
    p = subprocess.Popen([str(c) for c in cmd], pass_fds=[a.lock.fileno()])
    try:
        p.wait()
    finally:                                # this step was told to stop: the session must not go on alone
        if p.poll() is None:
            p.terminate()
            p.wait()


def collect(tool: Path, source: Path, docs: Path, out: Path, given_config: Path | None = None) -> dict:
    """Run scripts/sessions/collect.py on an annotated copy and return its record."""
    call(tool / "bin" / "python", SCRIPTS / "sessions" / "collect.py", "--source", source, "--docs", docs, "--config",
         STUDY_DIR / "inputs" / "graph_config.json", "--out", out,
         *(["--given-config", given_config] if given_config else []))
    return read_json(out)


def publish_logs(a: argparse.Namespace, folder: Path, name: str) -> None:
    """Copy the log of each attempt in `folder` to outputs/logs/<name>_attempt_<n>.jsonl."""
    for log in sorted(folder.glob("attempt_*/out/log.jsonl")):
        publish_log(log, STUDY_DIR / "outputs" / "logs" / f"{name}_{log.parents[1].name}.jsonl", a.token_file.read_text().strip())


def source_folder(a: argparse.Namespace) -> Path:
    """W/source with the documents; made on the first call."""
    if not (a.work / "source").is_dir():
        write_documents(STUDY, a.datasets, a.work / "source")
    return a.work / "source"


def agent_session(a: argparse.Namespace, source: Path, sid: str) -> tuple[dict, list[dict], Path]:
    """Session `sid`: the record that is scored, the discarded attempts, and the folder of the copy.
    Stops the step after a new attempt that does not count."""
    discarded: list[dict] = []
    for n in range(1, STUDY["sessions"]["max_attempts"] + 1):
        d = a.work / MARKED / f"session_{sid}" / f"attempt_{n}"
        if new := not d.exists():
            print(f"session {sid}, attempt {n}", flush=True)
            with complete(d) as folder:
                make_task(STUDY, STUDY_DIR, a.datasets, a.prosedag, folder / "task")
            sandbox(a, d / "task", d / "out", STUDY["sessions"], STUDY_DIR / "inputs" / "prompts" / f"{MARKED}.txt", True)
        plain_copy(d / "task" / "docs", d / "docs")
        if (d / "out" / "session.json").is_file():
            record = collect(a.tool, source, d / "docs", d / "raw.json", d / "task" / "graph_config.json")
            record |= {"id": sid, "log": log_record(d / "out")}
        else:
            record = {"id": sid}
        why = problems(record, STUDY["sessions"]["model"])
        if not why:
            break
        print(f"  does not count: {'; '.join(why)}", flush=True)
        if new:
            sys.exit("stopped; remove the cause, then call this step again")
        if n < STUDY["sessions"]["max_attempts"]:
            discarded.append({"id": sid, "attempt": n, "why": why, "log": record.get("log")})
    return record, discarded, d / "docs"


def step_sessions(a: argparse.Namespace) -> None:
    """See `sessions` in the module docstring."""
    check_frozen()
    check_versions(a)
    source, token = source_folder(a), check_login(a)
    raw: dict = {"arms": {MARKED: []}, "discarded": []}
    for i in range(1, STUDY["sessions"]["repeats"] + 1):
        record, discarded, docs = agent_session(a, source, str(i))
        raw["arms"][MARKED].append(record)
        raw["discarded"] += discarded
        for f in sorted(p for p in docs.rglob("*") if p.is_file()):
            check_public(str(f), f.read_text(encoding="utf-8", errors="replace"), token)
        publish_logs(a, a.work / MARKED / f"session_{i}", f"session_{i}")
        plain_copy(docs, STUDY_DIR / "outputs" / "annotated" / f"session_{i}")
    check_public("raw_results.json", json.dumps(raw), token)
    write_json(STUDY_DIR / "outputs" / "raw_results.json", raw)
    print("wrote outputs/raw_results.json; next: read, judge")


def judge_sheet(study_dir: Path, source: Path, raw: Path, to: Path) -> list[dict]:
    """Draw the links with scripts/judging/judge_sheet.py. Writes sheet.json and secret.json to `to`."""
    to.mkdir(parents=True, exist_ok=True)
    print(call(sys.executable, SCRIPTS / "judging" / "judge_sheet.py", "--study-dir", study_dir, "--source", source, "--raw", raw,
               "--sheet", to / "sheet.json", "--secret", to / "secret.json"))
    return read_json(to / "sheet.json")


def reader_sheet(study_dir: Path, source: Path, to: Path) -> dict:
    """Draw the paragraphs with scripts/reading/reader_sheet.py. Returns what stands behind each id."""
    print(call(sys.executable, SCRIPTS / "reading" / "reader_sheet.py", "--study-dir", study_dir, "--source", source, "--to", to))
    return read_json(to / "drawn.json")


def batches(sheet: list[dict]) -> list[list[dict]]:
    """The sheet in study.json["judging"]["batches"] parts of nearly equal size, in order."""
    n = STUDY["judging"]["batches"]
    return [sheet[len(sheet) * i // n:len(sheet) * (i + 1) // n] for i in range(n)]


def answered(path: Path, part: list[dict]) -> bool:
    """Does this file hold a yes, no or unclear for each item of the part, and nothing for any other?"""
    try:
        got = read_json(path)
    except (OSError, ValueError):
        return False
    return (isinstance(got, dict) and set(got) == {x["id"] for x in part}
            and all(isinstance(x, dict) and x.get("answer") in ANSWERS for x in got.values()))


def ask(a: argparse.Namespace, to: Path, name: str, plan: dict, prompt: str, fill, good) -> tuple[dict, list[dict]]:
    """Let a reader or the judge answer one sheet. `fill` puts the files into the new task folder, `good` says
    whether an answer file is complete. Returns the record of the attempt that counts and the discarded ones, and
    copies the answers to `to`/answers_<name>.json. Stops the step after a new attempt that does not count."""
    discarded: list[dict] = []
    for n in range(1, plan["max_attempts"] + 1):
        d = to / name / f"attempt_{n}"
        if new := not d.exists():
            print(f"{name}, attempt {n}", flush=True)
            with complete(d) as folder:
                (folder / "task").mkdir()
                fill(folder / "task")
            sandbox(a, d / "task", d / "out", plan, STUDY_DIR / "inputs" / "prompts" / prompt, False)
        log = log_record(d / "out") if (d / "out" / "session.json").is_file() else None
        why = log_problems(log, plan["model"])
        if not good(d / "task" / "answers.json"):
            why.append("an answer is missing or does not have the form that the prompt asks for")
        if not why:
            shutil.copyfile(d / "task" / "answers.json", to / f"answers_{name}.json")
            return {"sheet": name, "attempt": n, "log": log}, discarded
        print(f"  does not count: {'; '.join(why)}", flush=True)
        discarded.append({"sheet": name, "attempt": n, "why": why, "log": log})
        if new:
            sys.exit("stopped; remove the cause, then call this step again")
    sys.exit(f"{name} has no attempt that counts; see {to / name}")


def after_session(a: argparse.Namespace) -> tuple[str, Path]:
    """The token and the raw results. Stops before the session is over: until then, nothing that the readers or
    the judge write may be public, because the agent could find it."""
    check_frozen()
    check_versions(a)
    token, raw = check_login(a), STUDY_DIR / "outputs" / "raw_results.json"
    if not raw.is_file():
        sys.exit("run the step sessions first")
    return token, raw


def step_read(a: argparse.Namespace) -> None:
    """See `read` in the module docstring. The sheet is drawn again at each call and is always the same."""
    token, _ = after_session(a)
    to, plan, source, prompts = a.work / "reading", STUDY["reading"], source_folder(a), STUDY_DIR / "inputs" / "prompts"
    drawn = reader_sheet(STUDY_DIR, source, to)

    def fill(task: Path) -> None:
        """What a reader sees: the rules, the paragraphs, the list of addresses and the source documents."""
        shutil.copyfile(prompts / "reader.md", task / "reader.md")
        for name in ("sheet.json", "places.txt"):
            shutil.copyfile(to / name, task / name)
        shutil.copytree(source, task / "docs")

    def good(path: Path) -> bool:
        """Does the file hold a proper list for each paragraph?"""
        try:
            return proper(read_json(path), set(drawn))
        except (OSError, ValueError):
            return False

    out: dict = {"paragraphs": drawn, "readers": [], "discarded": []}
    for i in range(1, plan["readers"] + 1):
        record, discarded = ask(a, to, f"reader_{i}", plan, "reader_task.txt", fill, good)
        out["readers"].append(record | {"answers": read_json(to / f"answers_reader_{i}.json")})
        out["discarded"] += discarded
    check_public("raw_readings.json", json.dumps(out), token)
    for i in range(1, plan["readers"] + 1):
        publish_logs(a, to / f"reader_{i}", f"reader_{i}")
    write_json(STUDY_DIR / "outputs" / "raw_readings.json", out)
    print("wrote outputs/raw_readings.json")


def step_judge(a: argparse.Namespace) -> None:
    """See `judge` in the module docstring. The sheet is drawn again at each call and is always the same."""
    token, raw = after_session(a)
    to, plan, prompts = a.work / "judging", STUDY["judging"], STUDY_DIR / "inputs" / "prompts"
    done: dict = {"judges": [], "discarded": []}
    for i, part in enumerate(batches(judge_sheet(STUDY_DIR, source_folder(a), raw, to)), 1):

        def fill(task: Path) -> None:
            """What the judge sees: the rules and its part of the sheet."""
            shutil.copyfile(prompts / "judge.md", task / "judge.md")
            write_json(task / "sheet.json", part)

        record, discarded = ask(a, to, f"batch_{i}", plan, "judge_task.txt", fill, lambda path: answered(path, part))
        done["judges"].append(record)
        done["discarded"] += discarded
    write_json(to / "judges.json", done)
    draft = to / "raw_judgements.json"
    print(merge(to, draft))
    check_public(str(draft), draft.read_text(encoding="utf-8"), token)
    for i in range(1, plan["batches"] + 1):
        publish_logs(a, to / f"batch_{i}", f"judge_batch_{i}")
    shutil.copyfile(draft, STUDY_DIR / "outputs" / "raw_judgements.json")
    print("wrote outputs/raw_judgements.json")


def merge(work: Path, out: Path) -> str:
    """Join the judge's answers in `work` to `out`."""
    n = STUDY["judging"]["batches"]
    return call(sys.executable, SCRIPTS / "judging" / "merge_judgements.py", "--secret", work / "secret.json", "--answers",
                *(work / f"answers_batch_{i}.json" for i in range(1, n + 1)), "--judges", work / "judges.json", "--out", out)


def check_sandbox(a: argparse.Namespace, task: Path, out: Path) -> None:
    """Stop if the sandbox shows the study, the clones or the home folder, lets the agent change the
    config, or does not let it work on the documents with prosedag."""
    hidden = [STUDY_DIR, Path.home(), a.work, a.datasets, a.prosedag]
    tests = [(f"[ ! -e {shlex.quote(str(p))} ]", f"visible: {p}") for p in hidden]
    tests += [("! ( echo x >> graph_config.json ) 2>/dev/null", "the config can be changed"),
              ("touch docs/x && rm docs/x", "the documents cannot be changed"),
              ("[ -f .claude/skills/prosedag/SKILL.md ]", "the skill is missing"),
              ("prosedag docs --config graph_config.json export --format json >/dev/null", "prosedag does not run")]
    shell = "\n".join(f"{{ {test}; }} || {{ echo {shlex.quote(say)}; exit 1; }}" for test, say in tests)
    call(sys.executable, SCRIPTS / "sessions" / "run_session.py", "--claude", a.claude, "--task", task, "--out", out, "--tool", a.tool,
         "--timeout", 60, "--shell", shell)


def step_check(a: argparse.Namespace) -> None:
    """See `check` in the module docstring."""
    check_versions(a)
    print("versions are those of the plan")
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        t = Path(tmp)
        make_task(STUDY, STUDY_DIR, a.datasets, a.prosedag, t / "task")
        check_sandbox(a, t / "task", t / "sandbox")
        print("the sandbox hides the study, the clones and the home folder")
        copy = t / "study"
        shutil.copytree(STUDY_DIR, copy, ignore=shutil.ignore_patterns("outputs", "__pycache__"))
        call(sys.executable, STUDY_DIR / "tests" / "pretend_copy.py", "--docs", t / "task" / "docs", "--to", t / "pretend")
        record = collect(a.tool, t / "task" / "docs", t / "pretend", t / "pretend.json")
        model, n = STUDY["sessions"]["model"], STUDY["sessions"]["repeats"]
        log = {"exit": 0, "ended": "success", "is_error": False, "refused_edits": 0, "answers_by_model": {model: 1}}
        pretend = [record | {"id": str(i), "log": log, "config_untouched": True} for i in range(1, n + 1)]
        raw = copy / "outputs" / "raw_results.json"
        write_json(raw, {"arms": {MARKED: pretend}, "discarded": []})
        by = lambda model: log | {"answers_by_model": {model: 1}}
        to = t / "judging"
        sheet = judge_sheet(copy, t / "task" / "docs", raw, to)
        planted = {x["id"] for x in read_json(to / "secret.json") if x["planted"]}
        for i, part in enumerate(batches(sheet), 1):
            write_json(to / f"answers_batch_{i}.json", {x["id"]: {"answer": "no" if x["id"] in planted else "yes", "reason": "pretend"} for x in part})
        write_json(to / "judges.json", {"discarded": [], "judges": [{"log": by(STUDY["judging"]["model"])}] * STUDY["judging"]["batches"]})
        print(merge(to, copy / "outputs" / "raw_judgements.json"))
        drawn, entries = reader_sheet(copy, t / "task" / "docs", t / "reading"), read_json(STUDY_DIR / "inputs" / "answer_key.json")["entries"]
        lists = {i: [{"place": e["target"], "how": "needs", "why": "pretend"} for e in entries if (e["file"], e["line"]) == (p["file"], p["line"])]
                 for i, p in drawn.items()}
        write_json(copy / "outputs" / "raw_readings.json", {"paragraphs": drawn, "discarded": [], "readers": [
            {"log": by(STUDY["reading"]["model"]), "answers": lists}] * STUDY["reading"]["readers"]})
        got = set()
        for seed in STUDY["determinism"]["pythonhashseeds"]:
            call(sys.executable, copy / "score_study.py", "--study-dir", copy, env=os.environ | {"PYTHONHASHSEED": str(seed)})
            got.add((copy / "outputs" / "score.json").read_bytes())
        s = json.loads(got.pop())
        if got:
            sys.exit("the score depends on the hash seed")
        want = set(s["gates"]) - {"min_written_links_pass", "min_needed_links_pass"}      # the stand-in has few links
        if bad := sorted(g for g in want if not s["gates"][g]):
            sys.exit(f"the pretended sessions should pass these gates: {', '.join(bad)}")
    print("every step works; nothing was written to outputs/")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run the study step by step; see the docstring of this file.")
    steps = {"check": (step_check, ("datasets", "prosedag", "tool", "claude")),
             "sessions": (step_sessions, ("datasets", "prosedag", "tool", "claude", "token_file")),
             "read": (step_read, ("datasets", "claude", "token_file")),
             "judge": (step_judge, ("datasets", "claude", "token_file"))}
    p.add_argument("step", choices=steps)
    for name in ("datasets", "prosedag", "tool", "claude", "token-file"):
        p.add_argument("--" + name, type=Path)
    p.add_argument("--work", type=Path, required=True)
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    for n in (*needs, "work"):
        setattr(x, n, getattr(x, n).absolute())
    if x.work.is_relative_to(STUDY_DIR):
        p.error("--work must be outside the study folder")
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda n, _: sys.exit(f"stopped by signal {n}"))
    x.lock = lock(x.work)
    run(x)
