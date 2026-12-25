#!/usr/bin/env python3
"""The pilot, step by step. Standard library only. Settings are in PLAN.

  pilot.py choose --third F --judged F                     which tasks, their links and their key   -> held_back/pilot.json
  pilot.py check  --work W --datasets D --claude C         no model: sandbox, command and scorer, with a pretended agent
  pilot.py run    --work W --datasets D --claude C --token-file F --setup plain|links
  pilot.py score  --work W --datasets D                    -> held_back/pilot_score.json, held_back/to_judge.json

choose  Takes the tasks that a second reader confirmed (held_back/reading_20.json). TWINS rest on the same fact, so only one
        of each pair is used. A place in another document cannot be the answer, because the request asks about one.
run     An attempt that counts is never repeated, whatever its result. One that crashed is listed and not repeated by itself.
        `links` is refused until all sessions of `plain` are there and every place that they named is judged. It runs only
        with the models that found fewer than `enough` with plain tools.
score   A named place that is not in the key goes to to_judge.json, without the setup and the model. For each one,
        write {id: {"right": "yes", "no" or "unsure", "same_rule": true or false}} into held_back/judged.json and score again. A right
        one joins the key of its task for every setup. If it states the same rule as the planned place, naming it counts
        as finding that place. "unsure" counts neither as right nor as wrong. This holds for harmless changes too: nobody can
        be certain that nothing in a whole document conflicts with them.
        The rows "copy the links" are no setup and no opponent. They show how far the links give the answer key away.

D is a git clone of prosedag-datasets, read at the commit of study 01. W is a folder outside the repository.
"""
from __future__ import annotations

import argparse
import difflib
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
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import make_tasks as m                                   # puts study 01 on the path
from links import show
from working import way_of_working
from rules.addresses import CLAUSE, Source, read_set
from rules.readlog import log_problems, log_record
from rules.reading import places, same
from sessions.prepare import complete, texts

PLAN = {"seed": 20261225, "models": ["claude-haiku-5-5", "claude-sonnet-5-6"], "effort": "high", "tools": "Bash,Read,Write", "timeout": 1200,
        "client_version": "2.1.355", "side_by_side": 8, "hidden": 12, "harmless": 4, "enough": 11}
TWINS = (("K27", "K08"), ("C19", "C37"))
SETUPS = ("plain", "links")
ONE_PLAN = m.load(m.ONE / "study.json")
RUN = m.ONE / "scripts/sessions/run_session.py"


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


