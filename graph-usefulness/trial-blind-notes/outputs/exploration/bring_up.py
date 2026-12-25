#!/usr/bin/env python3
"""What brings up a note, or a rule, when a change arrives? Written after the trial. No model. Standard library only.

  bring_up.py --clones G        -> bring_up.json, next to this file

G holds git clones: eth and otel as in the trial, and runtime-spec, image-spec (both github.com/opencontainers) and
cloudevents (github.com/cloudevents/spec).

notes  For each case of the trial: which of the agent's notes come up with the real change, and how many with up to 60 other
       commits near it that touch the same folder.
reach  For 15 real changes that made a rule wrong elsewhere: does a way lead from the change to that rule, and how long is
       its list? A list holds sections that the change did not touch.

A section runs from one heading to the next. A name is a word in code marks in a heading, the name of a function or class, or a
constant in the first column of a table. A name or term does not count in a folder where more than a tenth of the sections use it.
  link       the note's `ensured_by` stands in a changed section
  edited     the rule itself stands in a changed section
  uses       the section uses a name that a changed section defines
  used by    a changed section uses a name that the section defines
  md link    the section has a Markdown link to a changed section
  words      the section has a term from the changed lines: in code marks, with_underscore, or in camelCase. The name of the
             project itself does not count
"""
import argparse
import json
import re
import statistics
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from posixpath import dirname, join, normpath

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(TRIAL / "scripts"))
from flagged import headings  # noqa: E402
from notes import git, load_cases, version  # noqa: E402

RIGHT = {"B": 24, "C": 2}
# (name, kind of text, clone, folder, change, repair, arguable or not). A rule whose heading changed later is given by its words
CASES = [
    ("rows of bits", "code", "eth", "specs", "e524a5830", "1995f56ef", "clear"),
    ("committee", "code", "eth", "specs", "75121756d", "d00c9ae82", "clear"),
    ("check of a bid", "code", "eth", "specs", "bc8470b67", "0c68a7e94", "arguable"),
    ("proposer head", "code", "eth", "specs", "43e716773", "0524372ef", "arguable"),
    ("seen_ttl", "prose", "eth", "specs", "95f36d99cf", "1242368b58", "clear"),
    ("OnEnding", "prose", "otel", "specification", "c55650e0", "3d01ce3e", "clear"),
    ("synchronous gauge", "prose", "otel", "specification", "d4b241f451", "17bda0bad6", "clear"),
    ("provider of logs", "prose", "otel", "specification", "560e5a86", "50628905", "clear"),
    ("identity of a scope", "prose", "otel", "specification", "ee00d2e0", "e5b37e1b", "clear"),
    ("payload renamed", "prose", "otel", "specification", "f85fe4d2f8", "64e772d857", "clear"),
    ("host name renamed", "prose", "otel", "specification", "f09e115d51", "c8c7cb47af", "clear"),
    ("type of a span", "prose", "otel", "specification", "41d51ace07", "01b97dea4c", "arguable"),
    ("links to /proc", "prose", "runtime-spec", ".", "279c3c0", "3aa9eb8", "clear"),
    ("mediaType", "prose", "image-spec", ".", "5fc84e5", "99e6104", "clear"),
    ("keys of extensions", "prose", "cloudevents", ".", "044d6aa", "4401c6d", "clear"),
]
BY_WORDS = {"check of a bid": ("specs/gloas/p2p-interface.md", "is_active_builder(state, bid.builder_index)"), "host name renamed": ("", "host.hostname")}
PROJECT = ("OpenTelemetry", "CloudEvent", "CloudEvents")       # the name of the project says nothing about a rule
WAYS = ("uses", "used by", "md link", "words")
words = lambda t: set(re.findall(r"[A-Za-z_]\w+", t))


def is_contents(text: str) -> bool:
    lines = [l for l in text.split("\n")[1:] if l.strip()]
    return len(lines) > 2 and sum(bool(re.match(r"\s*[-*+] \[.*\]\(#", l)) for l in lines) > len(lines) / 2


