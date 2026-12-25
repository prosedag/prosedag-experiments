"""How a place is sorted: small invented cases, then the real ones of hand_sorted.json."""
import json

from invented import STUDY, gate, lease
from rules.addresses import Source, read_set
from rules.kinds import Sorter
from rules.search import Search, code_names, words

assert words("hostUsers and policies, 60 glasses") == ["hostuser", "host", "user", "and", "policie", "60", "glasse"]
assert {"--api-audiences", "RuntimeClass", "runAsUser", "user_namespaces", "CRI"} <= code_names("--api-audiences RuntimeClass runAsUser user_namespaces the CRI")
assert not code_names("Nothing here. The Gate is Open")

s = Sorter(lease(), 1, None)
assert s.named("see Sections 2.1 (Drought) and 2.2, and Section 2.1(b)", "Lease 1.1") == {"Lease 2.1": True, "Lease 2.2": True, "Lease 2.1:b": True}
assert s.named("Section 9.9, section 2.1 and Section 2 of the UK Addendum", "Lease 1.1") == {}       # not there, and other papers
for citing, place, kind in (
        ("Lease 1.2", "Lease 2.1:b", "written_out"), ("Lease 1.2", "Lease 2.1", "written_out"),
        ("Lease 1.1", "Lease 3.1", "definition"), ("Lease 1.1", "Lease 3.2", "definition"), ("Note 2", "Note 1", "definition"),
        ("Lease 1.2:a", "Lease 1.2:b", "same_section"), ("Lease 1.2:a", "Lease 2.1:b", "named_nearby"), ("Lease 2.1:a", "Lease 1.2", "named_nearby"),
        ("Lease 2.2", "Lease 1.1", "hidden"), ("Lease 1.1", "Lease 2.3", "hidden")):
    assert s.kind(citing, place) == kind, (citing, place, s.kind(citing, place))
assert s.kind("Lease 2.3", "Lease 3.1") != "definition"                                             # the term is not used

g = Sorter(gate(), 1, 3)
for citing, place, kind in (
        ("KEP-7#summary:1", "KEP-7#colour-choice:1", "written_out"), ("KEP-7#colour-choice:3", "KEP-7#summary:1", "written_out"),
        ("KEP-7#test-plan-1:1", "KEP-7#colour-choice:1", "written_out"),
        ("KEP-7#test-plan-1:1", "KEP-7#test-plan:2", "findable"),                              # two equal titles do not name each other
        ("KEP-7#summary:2", "KEP-7#summary:3", "same_section"), ("KEP-7#summary:2", "KEP-7#colour-choice:2", "named_nearby")):
    assert g.kind(citing, place) == kind, (citing, place, g.kind(citing, place), g.named(g.source.at[citing]["text"], g.source.at[citing]["section"]))
assert g.defined["KEP-7#colour-choice:2"] == {"GateSpec", "GateColour", "gateColour"}

# near-copies are one hit, and the copies of the paragraph's own section are none
clause = "1. <span class=\"header_2\">Pay</span>\n    1. The buyer pays the price in cash on the day of the delivery.\n    2. The price goes up by {} percent a year if the {} wants it.\n"
many = Source(read_set("contract", {f"C{i}": "# C\n\n" + clause.format("five", "seller") for i in range(6)}))
hits = Search(many).hits(set(words("buyer price")), "C0 1.1", 5)
assert [h[0] for h in hits] == ["C0 1.2"] and len(hits[0]) == 6, hits

# words of the template are no part of the query
q = "Will this feature make the gate slower than before?"
t = Sorter(Source(read_set("proposal", {f"D{i}": f"# D{i}\n\n- {q} {w}\n" for i, w in enumerate(("Paint", "Never", "Rust"))})), 5, 3)
assert t.own_words(t.source.at["D0#d0:1"]) == {"paint"}

study = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
if (STUDY / "inputs" / "source.json").is_file():
    data, hand = json.loads((STUDY / "inputs" / "source.json").read_text(encoding="utf-8")), json.loads((STUDY / "tests" / "hand_sorted.json").read_text(encoding="utf-8"))
    for name in study["arms"]:
        real = Sorter(Source(data[name]), study["sorting"]["hits"], study["drawing"]["template_files"] if name.startswith("kub") else None)
        for citing, place, kind, _ in hand[name]:
            assert real.kind(citing, place) == kind, (citing, place, kind, real.kind(citing, place))
    print("ok kinds, with", sum(len(hand[n]) for n in study["arms"]), "real places")
else:
    print("ok kinds, but inputs/source.json is missing: the real places were not tested")
