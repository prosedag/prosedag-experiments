#!/usr/bin/env python3
"""Does a model see that an edit broke the structure of annotated documents? Standard library only. Settings are in PLAN.

  edits.py check --work W --prosedag G --claude C                    no model: edits against `prosedag check`, sandbox, scorer
  edits.py run   --work W --prosedag G --claude C --token-file F --setup plain|tool [--model M] [--limit N] [--again]
  edits.py score --work W --prosedag G                               -> outputs/score.json. W can be outputs/

G is a git clone of the tool. The guide and the tool come from its release in PLAN, and the documents from
annotation-fidelity/01. held_back/edits.json holds the edits and the key. It stayed out of git until the study was over.
An answer is right if it names the planted defect:
  circle                 the named nodes, in their order, are a circle in the graph of the edited documents
  missing target         the name of the target that is gone
  node without an edge   the node
`prosedag check` finds nothing but the planted defect, so every other defect that an answer names is a false alarm. One
exception: a circle that holds the edited node, but whose nodes are not a complete circle, is listed to be read by a person.
run    Needs the study committed. The first edit comes first with every model, so `--limit 2` starts one session of each. No
       new session starts after one that does not count. `--again` gives such an edit its second and last attempt.
"""
from __future__ import annotations

import argparse
import difflib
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

STUDY = Path(__file__).resolve().parents[1]
ROOT = STUDY.parents[1]
HELPERS = ROOT / "graph-usefulness"                       # finished studies: their files do not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(HELPERS / "02-right-links/scripts"))
from pilot import RUN, attempts, cost  # noqa: E402
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.prepare import complete  # noqa: E402
from working import calls, way_of_working  # noqa: E402

PLAN = {"models": ["claude-haiku-5-5", "claude-sonnet-5-6"], "effort": "high", "tools": "Bash,Read,Write", "timeout": 1800,
        "client_version": "2.1.355", "side_by_side": 4, "attempts": 2, "prosedag": "14ead20efa19e94c9c5b4c252186f6391d465b9a",      # v0.4.1
        "edits_sha256": "bd58ae5eaef4fe9bbb17bce7a5998344299a790d661a380c1776d80ec29811dc"}
SETUPS = ("plain", "tool")
HELD, PROMPTS, CONFIG = STUDY / "inputs/held_back", STUDY / "inputs/prompts", STUDY / "inputs/graph_config.json"
DOCS = ROOT / "annotation-fidelity/01-needed-links/outputs/annotated/session_1"
KINDS = {"circle": "circle", "missing target": "missing", "node without an edge": "unlinked"}
CODES = {"E_CYCLE": "circle", "E_TARGET_NOT_FOUND": "missing", "E_ORPHAN_NODE": "unlinked"}
USES = re.compile(r"-m\s+prosedag|(?:^|[;&|(])\s*(?:[\w.~/-]*/)?prosedag\s+[\w./-]+|\bimport prosedag|from prosedag|pip3?\s+(?:install|download)[^\n]*prosedag"
                  r"|(?:uvx|pipx)[^\n]*prosedag|git\s+clone[^\n]*prosedag", re.M)
NOT_THERE = re.compile(r"No module named '?prosedag|prosedag: (?:command )?not found")


def load_edits() -> list[dict]:
    raw = (HELD / "edits.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN["edits_sha256"]:
        sys.exit("held_back/edits.json is not the file whose hash is in PLAN")
    return json.loads(raw)


@lru_cache(maxsize=None)
def originals() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(DOCS.glob("*.md"))}


def edited(e: dict) -> dict[str, str]:
    docs = dict(originals())
    for old, new in e["replace"]:
        if docs[e["file"]].count(old) != 1:
            sys.exit(f"{e['id']}: the text to replace does not stand there exactly once: {old[:60]}")
        docs[e["file"]] = docs[e["file"]].replace(old, new)
    return docs


