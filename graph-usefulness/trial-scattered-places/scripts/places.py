#!/usr/bin/env python3
"""Does Haiku find the places that a new rule makes out of date? Two sessions, and two more if both miss a section. Standard library only.

  places.py check  --work W --docs D --claude C                    no model: documents, key, sandbox
  places.py run    --work W --docs D --claude C --token-file F [--sessions N]     runs those of 1 to N that are missing
  places.py sheet  --work W --docs D                               -> W/sheet.json: every entry, its quotes checked, for the grades
  places.py score  --work W --docs D                               needs W/grades.json: {"<session>": {"<entry>": ["P01", ...] or "right", "open", "not needed"}}
  places.py publish --work W --docs D --token-file F               answers, logs, grades and scores of the sessions -> outputs/

W is a folder outside the repository. D holds the 27 files as of 2024-04-15, built with prosedag-datasets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TRIAL = Path(__file__).resolve().parents[1]
ROOT = TRIAL.parents[1]
ONE = TRIAL.parent / "01-room-for-links/scripts"        # finished: it does not change
sys.dont_write_bytecode = True
sys.path.insert(0, str(ONE))
from rules.readlog import log_problems, log_record  # noqa: E402
from sessions.publish import check_public, publish_log  # noqa: E402

PLAN = {"model": "claude-haiku-5-5", "effort": "high", "tools": "Bash,Read,Write", "timeout": 1800, "client_version": "2.1.355", "files": 27,
        "sha256": "0d7ea4e2721a6e65651f419f4462cea06cb9552a3dfac4b3a97dc77afa52e681"}
NOT_ALLOWED = re.compile(r"ecfr|federalregister|govinfo|law\.cornell|faa\.gov|prosedag", re.I)
FIELDS = {"places": ("file", "section", "paragraph", "quote", "change", "part_38_quote", "why", "sure"), "left_out": ("file", "section", "quote", "why")}
MANY, ENOUGH = 3, 7


def key() -> dict:
    raw = (TRIAL / "held_back/key.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN["sha256"]:
        sys.exit("held_back/key.json is not the file whose hash is in PLAN")
    return json.loads(raw)


def core(k: dict) -> dict[str, list[str]]:
    """{section: its places} for the places that count for the decision."""
    out: dict[str, list[str]] = {}
    for p in k["places"]:
        if p["needed_by_the_request"] == "yes":
            out.setdefault(p["section"], []).append(p["id"])
    return out


def flat(text: str) -> str:
    return " ".join(str(text).split())


def quoted(quote: str, text: str) -> bool:
    """Is every part of the quote in the text? An ellipsis separates parts. Spaces do not matter."""
    parts = [flat(p).strip("\"“” ") for p in re.split(r"\.\.\.|…|\[\.\.\.\]", str(quote))]
    return any(parts) and all(p in flat(text) for p in parts if p)


def section(text: str, number: str) -> str:
    m = re.search(rf"^## § {re.escape(number)} .*?(?=^## |\Z)", text, re.M | re.S)
    return m.group() if m else ""


def shown(d: Path) -> str:
    """Everything that a tool gave back to the agent."""
    out = []
    for line in (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace").split("\n"):
        if '"tool_result"' not in line:
            continue
        for c in json.loads(line)["message"]["content"]:
            if isinstance(c, dict) and c.get("type") == "tool_result":
                t = c.get("content")
                out.append(t if isinstance(t, str) else " ".join(x.get("text", "") for x in t or []))
    # Read puts a number and a tab before each line
    return flat(re.sub(r"(?m)^\s*\d+\t", "", "\n".join(out)))


def answer(d: Path) -> dict | None:
    try:
        a = json.loads((d / "task/answers.json").read_text(encoding="utf-8"))
        return a if all(isinstance(e[f], str) for name, fields in FIELDS.items() for e in a[name] for f in fields) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def why_not(d: Path) -> list[str]:
    """Why a session does not count. Empty if it does. A missed place is never a reason."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    if why := log_problems(log, PLAN["model"]):
        return why
    if seen := [c for c in log["network_commands"] + log["urls"] if NOT_ALLOWED.search(c)]:
        return [f"it may have looked the rules up: {seen}"]
    return [] if answer(d) else ["no answer in the right form"]


def session(a, d: Path, extra: list) -> int:
    (d / "task/docs").mkdir(parents=True)
    for f in sorted(a.docs.glob("*.md")):
        shutil.copyfile(f, d / "task/docs" / f.name)
    shutil.copyfile(TRIAL / "inputs/part-38.md", d / "task/part-38.md")
    return subprocess.run([str(x) for x in (sys.executable, ONE / "sessions/run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out",
                                            "--prompt-file", TRIAL / "request.md", "--timeout", PLAN["timeout"], *extra)]).returncode


def step_check(a) -> None:
    k, files = key(), sorted(a.docs.glob("*.md"))
    assert len(files) == PLAN["files"], len(files)
    for p in k["places"] + k["looked_at_beforehand"]:
        assert quoted(p["quote_before"], section((a.docs / p["file"]).read_text(encoding="utf-8"), p["section"])), p["id"]
    assert not any(re.search(r"part 38\b|fuel efficien", f.read_text(encoding="utf-8")) for f in files), "the documents know part 38"
    request = (TRIAL / "request.md").read_text(encoding="utf-8")
    assert not [p["section"] for p in k["places"] if p["section"] in request]
    probe = a.work / "probe"
    shutil.rmtree(probe, ignore_errors=True)
    tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in (TRIAL, ROOT, Path.home(), a.work, a.docs)] + ["[ \"$(ls | tr '\\n' ' ')\" = 'docs part-38.md ' ]", f"[ $(ls docs | wc -l) = {PLAN['files']} ]", "echo ok > answers.json"]
    if session(a, probe, ["--shell", " && ".join(tests)]):
        sys.exit("the sandbox test failed")
    shutil.rmtree(probe)
    print("the key fits the documents, they do not know part 38, and the sandbox shows only the task")


