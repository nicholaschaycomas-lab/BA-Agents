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

from .common import run_job


def do_import() -> dict:
    from . import articles, importer, keydates, search

    r = importer.scan()
    r["search"] = search.index()
    r["articles"] = articles.build()
    r["key_dates"] = keydates.build()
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


def main(argv=None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv or argv[0] not in JOBS:
        print("usage: python -m aitools.jobs <" + "|".join(JOBS) + ">", file=sys.stderr)
        sys.exit(2)
    result = run_job(argv[0], JOBS[argv[0]])
    if sys.stdout:
        print(json.dumps(result, default=str))


if __name__ == "__main__":
    main()
