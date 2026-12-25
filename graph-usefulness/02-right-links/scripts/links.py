#!/usr/bin/env python3
"""Show a passage and its links in both directions: links.py docs/<file>:<line>

This file and links.json are put into the task folder of the setup with links. See pilot.py for what is in links.json.
Only some passages were read for what they depend on. For the others, it says so: "no links" would look like an answer.
"""
import json
import sys
from pathlib import Path


def show(data: dict, file: str, line: int) -> str:
    """The passage at this line, what it depends on and what depends on it."""
    here = [p for p in data["passages"] if p["file"] == file and p["line"] <= line]
    if not here:
        return f"no passage at {file}:{line}; give a file of docs/ and a line, such as docs/{data['passages'][0]['file']}:{data['passages'][0]['line']}"
    p = max(here, key=lambda x: x["line"])
    one = lambda x: f"docs/{x['file']}:{x['line']}\n{x['text']}\n"
    out = ["PASSAGE", one(p)]
    for key, title in (("needs", "IT DEPENDS ON"), ("needed_by", "THESE DEPEND ON IT")):
        none = "no links" if key == "needed_by" or p["read"] else "not known, nobody read this passage for it"
        out += [f"{title}: {len(p[key]) or none}", *(one(data["places"][i]) for i in p[key])]
    return "\n".join(out)


if __name__ == "__main__":
    file, _, line = (sys.argv[1] if len(sys.argv) == 2 else "").rpartition(":")
    if not file or not line.isdigit():
        sys.exit("usage: python3 links.py docs/<file>:<line>")
    file = file.removeprefix("/work/").removeprefix("./").removeprefix("docs/")
    print(show(json.loads((Path(__file__).parent / "links.json").read_text(encoding="utf-8")), file, int(line)))
