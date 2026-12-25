"""Draw the paragraphs for the readers. Standard library only.

Out of the draw, by rules that look at words and not at what a paragraph is about:
  - headings, code, tables and link targets
  - paragraphs with fewer than `min_words` words, not counting web addresses and code between backticks. This leaves out
    "No.", lists of packages with their test coverage, and the like
  - template text: a paragraph is template text if at least half of its runs of five words also stand in `template_files`
    or more documents of its set. This holds for proposals only. In the contracts, shared text is the contract itself
  - near-copies: the paragraphs are drawn one after the other. One is passed over if at least 80 % of its runs of five
    words stand in a paragraph that is already drawn, or the other way round

The same seed and documents always give the same draw.
"""
from __future__ import annotations

import random
import re

from rules.addresses import Source


def runs(text: str, n: int = 5) -> set[tuple[str, ...]]:
    """All runs of n words. A shorter text is one run."""
    w = re.findall(r"\w+", text.lower())
    return {tuple(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def prose_words(text: str) -> int:
    """Words that are left without code between backticks and web addresses."""
    text = re.sub(r"`[^`]*`|https?://[^\s)>]+", " ", text)
    return len(re.findall(r"[A-Za-z][A-Za-z'’-]*", text))


def near(a: set, b: set) -> bool:
    """Do at least 80 % of the runs of one text stand in the other?"""
    return 5 * len(a & b) >= 4 * min(len(a), len(b))


def shared_runs(source: Source, documents: int) -> set[tuple[str, ...]]:
    """The runs of words that stand in at least this many documents."""
    where: dict[tuple[str, ...], set[str]] = {}
    for p in source.pars:
        for r in runs(p["text"]):
            where.setdefault(r, set()).add(p["doc"])
    return {r for r, d in where.items() if len(d) >= documents}


def pool(source: Source, plan: dict, template: bool) -> list[dict]:
    """The paragraphs that can be drawn, in the order of the documents."""
    shared = shared_runs(source, plan["template_files"]) if template else set()
    out = []
    for p in source.pars:
        if p["kind"] != "par" or prose_words(p["text"]) < plan["min_words"]:
            continue
        r = runs(p["text"])
        if 2 * len(r & shared) >= len(r):
            continue
        out.append(p)
    return out


def draw(source: Source, plan: dict, name: str, template: bool) -> dict[str, dict]:
    """{id: paragraph} for the document set `name`."""
    order = pool(source, plan, template)
    random.Random(f"{plan['seed']}/{name}").shuffle(order)
    taken: list[tuple[dict, set]] = []
    for p in order:
        r = runs(p["text"])
        if not any(near(r, other) for _, other in taken):
            taken.append((p, r))
        if len(taken) == plan["paragraphs"]:
            return {f"R{i:02}": x for i, (x, _) in enumerate(taken, 1)}
    raise ValueError(f"{name} has only {len(taken)} paragraphs that can be drawn")
