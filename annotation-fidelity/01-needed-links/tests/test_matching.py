"""Small invented cases for each rule of matching.py and reading.py, for the word comparison and for ranges.
Standard library only.
"""
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY), str(STUDY / "scripts")]
from rules.reading import join, needed, places, proper  # noqa: E402
from rules.words import words  # noqa: E402
from rules.matching import Graph, Source, fewest_cuts, judge, reach  # noqa: E402
from score_study import score_written, unwritten_links, weights  # noqa: E402

P = {}
def par(line, sec, path=(), kind="par", under=()):
    """Add a paragraph to the invented source."""
    P[f"a.md|{line}"] = {"section": sec, "path": list(path), "term": "", "kind": kind, "under": list(under)}
par(1, "", kind="subpart")
par(3, "1.1", kind="heading"); par(5, "1.1", "a"); par(7, "1.1", ("a", "1"), under=[5]); par(9, "1.1", "b")
par(11, "1.2", kind="heading"); par(13, "1.2", "a"); par(15, "1.2", ("a", "1"), under=[13]); par(17, "1.2", "b")
S = Source(P)
def node(at, *holds): return {"at": [f"a.md|{at}"], "holds": [f"a.md|{x}" for x in (at, *holds)], "topic": "x", "type": "Rule"}
def entry(line, target, limits=False, i="1"): return {"id": i, "file": "a.md", "line": line, "target": target, "limits": limits, "depends": True}
def one(e, nodes, edges, refs=()): return judge(S, [e], nodes, edges, list(refs), True)["entries"][e["id"]]
D, Q = "depends_on", "qualifies"

N = {"A": node(5, 7), "B": node(13), "C": node(17)}
assert one(entry(5, "§ 1.2(a)"), N, [["A", "B", D]])["way"] == ["exact", "exact"]
assert one(entry(7, "§ 1.2(a)"), N, [["A", "B", D]])["way"] == ["above", "exact"]      # (a)(1) is plain text of A
assert not one(entry(9, "§ 1.2(a)"), N, [["A", "B", D]])["found"]                       # (b) is not under (a)
assert one(entry(5, "§ 1.2(a)(1)"), N, [["A", "B", D]])["why"] == "no node at the named place"
assert one(entry(5, "§ 1.2"), N, [["A", "C", D]])["way"] == ["exact", "below"]           # any node of the section
assert one(entry(5, "§ 1.2(a)"), N, [["A", "C", D]])["why"] == "nodes at both places, no link"
assert one(entry(5, "§ 1.2(a)"), N, [["B", "A", D]])["why"] == "link in the wrong direction"
assert one(entry(5, "§ 1.2(a)"), N, [], [["A", "B"]])["why"] == "only a [ref: ]"
# exceptions: both directions, each with its own relation
assert one(entry(5, "§ 1.2(a)", True), N, [["B", "A", Q]])["found"]
assert one(entry(5, "§ 1.2(a)", True), N, [["A", "B", D]])["found"]
assert not one(entry(5, "§ 1.2(a)", True), N, [["A", "B", Q]])["found"]
assert not one(entry(5, "§ 1.2(a)"), N, [["B", "A", Q]])["found"]
# an exception to a paragraph covers what stands below it, and nothing beside it; a plain link does not
U = {"A": node(5), "K": node(7), "C": node(9), "B": node(13)}
assert one(entry(7, "§ 1.2(a)", True), U, [["B", "A", Q]])["way"] == ["above", "exact"]
assert not one(entry(9, "§ 1.2(a)", True), U, [["B", "A", Q]])["found"]
assert not one(entry(7, "§ 1.2(a)", True), U, [["A", "B", D]])["found"]
assert not one(entry(7, "§ 1.2(a)"), U, [["B", "A", Q]])["found"]
# nesting is no link; a typed heading covers its section; a typed subpart covers nothing
assert not one(entry(5, "§ 1.2(a)"), N, [["A", "B", "contains"]])["found"]
H = N | {"H": node(11), "S": node(1)}
assert one(entry(5, "§ 1.2(b)"), {"A": N["A"], "H": H["H"]}, [["A", "H", D]])["way"] == ["exact", "heading"]
assert not one(entry(5, "§ 1.2(b)"), H, [["A", "S", D]])["found"]
# a child of the named paragraph counts, a node on the paragraph above it does not
assert one(entry(5, "§ 1.2(a)"), {"A": N["A"], "K": node(15)}, [["A", "K", D]])["way"] == ["exact", "below"]
# circles: the missing entry is blocked only if all links on the circle are right
two = [entry(5, "§ 1.2(a)", i="1"), entry(13, "§ 1.1(a)", i="2")]
r = judge(S, two, N, [["A", "B", D]], [], True)["entries"]
assert r["1"]["found"] and r["2"]["blocked"]
r = judge(S, two, H, [["A", "B", D]], [], True)["entries"]
assert r["2"]["blocked"]                                                                 # a typed heading is no way round
r = judge(S, [two[1]], N, [["A", "B", D]], [], True)["entries"]
assert not r["2"]["blocked"]                                                             # A -> B is not in this key
r = judge(S, two, N, [["A", "B", D], ["B", "A", D]], [], True)
assert len(r["cut"]) == 1 and sorted((x["found"], x["blocked"]) for x in r["entries"].values()) == [(False, True), (True, False)]
# the cut takes the fewest links, and among those the ones the key does not need
E = [("A", "B", D), ("B", "C", D), ("C", "A", D), ("C", "B", D)]
assert fewest_cuts(E, lambda c: 0) == [("B", "C", D)]
E = [("A", "B", D), ("B", "A", D)]
assert fewest_cuts(E, lambda c: sum(e == ("A", "B", D) for e in c)) == [("B", "A", D)]
assert reach(E, "A", "C") is None
# words
src = "# T\n\n(a) You shall do it. Then stop.\n\n(b) End."
assert words(src, src)[0]["changed"] == []
w = words(src, "# T\n\n(a) You may do it.\n\nThen stop.\n\n(b) End.")[0]
assert [(c["was"], c["now"]) for c in w["changed"]] == [("shall", "may")] and w["added_breaks"] == 1
w = words(src, "# T\n\n**Rule (X :** (a) You shall do it. Then stop. [-> @rule:x\n\n(b) End.")[0]
assert not w["changed"] and len(w["leftover"]) == 2, w
assert words(src, "# T\n\n(a) You shall do it. Then stop.")[0]["changed"][0]["was"] == "(b) End."
# a phrase with a range is one entry, split among its places
rng = [entry(5, "§ 1.2(a)", i="1") | {"start": 9, "range": True}, entry(5, "§ 1.2(b)", i="2") | {"start": 9, "range": True},
       entry(9, "§ 1.2(b)", i="3") | {"start": 0}, entry(9, "§ 1.2(a)", i="4") | {"start": 0}]
