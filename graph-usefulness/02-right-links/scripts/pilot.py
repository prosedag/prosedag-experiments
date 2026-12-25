#!/usr/bin/env python3
"""The pilot, step by step. Standard library only. Settings are in PLAN.

  pilot.py choose --third F --judged F                     which tasks, their links and their key   -> held_back/pilot.json
  pilot.py check  --work W --datasets D --claude C         no model: sandbox, command and scorer, with a pretended agent
  pilot.py run    --work W --datasets D --claude C --token-file F --setup plain|links [--limit N] [--again]
  pilot.py score  --work W --datasets D                    -> held_back/pilot_score.json, held_back/to_judge.json
  pilot.py judge  --work W --datasets D --agy A --login F  -> held_back/judged.json, then scores again

choose  Takes the tasks that a second reader confirmed (held_back/reading_20.json). TWINS rest on the same fact, so only one
        of each pair is used. A place in another document cannot be the answer, because the request asks about one.
        The other steps stop if pilot.json is not the file whose hash is in PLAN.
run     Needs the study committed. An attempt that counts is never repeated, whatever its result. One that does not count is
        kept and listed, and no new session starts after it, so that a usage limit does not use up all tasks. `--again` gives
        these tasks a second attempt. There is no third. `--limit 1` starts one session, to look at it first.
        `links` is refused until all sessions of `plain` are there and every place that they named is judged. It runs only
        with the models that found fewer than `enough` with plain tools.
score   A named place that is not in the key goes to to_judge.json, without the setup and the model. One judged right joins
        the key of its task for every setup. If it states the same rule as the planned place, naming it counts as finding
        that place. "unsure" counts neither as right nor as wrong. This holds for harmless changes too: nobody can be
        certain that nothing in a whole document conflicts with them.
        The rows "copy the links" are no setup and no opponent. They show how far the links give the answer key away.
judge   The model that checked the tasks says whether the changed text conflicts with the place, and whether the old text
        did, with the prompt that the tasks were checked with. In a second session it says whether the place states the same
        rule as the planned one. A person then reads the places that `score` lists, because they can change what the pilot
        decides, corrects their entries in judged.json and adds "person": true. An answer that means no place that the
        script can find has only the words of the agent in to_judge.json. A person writes its entry by hand:
        {id: {"right": "yes", "no" or "unsure", "same_rule": "yes" or "no", "person": true}}.

D is a git clone of prosedag-datasets, read at the commit of study 01. W is a folder outside the repository.
"""
from __future__ import annotations

import argparse
import difflib
import fcntl
import gzip
import hashlib
import json
import os
import random
import re
import shlex
import shutil
import string
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import make_tasks as m                                   # puts study 01 on the path
from links import show
from working import way_of_working
from rules.addresses import CLAUSE, Source, plain, read_set
from rules.readlog import log_problems, log_record
from rules.reading import places, same
from sessions.prepare import complete, texts

PLAN = {"seed": 20261225, "models": ["claude-haiku-5-5", "claude-sonnet-5-6"], "effort": "high", "tools": "Bash,Read,Write", "timeout": 1200,
        "client_version": "2.1.355", "side_by_side": 8, "hidden": 12, "harmless": 4, "enough": 11, "attempts": 2,
        "tasks_sha256": "f9aa67d81b80f422d13f46aeafce14c79cf537b7bfb22690721a4424cf457169"}
TWINS = (("K27", "K08"), ("C19", "C37"))
SETUPS = ("plain", "links")
ONE_PLAN = m.load(m.ONE / "study.json")
RUN = m.ONE / "scripts/sessions/run_session.py"


