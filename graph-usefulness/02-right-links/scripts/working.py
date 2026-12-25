"""What an agent did, from its log: actions and way of working, by the terms of PARAMETERS.md. Standard library only.

Whether a document was read in full is not taken from the commands but from what they printed: at least 95 % of its lines,
counted by their length, stand in the output of any call but links.py. So it does not matter how the agent opened it. HTML
tags, HTML comments and the table of contents do not count, because agents often take them out.
A call can be several things: `grep x f; sed -n 1,20p f` is a search and a read. A search counts only if it has to do with
the documents: `docs` or `.md` stands in the command or its output. A link counts only if links.py was run for a place, or
its data was opened. Looking at the source of links.py is neither.
Agents also write scripts. Their code is looked at like a command, also if it was written to a file in an earlier call.
This is a rule of thumb, so the numbers behind a name are reported with it, and some logs are read by eye.
"""
from __future__ import annotations

import json
import re

from rules.addresses import plain

GREP = r"(?<![\w./-])(?:[efr]?grep|rg|ag|git\ grep)\b"
SEARCH = re.compile(GREP + r"""(?!\s+-\w*v)                             # grep -v only takes lines out
                        |\bre\.(?:search|findall|finditer|match)\b
                        |(?:'[^'\n]+'|"[^"\n]+")\s+(?:not\s+)?in\s+[a-z]   # a script: if 'x' in line
                        |\.(?:find|index|count)\(\s*(?:'[^'\n]+'|"[^"\n]+")
                        |\bawk\b[^|;&\n]*?['"]\s*/                     # awk '/x/'
                        |\bsed\b[^|;&\n]*?['"]\s*/[^'"\n]*p\s*['"]     # sed -n '/x/p', but not sed 's/x/y/' or sed '/x/d'
                        """, re.X)
PRINTS = re.compile(r"(?<![\w./-])(?:cat(?!\s*>)|head|tail|less|more|nl|fold|sed|awk|cut|pr)\b|\.read\(|read_text|readlines|\bopen\(")
LISTS = re.compile(r"^\s*(?:find|ls|git ls-files)\b")             # find docs | grep x: looks for a file, and not in one
LINK = re.compile(r"\blinks\.py['\"]?\s+['\"]?[\w./$]|\blinks\.json")
OWN = re.compile(r"(?<![\w./-])(?:python3?|perl|node|ruby|bash|sh)\s+(?!-m\b)(?:-\S*\s*)?(?:<<|['\"]|[\w./-]+\.\w+)")
INTO_FILE = re.compile(r"cat\s*>\s*['\"]?([\w./-]+\.\w+)['\"]?\s*<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\2\b", re.S)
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


def written(cs: list[dict]) -> dict[str, str]:
    """{file name: code} of the scripts that the agent wrote into files."""
    out: dict[str, str] = {}
    for c in cs:
        if c["tool"] == "Write":
            out[c["input"].get("file_path", "").rsplit("/", 1)[-1]] = c["input"].get("content", "")
        elif c["tool"] == "Bash":
            out |= {name.rsplit("/", 1)[-1]: code for name, _, code in INTO_FILE.findall(c["input"].get("command", ""))}
    return out


def kinds(c: dict, scripts: dict[str, str] | None = None) -> set[str]:
    """"link", "search", "read" and "script" (one that the agent wrote) of one call. It can be several of them, or none."""
    if c["tool"] == "Read":
        name = c["input"].get("file_path", "")
        return {"link"} if "links.json" in name else set() if name.endswith("links.py") else {"read"}
    if c["tool"] in ("Grep", "Glob"):
        return {"search"} if c["tool"] == "Grep" else set()
    if c["tool"] != "Bash":
        return set()
    cmd, out = INTO_FILE.sub("", c["input"].get("command", "")), set()      # writing a script is not running it
    if LINK.search(cmd):
        out.add("link")
    own = [x for x in OWN.finditer(cmd) if not cmd[x.start():].split("\n")[0].split(";")[0].count("links.py")]
    if own:
        out.add("script")
        cmd += "".join("\n" + code for name, code in (scripts or {}).items() if re.search(rf"[\s/]{re.escape(name)}\b", cmd))
    # what a pipe passes on is searched and not read: `cat f | grep x`
    parts = [p for p in re.split(r"[;\n]+|&&|\|\|", cmd) if not re.search(r"links\.(?:py|json)", p)]
    if any(PRINTS.search(p) and not SEARCH.search(p) for p in parts):
        out.add("read")
    if any(SEARCH.search(p) and not LISTS.search(p) for p in parts) and re.search(r"\bdocs\b|\.md\b", cmd + c.get("output", "")):
        out.add("search")
    return out


def share_read(document: str, outputs: list[str]) -> float:
    """The share of the document that these outputs hold, by the length of its lines."""
    squeeze = lambda s: " ".join(plain(s).split())
    document = re.sub(r"<!-- toc -->.*?<!-- /toc -->|<!--.*?-->", "", document, flags=re.S)
    # line numbers of Read, cat -n and grep -n, and the file name of grep
    text = "\n".join(squeeze(re.sub(r"^(?:[\w./-]+\.md[:-])?\s*\d+(?:\t|→|:|-(?=\S))|^[\w./-]+\.md:", "", l)) for o in outputs for l in o.split("\n"))
    lines = [squeeze(l) for l in document.split("\n") if l.strip()]
    return sum(len(l) for l in lines if l in text) / sum(map(len, lines))


def way_of_working(log: str, document: str) -> dict:
    """{"way", "read_share", "searches", "links", "own_scripts", "calls"} for the document that the task is about."""
    cs = calls(log)
    mine = written(cs)
    k = [kinds(c, mine) for c in cs]
    share = share_read(document, [c["output"] for c, x in zip(cs, k) if x != {"link"}])
    first = {x: next((i for i, s in enumerate(k) if x in s), None) for x in ("link", "search")}
    whole = share >= WHOLE
    if first["link"] is not None:
        way = "links first" if not whole and (first["search"] is None or first["link"] < first["search"]) else "mixed"
    elif first["search"] is not None:
        way = "search and read" if not whole and any("read" in x for x in k) else "mixed"
    else:
        way = "read-through" if whole else "mixed"
    return {"way": way, "read_share": round(share, 3), "searches": sum("search" in x for x in k), "links": sum("link" in x for x in k),
            "own_scripts": sum("script" in x for x in k), "calls": len(cs)}
