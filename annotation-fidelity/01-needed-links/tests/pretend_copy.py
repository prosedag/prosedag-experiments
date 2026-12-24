#!/usr/bin/env python3
"""A stand-in for an annotated copy, for the dry run only. No part of the study's result.

One node for each section that cites another or is cited, and one link for each section number in the text.
Each node also gets two links that no text asks for, so that there is something for the judge. A link that
would close a circle is left out. No word is changed.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from rules.structure import SECTION, read  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--docs", type=Path, required=True)
p.add_argument("--to", type=Path, required=True)
a = p.parse_args()
pars, _ = read(a.docs)
title = {x.section: re.sub(r"^## § [\d.]+\s*", "", x.text).strip(" .") for x in pars if x.kind == "heading"}
part = lambda s: s.split(".")[0]


def named(text: str, own: str) -> list[str]:
    """Section numbers that the text writes out and that exist here, without its own; ranges written out."""
    out = []
    for m in re.finditer(r"(?:§+|\bsections?)\s*(\d+\.\d+)(?:\([^)]*\))*(?:(?:,| and| or| through|, and|, or)*\s+(?:§+\s*)?\d+\.\d+(?:\([^)]*\))*)*", text):
        run = m.group(0)
        nums = re.findall(r"(?<![\d.(])\d+\.\d+(?!\d)", run)
        for lo, hi in re.findall(r"(\d+\.\d+)(?:\([^)]*\))*\s+through\s+(\d+\.\d+)", run):
            nums += [s for s in title if part(s) == part(lo) and float(lo) <= float(s) <= float(hi)]
        out += [s for s in nums if s in title and s != own and s not in out]
    return out


links: dict[str, list[str]] = {s: [] for s in title}
dropped = []


def reaches(x: str, goal: str) -> bool:
    """Is there a way over the links set so far from x to goal?"""
    seen, todo = {x}, [x]
    while todo:
        n = todo.pop()
        if n == goal:
            return True
        for m in links[n]:
            if m not in seen:
                seen.add(m)
                todo.append(m)
    return False


for x in pars:
    if x.kind == "par" and x.section:
        for t in named(x.text, x.section):
            if t in links[x.section]:
                continue
            if reaches(t, x.section):
                dropped.append((x.section, t))
            else:
                links[x.section].append(t)
for s in [s for s in title if links[s]]:
    others = [t for t in title if t != s and t not in links[s] and s not in links[t] and not reaches(t, s)]
    links[s] += others[len(links) // 2:][:2] or others[:2]
linked = {s for s in title if links[s]} | {t for v in links.values() for t in v}
kind = lambda s: "Definition" if title[s].startswith("Definition") else "Rule"
a.to.mkdir(parents=True)
for f in sorted(a.docs.glob("*.md")):
    out = []
    for line in f.read_text(encoding="utf-8").split("\n"):
        m = SECTION.match(line)
        if m and m[1] in linked:
            s = m[1]
            words = " ".join(re.sub(r"[()]", "", title[s]).split()[:4])
            head = f"## **{kind(s)} ({s} {words}) [@S{s}]:** {line[3:]}"
            out.append(head)
            if links[s]:
                out += [""] + [f"> [edge: depends_on] -> @S{t}" for t in links[s]]
            continue
        out.append(line)
    (a.to / f.name).write_text("\n".join(out), encoding="utf-8")
print(len(linked), "nodes,", sum(map(len, links.values())), "links; left out because of a circle:", dropped)
