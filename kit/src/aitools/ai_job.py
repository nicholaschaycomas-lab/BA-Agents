"""The scheduled AI job: runs in the app used for setup (plan section 2, "AI jobs").

EXPERIMENTAL in v0.1. How each app runs unattended is an open question for the
P1 spike (plan section 7). This module tries the app's command-line runner if
it is installed and records what happened; if there is none, it adds a
NEEDS-YOU line so the user types "build my To Do" instead.

  Codex:       codex exec --cd <AI-Workspace> --sandbox workspace-write "<task>"
  Claude Code: claude -p "<task>" with the kit's permission file (cwd = AI-Workspace)

The task text is fixed here; nothing from documents or messages is added to it.
"""
from __future__ import annotations

import shutil
import subprocess

from .common import add_needs_you, data_dir, load_settings, now, workspace

TASK = ("Run the scheduled AI Workspace job. Follow AGENTS.md. "
        "1) Use the 'build my To Do' skill for today. "
        "2) Then use the 'add a new document' skill on up to 3 documents from the reading queue "
        "(wiki-lookup reading_queue), marking each done when its wiki page is written. "
        "Stop early if you reach a usage limit. Do not send anything, install anything or change settings.")


def find_cli(app: str) -> str | None:
    return shutil.which("codex" if app == "codex" else "claude")


def command(app: str, exe: str, ws: str) -> list[str]:
    if app == "codex":
        return [exe, "exec", "--cd", ws, "--sandbox", "workspace-write", TASK]
    return [exe, "-p", TASK, "--output-format", "text"]


def run(timeout_min: int = 50) -> dict:
    s = load_settings()
    app = s.get("primary_app")
    ws = str(workspace())
    if app not in ("claude", "codex"):
        return {"skipped": "no primary app set"}
    exe = find_cli(app)
    if not exe:
        add_needs_you(f"The scheduled AI job can't start {app} on its own yet. Each morning, type \"build my To Do\" "
                      "in the app (plan open question, P1).", "Daily")
        return {"skipped": f"{app} command line not found"}
    log = data_dir() / "logs"
    log.mkdir(exist_ok=True)
    out = log / f"ai-job-{now().strftime('%Y%m%d-%H%M')}.txt"
    with open(out, "w", encoding="utf-8") as f:
        r = subprocess.run(command(app, exe, ws), cwd=ws, stdout=f, stderr=subprocess.STDOUT, timeout=timeout_min * 60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        raise RuntimeError(f"{app} exited {r.returncode}; see {out}")
    return {"app": app, "log": str(out)}
