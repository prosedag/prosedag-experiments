"""Which places count when two readers have named theirs."""
from invented import gate, lease
from rules.reading import join, needed, places, proper

s = lease()
say = lambda *a, how="needs": [{"place": x, "how": how, "why": ""} for x in a]
# the paragraph itself, what is above or below it, and what does not exist
got, unknown = places(s, "Lease 1.2:b", say("Lease 1.2:b", "Lease 1.2", "Lease 1", "Lease 1.2:b.i", "Lease 9.9", "Lease", "Lease  3.2", "Lease 1.2:a"))
assert got == {"Lease 3.2": False, "Lease 1.2:a": False} and unknown == 2
j = lambda a, b: join(s, dict.fromkeys(a, False), dict.fromkeys(b, False))
assert j(["Lease 3.1"], ["Lease 3.1"]) == ({"Lease 3.1": False}, [], 0)
assert j(["Lease 2.1"], ["Lease 2.1:b"])[0] == {"Lease 2.1:b": False}                    # a section and a place in it: the place
assert j(["Lease 1.2:b"], ["Lease 1.2:b.i"])[0] == {"Lease 1.2:b": False}                # two items: the wider one
assert j(["Lease 2.1:a"], ["Lease 2.1:b"]) == ({"Lease 2.1": False}, [], 1)              # two items of one section: the section, once
assert j(["Lease 2.1:a", "Lease 2.1:b"], ["Lease 2.1:b"]) == ({"Lease 2.1:b": False}, ["Lease 2.1:a"], 0)
assert j(["Lease 1.1"], ["Lease 3.1"]) == ({}, ["Lease 1.1", "Lease 3.1"], 0)
assert join(s, {"Lease 2.1": False}, {"Lease 2.1:b": True})[0] == {"Lease 2.1:b": True}
g = gate()
assert join(g, {"KEP-7#summary:1": False}, {"KEP-7#summary:3": False})[0] == {"KEP-7#summary": False}
n = needed(s, {"R1": "Lease 1.1", "R2": "Lease 2.3"}, [{"R1": say("Lease 3.1", "Lease 2.1"), "R2": []}, {"R1": say("Lease 3.1"), "R2": []}])
assert n["places"] == {"R1": {"Lease 3.1": False}, "R2": {}} and n["apart"]["R1"] == ["Lease 2.1"]
ids = {"R1", "R2"}
assert proper({"R1": say("Lease 1"), "R2": []}, ids)
for bad in ({"R1": []}, {"R1": [], "R2": {}}, {"R1": say("x", how="maybe"), "R2": []}, {"R1": ["x"], "R2": []}, [], None):
    assert not proper(bad, ids), bad
print("ok reading")
