"""Address of every paragraph of the two document sets. Standard library only.

An address is `<document> <section>` or `<document>#<section>`, and `:<path>` for a paragraph in it:

  CSA 5.3                     the clause 5.3 of the Cloud Service Agreement, or its first lines
  CSA 5.3:b                   its item b. Deeper items are joined with dots: DPA 3.2:c.iv
  KEP-127#support-for-pods:2  the second paragraph under this heading of proposal 127

Contracts (`contract`). Clauses are nested Markdown lists. The depth is the indentation divided by 4: 5. / 3. / a. /
iv. Most files write the number of a clause into an HTML tag. All of them have it in the list as well, so it is taken
from there. A section is a clause of the second level (5.3), because that is what the text cites and what has a
title. A top clause (5) is a section too, and 5.3 stands under it. `marked` holds the terms that the contract leaves to a
cover page or order form. The Mutual NDA has only top clauses. Its cover page
has no clauses at all and is read by its headings.

Proposals (`proposal`). A section is what stands directly under one heading, without the headings below it. Its name is
the anchor that GitHub makes, so the links in the text lead to it, and two equal headings differ ("-1"). A paragraph is
a block between blank lines. Each item of the outer level of a list is a paragraph of its own, with all that is
indented under it. A code block is one paragraph. HTML comments hold the instructions of the template and are not
part of the text. The table of contents is left out as well. Lines that only say where a link leads (`[name]: https://...`)
keep their number, but are neither drawn nor searched.
"""
from __future__ import annotations

import re

