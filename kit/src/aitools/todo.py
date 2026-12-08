"""Daily To Do: gather what matters today, then the AI turns it into the list.

Chay's version takes three agents (Muse, ChatGPT, a 3 AM review). The kit
collapses that into one step:
  1. `python -m aitools.todo brief` (script, no AI) writes data/todo-brief.md
     and, if no list exists yet today, a plain draft list so the user always
     has one even when the AI job doesn't run.
  2. The "build my To Do" skill (AI job) reads the brief and rewrites
     AI-Workspace/Daily To Do/YYYY-MM-DD.md, keeping unfinished items.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

from .common import data_dir, now, open_needs_you, read_json, run_job, workspace
from .keydates import upcoming


def todo_dir(ws: Path | None = None) -> Path:
    d = (ws or workspace()) / "Daily To Do"
    d.mkdir(exist_ok=True)
    return d


def latest_list(before: dt.date | None = None, ws: Path | None = None) -> Path | None:
    files = sorted(p for p in todo_dir(ws).glob("????-??-??.md") if before is None or p.stem < before.isoformat())
    return files[-1] if files else None


def unfinished(path: Path | None) -> list[str]:
    if not path or not path.exists():
        return []
    return [ln[6:].strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith("- [ ] ")]


def open_cases(ws: Path) -> list[dict]:
    out = []
    for p in sorted((ws / "wiki" / "cases").glob("*.md")) if (ws / "wiki" / "cases").exists() else []:
        if p.name.startswith("_"):
            continue
        head = p.read_text(encoding="utf-8", errors="replace")[:2000]
        if re.search(r"(?mi)^case_status:\s*(closed|settled|withdrawn)", head):
            continue
        t = re.search(r'(?m)^title:\s*"?(.+?)"?\s*$', head)
        nxt = re.search(r"(?mi)^next_step:\s*\"?(.+?)\"?\s*$", head)
        out.append({"page": f"wiki/cases/{p.name}", "title": t.group(1) if t else p.stem,
                    "next_step": nxt.group(1) if nxt else ""})
    return out


def recent_comms(hours: int = 24) -> dict:
    dbp = data_dir() / "comms.db"
    if not dbp.exists():
        return {"available": False}
    import sqlite3

    con = sqlite3.connect(dbp.resolve().as_uri() + "?mode=ro", uri=True, timeout=60)  # read only
    con.row_factory = sqlite3.Row
    since = (now() - dt.timedelta(hours=hours)).isoformat()
    counts = {r["kind"]: r["n"] for r in con.execute(
        "SELECT kind, COUNT(*) n FROM items WHERE julianday(ts) >= julianday(?) AND kind IN ('email','sms','call') GROUP BY kind", (since,))}
    flagged = [dict(r) for r in con.execute(
        "SELECT kind, ts, contact, subject, lead_flags, source_path FROM items WHERE julianday(ts) >= julianday(?) AND lead_flags IS NOT NULL "
        "ORDER BY ts DESC LIMIT 15", (since,))]
    day_start = now().replace(hour=0, minute=0, second=0, microsecond=0)
    cal = [dict(r) for r in con.execute(
        "SELECT ts, end_ts, subject, location FROM items WHERE kind='calendar' AND removed=0 AND julianday(ts) >= julianday(?) AND julianday(ts) < julianday(?) ORDER BY ts",
        (day_start.astimezone(dt.timezone.utc).isoformat(), (day_start + dt.timedelta(days=2)).astimezone(dt.timezone.utc).isoformat()))]
    con.close()
    return {"available": True, "counts": counts, "flagged_leads": flagged, "calendar_next_2_days": cal}


def brief() -> dict:
    ws = workspace()
    today = now().date()
    prev = latest_list(before=today)
    queue = read_json(data_dir() / "reading-queue.json", []) or []
    try:
        dates, dates_error = upcoming(14), None
    except ValueError as e:  # key-dates.json is broken: say so on the list instead of failing the job
        dates, dates_error = [], str(e)
    b = {
        "date": today.isoformat(),
        "needs_you": open_needs_you(),
        "carried_over": unfinished(prev),
        "previous_list": prev.name if prev else None,
        "key_dates_next_14_days": dates,
        "key_dates_error": dates_error,
        "open_cases": open_cases(ws),
        "comms_last_24h": recent_comms(),
        "documents_waiting_to_be_read": len(queue),
        "health": [i for i in (read_json(data_dir() / "health.json", {}) or {}).get("items", []) if i.get("status") != "ok"],
    }
    md = ["# To Do brief " + today.isoformat(), "",
          "Gathered by script for the \"build my To Do\" skill. Items flagged by keyword are leads, not findings.", "",
          "```json", json.dumps(b, indent=2, default=str), "```", ""]
    (data_dir() / "todo-brief.md").write_text("\n".join(md), encoding="utf-8")
    out = todo_dir() / f"{today.isoformat()}.md"
    if not out.exists():
        out.write_text(draft_list(b), encoding="utf-8")
    return {"brief": str(data_dir() / "todo-brief.md"), "list": str(out)}


def draft_list(b: dict) -> str:
    lines = [f"# Daily To Do, {b['date']}", "", "_Draft made by script. The AI step rewrites this list when it runs._", ""]
    if b["needs_you"]:
        lines += ["## Needs you", *[f"- [ ] {x}" for x in b["needs_you"]], ""]
    if b.get("key_dates_error"):
        lines += ["## Key dates", f"- [ ] Key dates can't be read ({b['key_dates_error']}). Ask the AI to fix data/key-dates.json.", ""]
    if b["key_dates_next_14_days"]:
        lines += ["## Coming up"]
        lines += [f"- [ ] {k['date']} ({k['days_away']} days): {k.get('title', '')} [{k['status']}]" for k in b["key_dates_next_14_days"]]
        lines.append("")
    if b["carried_over"]:
        lines += ["## Carried over", *[f"- [ ] {x}" for x in b["carried_over"]], ""]
    cases = [c for c in b["open_cases"] if c["next_step"]]
    if cases:
        lines += ["## Case next steps", *[f"- [ ] {c['title']}: {c['next_step']}" for c in cases], ""]
    if b["documents_waiting_to_be_read"]:
        lines += [f"- [ ] {b['documents_waiting_to_be_read']} new document(s) waiting to be read into the wiki", ""]
    if len(lines) == 4:
        lines.append("Nothing found. Add items by hand or ask the AI to \"build my To Do\".")
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    print(json.dumps(run_job("todo-brief", brief)))


if __name__ == "__main__":
    main(sys.argv[1:])
