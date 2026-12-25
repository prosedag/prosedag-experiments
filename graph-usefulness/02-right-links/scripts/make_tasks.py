#!/usr/bin/env python3
"""Make the tasks of this study: pick pairs, let one model write the changes, let another one check them. Standard library only.

  make_tasks.py pick   --third F --judged F      which paragraphs and places get a change      -> held_back/items.json
  make_tasks.py write  --work W --datasets D --claude C --token-file F    `writer` in PLAN     -> held_back/changes.json
  make_tasks.py check  --work W --datasets D --agy A --login F            `checker` in PLAN    -> held_back/checks.json
  make_tasks.py select                            which tasks count                            -> held_back/tasks.json

Everything goes to inputs/held_back/, which git ignores. `--third` is the folder with the lists of the third reader of study
01, and `--judged` a list of the pairs that were found wrong, doubtful or easy when they were read against the source.
A step that has a finished session in W uses it and does not repeat it.

A task with a conflict counts if
  - the writer found a good change
  - the checker, who sees the pair among others and is not told what is expected, says "yes" to the changed text, and "no"
    to the text before the change
  - it is hidden or findable by the frozen rules of study 01, also with the changed text, as planned
A harmless one counts if the checker, who gets the whole document, names no place for it.
At most two tasks have the same paragraph.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ONE = STUDY.parent / "01-room-for-links"
sys.dont_write_bytecode = True
sys.path[:0] = [str(ONE), str(ONE / "scripts")]
from rules.addresses import Source  # noqa: E402
from rules.kinds import Sorter  # noqa: E402
from rules.reading import places, same  # noqa: E402
from score_study import sort_places  # noqa: E402
from rules.reading import needed  # noqa: E402
from sessions.prepare import texts  # noqa: E402

PLAN = {"seed": 20261225, "writer": "claude-opus-5-6", "writer_effort": "high", "checker": "gemini-4-neon-high", "timeout": 3600,
        "findable": 10, "harmless": 9, "per_paragraph": 2}         # findable and harmless: for each set, with some to spare
HELD, PROMPTS = STUDY / "inputs" / "held_back", STUDY / "inputs" / "prompts"
SETS = ("common-paper", "kubernetes-keps-auth")
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def save(name: str, data) -> None:
    HELD.mkdir(parents=True, exist_ok=True)
    (HELD / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def sorter(name: str, data: dict) -> Sorter:
    s = load(ONE / "study.json")
    return Sorter(Source(data), s["sorting"]["hits"], s["drawing"]["template_files"] if name == SETS[1] else None)


def text(source: Source, address: str) -> str:
    return source.at[address]["text"] if address in source.at and address not in source.sections else source.text(address)


def step_pick(a) -> None:
    """Hidden: all usable pairs. Findable and harmless: drawn, each from paragraphs that no other item uses."""
    data, raw, study = load(ONE / "inputs/source.json"), load(ONE / "outputs/raw_readings.json"), load(ONE / "study.json")
    not_used = {(x["set"], x["paragraph"], x["place"]) for x in load(a.judged)}
    items = []
    for name in SETS:
        source, planned = Source(data[name]), raw[name]["paragraphs"]
        lists = [r["answers"] for r in raw[name]["readers"]] + [load(a.third / name / "task" / "answers.json")]
        rows = sort_places(study, name, source, needed(source, planned, lists[:2]), planned)
        rule = sorter(name, data[name])
        pairs = [(r["paragraph"], r["place"], r["kind"]) for r in rows if r["kind"] in ("hidden", "findable")]
        for i, p in planned.items():
            for t in places(source, p, lists[2].get(i, []))[0]:
                if rule.kind(p, t) == "hidden" and not any(q == p and same(source, t, u) for q, u, _ in pairs):
                    pairs.append((p, t, "hidden"))
        pairs = [x for x in pairs if (name, *x[:2]) not in not_used]
        r = random.Random(f"{PLAN['seed']}/{name}")
        hidden = [x for x in pairs if x[2] == "hidden"]
        used = {p for p, _, _ in hidden}
        some = [x for x in pairs if x[2] == "findable" and x[0] not in used]
        r.shuffle(some)
        find = list({p: (p, t, k) for p, t, k in reversed(some)}.values())[:PLAN["findable"]]
        used |= {p for p, _, _ in find}
        rest = [p for p in planned.values() if p not in used]
        rows = hidden + find + [(p, None, "harmless") for p in r.sample(rest, PLAN["harmless"])]
        r.shuffle(rows)
        for n, (p, t, k) in enumerate(rows, 1):
            items.append({"id": f"{'C' if name == SETS[0] else 'K'}{n:02}", "set": name, "group": k, "paragraph": p, "place": t,
                          "paragraph_text": text(source, p), "place_text": text(source, t) if t else None})
    save("items.json", items)
    print(Counter((x["set"], x["group"]) for x in items))


def folder(a, name: str, step: str, prompt: str, sheet: list[dict]) -> Path:
    """The task folder of a session, or the existing one of a finished session."""
    d = a.work / step / name
    if (d / "out" / "session.json").is_file():
        return d
    shutil.rmtree(d, ignore_errors=True)
    t = d / "task"
    t.mkdir(parents=True)
    shutil.copyfile(PROMPTS / prompt, t / "task.md")
    (t / "sheet.json").write_text(json.dumps(sheet, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    source = Source(load(ONE / "inputs/source.json")[name])
    (t / "places.txt").write_text("".join(f"{p['address']}\t{' '.join(p['text'].split())[:100]}\n" for p in source.pars if p["kind"] != "links"), encoding="utf-8")
    one = load(ONE / "study.json")
    for doc, content in texts(one, a.datasets, name).items():
        f = t / "docs" / one["documents"]["sets"][name]["files"][doc]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(content)
    return d


def finish(started: list) -> None:
    """Start those that have not run yet, side by side, and wait."""
    try:
        running = [subprocess.Popen([str(c) for c in cmd]) for d, cmd in started if not (d / "out" / "session.json").is_file()]
        for p in running:
            p.wait()
    finally:
        for p in running:
            if p.poll() is None:
                p.terminate()


def answers(d: Path, sheet: list[dict]) -> dict:
    got = load(d / "task" / "answers.json")
    if load(d / "out" / "session.json")["exit"] or set(got) != {x["id"] for x in sheet}:
        sys.exit(f"{d}: the session failed or left something out")
    return got


def step_write(a) -> None:
    items, jobs = load(HELD / "items.json"), []
    for name in SETS:
        sheet = [{"id": x["id"], "kind": "harmless" if x["group"] == "harmless" else "conflict",
                  "paragraph": {"address": x["paragraph"], "text": x["paragraph_text"]}}
                 | ({"place": {"address": x["place"], "text": x["place_text"]}} if x["place"] else {}) for x in items if x["set"] == name]
        d = folder(a, name, "write", "writer.md", sheet)
        jobs.append((d, sheet, [sys.executable, ONE / "scripts/sessions/run_session.py", "--claude", a.claude, "--task", d / "task", "--out", d / "out",
                                "--token-file", a.token_file, "--prompt-file", PROMPTS / "task.txt", "--model", PLAN["writer"], "--effort", PLAN["writer_effort"],
                                "--tools", "Bash,Read,Write", "--timeout", PLAN["timeout"]]))
    finish([(d, c) for d, _, c in jobs])
    out = {}
    for d, sheet, _ in jobs:
        out |= answers(d, sheet)
    save("changes.json", out)
    print("no good change:", [i for i, x in out.items() if not x["changed"]])


def step_check(a) -> None:
    items, changes, jobs, meaning = load(HELD / "items.json"), load(HELD / "changes.json"), [], {}
    data, raw = load(ONE / "inputs/source.json"), load(ONE / "outputs/raw_readings.json")
    for name in SETS:
        r, source = random.Random(f"{PLAN['seed']}/check/{name}"), Source(data[name])
        mine = [x for x in items if x["set"] == name and changes[x["id"]]["changed"]]
        by_address = {p: i for i, p in raw[name]["paragraphs"].items()}
        pairs = []
        for x in mine:
            new = changes[x["id"]]["changed"]
            if x["place"]:
                pairs += [((x["id"], "changed"), x["paragraph"], new, x["place"]), ((x["id"], "before"), x["paragraph"], x["paragraph_text"], x["place"])]
            else:                                    # a harmless change with a place that its paragraph depends on
                near = sorted(places(source, x["paragraph"], raw[name]["readers"][0]["answers"][by_address[x["paragraph"]]])[0])
                if near:
                    pairs.append(((x["id"], "harmless"), x["paragraph"], new, r.choice(near)))
        r.shuffle(pairs)
        sheet = []
        for n, (what, p, t, place) in enumerate(pairs, 1):
            meaning[f"{name}/P{n:03}"] = what
            sheet.append({"id": f"P{n:03}", "first": {"address": p, "text": t}, "second": {"address": place, "text": text(source, place)}})
        whole = [{"id": x["id"], "paragraph": x["paragraph"], "old": x["paragraph_text"], "new": changes[x["id"]]["changed"]} for x in mine]
        r.shuffle(whole)
        for step, prompt, s in (("check_pairs", "check_pairs.md", sheet), ("check_whole", "check_whole.md", whole)):
            d = folder(a, name, step, prompt, s)
            jobs.append((name, step, d, s, [sys.executable, HERE / "run_agy.py", "--agy", a.agy, "--login", a.login, "--task", d / "task", "--out", d / "out",
                                            "--prompt-file", PROMPTS / "task.txt", "--model", PLAN["checker"], "--timeout", PLAN["timeout"]]))
    finish([(d, c) for _, _, d, _, c in jobs])
    out = {x["id"]: {} for x in items}
    for name, step, d, sheet, _ in jobs:
        for i, x in answers(d, sheet).items():
            if step == "check_pairs":
                item, what = meaning[f"{name}/{i}"]
                out[item][what] = x
            else:
                out[i]["whole"] = x
    save("checks.json", out)


def step_select(_) -> None:
    items, changes, checks, data = load(HELD / "items.json"), load(HELD / "changes.json"), load(HELD / "checks.json"), load(ONE / "inputs/source.json")
    out, why = [], Counter()
    for x in items:
        new, c, bad = changes[x["id"]]["changed"], checks[x["id"]], []
        kind = None
        if not new:
            bad = ["no good change"]
        elif x["place"]:
            d = copy.deepcopy(data[x["set"]])
            next(p for p in d["paragraphs"] if p["address"] == x["paragraph"])["text"] = new
            kind = sorter(x["set"], d).kind(x["paragraph"], x["place"])
            bad = [w for w, b in ((f"now {kind}", kind != x["group"]), (f"checker says {c['changed']['conflict']}", c["changed"]["conflict"] != "yes"),
                                  (f"before the change: {c['before']['conflict']}", c["before"]["conflict"] != "no")) if b]
        elif c["whole"]:
            bad = ["checker names a place"]
        elif c.get("harmless", {"conflict": "no"})["conflict"] != "no":
            bad = ["checker says it conflicts"]
        why[(x["set"], x["group"], "; ".join(bad) or "counts")] += 1
        out.append(x | {"changed": new, "writer_why": changes[x["id"]]["why"], "checks": c, "kind_after": kind, "dropped": bad})
    save("tasks.json", out)
    for k, n in sorted(why.items()):
        print(n, *k)
    for g in ("hidden", "findable", "harmless"):
        per = Counter((x["set"], x["paragraph"]) for x in out if x["group"] == g and not x["dropped"])
        print(g, "that count:", sum(per.values()), "| at most two of a paragraph:", sum(min(n, PLAN["per_paragraph"]) for n in per.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = {"pick": step_pick, "write": step_write, "check": step_check, "select": step_select}
    p.add_argument("step", choices=steps)
    for n in ("third", "judged", "work", "datasets", "claude", "token-file", "agy", "login"):
        p.add_argument("--" + n, type=Path)
    a = p.parse_args()
    steps[a.step](a)
