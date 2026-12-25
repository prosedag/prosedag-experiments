"""Read the documents at the pinned commit and make the task folder of a reader. Standard library only.

The documents are read with `git show` at the commit that study.json names, so the state of the local clone does not
matter. A folder gets its name only when it is complete, so a call that fails leaves nothing that a later call could take
for a finished one.
"""
from __future__ import annotations

import contextlib
import json
import shutil
import subprocess
from pathlib import Path

from rules.addresses import Source, read_set
from rules.draw import draw


@contextlib.contextmanager
def complete(to: Path):
    """Give a new folder beside `to`; it is renamed to `to` if nothing failed."""
    new = to.with_name(to.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    yield new
    new.rename(to)


def texts(study: dict, datasets: Path, name: str) -> dict[str, bytes]:
    """{short name: content} of the files of one document set."""
    d = study["documents"]
    s = d["sets"][name]
    show = lambda path: subprocess.run(["git", "-C", str(datasets), "show", f"{d['commit']}:{s['folder']}/{path}"], check=True, capture_output=True).stdout
    return {doc: show(path) for doc, path in s["files"].items()}


def make_source(study: dict, datasets: Path) -> str:
    """The content of inputs/source.json: every paragraph of both sets with its address."""
    data = {name: read_set(s["form"], {k: v.decode("utf-8") for k, v in texts(study, datasets, name).items()})
            for name, s in study["documents"]["sets"].items()}
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def make_task(study: dict, study_dir: Path, datasets: Path, data: dict, name: str, to: Path) -> None:
    """Put into the new folder `to` what a reader of the set `name` sees: the rules, the paragraphs, the list of
    addresses and the documents."""
    source = Source(data[name])
    drawn = draw(source, study["drawing"], name, study["documents"]["sets"][name]["form"] == "proposal")
    sheet = [{"id": i, "place": p["address"], "text": p["text"], "stands_under": [source.at[a]["text"] for a in p["under"]]} for i, p in drawn.items()]
    (to / "sheet.json").write_text(json.dumps(sheet, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [f"{p['address']}\t{' '.join(p['text'].split())[:100]}" for p in source.pars if p["kind"] != "links"]
    (to / "places.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    shutil.copyfile(study_dir / "inputs" / "prompts" / f"reader_{name}.md", to / "reader.md")
    for doc, content in texts(study, datasets, name).items():
        f = to / "docs" / study["documents"]["sets"][name]["files"][doc]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(content)
