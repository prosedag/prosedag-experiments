"""When does a link of the graph count for an entry of the answer key? Standard library only.

These are the rules of the study. STUDY.md only sums them up.

Places. A place of the source is a (file, line) pair. `pars` is the index of structure.py:
{"file|line": {"section", "path", "term", "kind", "under": [lines]}}.

Level. The finest place that the text names counts. A node holds a paragraph if it stands on it,
or on a paragraph above it and the paragraph is plain text inside the node. For the named place, a
node on a part of it counts too. A node on a section's heading holds the whole section; a node on a
subpart's heading holds nothing. If the text names a whole section, any node of that section counts.
The two nodes must be different. How each end is held is kept ("exact", "below", "above",
"heading"), so that weak matches can be reported apart.

Relation. `depends_on` from the citing to the named place always counts. `qualifies` counts from the
named to the citing place if the named place limits the citing text (the direction the skill asks
for), and from the citing to the named place if it does not. A place that limits a paragraph also limits
what stands below it, so a `qualifies` link to a paragraph above the citing one counts as well. Nesting and
`[ref: ]` never count.

Circles. proseDAG allows no circle of `depends_on` and `qualifies`. If a graph has one, the fewest
links that open it are taken out before scoring (`fewest_cuts`). A missing entry is "blocked" if
every link that would satisfy it closes a circle whose other links are all right by the key. A way
round over a typed heading is ignored if both places have nodes of their own.

Ranges are weighted in score_study.py (`weights`).
"""
from __future__ import annotations

import re

CAUSAL = ("depends_on", "qualifies")
ADDRESS = re.compile(r"^§ ([\d.]+)(?:\[(.*)\])?((?:\([^)]+\))*)$")


def split_address(a: str) -> tuple[str, str, tuple[str, ...]]:
    """"§ 160.103[Term](1)(ii)" -> ("160.103", "Term", ("1", "ii")). Raises ValueError on anything else."""
    m = ADDRESS.match(a)
    if not m:
        raise ValueError(f"no address: {a!r}")
    return m[1], m[2] or "", tuple(re.findall(r"\(([^)]+)\)", m[3]))


def key(file: str, line: int) -> str:
    """The name of a place: "file|line"."""
    return f"{file}|{line}"


class Source:
    """The paragraphs of the source, by place and by section."""

    def __init__(self, pars: dict[str, dict]):
        """Index the paragraphs by section."""
        self.pars = pars
        self.by_section: dict[str, list[str]] = {}
        for k, p in pars.items():
            if p["section"]:
                self.by_section.setdefault(p["section"], []).append(k)

    def section(self, k: str) -> str:
        """The section number of a place; "" outside a section."""
        return self.pars[k]["section"]

    def under(self, k: str) -> set[str]:
        """The places of the paragraphs above this one."""
        f = k.split("|")[0]
        return {key(f, n) for n in self.pars[k]["under"]}

    def target(self, address: str) -> tuple[set[str], set[str]]:
        """(the lines that hold the named label, the lines below them); a section has
        its heading in the first set and everything else in the second."""
        sec, term, path = split_address(address)
        lines = self.by_section.get(sec, [])
        if not term and not path:
            head = {k for k in lines if self.pars[k]["kind"] == "heading"}
            return head, set(lines) - head
        inside = [k for k in lines if self.pars[k]["term"] == term
                  and tuple(self.pars[k]["path"][:len(path)]) == path and self.pars[k]["kind"] == "par"]
        if not path:                                  # a whole definition
            top = {k for k in inside if not self.under(k) & set(inside)}
            return top, set(inside) - top
        if not inside:
            return set(), set()
        first = min(inside, key=lambda k: int(k.split("|")[1]))
        return {first}, set(inside) - {first}


