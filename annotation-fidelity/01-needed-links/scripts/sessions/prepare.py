"""Make the task folder of one session from pinned commits. Standard library only.

The documents and the skill are read with `git show` at the commits that study.json names, so the
state of the local clones does not matter. A folder gets its name only when it is complete, so a call
that fails leaves nothing that a later call could take for a finished one.
"""
from __future__ import annotations

import contextlib
import shutil
import subprocess
from pathlib import Path


def git(repo: Path, *args: str) -> bytes:
    """Output of a git command in `repo`. Raises CalledProcessError if it fails."""
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


@contextlib.contextmanager
def complete(to: Path):
    """Give a new folder beside `to`; it is renamed to `to` if nothing failed."""
    new = to.with_name(to.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    yield new
    new.rename(to)


def write_documents(study: dict, datasets: Path, to: Path) -> None:
    """Write the files of study.json["documents"] to the new folder `to`."""
    d = study["documents"]
    with complete(to) as new:
        for name in d["files"]:
            (new / name).write_bytes(git(datasets, "show", f"{d['commit']}:{d['folder']}/{name}"))


def make_task(study: dict, study_dir: Path, datasets: Path, prosedag: Path, to: Path) -> None:
    """Make the new folder `to`: docs/, graph_config.json and the full skill under .claude/."""
    t = study["tool"]
    write_documents(study, datasets, to / "docs")
    shutil.copyfile(study_dir / "inputs" / "graph_config.json", to / "graph_config.json")
    for name in git(prosedag, "ls-tree", "-r", "--name-only", t["commit"], t["skill_folder"]).decode().split():
        f = to / ".claude" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(git(prosedag, "show", f"{t['commit']}:{name}"))