def sections(docs: dict[str, str]) -> dict[tuple[str, str], str]:
    """{(file, heading): text}, without tables of contents and change logs."""
    out = {}
    for f, t in docs.items():
        if not re.search(r"(?i)change|release|roadmap|languages/", f):
            for l, h in zip(t.split("\n"), headings(t)):
                out.setdefault((f, h), []).append(l)
    return {k: s for k, v in out.items() if not is_contents(s := "\n".join(v))}


def defines(heading: str, text: str) -> set[str]:
    return set(re.findall(r"`([A-Za-z_]\w+)`", heading)) | set(re.findall(r"(?m)^(?:def|class) (\w+)", text)) | set(re.findall(r"(?m)^\| *`([A-Z][A-Z0-9_]+)`", text))


def terms(line: str) -> set[str]:
    return {x for x in set(re.findall(r"`([^`]{3,40})`", line)) | {w for w in words(line) if re.search(r"[a-z][A-Z]|_", w)} if len(x) > 2 and x not in PROJECT}


def anchor(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.lstrip("# ").lower()).replace(" ", "-")


class Old:
    """The text before a change, with what the ways need to know about it."""

    def __init__(self, secs: dict):
        self.secs, self.words = secs, {k: words(t) for k, t in secs.items()}
        self.own = {k: defines(k[1], t) for k, t in secs.items()}
        self.size, self.count = Counter(dirname(f) for f, _ in secs), {}
        for (f, _), w in self.words.items():
            self.count.setdefault(dirname(f), Counter()).update(w)

    def rare(self, names: set[str], folder: str) -> set[str]:
        return {n for n in names if self.count[folder][n] <= self.size[folder] / 10}

    def ways(self, changed: dict, search: bool = True) -> dict[str, set]:
        """{way: sections}. Sections that the change touched can be in it."""
        out = {w: set() for w in WAYS}
        both = lambda v: (v[0] or "") + "\n" + (v[1] or "")
        names = set().union(*(defines(k[1], both(v)) for k, v in changed.items()))
        used = set().union(*(words(both(v)) for v in changed.values()))
        anchors = {(f, anchor(h)) for f, h in changed}
        lines = set().union(*(set((a or "").split("\n")) ^ set((b or "").split("\n")) for a, b in changed.values()))
        found = {t: re.compile(rf"(?<!\w){re.escape(t)}(?!\w)") for t in sorted(set().union(*map(terms, lines)))} if search else {}
        self.by_term = {}
        for t, r in found.items():
            hits = [k for k, s in self.secs.items() if t in s and r.search(s)]
            n = Counter(dirname(f) for f, _ in hits)
            self.by_term[t] = {k for k in hits if n[dirname(k[0])] <= self.size[dirname(k[0])] / 10}
            out["words"] |= self.by_term[t]
        rare = {d: self.rare(names, d) for d in self.size}
        for k, t in self.secs.items():
            d = dirname(k[0])
            if self.words[k] & (rare[d] - self.own[k]):
                out["uses"].add(k)
            if self.rare(self.own[k], d) & used:
                out["used by"].add(k)
            if any((k[0] if not p else normpath(join(d, p)), a) in anchors for p, a in re.findall(r"\]\(([^)#\s]*)#([^)\s]+)\)", t)):
                out["md link"].add(k)
        return out


