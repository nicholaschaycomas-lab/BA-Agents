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

from .common import (SettingsError, data_dir, load_settings, now, open_needs_you, read_json, run_job, tools_root,
                     write_json)

TASKS = {
    "AI Workspace - Daily import": ("import", 26),
    "AI Workspace - Communications": ("comms", 30),
    "AI Workspace - Health and dashboard": ("health", 26),
    "AI Workspace - To Do brief": ("todo-brief", 26),
}
OPTIONAL_TASKS = {"AI Workspace - Update": ("update", 50)}
SYNCED = ("onedrive", "google drive", "googledrive", "my drive", "dropbox", "icloud", "sharepoint")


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


def _decode(b: bytes) -> str:
    if b.startswith((b"\xff\xfe", b"\xfe\xff")) or b[1:2] == b"\x00":
        return b.decode("utf-16", "replace")
    for enc in ("utf-8", "mbcs" if sys.platform == "win32" else "latin-1"):
        try:
            return b.decode(enc)
        except (UnicodeDecodeError, LookupError):
            pass
    return b.decode("latin-1")


def task_action(name: str) -> dict | None:
    """The program, arguments and folder a scheduled task starts, to catch a task left pointing at a moved folder (FG-2)."""
    if sys.platform != "win32":
        return None
    try:
        r = subprocess.run(["schtasks", "/Query", "/TN", name, "/XML"], capture_output=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    import html
    import re

    text = _decode(r.stdout or b"")
    out = {}
    for tag in ("Command", "Arguments", "WorkingDirectory"):
        m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.S)
        out[tag] = html.unescape(m.group(1).strip()) if m else ""
    return out if out["Command"] else None


def _folder_bytes(folder: Path) -> int:
    total = 0
    if folder.exists():
        for p in folder.rglob("*"):
            try:
                total += p.stat().st_size if p.is_file() else 0
            except OSError:
                pass
    return total


