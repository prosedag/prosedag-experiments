#!/usr/bin/env python3
"""Draw links of the graph at random and write them for the judge. Standard library only.

Only links that no written reference of the answer key asks for are drawn: the key settles the others.

  --sheet    one shuffled list for the judge
  --secret   what stands behind each item

The sheet holds the source text of both places, their section numbers and the claim in words. Topic,
alias, type and session stand only in the secret file, which the judge never sees.

Planted wrong links show whether the judge says yes too easily. They are left out of every share.
  far          the second passage is that of a node in another section
  sibling      the second passage is a neighbour of the right one: same level, next label
  reversed     a `depends_on` link read the wrong way round
None of them is a link of the graph or a reference of the key. The last two are near misses. Some of them
can be true by accident, so the pass mark leaves room for that. If there are too few near misses, far
ones take their place.

Numbers and seed are in study.json["judging"]. The same input always gives the same sheet.
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 2)]          # scripts/ and the study
from rules.matching import Source, drawable_links, key  # noqa: E402
from rules.structure import read  # noqa: E402
from score_study import unwritten_links, written_pairs  # noqa: E402

SAY = {"depends_on": "FIRST depends on SECOND", "qualifies": "FIRST limits SECOND"}


class Sheets:
    """Settings, source, key, and the links drawn from each session."""

    def __init__(self, study_dir: Path, source: Path, raw: Path):
        """Load the files and draw the links."""
        study = json.loads((study_dir / "study.json").read_text(encoding="utf-8"))
        self.plan, self.arm = study["judging"], study["marked_arm"]
        self.pars = {key(x.file, x.line): x for x in read(source)[0]}
        self.key = json.loads((study_dir / "inputs" / "answer_key.json").read_text(encoding="utf-8"))
        self.src = Source(self.key["paragraphs"])
        self.cites: dict[str, set[str]] = {}             # place -> all places that its references name
        for e in self.key["entries"]:
            top, below = self.src.target(e["target"])
            self.cites.setdefault(key(e["file"], e["line"]), set()).update(top | below)
        self.sessions = json.loads(raw.read_text(encoding="utf-8"))["arms"][self.arm]
        self.all = {s["id"]: drawable_links(s) for s in self.sessions}
        self.links = {s["id"]: unwritten_links(self.src, s, self.key) for s in self.sessions}
        self.drawn = {i: self.random(i).sample(l, min(self.plan["links"], len(l))) for i, l in self.links.items()}

    def random(self, name: str) -> random.Random:
        """A generator of its own for each purpose, so that one draw does not change another."""
        return random.Random(f"{self.plan['seed']}/{self.arm}/{name}")

    def text(self, node: dict) -> str:
        """The node's own paragraph and the plain text that belongs to it. For a heading: its section."""
        at = node["at"][0]
        x = self.pars[at]
        if x.kind == "subpart":
            body = [x.text.lstrip("# "), "(the heading of the whole subpart)"]
        elif x.kind == "heading":
            body = [x.text.lstrip("# "), "(the whole section; its text begins:)"]
            body += [y.text for y in self.pars.values() if y.section == x.section and y.kind == "par"]
        else:
            body = [f"[stands under: {self.pars[key(x.file, n)].text[:200]}]" for n in sorted(x.under)] + [x.text]
            body += [self.pars[k].text for k in sorted(node["holds"], key=lambda k: int(k.split("|")[1]))
                     if k != at and at in self.src.under(k)]
        t = "\n".join(body)
        limit = self.plan["max_passage_chars"]
        return t if len(t) <= limit else t[:limit] + " [...]"

    def item(self, session: str, first: dict, second: dict, link: list[str], **more) -> dict:
        """One item: both passages, and what stands behind it."""
        side = lambda node: {"place": self.pars[node["at"][0]].address, "text": self.text(node)}
        return {"arm": self.arm, "session": session, "link": link, "first": side(first), "second": side(second),
                "planted": ""} | more

    def near_misses(self) -> list[dict]:
        """study.json's number of near misses, siblings and reversed links in turn, as far as there are any."""
        kinds: dict[str, list[dict]] = {"sibling": [], "reversed": []}
        for s in self.sessions:
            n, rng = s["nodes"], self.random(f"near/{s['id']}")
            joined = {(n[a]["at"][0], n[b]["at"][0]) for a, b, _ in self.all[s["id"]]}
            for a, b, r in self.drawn[s["id"]]:
                pa, pb = n[a]["at"][0], n[b]["at"][0]
                apart = lambda p, q: p != q and p not in self.src.under(q) and q not in self.src.under(p)
                false = lambda p, q: apart(p, q) and (p, q) not in joined and q not in self.cites.get(p, ())
                if r != "depends_on" or not apart(pa, pb):
                    continue
                x = self.pars[pb]
                beside = [k for k, y in self.pars.items() if x.kind == y.kind == "par" and x.path and len(x.path) == len(y.path)
                          and (x.section, x.term, x.path[:-1]) == (y.section, y.term, y.path[:-1]) and x.path != y.path and false(pa, k)]
                if beside:
                    k = rng.choice(beside)
                    kinds["sibling"].append(self.item(s["id"], n[a], {"at": [k], "holds": [k]}, [a, k, r], planted="sibling"))
                if false(pb, pa):
                    kinds["reversed"].append(self.item(s["id"], n[b], n[a], [b, a, r], planted="reversed"))
        rows = []
        for name, group in kinds.items():
            seen: set = set()
            group[:] = [x for x in group if (p := (x["first"]["place"], x["second"]["place"])) not in seen and not seen.add(p)]
            self.random(f"near/{name}").shuffle(group)
        while len(rows) < self.plan["near_misses_among_planted"] and any(kinds.values()):
            rows += [g.pop() for g in kinds.values() if g]
        return rows[:self.plan["near_misses_among_planted"]]

    def far_misses(self) -> list[dict]:
        """A wrong link for each drawn one, if there is a fitting node in a third section."""
        pool = []
        for s in self.sessions:
            n, links, rng = s["nodes"], self.all[s["id"]], self.random(f"far/{s['id']}")
            refs = written_pairs(self.src, n, self.key["entries"])
            joined = {(a, b) for a, b, _ in links} | {(b, a) for a, b, _ in links}
            section = lambda i: self.src.section(n[i]["at"][0])
            ends = sorted({b for _, b, _ in links})
            for a, b, r in self.drawn[s["id"]]:
                other = [e for e in ends if e != a and (a, e) not in joined and (a, e) not in refs
                         and len({section(e), section(a), section(b), ""}) == 4]
                if other:
                    e = rng.choice(other)
                    pool.append(self.item(s["id"], n[a], n[e], [a, e, r], planted="far"))
        return pool

    def real(self) -> list[dict]:
        """The drawn links."""
        return [self.item(s["id"], s["nodes"][a], s["nodes"][b], [a, b, r]) for s in self.sessions for a, b, r in self.drawn[s["id"]]]


