"""Addresses, and which paragraphs can be drawn."""
from invented import LEASE, gate, lease
from rules.addresses import Source, anchor, read_set
from rules.draw import draw, pool, prose_words

s = lease()
assert [p["address"] for p in s.pars if p["doc"] == "Lease"] == [
    "Lease 1", "Lease 1.1", "Lease 1.2", "Lease 1.2:a", "Lease 1.2:b", "Lease 1.2:b.i", "Lease 2", "Lease 2.1", "Lease 2.1:a", "Lease 2.1:b",
    "Lease 2.2", "Lease 2.3", "Lease 3", "Lease 3.1", "Lease 3.2"]
assert s.at["Lease 1"]["kind"] == "heading" and s.at["Lease 1.2:b.i"]["under"] == ["Lease 1", "Lease 1.2", "Lease 1.2:b"]
assert s.at["Lease 1.1"]["marked"] == ["Plot"] and "<" not in s.at["Lease 1.1"]["text"]
assert s.sections["Lease 1.1"]["title"] == "Planting" and s.sections["Lease 3.1"]["title"] == "Crop"
assert s.section("Note 1") == "Note 1" and s.at["Note 1"]["kind"] == "par"              # a contract with top clauses only
for a, b, yes in (("Lease 1", "Lease 1.2:b", True), ("Lease 1.2", "Lease 1.2:b.i", True), ("Lease 1.2:b", "Lease 1.2:b.i", True),
                  ("Lease 1.2:a", "Lease 1.2:b", False), ("Lease 1.2:b", "Lease 1.2", False), ("Lease 1.1", "Lease 1.2", False)):
    assert s.covers(a, b) == yes, (a, b)
try:
    read_set("contract", {"X": "# X\n\n1. a\n        a. too deep\n"})
    raise SystemExit("a clause without the one above it was accepted")
except ValueError:
    pass

g = gate()
got = {p["address"]: p for p in g.pars}
assert list(got) == ["KEP-7#kep-7-paint-the-gate", "KEP-7#summary", "KEP-7#summary:1", "KEP-7#summary:2", "KEP-7#summary:3", "KEP-7#colour-choice",
                     "KEP-7#colour-choice:1", "KEP-7#colour-choice:2", "KEP-7#colour-choice:3", "KEP-7#test-plan", "KEP-7#test-plan:1",
                     "KEP-7#test-plan:2", "KEP-7#test-plan-1", "KEP-7#test-plan-1:1", "KEP-7#test-plan-1:2"], list(got)
assert got["KEP-7#summary:2"]["text"].endswith("and here") and got["KEP-7#colour-choice:2"]["kind"] == "code"
assert "# not a heading" in got["KEP-7#colour-choice:2"]["text"] and got["KEP-7#test-plan-1:2"]["kind"] == "links"
assert "Say what" not in g.text("KEP-7#summary") and "example.com" not in g.text("KEP-7#test-plan-1")
assert got["KEP-7#summary:1"]["line"] == 13                                              # a cut comment does not move the lines
assert g.above("KEP-7#test-plan") == ["KEP-7#colour-choice", "KEP-7#kep-7-paint-the-gate", "KEP-7"]
assert anchor("Add `a.b/c` & [more](x)") == "add-abc--more"

# what can be drawn: no headings, code or links, no template text, and one of each group of near-copies
assert prose_words("- `pkg/a b`: 2023 https://example.com/x y") == 1
plan = {"paragraphs": 2, "min_words": 4, "template_files": 3, "seed": 1}
same = "Every owner of a gate has to fill in this part of the page.\n\n"
docs = {f"D{i}": f"# D{i}\n\n{same}This text is about number {w} and nothing else at all.\n" for i, w in enumerate(("one", "two", "three"))}
d = Source(read_set("proposal", docs))
assert [p["address"] for p in pool(d, plan, True)] == ["D0#d0:2", "D1#d1:2", "D2#d2:2"] and len(pool(d, plan, False)) == 6
assert len(draw(d, plan, "x", False)) == 2 and draw(d, plan, "x", False) == draw(d, plan, "x", False)
copies = Source(read_set("contract", {"A": LEASE, "B": LEASE}))
n = len({p["text"] for p in pool(copies, plan, False)})
texts = [p["text"] for p in draw(copies, plan | {"paragraphs": n}, "x", False).values()]
assert len(set(texts)) == n
try:
    draw(copies, plan | {"paragraphs": n + 1}, "x", False)
    raise SystemExit("a near-copy was drawn")
except ValueError:
    pass
print("ok addresses")