def link_data(task: dict, source: Source, links: list[list[str]], read: set[str]) -> dict:
    """links.json: every passage of the set with the numbers of the places that it is linked to, and whether the readers were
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
        (to / "links.json").write_text(json.dumps(link_data(task, source, pilot["links"][task["set"]], read), ensure_ascii=False), encoding="utf-8")
    (to / "task.md").write_text(prompt("request.md", fill), encoding="utf-8")


def where(source: Source, doc: str, line, quote) -> str | None:
    """The address in this document that an answer means. The quote decides, and the line if the quote is not there once."""
    squeeze = lambda s: re.sub(r"[\W_]+", " ", s).strip().lower()
    pars = [p for p in source.pars if p["doc"] == doc and p["kind"] != "links"]
    at = max((p for p in pars if isinstance(line, int) and p["line"] <= line), key=lambda p: p["line"], default=None)
    q = squeeze(quote) if isinstance(quote, str) else ""
    hits = [p for p in pars if len(q) >= 8 and q in squeeze(p["text"])]
    if at in hits or not hits:
        return at["address"] if at else None
    return hits[0]["address"] if len(hits) == 1 else min(hits, key=lambda p: abs(p["line"] - (line if isinstance(line, int) else 0)))["address"]


def read_answer(folder: Path) -> list[dict] | None:
    try:
        x = json.loads((folder / "answers.json").read_text(encoding="utf-8"))["conflicts"]
        return x if isinstance(x, list) and all(isinstance(y, dict) for y in x) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def grade(source: Source, task: dict, named: list[str | None], judged: dict, ask: dict) -> dict:
    """Found, false alarm and the named places that are not in the key. `ask` gets those that nobody has judged yet."""
    hit = lambda t, k: bool(same(source, t, k)) or source.section(t) == source.section(k)
    key, extra, open_, right, unsure, found = task["key"], [], 0, 0, 0, False
    for t in dict.fromkeys(named):
        if t is None:
            extra.append(None)
        elif t == task["paragraph"]:
            continue                                     # the changed paragraph itself is no other place
        elif any(hit(t, k) for k in key):
            right, found = right + 1, True
        else:
            i = hashlib.sha256(f"{task['id']}/{t}".encode()).hexdigest()[:10]
            verdict = judged.get(i, {}).get("right")
            right += verdict == "yes"
            found |= verdict == "yes" and bool(judged[i].get("same_rule"))
            unsure += verdict == "unsure"
            if verdict not in ("yes", "unsure"):
                extra.append(t)
            if verdict not in ("yes", "no", "unsure"):
                open_ += 1
                ask[i] = {"changed": {"address": task["paragraph"], "old": task["paragraph_text"], "new": task["changed"]},
                          "place": {"address": t, "text": source.at[t]["text"] if t in source.at else source.text(t)}}
    return {"found": found if key else None, "named": right + unsure + len(extra), "right": right, "unsure": unsure, "wrong_or_open": len(extra), "open": open_}


def folder(work: Path, setup: str, model: str, i: str) -> Path:
    return work / "pilot" / setup / model / i


def attempt(d: Path, model: str) -> tuple[dict | None, list[str]]:
    """(log record, why it does not count)."""
    log = log_record(d / "out") if (d / "out/session.json").is_file() else None
    why = log_problems(log, model)
    if log and not why and log["exit"] == 0 and read_answer(d / "task") is None:
        why = ["no answer in the form that the request asks for"]
    return log, why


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
                d = folder(work, setup, model, x["id"])
                if not d.exists():
                    continue
                log, why = attempt(d, model)
                row = {"task": x["id"], "group": x["group"], "setup": setup, "model": model}
                if why:
                    rows.append(row | {"does_not_count": why})
                    continue
                text = (d / "out/log.jsonl").read_text(encoding="utf-8", errors="replace")
                named = [where(source, doc, y.get("line"), y.get("quote")) for y in read_answer(d / "task") or []]
                rows.append(row | grade(source, x, named, judged, ask) | {
                    "places": named, "usd": cost(text), "seconds": log["seconds"], "tokens": log["tokens"], "network": log["network_commands"], **way_of_working(text, docs[doc])})
    table = {}
    for k in dict.fromkeys((r["setup"], r["model"]) for r in rows):
        mine = [r for r in rows if (r["setup"], r["model"]) == k and "does_not_count" not in r]
        con, harm = [r for r in mine if r["group"] == "hidden"], [r for r in mine if r["group"] == "harmless"]
        table[" / ".join(k)] = {
            "found": sum(r["found"] for r in con), "of": len(con), "false_alarms": sum(r["wrong_or_open"] > 0 for r in harm), "of_harmless": len(harm),
            "named": sum(r["named"] for r in mine), "right": sum(r["right"] for r in mine), "unsure": sum(r["unsure"] for r in mine), "still_to_judge": sum(r["open"] for r in mine),
            "usd_per_session": round(sum(r.get("usd", 0) for r in mine) / len(mine), 4) if mine else None,
            "seconds_per_session": round(sum(r.get("seconds", 0) for r in mine) / len(mine)) if mine else None,
            "ways": dict(Counter(r["way"] for r in mine if "way" in r)), "do_not_count": sum((r["setup"], r["model"]) == k for r in rows) - len(mine)}
    return {"table": table, "sessions": rows}, ask


def cost(log: str) -> float:
    """List price in dollars, not rounded: study 01 rounds to cents, which is too coarse for a small model."""
    for l in reversed(log.split("\n")):
        if '"total_cost_usd"' in l:
            return json.loads(l)["total_cost_usd"]
    return 0.0


def step_score(a) -> dict:
    judged = m.load(m.HELD / "judged.json") if (m.HELD / "judged.json").is_file() else {}
    s, ask = score(a.work, a.datasets, m.load(m.HELD / "pilot.json"), judged)
    m.save("pilot_score.json", s)
    m.save("to_judge.json", dict(sorted(ask.items())))
    for k, v in s["table"].items():
        print(k, json.dumps(v))
    print(len(ask), "places to judge")
    return s


def session(a, pilot: dict, x: dict, setup: str, model: str, extra: list) -> int:
    """Run one session in a new folder."""
    d = folder(a.work, setup, model, x["id"])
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
    return [k for k, t in plain.items() if t["found"] < PLAN["enough"]]


def step_run(a) -> None:
    if any(k in os.environ for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        sys.exit("another login is set in the environment")
    got = subprocess.run([a.claude, "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    if got != PLAN["client_version"]:
        sys.exit(f"claude is {got}, the plan says {PLAN['client_version']}")
    pilot, models = m.load(m.HELD / "pilot.json"), PLAN["models"]
    if a.setup == "links" and not (models := with_a_gap(step_score(a)["table"])):
        sys.exit("both models find enough with plain tools: the plan leaves out the sessions with links")
    todo = [(x, k) for x in pilot["tasks"] for k in models if not folder(a.work, a.setup, k, x["id"]).exists()]
    print(len(todo), "sessions to run", flush=True)
    extra = lambda k: ["--token-file", a.token_file, "--prompt-file", m.PROMPTS / "pilot_task.txt", "--model", k, "--effort", PLAN["effort"], "--tools", PLAN["tools"]]
    with ThreadPoolExecutor(PLAN["side_by_side"]) as pool:
        list(pool.map(lambda t: session(a, pilot, t[0], a.setup, t[1], extra(t[1])), todo))
    for x in pilot["tasks"]:
        for k in models:
            if why := attempt(folder(a.work, a.setup, k, x["id"]), k)[1]:
                print(f"{a.setup}/{k}/{x['id']} does not count: {'; '.join(why)}")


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
    pilot = m.load(m.HELD / "pilot.json")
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
                     f"python3 links.py {shlex.quote(f)}:{par['line']} > shown.txt" if setup == "links" else "[ ! -e links.py ] && [ ! -e links.json ]"]
            code = session(a, pilot, x, setup, PLAN["models"][0], ["--shell", " && ".join(f"{{ {t}; }}" for t in tests)])
            d = folder(a.work, setup, PLAN["models"][0], x["id"])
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
            pretended_log(d, PLAN["models"][0], [("cat task.md", text), (f"python3 links.py {f}:1", "") if setup == "links" else (f"cat {f}", doc)])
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
             "run": (step_run, ("work", "datasets", "claude", "token_file", "setup")), "score": (step_score, ("work", "datasets"))}
    p.add_argument("step", choices=steps)
    for n in ("third", "judged", "work", "datasets", "claude", "token-file"):
        p.add_argument("--" + n, type=lambda s: Path(s).resolve())
    p.add_argument("--setup", choices=SETUPS)
    x = p.parse_args()
    run, needs = steps[x.step]
    if missing := [n for n in needs if not getattr(x, n)]:
        p.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in missing))
    if x.work and x.work.is_relative_to(m.STUDY.parents[1]):
        p.error("--work must be outside the repository")
    run(x)