assert [float(x) for x in weights(rng).values()] == [.5, .5, 1, 1]
s = {"nodes": N | {"E": node(9)}, "edges": [["A", "B", D], ["E", "C", D]]}
w, exact = score_written(s, rng, S)
assert (w["entries"], w["found"], w["share"], float(exact)) == (3, 1.5, .5, .5), w
# only links that no reference asks for go to the judge; one that points the wrong way does
s["edges"] += [["B", "E", D], ["C", "A", D]]
assert unwritten_links(S, s, {"entries": rng[:1] + rng[2:3]}) == [("B", "E", D), ("C", "A", D)]

# the readers: what is dropped
say = lambda *ps: [{"place": p, "how": "needs", "why": ""} for p in ps]
assert places(S, "a.md|7", say("§ 1.1(a)", "§ 1.1(a)(1)", "§ 1.1", "§ 9.9", "nonsense", "§ 1.1(b)")) == ({"§ 1.1(b)": False}, 2)
assert places(S, "a.md|5", say("§ 1.1(a)(1)", " §  1.2(a) ")) == ({"§ 1.2(a)": False}, 0)
# what both name: the same place, or one in the other; a whole section is too wide
no = lambda *a: dict.fromkeys(a, False)
assert join(no("§ 1.2(a)"), {"§ 1.2(a)": True}) == ({"§ 1.2(a)": True}, [])
assert join(no("§ 1.2(a)(1)", "§ 1.2(b)"), no("§ 1.2(a)")) == (no("§ 1.2(a)"), ["§ 1.2(b)"])
assert join(no("§ 1.2"), no("§ 1.2(a)")) == (no("§ 1.2(a)"), [])
assert join(no("§ 1.2"), no("§ 1.2")) == (no("§ 1.2"), [])
assert join(no("§ 1.3[Person]"), no("§ 1.3[Person](1)", "§ 1.3[State]")) == (no("§ 1.3[Person]"), ["§ 1.3[State]"])
assert join(no("§ 1.2(a)(1)", "§ 1.2(a)"), no("§ 1.2(a)(1)")) == (no("§ 1.2(a)(1)"), [])
r = needed(S, {"paragraphs": {"R1": {"file": "a.md", "line": 9, "address": "§ 1.1(b)"}},
               "readers": [{"answers": {"R1": say("§ 1.2(a)", "§ 1.2(b)")}}, {"answers": {"R1": say("§ 1.2(a)(1)", "§ 7")}}]})
assert [(e["line"], e["target"]) for e in r["entries"]] == [(9, "§ 1.2(a)")] and r["apart"] == [["§ 1.1(b)", "§ 1.2(b)"]] and r["unknown_addresses"] == 1, r
for bad in ({}, {"R1": "x"}, {"R1": [{"place": "§ 1.2"}]}, {"R1": [{"place": "§ 1.2", "how": "maybe"}]}, {"R1": [], "R2": []}):
    assert not proper(bad, {"R1"}), bad
assert proper({"R1": []}, {"R1"}) and proper({"R1": say("§ 1.2")}, {"R1"})
print("ok")
