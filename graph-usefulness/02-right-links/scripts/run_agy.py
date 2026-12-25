#!/usr/bin/env python3
"""Run one agy (Antigravity CLI) session in bubblewrap, like run_session.py of the study does for claude.

The sandbox sees /usr, a few files of /etc, the task folder as /work and the agy binary. The home folder is empty
except for a copy of the login, which goes in through a file descriptor and lives in memory only.
--shell runs a shell command in place of agy, to test the sandbox.
"""
import argparse
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ETC = ["ssl", "ca-certificates", "nsswitch.conf", "hosts", "ld.so.cache", "ld.so.conf",
       "ld.so.conf.d", "alternatives", "localtime", "python3", "python3.12", "mime.types"]
ALLOW = {"permissions": {"allow": ["command(*)", "read_file(/work)", "write_file(/work)"]}, "trustedWorkspaces": ["/work"]}

p = argparse.ArgumentParser()
p.add_argument("--agy", type=Path, required=True)
p.add_argument("--task", type=Path, required=True)
p.add_argument("--out", type=Path, required=True)
p.add_argument("--prompt-file", type=Path)
p.add_argument("--model")
p.add_argument("--timeout", type=int, default=3600)
p.add_argument("--shell")
p.add_argument("--login", type=Path, help="the saved login of agy; without it, the session is not signed in")
a = p.parse_args()
for s in (signal.SIGTERM, signal.SIGHUP):
    signal.signal(s, lambda n, _: sys.exit(128 + n))
a.out.mkdir(parents=True, exist_ok=True)

files = {"/etc/passwd": f"agent:x:{os.getuid()}:{os.getgid()}::/agent:/bin/bash\n", "/etc/group": f"agent:x:{os.getgid()}:\n",
         "/agent/.gemini/antigravity-cli/settings.json": json.dumps(ALLOW)}
if a.login:
    files["/agent/.gemini/antigravity-cli/antigravity-oauth-token"] = a.login.read_text()
x = ["--unshare-user", "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--hostname", "sandbox", "--die-with-parent",
     "--new-session", "--clearenv", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
     "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local", "--dir", "/etc", "--dir", "/run"]
for link in ("bin", "sbin", "lib", "lib64"):
    x += ["--symlink", f"usr/{link}", f"/{link}"]
for name in ETC:
    if Path("/etc", name).exists():
        x += ["--ro-bind", f"/etc/{name}", f"/etc/{name}"]
x += ["--ro-bind", str(Path("/etc/resolv.conf").resolve()), "/etc/resolv.conf", "--tmpfs", "/agent",
      "--ro-bind", str(a.agy.resolve()), "/opt/agy/agy", "--bind", str(a.task.resolve()), "/work"]
fds, keep = [], []
for path, text in files.items():
    f = tempfile.TemporaryFile()
    f.write(text.encode())
    f.seek(0)
    keep.append(f)
    fds.append(f.fileno())
    x += ["--perms", "0600", "--file", str(f.fileno()), path]
for k, v in {"HOME": "/agent", "USER": "agent", "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "TERM": "dumb",
             "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "1", "AGY_CLI_DISABLE_AUTO_UPDATE": "1", "PYTHONDONTWRITEBYTECODE": "1"}.items():
    x += ["--setenv", k, v]
cmd = ["/bin/bash", "-c", a.shell] if a.shell else [
    "/opt/agy/agy", "--model", a.model, "--output-format", "stream-json", "--print-timeout", f"{a.timeout}s",
    "-p", a.prompt_file.read_text().strip()]
full = ["timeout", "--kill-after=30", str(a.timeout), "bwrap", *x, "--chdir", "/work", "--", *cmd]
if a.shell:
    raise SystemExit(subprocess.run(full, pass_fds=fds, stdin=subprocess.DEVNULL).returncode)
start = dt.datetime.now(dt.timezone.utc)
with open(a.out / "log.jsonl", "wb") as o, open(a.out / "stderr.txt", "wb") as e:
    code = subprocess.run(full, pass_fds=fds, stdin=subprocess.DEVNULL, stdout=o, stderr=e).returncode
end = dt.datetime.now(dt.timezone.utc)
(a.out / "session.json").write_text(json.dumps({"model": a.model, "exit": code, "timeout_s": a.timeout,
    "start_utc": start.isoformat(timespec="seconds"), "seconds": round((end - start).total_seconds())}, indent=2) + "\n")
raise SystemExit(code)