class Graph:
    """One session's graph. nodes: {id: {"at": [declared lines], "holds": [lines], "heading": bool}}"""

    def __init__(self, source: Source, nodes: dict[str, dict], edges: list[list[str]]):
        """Keep the links that can count, and index which node holds which place."""
        self.s, self.nodes = source, nodes
        self.edges = sorted({(a, b, r) for a, b, r in edges if a in nodes and b in nodes and r in CAUSAL and a != b})
        self.exact: dict[str, set[str]] = {}
        self.above: dict[str, set[str]] = {}
        self.head: dict[str, set[str]] = {}
        for i, n in nodes.items():
            for k in n["at"]:
                kind = source.pars[k]["kind"]
                if kind == "subpart":
                    continue
                self.exact.setdefault(k, set()).add(i)
                if kind == "heading":
                    for x in source.by_section[source.section(k)]:
                        if x != k:
                            self.head.setdefault(x, set()).add(i)
            at = set(n["at"])
            for k in n["holds"]:
                if k not in at and source.under(k) & at:
                    self.above.setdefault(k, set()).add(i)

    def holders(self, k: str) -> dict[str, str]:
        """{node: how it holds this paragraph}; the closest way wins."""
        out = {i: "heading" for i in self.head.get(k, ())}
        out |= {i: "above" for i in self.above.get(k, ())}
        return out | {i: "exact" for i in self.exact.get(k, ())}

    def named(self, address: str) -> dict[str, str]:
        """{node: how it holds the named place}. A node on a part of the place counts as "below"."""
        top, below = self.s.target(address)
        out: dict[str, str] = {}
        for k in sorted(below):
            for i, how in self.holders(k).items():
                if how == "exact":
                    out[i] = "below"
        for k in sorted(top):
            out |= self.holders(k)
        return out

    def pairs(self, entry: dict) -> dict[tuple[str, str, str], tuple[str, str]]:
        """Each link that would satisfy the entry -> how its ends hold the two places."""
        cite = self.holders(key(entry["file"], entry["line"]))
        name = self.named(entry["target"])
        out = {}
        for a, ha in cite.items():
            for b, hb in name.items():
                if a == b:
                    continue
                out[a, b, "depends_on"] = (ha, hb)
                if entry["limits"]:
                    out[b, a, "qualifies"] = (ha, hb)
                else:
                    out[a, b, "qualifies"] = (ha, hb)
        if entry["limits"]:
            for k in sorted(self.s.under(key(entry["file"], entry["line"]))):
                for a in self.exact.get(k, ()):
                    for b, hb in name.items():
                        if a != b:
                            out.setdefault((b, a, "qualifies"), ("above", hb))
        return out


def reach(edges, start: str, goal: str) -> list[tuple[str, str, str]] | None:
    """A shortest way from start to goal as a list of links."""
    out: dict[str, list] = {}
    for e in edges:
        out.setdefault(e[0], []).append(e)
    back: dict[str, tuple | None] = {start: None}
    todo = [start]
    for n in todo:
        if n == goal:
            way = []
            while back[n]:
                way.append(back[n])
                n = back[n][0]
            return way[::-1]
        for e in out.get(n, ()):
            if e[1] not in back:
                back[e[1]] = e
                todo.append(e[1])
    return None


def _shortest_circle(edges):
    """The links of a shortest circle, or None."""
    best = None
    for e in edges:
        way = reach(edges, e[1], e[0])
        if way is not None and (best is None or len(way) + 1 < len(best)):
            best = [e, *way]
            if len(best) == 2:
                break
    return best


def fewest_cuts(edges, worth, limit: int = 4000) -> list[tuple[str, str, str]]:
    """The fewest links whose removal leaves no circle. Of the smallest sets, the one that
    keeps the most entries: `worth(removed)` is what a set would lose. Each group of nodes
    that lie on common circles is solved on its own."""
    cuts: list = []
    for group in _knots(edges):
        found: list = []
        for size in range(1, len(group) + 1):
            seen: set = set()

            def search(gone: frozenset) -> None:
                """Cut each link of a shortest circle in turn, up to `size` cuts."""
                if gone in seen or len(seen) > limit:
                    return
                seen.add(gone)
                circle = _shortest_circle([e for e in group if e not in gone])
                if circle is None:
                    found.append(tuple(sorted(gone)))
                elif len(gone) < size:
                    for e in circle:
                        search(gone | {e})

            search(frozenset())
            if found:
                break
        cuts += min(found, key=lambda c: (len(c), worth(c), c))
    return cuts


