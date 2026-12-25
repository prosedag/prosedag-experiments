"""From the lists of two readers to the places that count. Standard library only. After the script of the same name in
annotation-fidelity/01-needed-links, with the addresses of this study.

What is dropped. An address that is not in the source or stands for a whole document, and a place that is the
paragraph itself, above it or below it.

What counts. A place that both readers name. Two addresses are the same place if one lies in the other, such as
5.3 and 5.3:a. The finer one counts if the wider one is a section, and the wider one if both are items. What is left
over then: if one reader names a paragraph of a section and the other a different paragraph of the same section, the
section counts once. If either reader says that the place limits the paragraph, it does.

`apart` holds what only one reader names. It is reported and never scored.
"""
from __future__ import annotations

from rules.addresses import Source

HOW = ("needs", "limited_by")


def proper(answers, ids: set[str]) -> bool:
    """Is this a list of places for each of these paragraphs, in the form that the prompt asks for?"""
    return (isinstance(answers, dict) and set(answers) == ids and all(isinstance(x, list) for x in answers.values())
            and all(isinstance(p, dict) and isinstance(p.get("place"), str) and p.get("how") in HOW for x in answers.values() for p in x))


def same(source: Source, a: str, b: str) -> str | None:
    """The address that counts if both name one place, else None."""
    if source.covers(b, a):
        a, b = b, a
    if not source.covers(a, b):
        return None
    return b if a in source.sections else a


def places(source: Source, citing: str, given: list[dict]) -> tuple[dict[str, bool], int]:
    """{address: does it limit the paragraph?} without what is dropped, and the number of addresses that do not
    exist."""
    out: dict[str, bool] = {}
    unknown = 0
    for p in given:
        address = " ".join(p["place"].split())
        if not source.exists(address) or address in source.sections and source.sections[address]["above"] is None:
            unknown += 1
        elif not source.covers(address, citing) and not source.covers(citing, address):
            out[address] = out.get(address, False) or p["how"] == "limited_by"
    return out, unknown


def join(source: Source, first: dict[str, bool], second: dict[str, bool]) -> tuple[dict[str, bool], list[str], int]:
    """({address that both name: does it limit?}, [addresses that only one names], how many are the same section only)."""
    agreed = {a: first[a] or second[a] for a in sorted(first.keys() & second.keys())}
    exact = set(agreed)
    matched = set(exact)
    for a in sorted(first):
        for b in sorted(second):
            if a != b and (c := same(source, a, b)):
                matched |= {a, b}
                if not any(same(source, c, x) for x in exact):
                    agreed[c] = agreed.get(c, False) or first[a] or second[b]
    loose = 0
    left = [sorted(x.keys() - matched) for x in (first, second)]
    for s in sorted({source.section(a) for a in left[0]} & {source.section(b) for b in left[1]}):
        both = [a for side in left for a in side if source.section(a) == s]
        matched |= set(both)
        if not any(source.section(x) == s for x in agreed):
            agreed[s] = any(first.get(a) or second.get(a) for a in both)
            loose += 1
    return agreed, sorted((first.keys() | second.keys()) - matched), loose


def needed(source: Source, paragraphs: dict[str, str], lists: list[dict]) -> dict:
    """The places that both readers name, for each paragraph id, and how far the two readers agree."""
    out: dict = {"places": {}, "apart": {}, "unknown_addresses": 0, "same_section_only": 0}
    for pid, citing in sorted(paragraphs.items()):
        both = []
        for answers in lists[:2]:
            got, n = places(source, citing, answers.get(pid, []))
            both.append(got)
            out["unknown_addresses"] += n
        agreed, apart, loose = join(source, *both) if len(both) == 2 else ({}, [], 0)
        out["places"][pid], out["apart"][pid] = agreed, apart
        out["same_section_only"] += loose
    return out
