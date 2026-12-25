#!/usr/bin/env python3
"""Run the study step by step. Standard library only. Settings are in study.json.

  study.py check    --work W --repo G --prosedag P --tool T --claude C                  no model
  study.py sessions --work W --repo G --prosedag P --tool T --claude C --token-file F [--limit N]
  study.py judge    --work W --repo G --tool T --claude C --token-file F
  study.py collect  --work W --repo G --tool T --token-file F                           -> outputs/

G is a git clone of the specification, P one of proseDAG, T a Python environment with prosedag, C the claude program, F a file
with its login, W a folder outside the repository.

sessions  Needs the study locked and committed. An attempt that does not count is repeated once, at the next call. The step stops
          after such an attempt, so that its cause can be found first.
judge     One session for each graph that leads to the place. It sees the paths, the change and the repair, and no length.
collect   Writes one record for each graph, the annotated copies and the logs. It counts nothing. score_study.py gives the verdict.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
ROOT = STUDY.parents[1]
FIRST = ROOT / "annotation-fidelity/01-needed-links/scripts"            # that study is finished: its files do not change
sys.dont_write_bytecode = True
sys.path[:0] = [str(STUDY), str(FIRST)]
from make_case import documents, git  # noqa: E402
from rules.readlog import log_problems, log_record, problems  # noqa: E402
from score_study import DECIDES, follow, moves  # noqa: E402
from sessions.prepare import complete  # noqa: E402
from sessions.prepare import git as git_bytes  # noqa: E402
from sessions.publish import check_public, plain_copy, publish_log  # noqa: E402

PLAN = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
CASE = json.loads((STUDY / "inputs/case.json").read_text(encoding="utf-8"))
CONFIG, PROMPTS = STUDY / "inputs/graph_config.json", STUDY / "inputs/prompts"
CLAIMS = {"depends_on": "{b} depends on {a}", "qualifies": "{b} limits {a}", "is limited by": "{a} limits {b}", "contains": "{b} contains {a}", "holds": "{b} contains {a}"}


def load(f: Path):
    return json.loads(f.read_text(encoding="utf-8"))


def save(f: Path, data) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def write_docs(repo: Path, to: Path) -> Path:
    """The documents before the change."""
    for name, text in documents(repo, PLAN["documents"]["before"]).items():
        f = to / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return to


def make_task(a, to: Path) -> None:
    """What the agent sees: docs/, graph_config.json and the skill."""
    write_docs(a.repo, to / "docs")
    shutil.copyfile(CONFIG, to / CONFIG.name)
    t = PLAN["tool"]
    for name in git_bytes(a.prosedag, "ls-tree", "-r", "--name-only", t["commit"], t["skill_folder"]).decode().split():
        f = to / ".claude" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(git_bytes(a.prosedag, "show", f"{t['commit']}:{name}"))


def sandbox(a, d: Path, plan: dict, *extra) -> int:
    cmd = [sys.executable, FIRST / "sessions/run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", plan["timeout_seconds"], *extra]
    return subprocess.run([str(c) for c in cmd]).returncode


def session(a, d: Path, plan: dict, prompt: str, *extra) -> int:
    return sandbox(a, d, plan, "--token-file", a.token_file, "--prompt-file", PROMPTS / prompt, "--model", plan["model"], "--effort", plan["effort"], "--tools", plan["tools"], *extra)


def attempts(f: Path) -> list[Path]:
    return sorted(f.glob("attempt_?"))


def read_copy(a, docs: Path, given: Path, out: Path) -> dict:
    """The record of an annotated copy, by scripts/collect.py."""
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([str(a.tool / "bin/python"), str(STUDY / "scripts/collect.py"), "--source", str(write_docs(a.repo, Path(tmp) / "source")), "--docs", str(docs),
                            "--config", str(CONFIG), "--given-config", str(given), "--out", str(out)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("collect.py failed:\n" + r.stderr)
    return load(out)


def leaks(log: Path) -> list[str]:
    """Words that exist only after the change, in something that a tool returned. What the agent itself writes does not count."""
    out = set()
    for line in log.read_text(encoding="utf-8", errors="replace").split("\n"):
        if '"tool_result"' in line:
            out |= {w for w in PLAN["documents"]["only_after_the_change"] if w in line}
    return sorted(out)


def attempt(a, d: Path) -> tuple[dict, list[str]]:
    """The record of an annotating attempt, and why it does not count."""
    if not (d / "out/session.json").is_file():
        return {}, ["interrupted"]
    plain_copy(d / "task/docs", d / "docs")
    r = read_copy(a, d / "docs", d / "task" / CONFIG.name, d / "raw.json") | {"attempt": d.name, "log": log_record(d / "out")}
    why = problems(r, PLAN["sessions"]["model"])
    if seen := leaks(d / "out/log.jsonl"):
        why.append("it saw text from after the change: " + ", ".join(seen))
    return r, why


def check_ready(a) -> None:
    """Stop unless the login, the version of the client, the lock and the history are in order."""
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    check_versions(a)
    if not (STUDY / "manifest.lock.json").is_file():
        sys.exit("lock the study first, with `ledger.py freeze`")


def check_versions(a) -> None:
    a.claude = a.claude.resolve()
    got = subprocess.run([str(a.claude), "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    tool = subprocess.run([str(a.tool / "bin/python"), "-I", "-c", "from importlib.metadata import version; print(version('prosedag'))"], capture_output=True, text=True, check=True).stdout.strip()
    if (got, tool) != (want := (PLAN["sessions"]["client_version"], PLAN["tool"]["version"])):
        sys.exit(f"claude and prosedag are {got} and {tool}, the plan says {want[0]} and {want[1]}")


# ---- the annotating sessions ----------------------------------------------------------

def step_sessions(a) -> None:
    check_ready(a)
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(STUDY)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the study first, so that the history shows what the sessions ran with:\n" + out)
    started = 0
    for i in range(1, PLAN["sessions"]["repeats"] + 1):
        f = a.work / "graph" / f"session_{i}"
        done = attempts(f)
        if done and (not attempt(a, done[-1])[1] or len(done) >= PLAN["sessions"]["max_attempts"]):
            continue
        if a.limit is not None and started >= a.limit:
            break
        started += 1
        d = f / f"attempt_{len(done) + 1}"
        with complete(d) as new:
            make_task(a, new / "task")
        print(f"session {i}, {d.name}", flush=True)
        session(a, d, PLAN["sessions"], "annotate.txt", "--tool", a.tool)
        if why := attempt(a, d)[1]:
            sys.exit(f"  does not count: {'; '.join(why)}. Find the cause, then call this step again")
    print(started, "sessions ran")


def graphs(a) -> tuple[list[dict], list[dict]]:
    """(records that count, attempts that do not)."""
    good, bad = [], []
    for i in range(1, PLAN["sessions"]["repeats"] + 1):
        for d in attempts(a.work / "graph" / f"session_{i}"):
            r, why = attempt(a, d)
            if why:
                bad.append({"id": str(i), "attempt": d.name, "why": why, "log": r.get("log")})
            else:
                good.append(r | {"id": str(i)})
    return good, bad


# ---- the judge ------------------------------------------------------------------------

def make_sheet(repo: Path, graph: dict) -> dict | None:
    """What the judge sees of one graph; None if it does not lead to the place."""
    found = follow(CASE, graph, DECIDES, PLAN["judging"]["max_paths"])
    if "paths" not in found:
        return None
    docs, why, most, d = documents(repo, PLAN["documents"]["before"]), moves(graph), PLAN["judging"]["max_passage_chars"], PLAN["documents"]
    name = {n: f"P{i}" for i, n in enumerate(sorted({n for p in found["paths"] for n in p}), 1)}

    def text(n: str) -> str:
        """The lines of a node, and its file. Long ones are cut around the lines that matter: changed ones and the place."""
        key = {tuple(x) for x in CASE["before"]["changed_lines"]} | {(p["file"], l) for p in [CASE["places"][DECIDES]["before"]] for l in range(p["lines"][0], p["lines"][1] + 1)}
        rows = [(f, l, docs[f].split("\n")[l - 1]) for f, l in graph["nodes"][n]["holds"]]
        if sum(len(r[2]) + 1 for r in rows) > most:
            hits = [i for i, r in enumerate(rows) if (r[0], r[1]) in key] or [0]
            keep, used = set(), 0
            for i in sorted(range(len(rows)), key=lambda i: (min(abs(i - h) for h in hits), i)):
                used += len(rows[i][2]) + 1
                if used > most:
                    break
                keep.add(i)
            rows = [r if i in keep else (r[0], r[1], None) for i, r in enumerate(rows)]
        out, last = [], None
        for f, _, t in rows:
            if t is None and last is not None or t is not None:
                out.append("[...]" if t is None else t)
            last = t
        return "\n".join(out)
    links = {}
    for p in found["paths"]:
        for x, y in zip(p, p[1:]):
            links[f"{x} | {y}"] = " / ".join(sorted({CLAIMS[r].format(a=name[x], b=name[y]) for r in why[x][y]}))
    diff = lambda old, new: git(repo, "diff", "--no-color", "--no-ext-diff", old, new, "--", d["folder"])
    return {"change": diff(d["before"], d["after"]), "repair": diff(d["repair"] + "^", d["repair"]),
            "passages": {name[n]: {"topic": graph["nodes"][n]["topic"], "file": graph["nodes"][n]["file"], "text": text(n)} for n in name},
            "links": links, "paths": {f"p{i}": [name[n] for n in p] for i, p in enumerate(found["paths"], 1)}}


def given(d: Path) -> tuple[dict, dict]:
    """What the judge sees, with short ids in place of the node names; and short id -> link."""
    ids = {f"l{i}": k for i, k in enumerate(sorted(d["links"]), 1)}
    return d | {"links": {i: d["links"][k] for i, k in ids.items()}}, ids


def read_judge(f: Path, sheet: dict) -> dict | None:
    """The answers with the names of the links, or None if one is missing or has another form."""
    shown, ids = given(sheet)
    try:
        got = load(f)
        if any(set(got[k]) != set(shown[k]) or any(x["answer"] not in ("yes", "no", "unclear") for x in got[k].values()) for k in ("links", "paths")):
            return None
        return {"links": {ids[i]: x for i, x in got["links"].items()}, "paths": got["paths"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def judged(a, i: str, sheet: dict) -> tuple[dict | None, list[Path], list[str]]:
    """(answers, attempts, why the last attempt does not count)."""
    done, why = attempts(a.work / "judge" / f"graph_{i}"), []
    for d in done:
        log = log_record(d / "out") if (d / "out/session.json").is_file() else None
        got, why = read_judge(d / "task/answers.json", sheet), log_problems(log, PLAN["judging"]["model"])
        if got and not why:
            return got | {"attempt": d.name, "log": log}, done, []
        why = why or ["an answer is missing or has another form"]
    return None, done, why


def step_judge(a) -> None:
    check_ready(a)
    for r in graphs(a)[0]:
        if not (sheet := make_sheet(a.repo, r["graph"])):
            print(f"graph {r['id']} does not lead to the place, so there is nothing to judge")
            continue
        got, done, _ = judged(a, r["id"], sheet)
        if got or len(done) >= PLAN["judging"]["max_attempts"]:
            continue
        d = a.work / "judge" / f"graph_{r['id']}" / f"attempt_{len(done) + 1}"
        with complete(d) as new:
            (new / "task").mkdir()
            shutil.copyfile(PROMPTS / "judge.md", new / "task/judge.md")
            save(new / "task/sheet.json", given(sheet)[0])
        print(f"judging graph {r['id']}, {d.name}", flush=True)
        session(a, d, PLAN["judging"], "judge_task.txt")
        if why := judged(a, r["id"], sheet)[2]:
            sys.exit(f"  does not count: {'; '.join(why)}. Find the cause, then call this step again")


# ---- the records ----------------------------------------------------------------------

def step_collect(a) -> None:
    good, bad = graphs(a)
    token = a.token_file.read_text().strip()
    for r in good:
        sheet = make_sheet(a.repo, r["graph"])
        r["judged"] = judged(a, r["id"], sheet)[0] if sheet else None
        d = a.work / "graph" / f"session_{r['id']}" / r["attempt"] / "docs"
        for f in (f for f in d.rglob("*") if f.is_file()):
            check_public(str(f), f.read_text(encoding="utf-8", errors="replace"), token)
        plain_copy(d, STUDY / "outputs/annotated" / f"session_{r['id']}")
        if sheet:
            save(STUDY / "outputs/judge_sheets" / f"graph_{r['id']}.json", sheet)
    for kind in ("graph", "judge"):
        for log in sorted((a.work / kind).glob("*/attempt_?/out/log.jsonl")):
            publish_log(log, STUDY / "outputs/logs" / f"{kind}_{log.parents[2].name}_{log.parents[1].name}.jsonl", token)
    raw = {"arms": {"names": [{"id": "1", "made_from": "inputs/case.json"}], "graph": good}, "attempts_that_do_not_count": bad}
    check_public("raw_results.json", json.dumps(raw), token)
    save(STUDY / "outputs/raw_results.json", raw)
    print(len(good), "graphs written,", len(bad), "attempts do not count")


# ---- the check before the lock ---------------------------------------------------------

def annotate(text: str, line: str, header: str, end: str = "", below: str = "") -> str:
    """Put a header into the one line `line`, a citation after it, and an edge line below it."""
    if text.count(line + "\n") != 1:
        sys.exit(f"the test copy does not find: {line}")
    signs = line[:len(line) - len(line.lstrip("#- "))]
    return text.replace(line + "\n", signs + header + " " + line[len(signs):] + end + "\n" + (f"\n{below}\n" if below else ""))


def check_reading(a, tmp: Path) -> None:
    """A copy annotated by this script: a removed rule <- the definition of an active builder <- the place. Two steps."""
    p = CASE["places"][DECIDES]["before"]
    for twice in (False, True):             # True: an ID exists twice, so the graph loads only after the repair
        docs = write_docs(a.repo, tmp / f"copy_{twice}")
        chain, net = docs / "beacon-chain.md", docs / p["file"]
        t = annotate(chain.read_text(encoding="utf-8"), "###### Modified `process_voluntary_exit`", "**Rule (Leaving) [@leave]:**")
        t = annotate(t, "#### New `is_active_builder`", "**Definition (Active) [@active]:**", below="> [edge: depends_on] -> @leave")
        t = annotate(t, "#### New `initiate_builder_exit`", "**Rule (Leaving):**" if twice else "**Rule (Starting to leave):**", below="> [edge: depends_on] -> @active")
        chain.write_text(t, encoding="utf-8")
        text = net.read_text(encoding="utf-8")
        first, last = (text.split("\n")[n - 1] for n in p["lines"])
        net.write_text(annotate(text, first, "**Rule (Bid):**").replace(last + "\n", last + " [-> @active (depends_on)]\n", 1), encoding="utf-8")
        r = read_copy(a, docs, CONFIG, tmp / "raw.json")
        f, sheet = follow(CASE, r["graph"], DECIDES), make_sheet(a.repo, r["graph"])
        held = {tuple(x) for x in r["graph"]["nodes"]["@rule:bid"]["holds"]}
        want = {(p["file"], n) for n in range(p["lines"][0], p["lines"][1] + 1)}
        gaps = sum(s["changed"] for s in CASE["before"]["sections"]) - 1
        ok = (held == want and r["loads"] and bool(r["repairs"]) == twice and r["config_untouched"] and not any(r["words_changed"].values()) and f["found"] == "the lines"
              and f["steps"] == 2 and f["sections"] == gaps + 3 and f["number_of_paths"] == 1 and len(sheet["links"]) == 2 and read_judge(tmp / "none", sheet) is None)
        if not ok:
            sys.exit(f"the test copy is not read as it should be (an ID twice: {twice}): " + json.dumps({k: v for k, v in r.items() if k != "graph"} | {"found": f, "held": sorted(held)}))


def step_check(a) -> None:
    check_versions(a)
    if subprocess.run([sys.executable, str(STUDY / "scripts/make_case.py"), "--repo", str(a.repo), "--check"]).returncode:
        sys.exit(1)
    a.work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        d = Path(tmp) / "one"
        make_task(a, d / "task")
        for f in (f for f in (d / "task").rglob("*") if f.is_file()):
            if seen := [w for w in PLAN["documents"]["only_after_the_change"] if w in f.read_text(encoding="utf-8", errors="replace")]:
                sys.exit(f"{f.name} of the task already holds {seen}")
        hidden = [STUDY, ROOT, Path.home(), a.work, a.repo, a.prosedag]
        tests = [(f"[ ! -e {shlex.quote(str(p))} ]", f"visible: {p}") for p in hidden] + [
            ("! ls -A /home /root /mnt /media 2>/dev/null | grep -q .", "another folder of the computer is visible"),
            ("[ ! -e .git ]", "the history is visible"),
            ("! ( echo x >> graph_config.json ) 2>/dev/null", "the config can be changed"),
            ("touch docs/x && rm docs/x", "the documents cannot be changed"),
            ("[ -f .claude/skills/prosedag/SKILL.md ]", "the skill is missing"),
            ("[ -s docs/light-client/fork.md ]", "a document is missing"),
            ("prosedag docs --config graph_config.json export --format json >/dev/null", "prosedag does not run")]
        shell = "\n".join(f"{{ {t}; }} || {{ echo {shlex.quote(say)}; exit 1; }}" for t, say in tests)
        if sandbox(a, d, {"timeout_seconds": 60}, "--tool", a.tool, "--shell", shell):
            sys.exit("the sandbox test failed")
        check_reading(a, Path(tmp))
    print("a copy with a known path gives the right list, the case file fits the clone, the task shows nothing from after the change, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "repo", "prosedag", "tool", "claude")), "sessions": (step_sessions, ("work", "repo", "prosedag", "tool", "claude", "token_file")),
             "judge": (step_judge, ("work", "repo", "tool", "claude", "token_file")), "collect": (step_collect, ("work", "repo", "tool", "token_file"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "repo", "prosedag", "tool", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).absolute())
    p.add_argument("--limit", type=int)
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