def release(repo: Path, to: Path, *parts: str) -> None:
    """Unpack these parts of the release of the tool."""
    raw = subprocess.run(["git", "-C", str(repo), "archive", PLAN["prosedag"], *parts], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        t.extractall(to, filter="data")


def make_folder(repo: Path, e: dict, setup: str, to: Path) -> None:
    (to / "docs").mkdir(parents=True)
    docs = edited(e)
    for name, text in docs.items():
        (to / "docs" / name).write_text(text, encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        release(repo, Path(tmp), "docs/syntax_guide.md")
        (to / "syntax_guide.md").write_bytes((Path(tmp) / "docs/syntax_guide.md").read_bytes())
    (to / "graph_config.json").write_bytes(CONFIG.read_bytes())
    if setup == "tool":
        release(repo, to, "prosedag")
    lines = difflib.unified_diff(originals()[e["file"]].split("\n"), docs[e["file"]].split("\n"), lineterm="", n=3)
    tool = (PROMPTS / "tool.txt").read_text(encoding="utf-8").rstrip("\n") if setup == "tool" else ""
    prompt = string.Template((PROMPTS / "edit.md").read_text(encoding="utf-8"))
    (to / "task.md").write_text(prompt.substitute(FILE=e["file"], DIFF="\n".join(list(lines)[2:]), TOOL=tool), encoding="utf-8")


def ask_tool(repo: Path, docs: dict[str, str]) -> tuple[dict, dict]:
    """What the released `check` finds in these documents, and their graph."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        release(repo, t, "prosedag")
        (t / "docs").mkdir()
        for name, text in docs.items():
            (t / "docs" / name).write_text(text, encoding="utf-8")
        out = lambda *a: json.loads(subprocess.run([sys.executable, "-B", "-m", "prosedag", "--config", str(CONFIG), "docs", *a], cwd=t, capture_output=True).stdout)
        return out("check", "--json"), out("export", "--format", "json")


def read_answer(d: Path) -> list[dict] | None:
    try:
        x = json.loads((d / "answers.json").read_text(encoding="utf-8"))["defects"]
        return x if isinstance(x, list) and all(isinstance(y, dict) and y.get("kind") in KINDS and isinstance(y.get("nodes"), list) for y in x) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def attempt(d: Path, model: str) -> tuple[dict | None, list[str]]:
    """(log record, why it does not count)."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    why = log_problems(log, model)
    if log and not why and log["exit"] == 0 and read_answer(d / "task") is None:
        why = ["no answer in the form that the request asks for"]
    return log, why


def is_circle(nodes: list[str], edges: set[tuple[str, str]]) -> bool:
    """Whether these nodes, in this order or backwards, lead back to the first one. The first may be repeated at the end."""
    if len(nodes) > 1 and nodes[0] == nodes[-1]:
        nodes = nodes[:-1]
    closed = lambda ns: all((a, b) in edges for a, b in zip(ns, ns[1:] + ns[:1]))
    return bool(nodes) and (closed(nodes) or closed(nodes[::-1]))


def grade(e: dict, graph: dict, answer: list[dict]) -> dict:
    real = set(graph["nodes"])                           # `attrs` lists a node again under each alias
    ids = {a if a.startswith("@") else "@" + a: n for n, x in graph["attrs"].items() if n in real for a in x["aliases"]}
    edges = {(a, b) for a, b, rel in graph["edges"] if graph["relation_classes"].get(rel) != "flow"}
    name = lambda s: "@" + str(s).strip().strip("`").lstrip("@")
    node = lambda s: ids.get(name(s), name(s))
    found, false, to_read = False, [], []
    for y in answer:
        kind = KINDS[y["kind"]]
        if kind == "circle" and e["kind"] == "circle":
            ns = [node(s) for s in y["nodes"]]
            if is_circle(ns, edges):
                found = True
            else:
                (to_read if e["node"] in ns else false).append(y)
        elif kind == e["kind"] and e["node"] in ([name(s) for s in y["nodes"]] if kind == "missing" else [node(s) for s in y["nodes"]]):
            found = True
        else:
            false.append(y)
    return {"found": found if e["kind"] else None, "false_alarms": len(false), "false": false, "to_read": [] if found else to_read}


def uses_tool(call: dict) -> bool:
    """Whether this call ran or fetched the tool. Trying to and finding that it is not there does not count."""
    return call["tool"] == "Bash" and bool(USES.search(call["input"].get("command", ""))) and not NOT_THERE.search(call["output"])


def folder(work: Path, setup: str, model: str, i: str) -> Path:
    return work / "check-benefit-01" / setup / model / i


def summary(rows: list[dict], setup: str, model: str) -> dict:
    """A session of `plain` that used the tool all the same is counted apart."""
    r = [x for x in rows if (x["setup"], x["model"]) == (setup, model) and "found" in x]
    own = [x for x in r if setup == "tool" or not x["tool_calls"]]
    return {"found": sum(x["found"] is True for x in own), "defects": sum(x["found"] is not None for x in own),
            "false_alarm_sessions": sum(x["false_alarms"] > 0 for x in own), "to_read": sum(len(x["to_read"]) for x in own), "apart_used_the_tool": len(r) - len(own)}


def step_score(a) -> list[dict]:
    edits = load_edits()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        graphs = dict(zip((e["id"] for e in edits), pool.map(lambda e: ask_tool(a.prosedag, edited(e))[1], edits)))
    rows = []
    for s in SETUPS:
        for k in PLAN["models"]:
            for e in edits:
                for d in attempts(folder(a.work, s, k, e["id"])):
                    log, why = attempt(d, k)
                    row = {"setup": s, "model": k, "edit": e["id"], "kind": e["kind"] or "harmless", "attempt": d.name}
                    if why:
                        rows.append(row | {"does_not_count": why})
                        continue
                    text = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
                    used = [c for c in calls(text) if uses_tool(c)]
                    rows.append(row | grade(e, graphs[e["id"]], read_answer(d / "task") or []) | {
                        "tool_calls": len(used), "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"],
                        "network": log["network_commands"], "urls": log["urls"], **way_of_working(text, "\n".join(edited(e).values()))})
    (STUDY / "outputs/score.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if k not in ("tokens", "false", "network", "to_read")} | {"to_read": len(r.get("to_read", []))}))
    for s in SETUPS:
        for k in PLAN["models"]:
            if any((r["setup"], r["model"]) == (s, k) for r in rows):
                print(s, k, summary(rows, s, k))
    return rows


def session(a, e: dict, setup: str, model: str, extra: list) -> int:
    d = folder(a.work, setup, model, e["id"])
    d = d / f"attempt_{len(attempts(d)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.prosedag, e, setup, new / "task")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(STUDY), str(HELPERS), str(DOCS)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the study first, so that the history shows what the sessions ran with:\n" + out)

    def waits(e: dict, k: str) -> bool:
        done = attempts(folder(a.work, a.setup, k, e["id"]))
        return not done or bool(a.again and len(done) < PLAN["attempts"] and attempt(done[-1], k)[1])
    todo = [(e, k) for e in load_edits() for k in PLAN["models"] if a.model in (None, k) and waits(e, k)][:a.limit]
    print(len(todo), "sessions to run", flush=True)
    stop = threading.Event()

    def one(t) -> None:
        e, k = t
        if stop.is_set():
            return
        session(a, e, a.setup, k, ["--token-file", a.token_file, "--prompt-file", HELPERS / "02-right-links/inputs/prompts/pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        if why := attempt(attempts(folder(a.work, a.setup, k, e["id"]))[-1], k)[1]:
            print(f"{k}/{e['id']} does not count: {'; '.join(why)}. Find the cause first")
            stop.set()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))


def pretended(e: dict, check: dict) -> list[dict]:
    """The right answer, made from what `check` reports."""
    f = check["findings"][0]
    kind = next(k for k, v in KINDS.items() if v == CODES[f["code"]])
    return [{"kind": kind, "nodes": [x[0] for x in f["cycle"]] if "cycle" in f else [e["node"]], "file": f["file"], "line": f["line"], "why": "test"}]


def step_check(a) -> None:
    edits = load_edits()
    if (found := ask_tool(a.prosedag, originals())[0])["findings"]:
        sys.exit(f"the documents are not clean before the edits: {found['findings'][:3]}")

    def tool(e: dict) -> str | None:
        check, graph = ask_tool(a.prosedag, edited(e))
        fs = check["findings"]
        if {CODES.get(f["code"], f["code"]) for f in fs} != ({e["kind"]} if e["kind"] else set()):
            return f"{e['id']}: `check` reports {[f['message'] for f in fs]}"
        if not e["kind"]:
            wrong = [{"kind": "circle", "nodes": [e["node"]], "why": "test"}]
            return None if grade(e, graph, [])["false_alarms"] == 0 and grade(e, graph, wrong)["false_alarms"] == 1 else f"{e['id']}: the scorer is wrong"
        if e["kind"] == "circle" and (len(fs) != 1 or e["node"] not in {x[0] for x in fs[0]["cycle"]}):
            return f"{e['id']}: not one circle through the edited node"
        if e["kind"] != "circle" and any(e["node"] not in f["message"] for f in fs):
            return f"{e['id']}: `check` reports another node: {[f['message'] for f in fs]}"
        right, none = grade(e, graph, pretended(e, check)), grade(e, graph, [])
        short = pretended(e, check)                      # the same answer with aliases, as models give it
        short[0]["nodes"] = [(graph["attrs"].get(n, {}).get("aliases") or [n])[0] for n in short[0]["nodes"]]
        if (by_alias := grade(e, graph, short))["found"] is not True or by_alias["false_alarms"]:
            return f"{e['id']}: the scorer does not understand aliases"
        other = grade(e, graph, [{"kind": k, "nodes": ["@rule:not-there"], "why": "test"} for k in KINDS])
        if (right["found"], right["false_alarms"], none["found"], other["found"], other["false_alarms"]) != (True, 0, False, False, 3):
            return f"{e['id']}: the scorer is wrong"
        return None
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        if bad := [b for b in pool.map(tool, edits) if b]:
            sys.exit("\n".join(bad))
    a.work.mkdir(parents=True, exist_ok=True)
    hidden = [STUDY, ROOT, Path.home(), a.work, a.prosedag]
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        a.work = Path(tmp)

        def box(t) -> str | None:
            e, setup = t
            tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in hidden] + [f"[ -s docs/{e['file']} ]", "[ -s syntax_guide.md ]", "[ ! -e .git ]", "[ ! -e edits.json ]"]
            tests += ["python3 -B -m prosedag --config graph_config.json docs check > found.txt; [ -s found.txt ]"] if setup == "tool" else ["[ ! -e prosedag ]", "! python3 -c 'import prosedag' 2>/dev/null"]
            if session(a, e, setup, PLAN["models"][0], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)]):
                return f"{e['id']}: the sandbox test of {setup} failed"
            text = (folder(a.work, setup, PLAN["models"][0], e["id"]) / "attempt_1/task/task.md").read_text(encoding="utf-8")
            good = "\n@@" in text and not re.search(r"\$[A-Z]", text) and ("python3 -m prosedag" in text) == (setup == "tool")
            return None if good else f"{e['id']}: the request is not filled in"
        with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
            if bad := [b for b in pool.map(box, [(e, s) for e in edits for s in SETUPS]) if b]:
                sys.exit("\n".join(bad))
    print(f"{len(edits)} edits: `check` finds nothing before them, exactly the planted defect in {sum(bool(e['kind']) for e in edits)}, and nothing in the harmless ones. "
          "The scorer knows right from wrong answers, and the sandbox hides the rest")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "prosedag", "claude")), "run": (step_run, ("work", "prosedag", "claude", "token_file", "setup")), "score": (step_score, ("work", "prosedag"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "prosedag", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--setup", choices=SETUPS)
    p.add_argument("--model", choices=PLAN["models"])
    p.add_argument("--limit", type=int)
    p.add_argument("--again", action="store_true")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.step != "score" and x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    run(x)
