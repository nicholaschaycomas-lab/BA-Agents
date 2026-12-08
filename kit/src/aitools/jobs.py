"""Scheduled job entry points. Windows tasks run: <venv>\\Scripts\\pythonw.exe -m aitools.jobs <job>

  import      new documents -> reading copies -> search index, article index, key-dates page and .ics
  comms       email, texts, calls, calendar and transcripts -> comms.db
  health      health report, then the dashboard
  todo-brief  gather today's To Do brief (and a plain draft list)
  ai          the AI job in the app used for setup (read queued documents, build the To Do)
  update      check GitHub for a newer kit release and install it (with rollback); see update.py
"""
from __future__ import annotations

import json
import sys

import platform

from .common import add_needs_you, data_dir, log_run, read_json, run_job, workspace


def do_import() -> dict:
    from . import articles, importer, keydates, search

    r = importer.scan()
    r["search"] = search.index()
    r["articles"] = articles.build()
    try:
        r["key_dates"] = keydates.build()
    except keydates.KeyDatesError as e:
        # keep the last good page and calendar; health and the To Do say what to fix
        r["key_dates"] = {"error": str(e)}
    return r


def do_comms() -> dict:
    from .comms import update

    return update()


def do_health() -> dict:
    from .health import health_and_dashboard

    return health_and_dashboard()


def do_todo() -> dict:
    from .todo import brief

    return brief()


def do_ai() -> dict:
    from .ai_job import run

    return run()


def do_update() -> dict:
    from .update import run

    return run()


JOBS = {"import": do_import, "comms": do_comms, "health": do_health, "todo-brief": do_todo, "ai": do_ai,
        "update": do_update}


# The updater waits a short while for other jobs, then tries again the next night.
LOCK_WAIT = {"update": 15 * 60, "ai": 30 * 60}


def report_self_heal() -> None:
    """run-job.py (outside app\\) restores app\\ from rollback\\ if an update left it broken; tell the user once."""
    p = data_dir() / "self-heal.json"
    note = read_json(p)
    if not note:
        return
    try:
        add_needs_you(f"{note.get('what', 'The kit was restored to its previous version')} ({str(note.get('at', ''))[:16]}). "
                      "Say \"fix my workspace\" so the AI runs setup.py repair and checks everything.", "Updates")
        p.unlink()
    except (SystemExit, OSError):
        pass


def other_pc_owns_workspace() -> str | None:
    """setup.py records which PC runs the kit for a workspace. If another PC took over, this one stops."""
    try:
        owner = read_json(workspace() / "data" / "kit-owner.json") or {}
    except Exception:  # noqa: BLE001 - no settings yet: nothing to compare
        return None
    pc = owner.get("computer")
    if pc and pc.lower() != platform.node().lower():
        return (f"this AI-Workspace is now run by the computer \"{pc}\"; this PC's kit stopped its jobs. "
                "Uninstall it here (setup.py uninstall) or, if this PC should run it, setup.py repair --take-over-workspace")
    return None


def main(argv=None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv or argv[0] not in JOBS:
        print("usage: python -m aitools.jobs <" + "|".join(JOBS) + ">", file=sys.stderr)
        sys.exit(2)
    if argv[0] != "update":
        other = other_pc_owns_workspace()
        if other:
            log_run(argv[0], "skipped", error=other)
            print(json.dumps({"skipped": other}))
            return
    try:
        report_self_heal()
    except Exception:  # noqa: BLE001 - never stop a job over the notice
        pass
    result = run_job(argv[0], JOBS[argv[0]], lock_wait=LOCK_WAIT.get(argv[0], 90 * 60))
    if sys.stdout:
        print(json.dumps(result, default=str))


if __name__ == "__main__":
    main()