def _newest(folder: Path, pattern: str = "*") -> Path | None:
    if not folder.exists():
        return None
    files = [p for p in folder.rglob(pattern) if p.is_file()]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def collect(check_tasks: bool = True) -> list[dict]:
    items: list[dict] = []

    def add(name, status, detail, fix=""):
        items.append({"name": name, "status": status, "detail": detail, "fix": fix})

    try:
        s = load_settings()
    except SettingsError as e:
        add("Settings file", "fail", str(e)[:400], "Say \"fix my workspace\": the AI runs `python -m aitools.settings check` "
            "and repairs the file. Every scheduled job is stopped until then.")
        return items
    ws = Path(s["workspace"]) if s.get("workspace") else None
    if ws:
        write_json(data_dir() / "last-workspace.json", {"workspace": str(ws), "user_name": s.get("user_name", "")})
    if not ws or not ws.exists():
        add("Workspace folder", "fail", f"not found: {ws}", "Run setup.py repair, or check that OneDrive is signed in and syncing.")
        return items
    add("Workspace folder", "ok", str(ws))
    if "onedrive" not in str(ws).lower():
        add("OneDrive", "warn", "AI-Workspace is not inside OneDrive, so it isn't backed up or synced.", "Your choice; see FG-4.")

    if any(m in str(tools_root()).lower() for m in SYNCED):
        add("Database location", "fail", f"AI-Tools is inside a synced folder: {tools_root()}",
            "Live databases in OneDrive/Google Drive get corrupted (FG-4). Say \"fix my workspace\" to move AI-Tools to the local disk.")
    venv_py = tools_root() / ".venv" / "Scripts" / "python.exe"
    add("Python environment", "ok" if venv_py.exists() or sys.platform != "win32" else "fail",
        str(venv_py), "Run setup.py repair.")
    heal = read_json(data_dir() / "self-heal.json")
    if heal:
        add("Kit restored", "warn", f"{heal.get('what')} ({str(heal.get('at', ''))[:16]})", "Say \"fix my workspace\".")
    owner = read_json(ws / "data" / "kit-owner.json") or {}
    import platform

    if owner.get("computer") and owner["computer"].lower() != platform.node().lower():
        add("Workspace owner", "fail", f"this AI-Workspace is run by the computer \"{owner['computer']}\"; this PC's jobs are stopped",
            "Uninstall the kit on this PC, or run setup.py repair --take-over-workspace if this PC should run it.")
    longest, where = 0, ""
    for sub in ("raw", "wiki", "Daily To Do"):
        for p in (ws / sub).rglob("*") if (ws / sub).exists() else []:
            if len(str(p)) > longest:
                longest, where = len(str(p)), sub
    if longest > 240:
        add("Long file paths", "warn", f"a file path in {where}\\ is {longest} characters; Windows stops at 260",
            f"Shorten folder or file names under {where}\\ (the AI can do it with your OK).")

    state = read_json(data_dir() / "state.json", {}) or {}
    tasks = dict(TASKS)
    if (s.get("updates") or {}).get("mode", "auto") != "off":
        tasks.update(OPTIONAL_TASKS)
    if s.get("ai_job_enabled"):
        tasks["AI Workspace - AI job"] = ("ai", 26)
    for task, (job, max_h) in tasks.items():
        rec = state.get(job)
        age = _age_hours(rec.get("at")) if rec else None
        if rec is None:
            add(f"Job: {job}", "warn", "has not run yet", f"Wait for the scheduled time, or run it now: python -m aitools.jobs {job}")
        elif rec.get("status") == "skipped":
            add(f"Job: {job}", "warn", f"last run skipped: {rec.get('error', '')[:300]}", "It runs again at its next time.")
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
            elif ex:
                act = task_action(task)
                want = tools_root() / ".venv" / "Scripts" / "pythonw.exe"
                launcher = str(tools_root() / "run-job.py").lower()
                if act and (Path(act["Command"]).resolve() != want.resolve() or launcher not in act["Arguments"].lower()):
                    add(f"Scheduled task: {task}", "fail", f"points at an old location or an old kit: {act['Command']} {act['Arguments']}",
                        "Run setup.py repair; it re-creates the task for the current folder (FG-2).")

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
        if s["outlook"].get("calendar_source") == "microsoft365" and not (s.get("calendar") or {}).get("ics_urls"):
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

    last = read_json(data_dir() / "comms-last.json", {}) or {}
    if last.get("errors"):
        add("Communications import", "warn", f"{len(last['errors'])} problem(s), e.g. {last['errors'][0][:200]}",
            "Usually a moved folder (FG-2) or a changed export format (FG-3). Say \"fix my workspace\".")
    elif last:
        add("Communications import", "ok", "last run read every file" + (
            f"; {len(last.get('warnings', []))} file(s) will be retried" if last.get("warnings") else ""))
    phone_type = (s.get("phone") or {}).get("type", "unknown")
    if phone_type in ("android", "iphone"):
        for sub, label in (("texts", "Texts"), ("calls", "Calls")):
            newest = _newest(ws / "raw" / sub)
            age = (now().timestamp() - newest.stat().st_mtime) / 3600 if newest else None
            add(f"{label} export", "ok" if age is not None and age < 72 else "warn",
                f"newest {sub} file {age:.0f} hours old" if age is not None else f"no {sub} files yet",
                "Check the phone backup app's schedule and destination folder (guides/phone-export.md, FG-5).")
        gb = (_folder_bytes(ws / "raw" / "texts") + _folder_bytes(ws / "raw" / "calls")) / 2**30
        if gb > 5:
            add("Phone backup size", "warn", f"{gb:.1f} GB of phone backups in OneDrive",
                "Full daily backups pile up. Switch the app to new messages only (guides/phone-export.md).")
    links = (s.get("calendar") or {}).get("ics_urls") or []
    if links:
        feeds = sorted((ws / "raw" / "calendar").glob("feed-*.ics"))
        age = min(((now().timestamp() - f.stat().st_mtime) / 3600 for f in feeds), default=None)
        add("Calendar link", "ok" if age is not None and age < 30 else "warn",
            f"calendar fetched {age:.0f} hours ago" if age is not None else "calendar link not fetched yet",
            "If the link was reset in Outlook, publish it again and give the AI the new link (guides/calendar-flow.md).")
    upd = read_json(data_dir() / "update.json", {}) or {}
    if upd:
        res = upd.get("result")
        status = "warn" if res in ("update-failed", "check-failed", "notified", "postponed", "skipped-failed") else "ok"
        detail = {"up-to-date": f"kit {upd.get('installed')} is the newest",
                  "updated": f"updated to kit {upd.get('installed')}; reopen your AI app to use it",
                  "notified": f"kit {upd.get('latest')} is ready to install",
                  "update-failed": f"update to {upd.get('latest')} failed: {str(upd.get('error', ''))[:200]}",
                  "postponed": f"update to {upd.get('latest')} waits for the next night: {str(upd.get('error', ''))[:200]}",
                  "skipped-failed": f"kit {upd.get('latest')} failed twice on this PC and isn't retried automatically",
                  "check-failed": "couldn't reach GitHub to check for updates",
                  "no-release": "no kit release published yet", "off": "automatic updates are off"}.get(res, res)
        add("Kit updates", status, f"{detail} (checked {str(upd.get('checked', ''))[:16]})",
            "Say \"update my workspace\"." if res in ("notified", "update-failed", "skipped-failed") else "")

    if (ws / "data" / "key-dates.json").exists():
        from .keydates import KeyDatesError, check

        try:
            r = check()
            add("Key dates", "warn" if r["problems"] else "ok",
                f"{r['entries']} entries; {len(r['problems'])} with problems",
                "Ask the AI to recheck the flagged key dates." if r["problems"] else "")
        except KeyDatesError as e:
            add("Key dates", "fail", f"data/key-dates.json can't be read: {e}. The key-dates page and calendar file keep "
                "their last good version.", "Say \"fix my workspace\" so the AI repairs the file.")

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

    try:
        build()
    except SettingsError:
        # settings.json is broken: still show that on the dashboard, from the last workspace path that worked
        last = read_json(data_dir() / "last-workspace.json") or {}
        if last.get("workspace") and Path(last["workspace"]).exists():
            build(ws=Path(last["workspace"]), s={"user_name": last.get("user_name", "")})
    if r["overall"] == "fail" and any(i["name"] == "Settings file" for i in r["items"]):
        raise RuntimeError(next(i["detail"] for i in r["items"] if i["name"] == "Settings file"))
    return {"overall": r["overall"], "items": len(r["items"])}


def main(argv=None) -> None:
    if argv and argv[0] == "report":
        print(json.dumps(report(), indent=2))
    else:
        print(json.dumps(run_job("health", health_and_dashboard)))


if __name__ == "__main__":
    main(sys.argv[1:])