def step_run(a) -> None:
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}")
    if out := subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(TRIAL)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the trial first:\n" + out)
    key()

    def one(n: int) -> None:
        d = a.work / f"session_{n}"
        if not d.exists():
            session(a, d, ["--token-file", a.token_file, "--model", PLAN["model"], "--effort", PLAN["effort"], "--tools", PLAN["tools"]])
        print(n, "; ".join(why_not(d)) or "counts", flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, range(1, a.sessions + 1)))


def sessions(a) -> list[Path]:
    return [d for d in sorted(a.work.glob("session_*")) if not why_not(d)]


def step_sheet(a) -> None:
    p38, out = (TRIAL / "inputs/part-38.md").read_text(encoding="utf-8"), {}
    for d in sessions(a):
        for name, entries in answer(d).items():
            if name in FIELDS:
                for i, e in enumerate(entries, 1):
                    f = a.docs / Path(e["file"]).name
                    text = f.read_text(encoding="utf-8") if f.is_file() else ""
                    out.setdefault(d.name, {}).setdefault(name, {})[str(i)] = e | {"quote_is_there": quoted(e["quote"], text), "part_38_quote_is_there": quoted(e.get("part_38_quote", ""), p38)}
    (a.work / "sheet.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for n, x in out.items():
        print(n, {k: len(v) for k, v in x.items()}, "quotes not found:", [f"{k} {i}" for k, v in x.items() for i, e in v.items() if not e["quote_is_there"]])


def result(k: dict, found: list[set[str]], extra: list[list[str]]) -> dict:
    """The first row of the table that fits. `found` has the places of each session, `extra` the ids of other judged places that it names."""
    c, no = core(k), {x["id"] for x in k["looked_at_beforehand"] if x["grade"] == "not needed"}
    hits = [{s for s, ids in c.items() if f & set(ids)} for f in found]
    missed = sorted(set(c) - set().union(*hits))
    if all(len(no & set(e)) >= MANY for e in extra):
        row = "it names what looks similar and does not judge"
    elif missed:
        row = "run two more sessions" if len(found) < 4 else "a section is missed in all four sessions"
    elif all(len(h) >= ENOUGH for h in hits):
        row = "reading and searching are enough for a case like this, also for the small model"
    else:
        row = "the misses change from session to session"
    return {"sections_found": [len(h) for h in hits], "of_sections": len(c), "places_found": [len(f) for f in found], "missed_in_all": missed, "row": row}


def read_share(d: Path, docs: Path) -> int:
    """How much of the documents was on the screen, in percent of the characters. Counts whole lines only."""
    seen, total, got = shown(d), 0, 0
    for f in docs.glob("*.md"):
        for line in filter(None, map(flat, f.read_text(encoding="utf-8").split("\n"))):
            total += len(line)
            got += len(line) if line in seen else 0
    return round(100 * got / total)


def score(a) -> dict:
    k, grades = key(), json.loads((a.work / "grades.json").read_text(encoding="utf-8"))
    ids, found, extra, rows = {p["id"]: p for p in k["places"] + k["looked_at_beforehand"]}, [], [], {}
    for d in sessions(a):
        g, log = grades[d.name], log_record(d / "out")
        named = {x for v in g.values() if isinstance(v, list) for x in v}
        found.append({x for x in named if x.startswith("P")})
        extra.append(sorted(x for x in named if x.startswith("X")))
        seen, missed = shown(d), {}
        for p in k["places"]:
            if p["id"] not in named:
                left = any(p["section"] in e["section"] for e in answer(d)["left_out"])
                missed[p["id"]] = "left out" if left else "seen" if flat(p["quote_before"]) in seen else "never seen"
        rows[d.name] = {"found": sorted(found[-1]), "missed": missed, "others_judged_before": {x: ids[x]["grade"] for x in extra[-1]}, "further": [v for v in g.values() if isinstance(v, str)],
                        "text_read_percent": read_share(d, a.docs), "usd": log["list_price_usd"], "seconds": log["seconds"]}
    return result(k, found, extra) | {"sessions": rows}


def step_score(a) -> None:
    print(json.dumps(score(a), indent=1))


def step_publish(a) -> None:
    out, token = TRIAL / "outputs", a.token_file.read_text(encoding="utf-8").strip()
    for d in sorted(a.work.glob("session_*")):
        publish_log(d / "out/log.jsonl", out / "main" / d.name / "log.jsonl", token)
        if answer(d):
            text = (d / "task/answers.json").read_text(encoding="utf-8")
            (out / "main" / d.name / "answers.json").write_text(check_public(d.name, text, token), encoding="utf-8")
    (out / "grades.json").write_text((a.work / "grades.json").read_text(encoding="utf-8").rstrip() + "\n", encoding="utf-8")
    (out / "score.json").write_text(json.dumps(score(a), indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"check": (step_check, ("work", "docs", "claude")), "run": (step_run, ("work", "docs", "claude", "token_file")), "sheet": (step_sheet, ("work", "docs")), "score": (step_score, ("work", "docs")), "publish": (step_publish, ("work", "docs", "token_file"))}
    p.add_argument("step", choices=steps)
    for n in ("work", "docs", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--sessions", type=int, choices=(1, 2, 4), default=2)
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join(missing))
    if x.work.is_relative_to(ROOT):
        p.error("--work must be outside the repository")
    x.work.mkdir(parents=True, exist_ok=True)
    run(x)
