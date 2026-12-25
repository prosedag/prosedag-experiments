"""What an agent did, from its log: actions and way of working, by the terms of PARAMETERS.md. Standard library only.

Whether a document was read in full is not taken from the commands but from what they printed: a line counts as read if it
stands in the output of a call that is no pure search and no use of links.py. A document is read in full if at least 95 %
of its lines were, counted by their length. So it does not matter how the agent opened it.
HTML tags, HTML comments and the table of contents do not count, because agents often take them out.
A call that searches and also prints a part of a file, such as `grep x f; sed -n 1,20p f`, is both. A search counts only if
it has to do with the documents: `docs` or `.md` stands in the command or its output.
"""
from __future__ import annotations

import json
import re

from rules.addresses import plain

SEARCH = re.compile(r"""(?<![\w./-])(?:[efr]?grep|rg|ag|git\ grep)\b
                        |\bre\.(?:search|findall|finditer|match)\b
                        |\b(?:awk|sed)\b[^|;&\n]*?['"]\s*/                # awk '/x/' and sed -n '/x/p', but not sed 's/x/y/'
                        """, re.X)
PRINTS = re.compile(r"(?<![\w./-])(?:cat(?!\s*>)|head|tail|less|more|nl|fold|sed|awk|cut|pr)\b|\.read\(|read_text|readlines|\bopen\(")
LINK = re.compile(r"\blinks\.(?:py|json)\b")
WHOLE = 0.95


def calls(log: str) -> list[dict]:
    """[{tool, input, output}] in the order of the log."""
    out, by_id = [], {}
    for l in log.split("\n"):
        try:
            content = json.loads(l)["message"]["content"]
        except (ValueError, KeyError, TypeError):
            continue
        for c in content if isinstance(content, list) else []:
            if c.get("type") == "tool_use":
                by_id[c["id"]] = {"tool": c["name"], "input": c["input"], "output": ""}
                out.append(by_id[c["id"]])
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in by_id:
                r = c.get("content")
                by_id[c["tool_use_id"]]["output"] = r if isinstance(r, str) else "\n".join(x.get("text", "") for x in r or [])
    return out


def kinds(c: dict) -> set[str]:
    """"link", "search" and "read" of one call; a call can be more than one of them, or none."""
    if c["tool"] == "Read":
        return {"link"} if LINK.search(c["input"].get("file_path", "")) else {"read"}
    if c["tool"] in ("Grep", "Glob"):
        return {"search"} if c["tool"] == "Grep" else set()
    if c["tool"] != "Bash":
        return set()
    cmd = c["input"].get("command", "")
    if LINK.search(cmd):
        return {"link"}
    # what a pipe passes on is searched and not read: `cat f | grep x`
    prints = any(PRINTS.search(part) and not SEARCH.search(part) for part in re.split(r"[;&\n]+", cmd))
    documents = re.search(r"\bdocs\b|\.md\b", cmd + c.get("output", ""))
    return ({"search"} if SEARCH.search(cmd) and documents else set()) | ({"read"} if prints else set())


def share_read(document: str, outputs: list[str]) -> float:
    """The share of the document that these outputs hold, by the length of its lines."""
    squeeze = lambda s: " ".join(plain(s).split())
    document = re.sub(r"<!-- toc -->.*?<!-- /toc -->|<!--.*?-->", "", document, flags=re.S)
    text = "\n".join(squeeze(re.sub(r"^\s*\d+(?:\t|→)", "", l)) for o in outputs for l in o.split("\n"))
    lines = [squeeze(l) for l in document.split("\n") if l.strip()]
    return sum(len(l) for l in lines if l in text) / sum(map(len, lines))


def way_of_working(log: str, document: str) -> dict:
    """{"way", "read_share", "searches", "links", "calls"} for the document that the task is about."""
    cs = calls(log)
    k = [kinds(c) for c in cs]
    share = share_read(document, [c["output"] for c, x in zip(cs, k) if "read" in x])
    first = {x: next((i for i, s in enumerate(k) if x in s), None) for x in ("link", "search")}
    whole = share >= WHOLE
    if first["link"] is not None:
        way = "links first" if not whole and (first["search"] is None or first["link"] < first["search"]) else "mixed"
    elif first["search"] is not None:
        way = "mixed" if whole or share == 0 else "search and read"
    else:
        way = "read-through" if whole else "mixed"
    return {"way": way, "read_share": round(share, 3), "searches": sum("search" in x for x in k), "links": sum("link" in x for x in k), "calls": len(cs)}