def _knots(edges):
    """The links in groups: each group joins nodes that lie on common circles."""
    ends = {(a, b) for a, b, _ in edges}
    adj: dict[str, set[str]] = {}
    for a, b in ends:
        adj.setdefault(a, set()).add(b)

    def reachable(n):
        """All nodes that a way from n reaches."""
        seen, todo = set(), [n]
        while todo:
            for m in adj.get(todo.pop(), ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return seen

    far = {n: reachable(n) for n in {x for e in ends for x in e}}
    group = {n: frozenset(m for m in far[n] if n in far.get(m, ())) for n in far}
    out = []
    for g in sorted({g for g in group.values() if g}, key=sorted):
        out.append([e for e in edges if e[0] in g and e[1] in g])
    return out


def key_entries(key_doc: dict) -> list[dict]:
    """The entries of the mark: one for each citing paragraph and named place that depends."""
    return [e for e in key_doc["entries"] if e["depends"]]


def judge(source: Source, entries: list[dict], nodes: dict, edges: list, refs: list, cut_first: bool) -> dict:
    """Every entry with what became of it. `cut_first`: take out circles before scoring."""
    g = Graph(source, nodes, edges)
    want = {e["id"]: g.pairs(e) for e in entries}
    have = set(g.edges)

    def lost(cut) -> int:
        """How many entries would no longer be found without the links in `cut`."""
        left = have - set(cut)
        return sum(1 for p in want.values() if have & p.keys() and not left & p.keys())

    cut = fewest_cuts(g.edges, lost)
    if cut and not cut_first:
        raise ValueError("this graph has a circle")
    left = [e for e in g.edges if e not in set(cut)]
    right = {e for p in want.values() for e in p} & set(left)
    ref_pairs = {(a, b) for a, b in refs}
    out = {}
    for e in entries:
        pairs = want[e["id"]]
        hit = sorted(set(left) & pairs.keys(), key=lambda x: (_rank(pairs[x]), x))
        r = {"found_before_cut": bool(have & pairs.keys()), "found": bool(hit), "blocked": False,
             "way": list(pairs[hit[0]]) if hit else None, "link": list(hit[0]) if hit else None, "why": None}
        if not hit:
            cand = sorted(pairs)
            # a way round a circle over a typed heading is not asked for if both places have nodes
            near = [c for c in cand if "heading" not in pairs[c]] or cand
            if not cand:
                f = key(e["file"], e["line"])
                r["why"] = "no node at " + ("either place" if not g.holders(f) and not g.named(e["target"])
                                            else "the citing place" if not g.holders(f)
                                            else "the named place" if not g.named(e["target"]) else "two different places")
            elif all(reach(sorted(right), c[1], c[0]) is not None for c in near):
                r["blocked"], r["why"] = True, "blocked by a circle"
            elif any((a, b) in ref_pairs or (b, a) in ref_pairs for a, b, _ in cand):
                r["why"] = "only a [ref: ]"
            elif have & {(b, a, k) for a, b, _ in cand for k in CAUSAL}:
                r["why"] = "link in the wrong direction"
            else:
                r["why"] = "nodes at both places, no link"
        out[e["id"]] = r
    return {"entries": out, "cut": [list(c) for c in cut], "links": [list(e) for e in left],
            "right_by_key": [list(e) for e in sorted(right)]}


def _rank(ways: tuple[str, str]) -> int:
    """Order of the ways to hold a place, closest first; the weaker end decides."""
    order = {"exact": 0, "below": 1, "above": 2, "heading": 3}
    return max(order[w] for w in ways)


def drawable_links(session: dict) -> list[tuple[str, str, str]]:
    """The links of a session that can be drawn for judging: `depends_on` or `qualifies` between two
    different nodes that both have a place in the source. Sorted, each once."""
    n = session.get("nodes", {})
    return sorted({tuple(e) for e in session.get("edges", []) if e[2] in CAUSAL and e[0] in n and e[1] in n
                   and e[0] != e[1] and n[e[0]]["at"] and n[e[1]]["at"]})
