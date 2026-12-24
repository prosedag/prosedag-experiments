"""Copy what a session left behind to outputs/, which is pushed to a public repository. Standard library only."""
from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

SECRET = "sk-ant-"                  # how keys and tokens of the client begin
PRIVATE = ("rate_limit_event",)     # how much of the Claude subscription is used up


def check_public(name: str, text: str, token: str) -> str:
    """Return `text`. Raises ValueError if it holds the token or anything that begins like one."""
    if SECRET in text or (token and token in text):
        raise ValueError(f"{name} holds a token; nothing of it was copied")
    return text


def plain_copy(docs: Path, to: Path) -> None:
    """Copy the regular files of an agent's folder to the new folder `to`. Links are never followed and
    never copied: one could point to a file that the sandbox did not show."""
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    if docs.is_symlink():
        return
    for folder, _, names in os.walk(docs, followlinks=False):
        for name in sorted(names):
            f = Path(folder, name)
            if stat.S_ISREG(f.lstat().st_mode):
                new = to / f.relative_to(docs)
                new.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, new)


def publish_log(log: Path, to: Path, token: str) -> None:
    """Copy log.jsonl line by line without the events of PRIVATE. A line that is no JSON is kept as it is.
    Raises ValueError, and writes nothing, if the log holds a token."""
    kept = []
    for line in check_public(str(log), log.read_text(encoding="utf-8", errors="replace"), token).split("\n"):
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if line and not (isinstance(event, dict) and event.get("type") in PRIVATE):
            kept.append(line)
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text("\n".join(kept) + "\n", encoding="utf-8")
