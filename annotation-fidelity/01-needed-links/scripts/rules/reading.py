"""From the lists of two readers to the links that a graph should hold. Standard library only.

Each reader lists, for the same paragraphs, the places that the paragraph depends on. A reader sees the
source and no graph.

What is dropped. An address that is not in the source, and a place that is the paragraph itself, above
it or below it.

What counts. A place that both readers name. Two addresses are the same place if one lies in the other,
such as (a) and (a)(1). The wider one counts then, because a link to any part of it is a link to it. A
whole section is too wide for that: if one reader names a section and the other a place in it, the
place counts. If either reader says that the place limits the paragraph, it does.

`apart` holds what only one reader names. It is reported and never scored.
"""
from __future__ import annotations

from rules.matching import Source, key, split_address

HOW = ("needs", "limited_by")


def proper(answers, ids: set[str]) -> bool:
    """Is this a list of places for each of these paragraphs, in the form that the prompt asks for?"""
    return (isinstance(answers, dict) and set(answers) == ids and all(isinstance(x, list) for x in answers.values())
            and all(isinstance(p, dict) and isinstance(p.get("place"), str) and p.get("how") in HOW for x in answers.values() for p in x))


def covers(a: str, b: str) -> bool:
    """Is address `b` the same place as `a`, or a part of it?"""
    (sa, ta, pa), (sb, tb, pb) = split_address(a), split_address(b)
    return sa == sb and (not ta and not pa or ta == tb and pb[:len(pa)] == pa)


def same(a: str, b: str) -> str | None:
    """The address that counts if both name one place, else None."""
    if covers(b, a):
        a, b = b, a
    if not covers(a, b):
        return None
    _, term, path = split_address(a)
    return a if term or path else b


def places(source: Source, citing: str, given: list[dict]) -> tuple[dict[str, bool], int]:
    """{address: does it limit the paragraph?} without what is dropped, and the number of addresses that do
    not exist."""
    out: dict[str, bool] = {}
    unknown = 0
    for p in given:
        address = " ".join(p["place"].split())
        try:
            top, below = source.target(address)
        except ValueError:
            top = below = set()
        if not top | below:
            unknown += 1
        elif citing not in top | below and not any(citing in source.under(x) for x in top):
            out[address] = out.get(address, False) or p["how"] == "limited_by"
    return out, unknown


def join(first: dict[str, bool], second: dict[str, bool]) -> tuple[dict[str, bool], list[str]]:
    """({address that both name: does it limit?}, [addresses that only one names])."""
    agreed = {a: first[a] or second[a] for a in sorted(first.keys() & second.keys())}
    exact = set(agreed)
    matched = set(exact)
    for a in sorted(first):
        for b in sorted(second):
            if a != b and (c := same(a, b)):
                matched |= {a, b}
                if not any(same(c, x) for x in exact):
                    agreed[c] = agreed.get(c, False) or first[a] or second[b]
    return agreed, sorted((first.keys() | second.keys()) - matched)


def needed(source: Source, readings: dict) -> dict:
    """The links that both readers ask for, as entries like those of the answer key, and how far the two
    readers agree. `readings` is outputs/raw_readings.json."""
    lists = [r["answers"] for r in readings["readers"]]
    entries, apart, unknown = [], [], 0
    for pid, p in sorted(readings["paragraphs"].items()):
        both = []
        for answers in lists[:2]:
            got, n = places(source, key(p["file"], p["line"]), answers[pid])
            both.append(got)
            unknown += n
        agreed, single = join(*both) if len(both) == 2 else ({}, [])
        entries += [{"id": f"{pid}-{n}", "file": p["file"], "line": p["line"], "citing": p["address"], "target": a, "limits": l,
                     "depends": True} for n, (a, l) in enumerate(sorted(agreed.items()), 1)]
        apart += [[p["address"], a] for a in single]
    return {"entries": entries, "apart": apart, "unknown_addresses": unknown}