def sheet(rows: list[tuple[str, dict]]) -> list[dict]:
    """What a judge sees of each (id, item): the claim and both passages."""
    return [{"id": i, "claim": SAY[x["link"][2]], "first": x["first"], "second": x["second"]} for i, x in rows]


def main() -> None:
    """See the module docstring."""
    p = argparse.ArgumentParser(description="Draw the links for the judge.")
    for name in ("study-dir", "source", "raw", "sheet", "secret"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    s = Sheets(a.study_dir, a.source, a.raw)
    dump = lambda f, data: f.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    near = s.near_misses()
    far, n_far = s.far_misses(), s.plan["planted_wrong_links"] - len(near)
    if len(far) < n_far:
        sys.exit(f"too few links to judge: {n_far} far misses are needed, {len(far)} can be made. Score the study without judgements")
    rows = s.real() + near + s.random("far").sample(far, n_far)
    s.random("order").shuffle(rows)
    rows = [(f"L{i:03}", x) for i, x in enumerate(rows, 1)]
    dump(a.sheet, sheet(rows))
    dump(a.secret, [{"id": i, **{k: x[k] for k in ("arm", "session", "link", "planted")}} for i, x in rows])
    print(len(rows), "links,", sum(bool(x["planted"]) for _, x in rows), "of them planted")


if __name__ == "__main__":
    main()