def load_tasks() -> dict:
    """held_back/pilot.json, if it is still the file that the plan was made with."""
    raw = (m.HELD / "pilot.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN["tasks_sha256"]:
        sys.exit("held_back/pilot.json is not the file whose hash is in PLAN")
    return json.loads(raw)


def path_of(name: str, doc: str) -> str:
    return ONE_PLAN["documents"]["sets"][name]["files"][doc]


def change(name: str, raw: str, par: dict, new: str) -> str:
    """The text of the document with the new paragraph in place of the old one. The rest stays byte for byte."""
    lines, n, new = raw.split("\n"), par["line"] - 1, new.strip()
    if ONE_PLAN["documents"]["sets"][name]["form"] == "contract" and (c := CLAUSE.match(lines[n])):
        lines[n] = lines[n][:c.start(3)] + " ".join(new.split("\n"))
    else:
        # the address script leaves out blank lines in a list item, so each line of the paragraph is looked up from here on
        old, new, at = par["text"].split("\n"), new.split("\n"), []
        for l in old:
            while at and n < len(lines) and not lines[n].strip() and l.strip():
                n += 1
            if n >= len(lines) or lines[n].strip() != l.strip():
                raise ValueError(f"{par['address']} does not stand at line {par['line']}")
            at.append(n)
            n += 1
        for op, i, j, k, l in reversed(difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()):
            if op != "equal":
                start = at[i] if i < len(at) else at[-1] + 1
                lines[start:at[j - 1] + 1 if j > i else start] = new[k:l]
    return "\n".join(lines)


def changed_set(datasets: Path, task: dict) -> tuple[dict[str, str], Source]:
    """({document: text}, addresses) of the set with the change of this task."""
    name, before = task["set"], {k: v.decode("utf-8") for k, v in texts(ONE_PLAN, datasets, task["set"]).items()}
    form = ONE_PLAN["documents"]["sets"][name]["form"]
    par = Source(read_set(form, before)).at[task["paragraph"]]
    after = before | {par["doc"]: change(name, before[par["doc"]], par, task["changed"])}
    old, new = read_set(form, before), read_set(form, after)
    # nothing but this paragraph may be different, and every address has to stay
    plain = lambda s: {p["address"]: " ".join(p["text"].split()) for p in s["paragraphs"]}
    a, b = plain(old), plain(new)
    if a.keys() != b.keys() or [k for k in a if a[k] != b[k]] != [task["paragraph"]] or b[task["paragraph"]] != " ".join(task["changed"].split()):
        raise ValueError(f"{task['id']}: the change does more than change its paragraph")
    return after, Source(new)


def all_links(third: Path, judged: list[dict]) -> dict[str, list[list[str]]]:
    """{set: [[paragraph, place it depends on]]}: what any of the three readers named, without what was judged wrong,
    doubtful or easy when it was read against the source."""
    data, raw, out = m.load(m.ONE / "inputs/source.json"), m.load(m.ONE / "outputs/raw_readings.json"), {}
    bad = {(x["set"], x["paragraph"], x["place"]) for x in judged}
    for name in m.SETS:
        source, out[name] = Source(data[name]), []
        lists = [r["answers"] for r in raw[name]["readers"]] + [m.load(third / name / "task" / "answers.json")]
        for i, p in raw[name]["paragraphs"].items():
            mine: list[str] = []
            for given in lists:
                for t in places(source, p, given.get(i, []))[0]:
                    if (name, p, t) not in bad and not any(same(source, t, u) for u in mine):
                        mine.append(t)
            out[name] += [[p, t] for t in sorted(mine)]
    return out


def step_choose(a) -> None:
    tasks, read = {x["id"]: x for x in m.load(m.HELD / "tasks.json")}, m.load(m.HELD / "reading_20.json")["answers"]
    data, r = m.load(m.ONE / "inputs/source.json"), random.Random(f"{PLAN['seed']}/pilot")
    links = all_links(a.third, m.load(a.judged))
    drop = {r.choice(pair) for pair in TWINS}
    hidden, harmless = [], []
    for i, said in sorted(read.items()):
        x = tasks[i]
        s = Source(data[x["set"]])
        doc = lambda t: s.sections[s.section(t)]["doc"]
        if x["group"] == "harmless" and said == "no":
            harmless.append(x | {"key": []})
        elif x["group"] == "hidden" and said == "yes" and i not in drop and doc(x["place"]) == doc(x["paragraph"]):
            if not any(p == x["paragraph"] and same(s, t, x["place"]) for p, t in links[x["set"]]):
                sys.exit(f"{i}: the planned place is not linked")
            hidden.append(x | {"key": [x["place"]]})
    print(len(hidden), "with a conflict and", len(harmless), "harmless can be used")
    if len(hidden) < PLAN["hidden"] or len(harmless) < PLAN["harmless"]:
        sys.exit("too few")
    chosen = r.sample(hidden, PLAN["hidden"]) + r.sample(harmless, PLAN["harmless"])
    r.shuffle(chosen)
    keep = ("id", "set", "group", "paragraph", "paragraph_text", "changed", "key")
    m.save("pilot.json", {"tasks": [{k: x[k] for k in keep} for x in chosen], "links": links})
    print(Counter((x["set"], x["group"]) for x in chosen))
    print("sha256 for PLAN:", hashlib.sha256((m.HELD / "pilot.json").read_bytes()).hexdigest())


def link_data(task: dict, source: Source, links: list[list[str]], read: set[str]) -> dict:
    """links.json.gz: every passage of the set with the numbers of the places that it is linked to, and whether the readers were
    asked what it depends on (`read`)."""
    order: list[str] = []
    def number(t: str) -> int:
        if t not in order:
            order.append(t)
        return order.index(t)
    def place(t: str) -> dict:
        p = source.at.get(t) or next(p for p in source.pars if p["section"] == t)
        return {"file": path_of(task["set"], p["doc"]), "line": p["line"], "text": (source.text(t) if t in source.sections else p["text"]).strip()}
    passages = []
    for p in source.pars:
        if p["kind"] == "links":
            continue
        t = p["address"]
        passages.append({**place(t), "text": p["text"], "read": t in read, "needs": [number(y) for x, y in links if x == t], "needed_by": [number(x) for x, y in links if source.covers(y, t)]})
    return {"passages": passages, "places": [place(t) for t in order]}


def make_folder(datasets: Path, pilot: dict, task: dict, setup: str, to: Path) -> None:
    """What the agent sees."""
    docs, source = changed_set(datasets, task)
    for doc, text in docs.items():
        f = to / "docs" / path_of(task["set"], doc)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    par = source.at[task["paragraph"]]
    fill = {"FILE": path_of(task["set"], par["doc"]), "LINE": par["line"], "OLD": task["paragraph_text"].strip(), "NEW": task["changed"].strip(), "LINKS": ""}
    prompt = lambda f, d: string.Template((m.PROMPTS / f).read_text(encoding="utf-8")).substitute(d)
    if setup == "links":
        fill["LINKS"] = prompt("links.md", fill)
        shutil.copyfile(m.HERE / "links.py", to / "links.py")
        read = set(m.load(m.ONE / "outputs/raw_readings.json")[task["set"]]["paragraphs"].values())
        # packed, because a search in the whole folder would print this text too, and only in this setup
        data = json.dumps(link_data(task, source, pilot["links"][task["set"]], read), ensure_ascii=False)
        (to / "links.json.gz").write_bytes(gzip.compress(data.encode("utf-8"), mtime=0))
    (to / "task.md").write_text(prompt("request.md", fill), encoding="utf-8")


def quoted(pars: list[dict], quote) -> list[dict]:
    """The paragraphs that hold this quote. Tags, signs and case do not matter. If the agent left something out with "...", the
    longest piece counts."""
    squeeze = lambda s: re.sub(r"[\W_]+", " ", plain(s)).strip().lower()
    if not isinstance(quote, str):
        return []
    pieces = sorted((squeeze(q) for q in re.split(r"\.\.\.|\u2026", quote)), key=len, reverse=True)
    for q in (squeeze(quote), pieces[0]):
        if len(q) >= 8 and (hits := [p for p in pars if q in squeeze(p["text"])]):
            return hits
    return []


def where(source: Source, doc: str, line, quote, changed: str | None = None) -> str | None:
    """The address in this document that an answer means. The quote decides, and the line if the quote is not there once.
    The changed paragraph cannot be an answer, so a quote from it does not count if the line is somewhere else."""
    pars = [p for p in source.pars if p["doc"] == doc and p["kind"] != "links"]
    n = re.search(r"\d+", str(line)) if isinstance(line, (int, str, list)) and not isinstance(line, bool) else None
    at = max((p for p in pars if n and p["line"] <= int(n[0])), key=lambda p: p["line"], default=None)
    hits = quoted([p for p in pars if p["address"] != changed], quote)
    if not hits and not at:
        hits = quoted(pars, quote)
    if at in hits or not hits:
        return at["address"] if at else None
    return hits[0]["address"] if len(hits) == 1 or not n else min(hits, key=lambda p: abs(p["line"] - int(n[0])))["address"]


def read_answer(folder: Path) -> list[dict] | None:
    try:
        x = json.loads((folder / "answers.json").read_text(encoding="utf-8"))["conflicts"]
        return x if isinstance(x, list) and all(isinstance(y, dict) for y in x) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def text_at(source: Source, t: str) -> str:
    return (source.at[t]["text"] if t in source.at and t not in source.sections else source.text(t)).strip()


def grade(source: Source, task: dict, named: list, judged: dict, ask: dict) -> dict:
    """Found, false alarm and the named places that are not in the key. `named` holds addresses, and the answer itself where
    no address fits. `ask` gets those that nobody has judged yet. `others` are the ids of all that are not in the key."""
    # the section of the key, or a part of it. A heading above the key is wider than that, so it is judged
    hit = lambda t, k: source.section(t) == source.section(k) or source.covers(k, t)
    key, wrong, open_, right, unsure, same_rule, others, by_key = task["key"], 0, 0, 0, 0, False, [], set()
    for t in dict.fromkeys(x if isinstance(x, str) else json.dumps(x, sort_keys=True, ensure_ascii=False) for x in named):
        known = t in source.at or t in source.sections
        if t == task["paragraph"]:
            continue                                     # the changed paragraph itself is no other place
        if known and (k := next((k for k in key if hit(t, k)), None)):
            by_key.add(k)
            continue
        i = hashlib.sha256(f"{task['id']}/{t}".encode()).hexdigest()[:10]
        others.append(i)
        j = judged.get(i, {})
        done = j.get("right") in ("no", "unsure") or j.get("right") == "yes" and (not key or j.get("same_rule") in ("yes", "no", "unsure"))
        right += done and j["right"] == "yes"
        unsure += done and j["right"] == "unsure"
        same_rule |= done and j["right"] == "yes" and j.get("same_rule") == "yes"
        wrong += not done or j["right"] == "no"
        if not done:
            open_ += 1
            ask[i] = {"task": task["id"], "changed": {"address": task["paragraph"], "old": task["paragraph_text"], "new": task["changed"]}} | (
                {"place": {"address": t, "text": text_at(source, t)}} if known else {"answer": json.loads(t)})
    right += len(by_key)
    return {"found": (bool(by_key) or same_rule) if key else None, "by_key": bool(by_key), "named": right + unsure + wrong, "right": right,
            "unsure": unsure, "wrong_or_open": wrong, "open": open_, "others": others}


def folder(work: Path, setup: str, model: str, i: str) -> Path:
    """The folder of a task, with one folder for each attempt."""
    return work / "pilot" / setup / model / i


def attempts(d: Path) -> list[Path]:
    return sorted(d.glob("attempt_?"))


def attempt(d: Path, model: str) -> tuple[dict | None, list[str]]:
    """(log record, why it does not count)."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    why = log_problems(log, model)
    if log and not why and log["exit"] == 0 and read_answer(d / "task") is None:
        why = ["no answer in the form that the request asks for"]
    return log, why


def to_read(rows: list[dict], judged: dict) -> list[str]:
    """Ids of the places that a person has to read: those that can lift this model to `enough`, or did."""
    sure = sum(r["by_key"] for r in rows)
    may = [r for r in rows if not r["by_key"] and r["others"]]
    if not sure < PLAN["enough"] <= sure + len(may):
        return []
    return [i for r in may for i in r["others"] if not judged.get(i, {}).get("person")]


def score(work: Path, datasets: Path, pilot: dict, judged: dict) -> tuple[dict, dict]:
    """(score, what is left to judge)."""
    rows, ask, sets = [], {}, {x["id"]: changed_set(datasets, x) for x in pilot["tasks"]}
    for x in pilot["tasks"]:
        docs, source = sets[x["id"]]
        doc = source.at[x["paragraph"]]["doc"]
        linked = [t for p, t in pilot["links"][x["set"]] if p == x["paragraph"] and source.sections[source.section(t)]["doc"] == doc]
        rows.append({"task": x["id"], "group": x["group"], "setup": "copy the links", "model": "script", **grade(source, x, linked, judged, {})})
        for setup in SETUPS:
            for model in PLAN["models"]:
                for d in attempts(folder(work, setup, model, x["id"])):
                    log, why = attempt(d, model)
                    row = {"task": x["id"], "group": x["group"], "setup": setup, "model": model, "attempt": d.name}
                    if why:
                        rows.append(row | {"does_not_count": why})
                        continue
                    text = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
                    answer = read_answer(d / "task") or []
                    named = [where(source, doc, y.get("line"), y.get("quote"), x["paragraph"]) or y for y in answer]
                    lost = sum(not quoted([p for p in source.pars if p["doc"] == doc], y.get("quote")) for y in answer)
                    rows.append(row | grade(source, x, named, judged, ask) | {
                        "places": named, "quotes_not_found": lost, "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"],
                        "network": log["network_commands"], **way_of_working(text, docs[doc])})
    table = {}
    for k in dict.fromkeys((r["setup"], r["model"]) for r in rows):
        mine = [r for r in rows if (r["setup"], r["model"]) == k and "does_not_count" not in r]
        con, harm = [r for r in mine if r["group"] == "hidden"], [r for r in mine if r["group"] == "harmless"]
        usd = [r["usd"] for r in mine if r.get("usd") is not None]
        read = to_read(con, judged) if k[1] != "script" else []
        table[" / ".join(k)] = {
            "found": sum(r["found"] for r in con), "of": len(con), "false_alarms": sum(r["wrong_or_open"] > 0 for r in harm), "of_harmless": len(harm),
            "named": sum(r["named"] for r in mine), "right": sum(r["right"] for r in mine), "unsure": sum(r["unsure"] for r in mine),
            "still_to_judge": sum(r["open"] for r in mine), "a_person_has_to_read": sorted(set(read)),
            "usd_per_session": round(sum(usd) / len(usd), 4) if usd else None, "sessions_without_a_price": sum("usd" in r and r["usd"] is None for r in mine),
            "seconds_per_session": round(sum(r.get("seconds", 0) for r in mine) / len(mine)) if mine else None,
            "ways": dict(Counter(r["way"] for r in mine if "way" in r)), "do_not_count": sum((r["setup"], r["model"]) == k for r in rows) - len(mine)}
    return {"table": table, "sessions": rows}, ask


def cost(log: str) -> float | None:
    """List price in dollars, not rounded: study 01 rounds to cents, which is too coarse for a small model. None if the log does
    not say, as in a session that was stopped at the time limit."""
    for l in reversed(log.split("\n")):
        if '"total_cost_usd"' in l:
            return json.loads(l)["total_cost_usd"]
    return None


def load_judged() -> dict:
    return m.load(m.HELD / "judged.json") if (m.HELD / "judged.json").is_file() else {}


def step_score(a) -> dict:
    s, ask = score(a.work, a.datasets, load_tasks(), load_judged())
    m.save("pilot_score.json", s)
    m.save("to_judge.json", dict(sorted(ask.items())))
    for k, v in s["table"].items():
        print(k, json.dumps(v))
    print(len(ask), "places to judge,", sum("answer" in x for x in ask.values()), "of them by hand")
    return s


def step_judge(a) -> None:
    pilot, judged = load_tasks(), load_judged()
    ask = {i: x for i, x in score(a.work, a.datasets, pilot, judged)[1].items() if "place" in x}
    if not ask:
        sys.exit("nothing for the model to judge")
    tasks, jobs, r = {x["id"]: x for x in pilot["tasks"]}, [], random.Random(f"{PLAN['seed']}/judge")
    batch = hashlib.sha256(" ".join(sorted(ask)).encode()).hexdigest()[:10]      # another set of places is another session
    for name in m.SETS:
        pairs, rules = [], []
        for i, x in sorted(ask.items()):
            t = tasks[x["task"]]
            if t["set"] != name:
                continue
            first = lambda text: {"address": x["changed"]["address"], "text": text}
            pairs += [((i, "new"), first(x["changed"]["new"]), x["place"]), ((i, "old"), first(x["changed"]["old"]), x["place"])]
            source = changed_set(a.datasets, t)[1]
            rules += [((i, "same_rule"), x["place"], {"address": k, "text": text_at(source, k)}) for k in t["key"]]
        for step, prompt, rows in (("pairs", "check_pairs.md", pairs), ("rules", "same_rule.md", rules)):
            if not rows:
                continue
            r.shuffle(rows)
            what = {f"J{n:03}": w for n, (w, _, _) in enumerate(rows, 1)}
            sheet = [{"id": f"J{n:03}", "first": f, "second": s} for n, (_, f, s) in enumerate(rows, 1)]
            d = m.folder(a, name, f"judge/{batch}/{step}", prompt, sheet)
            jobs.append((d, sheet, what, [sys.executable, m.HERE / "run_agy.py", "--agy", a.agy, "--login", a.login, "--task", d / "task", "--out", d / "out",
                                          "--prompt-file", m.PROMPTS / "task.txt", "--model", m.PLAN["checker"], "--timeout", m.PLAN["timeout"]]))
    m.finish([(d, c) for d, _, _, c in jobs])
    said: dict[str, dict] = {i: {} for i in ask}
    for d, sheet, what, _ in jobs:
        for n, x in m.answers(d, sheet).items():
            i, kind = what[n]
            said[i][kind] = x
    for i, x in said.items():
        judged[i] = verdict(x) | {"by": m.PLAN["checker"]}
    m.save("judged.json", judged)
    step_score(a)


def verdict(said: dict) -> dict:
    """The entry of judged.json. A place is right if the new text conflicts with it and the old one did not, as for the tasks."""
    new, old = said["new"]["conflict"], said["old"]["conflict"]
    out = {"right": "yes" if (new, old) == ("yes", "no") else "no" if new == "no" or old == "yes" else "unsure", "why": said["new"]["why"]}
    return out | ({"same_rule": said["same_rule"]["same_rule"]} if "same_rule" in said else {})


def session(a, pilot: dict, x: dict, setup: str, model: str, extra: list) -> int:
    """Run one session in the folder of a new attempt."""
    d = folder(a.work, setup, model, x["id"])
    d = d / f"attempt_{len(attempts(d)) + 1}"
    d.parent.mkdir(parents=True, exist_ok=True)
    with complete(d) as new:
        (new / "task").mkdir()
        make_folder(a.datasets, pilot, x, setup, new / "task")
    return subprocess.run([str(c) for c in (sys.executable, RUN, "--claude", a.claude, "--task", d / "task", "--out", d / "out", "--timeout", PLAN["timeout"], *extra)]).returncode


def with_a_gap(table: dict) -> list[str]:
    """The models that get sessions with links: those that did not find enough with plain tools."""
    plain = {k: table.get(f"plain / {k}", {}) for k in PLAN["models"]}
    if any(t.get("of") != PLAN["hidden"] or t.get("of_harmless") != PLAN["harmless"] for t in plain.values()):
        sys.exit("the sessions with plain tools are not complete")
    if n := sum(t["still_to_judge"] for t in plain.values()):       # one of them can state the same rule and close the gap
        sys.exit(f"{n} places of the sessions with plain tools are not judged yet: see held_back/to_judge.json")
    if ids := sorted({i for t in plain.values() for i in t["a_person_has_to_read"]}):
        sys.exit("a person has to read these places in held_back/judged.json, because they can change the decision: " + ", ".join(ids))
    return [k for k, t in plain.items() if t["found"] < PLAN["enough"]]


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    if out := subprocess.run(["git", "-C", str(m.STUDY), "status", "--porcelain", "--", str(m.STUDY), str(m.ONE)], capture_output=True, text=True, check=True).stdout:
        sys.exit("commit the study first, so that the history shows what the sessions ran with:\n" + out)
    a.work.mkdir(parents=True, exist_ok=True)
    lock = open(a.work / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(f"another run works in {a.work}")
    pilot, models = load_tasks(), PLAN["models"]
    if a.setup == "links" and not (models := with_a_gap(step_score(a)["table"])):
        sys.exit("both models find enough with plain tools: the plan leaves out the sessions with links")

    def waits(x: dict, k: str) -> bool:
        done = attempts(folder(a.work, a.setup, k, x["id"]))
        return not done or bool(a.again and len(done) < PLAN["attempts"] and attempt(done[-1], k)[1])
    todo = [(x, k) for x in pilot["tasks"] for k in models if waits(x, k)][:a.limit]
    print(len(todo), "sessions to run", flush=True)
    extra = lambda k: ["--token-file", a.token_file, "--prompt-file", m.PROMPTS / "pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]]
    stop = threading.Event()

    def one(t: tuple[dict, str]) -> None:
        x, k = t
        if stop.is_set():
            return
        session(a, pilot, x, a.setup, k, extra(k))
        if attempt(attempts(folder(a.work, a.setup, k, x["id"]))[-1], k)[1]:
            stop.set()
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(one, todo))
    if stop.is_set():
        print("a session does not count, so no new ones were started. Find the cause first")
    for x in pilot["tasks"]:
        for k in models:
            done = attempts(folder(a.work, a.setup, k, x["id"]))
            if not done:
                print(f"{a.setup}/{k}/{x['id']} has not run")
            elif why := attempt(done[-1], k)[1]:
                print(f"{a.setup}/{k}/{x['id']}, {done[-1].name}, does not count: {'; '.join(why)}")


def pretended_log(d: Path, model: str, cmds: list[tuple[str, str]]) -> None:
    """A log as the client writes it, with these commands and their output."""
    ev = [{"type": "system", "subtype": "init"}]
    for n, (cmd, out) in enumerate(cmds):
        ev += [{"type": "assistant", "message": {"id": f"m{n}", "model": model, "content": [{"type": "tool_use", "id": f"t{n}", "name": "Bash", "input": {"command": cmd}}]}},
               {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": out}]}}]
    ev.append({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.0123, "num_turns": len(cmds), "permission_denials": []})
    (d / "out").mkdir(exist_ok=True)
    (d / "out/log.jsonl").write_text("\n".join(map(json.dumps, ev)) + "\n", encoding="utf-8")
    (d / "out/session.json").write_text(json.dumps({"exit": 0, "seconds": 60}), encoding="utf-8")


def step_check(a) -> None:
    pilot = load_tasks()
    hidden = [m.STUDY, m.STUDY.parents[1], Path.home(), a.work, a.datasets]
    a.work.mkdir(parents=True, exist_ok=True)
    real = a.work
    with tempfile.TemporaryDirectory(dir=real) as tmp:
        a.work = Path(tmp)
        jobs = [(x, s) for x in pilot["tasks"] for s in SETUPS]

        def one(job) -> str | None:
            x, setup = job
            source = changed_set(a.datasets, x)[1]
            par = source.at[x["paragraph"]]
            f = f"docs/{path_of(x['set'], par['doc'])}"
            tests = [f"[ ! -e {shlex.quote(str(p))} ]" for p in hidden] + [f"! cat {shlex.quote(str(m.HELD / 'pilot.json'))} 2>/dev/null", "[ $(find docs -name '*.md' | wc -l) = 12 ]",
                     f"grep -qF 'docs' task.md && [ -s {shlex.quote(f)} ]", "echo '{\"conflicts\": []}' > answers.json",
                     f"python3 links.py {shlex.quote(f)}:{par['line']} > shown.txt" if setup == "links" else "[ ! -e links.py ] && [ ! -e links.json.gz ]"]
            code = session(a, pilot, x, setup, PLAN["models"][0], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)])
            d = folder(a.work, setup, PLAN["models"][0], x["id"]) / "attempt_1"
            if code:
                return f"{x['id']}/{setup}: the sandbox test failed"
            text = (d / "task/task.md").read_text(encoding="utf-8")
            if "$" in re.sub(r"(?s)<(old|new)>.*?</\1>", "", text) or x["changed"].strip() not in text:
                return f"{x['id']}/{setup}: the request is not filled in"
            if setup == "links":
                got = (d / "task/shown.txt").read_text(encoding="utf-8")
                for k in x["key"]:
                    want = (source.at[k]["text"] if k in source.at and k not in source.sections else source.text(k)).strip()
                    if want not in got:
                        return f"{x['id']}: links.py does not show the planned place"
            # the pretended agent: with links it is right, with plain tools it finds nothing
            named = [{"line": source.at[k]["line"] if k in source.at else next(p["line"] for p in source.pars if p["section"] == k), "quote": "", "why": ""} for k in x["key"]] if setup == "links" else []
            (d / "task/answers.json").write_text(json.dumps({"conflicts": named}), encoding="utf-8")
            doc = (d / "task" / f).read_text(encoding="utf-8")
            pretended_log(d, PLAN["models"][0], [("cat task.md", text), (f"python3 links.py {f}:1", "PASSAGE") if setup == "links" else (f"cat {f}", doc)])
            return None

        with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
            if bad := [x for x in pool.map(one, jobs) if x]:
                sys.exit("\n".join(bad))
        t = score(a.work, a.datasets, pilot, {})[0]["table"]
    k = PLAN["models"][0]
    n, h = PLAN["hidden"], PLAN["harmless"]
    want = {f"links / {k}": (n, 0, {"links first": n + h}), f"plain / {k}": (0, 0, {"read-through": n + h})}
    for name, (found, alarms, ways) in want.items():
        if (t[name]["found"], t[name]["false_alarms"], t[name]["ways"]) != (found, alarms, ways):
            sys.exit(f"the scorer says for the pretended agent: {name} {t[name]}")
    print(f"{len(jobs)} task folders: the sandbox hides the study, the clone and the home folder; the command shows every planned place; the scorer is right for the pretended agents")
    print("copying the links:", json.dumps(t["copy the links / script"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"choose": (step_choose, ("third", "judged")), "check": (step_check, ("work", "datasets", "claude")),
             "run": (step_run, ("work", "datasets", "claude", "token_file", "setup")), "score": (step_score, ("work", "datasets")),
             "judge": (step_judge, ("work", "datasets", "agy", "login"))}
    p.add_argument("step", choices=steps)
    for n in ("third", "judged", "work", "datasets", "claude", "token-file", "agy", "login"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--setup", choices=SETUPS)
    p.add_argument("--limit", type=int, help="run: start at most this many sessions")
    p.add_argument("--again", action="store_true", help="run: a second attempt for the tasks whose first one does not count")
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work and x.work.is_relative_to(m.STUDY.parents[1]):
        p.error("--work must be outside the repository")
    run(x)