CLAUSE = re.compile(r"^( *)(\d+|[a-z]+)\.\s+(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
ITEM = re.compile(r"^( {0,3})(?:[-*+]|\d+[.)])\s+")
LINK_TARGET = re.compile(r"^\[[^\]]+\]:\s")
FENCE = re.compile(r"^\s*(```|~~~)")


def plain(text: str) -> str:
    """The text without HTML tags."""
    return re.sub(r"</?(?:span|code|a|br|label)\b[^>]*>", "", text)


def anchor(title: str) -> str:
    """The anchor of a heading as GitHub makes it."""
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", plain(title)).strip().lower()
    return re.sub(r"[^\w\- ]", "", t).replace(" ", "-")


def _par(doc: str, section: str, path: list[str], kind: str, text: str, line: int, under: list[str]) -> dict:
    """One paragraph. `under` holds the addresses of the paragraphs that it stands under."""
    return {"doc": doc, "section": section, "address": section + (":" + ".".join(path) if path else ""), "kind": kind,
            "text": text, "line": line, "under": under}


def contract(doc: str, text: str) -> tuple[list[dict], dict[str, dict]]:
    """(paragraphs, sections) of a contract. A section has a title, the section above it and its document."""
    pars: list[dict] = []
    lines = text.split("\n")
    title = next(HEADING.match(l)[2] for l in lines if HEADING.match(l))
    sections = {doc: {"title": title, "above": None, "doc": doc}}
    stack: list[tuple[str, str]] = []                  # (label, address) from the top clause down
    for n, raw in enumerate(lines, 1):
        m = CLAUSE.match(raw)
        if not m:
            continue                                   # the title, and one line about the licence
        depth = len(m[1]) // 4
        del stack[depth:]
        if len(stack) != depth:
            raise ValueError(f"{doc}:{n}: a clause without the one above it")
        body = plain(m[3]).strip()
        labels = [s[0] for s in stack] + [m[2]]
        section = f"{doc} " + ".".join(labels[:2])
        if depth < 2:
            head = re.search(r'class="header_\d"[^>]*>([^<]*)<', m[3]) or re.match(r"\*\*([^*]+)\*\*", m[3])
            sections[section] = {"title": head[1].strip().rstrip(".").strip('"“”') if head else "", "above": stack[0][1] if depth else doc, "doc": doc}
        only_title = depth == 0 and 'class="header_2"' in m[3]
        par = _par(doc, section, labels[2:], "heading" if only_title else "par", body, n, [a for _, a in stack])
        par["marked"] = sorted({x.strip() for x in re.findall(r'class="\w+_link"[^>]*>([^<]*)<', m[3])})
        stack.append((m[2], par["address"]))
        pars.append(par)
    return pars, sections


def _blocks(lines: list[str]) -> list[tuple[int, str, list[str]]]:
    """(line number, "heading" | "code" | "table" | "links" | "par", lines) for each block of a proposal."""
    out: list[tuple[int, str, list[str]]] = []
    fence, in_list, blank = False, False, True
    for n, l in enumerate(lines, 1):
        if fence:
            out[-1][2].append(l)
            fence = not FENCE.match(l)
            continue
        if not l.strip():
            blank = True
            continue
        indented = l.startswith("  ")
        if FENCE.match(l):
            if in_list and indented:
                out[-1][2].append(l)
            else:
                out.append((n, "code", [l]))
                in_list = False
            fence, blank = True, False
        elif HEADING.match(l):
            out.append((n, "heading", [l]))
            in_list, blank = False, True
        elif ITEM.match(l) and not (in_list and indented):
            out.append((n, "par", [l]))
            in_list, blank = True, False
        elif blank and not (in_list and indented) or out[-1][1] in ("heading", "code"):
            kind = "table" if l.lstrip().startswith("|") else "links" if LINK_TARGET.match(l) else "par"
            out.append((n, kind, [l]))
            in_list, blank = False, False
        else:
            out[-1][2].append(l)
            blank = False
    return out


def proposal(doc: str, text: str) -> tuple[list[dict], dict[str, dict]]:
    """(paragraphs, sections) of a proposal, or of any page that is read by its headings."""
    keep_lines = lambda m: "\n" * m[0].count("\n")     # so that the line numbers stay
    text = re.sub(r"<!-- toc -->.*?<!-- /toc -->", keep_lines, text, flags=re.S)
    text = re.sub(r"<!--.*?-->", keep_lines, text, flags=re.S)
    pars: list[dict] = []
    sections: dict[str, dict] = {doc: {"title": doc, "above": None, "doc": doc}}
    stack: list[tuple[int, str]] = [(0, doc)]
    seen: dict[str, int] = {}
    section, count = doc, 0
    for n, kind, lines in _blocks(text.split("\n")):
        body = "\n".join(lines).strip()
        if kind == "heading":
            m = HEADING.match(lines[0])
            name = anchor(m[2])
            k = seen.get(name, 0)
            seen[name] = k + 1
            section, count = f"{doc}#{name}" + (f"-{k}" if k else ""), 0
            while stack[-1][0] >= len(m[1]):
                stack.pop()
            sections[section] = {"title": plain(m[2]).replace("`", ""), "above": stack[-1][1], "doc": doc}
            pars.append(_par(doc, section, [], "heading", body, n, [a for _, a in stack[1:]]))
            stack.append((len(m[1]), section))
            continue
        count += 1
        pars.append(_par(doc, section, [str(count)], kind, body, n, [a for _, a in stack[1:]]))
    return pars, sections


class Source:
    """The paragraphs and sections of one document set, and which address stands above which."""

    def __init__(self, data: dict):
        self.pars: list[dict] = data["paragraphs"]
        self.sections: dict[str, dict] = data["sections"]
        self.at = {p["address"]: p for p in self.pars}
        self.children: dict[str, list[str]] = {}
        for s, x in self.sections.items():
            self.children.setdefault(x["above"], []).append(s)
        self._text: dict[str, str] = {}
        for p in self.pars:
            if p["kind"] == "links":
                continue
            self._text[p["section"]] = self._text.get(p["section"], "") + p["text"] + "\n"

    def exists(self, address: str) -> bool:
        """Is this the address of a section or of a paragraph?"""
        return address in self.at or address in self.sections

    def section(self, address: str) -> str:
        """The section of an address."""
        return self.at[address]["section"] if address in self.at else address

    def above(self, section: str) -> list[str]:
        """The sections above this one, the nearest first. The document is the last one."""
        out = []
        while section := self.sections[section]["above"]:
            out.append(section)
        return out

    def below(self, section: str) -> list[str]:
        """This section and all sections below it."""
        out = [section]
        for s in out:
            out += self.children.get(s, [])
        return out

    def text(self, section: str) -> str:
        """The text that stands directly in this section, its heading included."""
        return self._text.get(section, "")

    def covers(self, a: str, b: str) -> bool:
        """Is address `b` the same place as `a`, or a part of it?"""
        if a == b:
            return True
        sa, sb = self.section(a), self.section(b)
        if a in self.sections:                         # a whole section: everything in it and below it
            return sa == sb or sa in self.above(sb)
        return sa == sb and b.startswith(a + ".")


def read_set(kind: str, texts: dict[str, str]) -> dict:
    """{"paragraphs", "sections"} of a document set. `texts` maps the short name of a document to its text."""
    pars: list[dict] = []
    sections: dict[str, dict] = {}
    for doc, text in texts.items():
        clauses = kind == "contract" and any(CLAUSE.match(l) for l in text.split("\n"))
        p, s = (contract if clauses else proposal)(doc, text)
        pars += p
        sections |= s
    addresses = [p["address"] for p in pars]
    if double := sorted({a for a in addresses if addresses.count(a) > 1}):
        raise ValueError(f"addresses that stand for two paragraphs: {double[:5]}")
    return {"paragraphs": pars, "sections": sections}