def compare(a: dict, b: dict) -> dict:
    return {k: (a.get(k), b.get(k)) for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def at(repo: Path, commit: str, folder: str) -> dict:
    return sections(version(repo, commit, folder))


def change(repo: Path, commit: str, folder: str) -> dict:
    """Only files that differ are split, which saves most of the time."""
    a, b = version(repo, commit + "^", folder), version(repo, commit, folder)
    differ = {f for f in a.keys() | b.keys() if a.get(f) != b.get(f)}
    return compare(*(sections({f: t for f, t in x.items() if f in differ}) for x in (a, b)))


def reach(job: tuple) -> dict:
    clones, (name, kind, clone, folder, cause, repair, how) = job
    repo = clones / clone
    old, changed, fixed = Old(at(repo, cause + "^", folder)), change(repo, cause, folder), change(repo, repair, folder)
    file, text = BY_WORDS.get(name, (None, None))
    rule = {k for k, s in old.secs.items() if (k in fixed and fixed[k][0] is not None if text is None else k[0].startswith(file) and text in s)} - changed.keys()
    if not rule:
        sys.exit(f"{name}: the rule was not there before the change, or the change touched it")
    ways = {w: s - changed.keys() for w, s in old.ways(changed).items()}
    ways["names, both ways"] = ways["uses"] | ways["used by"]
    return {"case": name, "text": kind, "how_clear": how, "sections": len(old.secs), "rule": sorted(" ".join(k) for k in rule),
            "ways": {w: {"reaches_the_rule": bool(rule & s), "list": len(s)} for w, s in ways.items()},
            "terms_that_reach_it": sorted(t for t, ks in old.by_term.items() if ks & rule)}


def come_up(old: Old, notes: list[dict], places: dict, changed: dict) -> dict[str, list[int]]:
    ways = old.ways(changed, search=False)
    out = {"link": [n for n, (_, e) in places.items() if e in changed], "edited": [n for n, (r, _) in places.items() if r in changed]}
    out["edited or uses"] = [n for n, (r, _) in places.items() if r in changed or r in ways["uses"]]
    return out


def of_notes(job: tuple) -> dict:
    clones, x, notes = job
    repo, docs = clones / x["repo"], version(clones / x["repo"], x["cause"] + "^", x["folder"])
    old, place = Old(sections(docs)), lambda f, lines: (f, headings(docs[f])[lines[0] - 1]) if f and lines else None
    places = {n["n"]: (place(x["file"], n["lines"]), place(e["file"], e["lines"]) if (e := n.get("ensured_by")) else None) for n in notes}
    log = lambda *a: git(repo, "log", "--no-merges", "--format=%H", *a, "--", f"{dirname(x['file'])}/*.md").decode().split()
    near = log("-30", x["cause"] + "^") + log("--reverse", f"{x['cause']}..HEAD")[:30]
    others = [come_up(old, notes, places, c) for h in near if (c := change(repo, h, x["folder"]))]
    real, right = come_up(old, notes, places, change(repo, x["cause"], x["folder"])), RIGHT.get(x["id"])
    return {"case": x["id"], "notes": len(notes), "other_commits": len(others), "ways": {w: {
        "real_change": v, "right_note_is_there": right in v if right else None,
        "other_commits_median": statistics.median(len(o[w]) for o in others), "other_commits_most": max(len(o[w]) for o in others)} for w, v in real.items()}}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--clones", type=lambda s: Path(s).resolve(), required=True)
    clones = p.parse_args().clones
    notes = {r["case"]: r["notes"] for r in json.loads((HERE.parent / "notes.json").read_text(encoding="utf-8"))}
    with ProcessPoolExecutor(6) as pool:
        a = pool.map(of_notes, [(clones, x, notes[x["id"]]) for x in load_cases(TRIAL / "key")])
        b = pool.map(reach, [(clones, c) for c in CASES])
        out = {"notes": list(a), "reach": list(b)}
    (HERE / "bring_up.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in out["notes"]:
        print(r["case"], r["notes"], "notes,", r["other_commits"], "other commits", *(f"\n   {w}: {len(v['real_change'])} come up, right one: {v['right_note_is_there']}, others: median {v['other_commits_median']}, most {v['other_commits_most']}" for w, v in r["ways"].items()))
    for r in out["reach"]:
        print(f"{r['case']:20} {r['text']:5} {r['how_clear']:8} of {r['sections']:4}", *(f"| {w} {'YES' if v['reaches_the_rule'] else '-'} {v['list']}" for w, v in r["ways"].items()))


if __name__ == "__main__":
    main()
