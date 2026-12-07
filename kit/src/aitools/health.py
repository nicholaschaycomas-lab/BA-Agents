"""Health report: is every part of the workspace working? Generic version of Chay's System-Health.

Writes data/health.json; the dashboard and the "fix my workspace" skill read it.
Each item: {"name", "status": ok|warn|fail, "detail", "fix"}. The report only
reads; fixes happen in the "fix my workspace" skill, with the user's OK.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .common import data_dir, load_settings, now, open_needs_you, read_json, run_job, tools_root, write_json

TASKS = {
    "AI Workspace - Daily import": ("import", 26),
    "AI Workspace - Communications": ("comms", 30),
    "AI Workspace - Health and dashboard": ("health", 26),
    "AI Workspace - To Do brief": ("todo-brief", 26),
}


def _age_hours(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        return (now() - dt.datetime.fromisoformat(iso)).total_seconds() / 3600
    except ValueError:
        return None


def task_exists(name: str) -> bool | None:
    if sys.platform != "win32":
        return None
    try:
        r = subprocess.run(["schtasks", "/Query", "/TN", name], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return None


def _newest(folder: Path, pattern: str = "*") -> Path | None:
    if not folder.exists():
        return None
    files = [p for p in folder.rglob(pattern) if p.is_file()]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def collect(check_tasks: bool = True) -> list[dict]:
    items: list[dict] = []

    def add(name, status, detail, fix=""):
        items.append({"name": name, "status": status, "detail": detail, "fix": fix})

    s = load_settings()
    ws = Path(s["workspace"]) if s.get("workspace") else None
    if not ws or not ws.exists():
        add("Workspace folder", "fail", f"not found: {ws}", "Run setup.py repair, or check that OneDrive is signed in and syncing.")
        return items
    add("Workspace folder", "ok", str(ws))
    if "onedrive" not in str(ws).lower():
        add("OneDrive", "warn", "AI-Workspace is not inside OneDrive, so it isn't backed up or synced.", "Your choice; see FG-4.")

    venv_py = tools_root() / ".venv" / "Scripts" / "python.exe"
    add("Python environment", "ok" if venv_py.exists() or sys.platform != "win32" else "fail",
        str(venv_py), "Run setup.py repair.")

    state = read_json(data_dir() / "state.json", {}) or {}
    for task, (job, max_h) in TASKS.items():
        rec = state.get(job)
        age = _age_hours(rec.get("at")) if rec else None
        if rec is None:
            add(f"Job: {job}", "warn", "has not run yet", f"Wait for the scheduled time, or run it now: python -m aitools.jobs {job}")
        elif rec.get("status") != "ok":
            add(f"Job: {job}", "fail", f"last run failed: {rec.get('error', '')[:300]}", "Say \"fix my workspace\".")
        elif age is not None and age > max_h:
            add(f"Job: {job}", "warn", f"last ran {age:.0f} hours ago", "Is the PC asleep at the scheduled time? See FG (PC asleep).")
        else:
            add(f"Job: {job}", "ok", f"last ran {age:.1f} hours ago" if age is not None else "ran")
        if check_tasks:
            ex = task_exists(task)
            if ex is False:
                add(f"Scheduled task: {task}", "fail", "missing", "Run setup.py repair.")

    cat = read_json(data_dir() / "catalog.json", {"sources": {}}) or {"sources": {}}
    srcs = cat.get("sources", {})
    errs = [k for k, v in srcs.items() if v.get("status") == "error"]
    ocr = [k for k, v in srcs.items() if v.get("status") == "needs-ocr"]
    add("Documents", "fail" if errs else ("warn" if ocr else "ok"),
        f"{len(srcs)} cataloged; {len(errs)} failed; {len(ocr)} need OCR",
        "Say \"fix my workspace\"." if errs or ocr else "")
    q = read_json(data_dir() / "reading-queue.json", []) or []
    add("Reading queue", "ok" if len(q) < 25 else "warn", f"{len(q)} document(s) waiting for the AI to read",
        "The AI job reads them on schedule; usage limits can slow it." if q else "")

    if s.get("outlook", {}).get("power_automate"):
        newest = _newest(ws / "raw" / "email", "*.eml")
        age = (now().timestamp() - newest.stat().st_mtime) / 3600 if newest else None
        add("Email flow", "ok" if age is not None and age < 72 else "warn",
            f"newest email file {age:.0f} hours old" if age is not None else "no email files yet",
            "Check the Power Automate flow's run history (site page 06).")
        if s["outlook"].get("calendar_source") == "microsoft365":
            snap = _newest(ws / "raw" / "calendar", "*.json")
            if not snap:
                add("Calendar flow", "warn", "no calendar snapshots yet", "Finish guides/calendar-flow.md.")
            else:
                age = (now().timestamp() - snap.stat().st_mtime) / 3600
                try:
                    d = json.loads(snap.read_text(encoding="utf-8-sig"))
                    complete = d.get("complete") is True and d.get("event_count") == len(d.get("events") or [])
                except (OSError, json.JSONDecodeError):
                    complete = False
                add("Calendar flow", "ok" if age < 48 and complete else "warn",
                    f"newest snapshot {age:.0f} hours old, {'complete' if complete else 'PARTIAL (removals not applied)'}",
                    "" if complete else "Open the flow's run history; the last page may have failed.")

    kd = read_json(ws / "data" / "key-dates.json", []) or []
    if kd:
        from .keydates import check

        r = check()
        add("Key dates", "warn" if r["problems"] else "ok",
            f"{r['entries']} entries; {len(r['problems'])} with problems", "Ask the AI to recheck the flagged key dates." if r["problems"] else "")

    needs = open_needs_you()
    add("Needs you", "warn" if needs else "ok", f"{len(needs)} open item(s) in NEEDS-YOU.md")

    free = shutil.disk_usage(str(tools_root())).free / 2**30
    add("Disk space", "ok" if free > 5 else "warn", f"{free:.1f} GB free", "Free up space; OCR and models need room.")
    return items


def report(check_tasks: bool = True) -> dict:
    items = collect(check_tasks=check_tasks)
    worst = "fail" if any(i["status"] == "fail" for i in items) else ("warn" if any(i["status"] == "warn" for i in items) else "ok")
    out = {"at": now().isoformat(timespec="seconds"), "overall": worst, "items": items}
    write_json(data_dir() / "health.json", out)
    return out


def health_and_dashboard() -> dict:
    r = report()
    from .dashboard import build

    build()
    return {"overall": r["overall"], "items": len(r["items"])}


def main(argv=None) -> None:
    if argv and argv[0] == "report":
        print(json.dumps(report(), indent=2))
    else:
        print(json.dumps(run_job("health", health_and_dashboard)))


if __name__ == "__main__":
    main(sys.argv[1:])
