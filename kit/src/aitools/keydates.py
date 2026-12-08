"""Key dates and deadlines: check them against their sources, then publish a page and an Outlook calendar file.

Input (the AI and the user edit this; it is the only hand-edited file here):
  AI-Workspace/data/key-dates.json
  [{"id": "kd-001", "title": "Acme CBA expires", "date": "2027-06-30", "kind": "contract-expiration",
    "employer": "Acme", "case": "", "source": "S0001", "page": 12,
    "quote": "shall remain in full force and effect through June 30, 2027", "notes": ""}]

Checks (like Chay's check_* tools): when an entry has a quote, the quote must
appear on the cited page of the source's reading copy. A deadline that has no
checked quote is labeled **Open question**, never stated as settled.

Outputs (generated; never edit by hand):
  AI-Workspace/wiki/key-dates.md
  AI-Workspace/exports/key-dates.ics
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import uuid
from pathlib import Path

from .common import data_dir, load_json_strict, now, read_json, run_job, workspace

GENERATED_MARK = "Generated from `data/key-dates.json`."
ICS_PRODID = "PRODID:-//BA AI Kit//Key dates//EN"


class KeyDatesError(ValueError):
    """key-dates.json can't be read; the last good page and calendar are kept."""


DEADLINE_KINDS = {"grievance-deadline", "arbitration-deadline", "filing-deadline", "response-deadline", "deadline"}


def _norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u00ad", "")
    s = re.sub(r"-\s*\n\s*", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def page_text(source_id: str, page: int | None) -> str | None:
    cat = read_json(data_dir() / "catalog.json", {"sources": {}})
    rec = cat.get("sources", {}).get(source_id)
    if not rec or not rec.get("text_path"):
        return None
    text = (data_dir() / rec["text_path"]).read_text(encoding="utf-8", errors="replace")
    if page is None:
        return text
    parts = re.split(r"<!-- page (\d+) -->", text)
    for i in range(1, len(parts), 2):
        if int(parts[i]) == int(page):
            return parts[i + 1]
    return None


def entry_date(e: dict) -> dt.date | None:
    v = e.get("date") if isinstance(e, dict) else None
    if not isinstance(v, str):
        return None
    try:
        return dt.date.fromisoformat(v.strip())
    except ValueError:
        return None


def check_entry(e: dict) -> list[str]:
    if not isinstance(e, dict):
        return ["entry is not an object {...}"]
    problems = []
    if entry_date(e) is None:
        problems.append("date is not YYYY-MM-DD" if e.get("date") else "no date yet")
    if e.get("quote"):
        if not e.get("source"):
            problems.append("quote has no source ID")
        else:
            txt = page_text(e["source"], e.get("page"))
            if txt is None:
                problems.append(f"cannot open {e['source']} page {e.get('page')}")
            elif _norm(e["quote"]) not in _norm(txt):
                problems.append(f"quote not found on {e['source']} page {e.get('page')}")
    return problems


def load() -> list[dict]:
    """The entries, or KeyDatesError if the file is broken (never an empty list in its place)."""
    p = workspace() / "data" / "key-dates.json"
    try:
        data = load_json_strict(p, [])
    except ValueError as e:
        raise KeyDatesError(str(e)) from e
    if data is None:
        return []
    if not isinstance(data, list):
        raise KeyDatesError("key-dates.json must be a list [ {...}, {...} ]")
    return [e if isinstance(e, dict) else {"title": f"(not an entry: {str(e)[:40]})"} for e in data]


def _id(e: dict, i: int) -> str:
    return str(e.get("id") or f"#{i}")


def check() -> dict:
    entries = load()
    results = {_id(e, i): check_entry(e) for i, e in enumerate(entries)}
    bad = {k: v for k, v in results.items() if v}
    return {"entries": len(entries), "problems": bad}


def status_of(e: dict, problems: list[str]) -> str:
    if problems:
        return "Open question (check failed: " + "; ".join(problems) + ")"
    if e.get("quote"):
        return "Source says"
    if e.get("kind") in DEADLINE_KINDS:
        return "Open question (no source quote yet)"
    return "Unverified"


def _ics_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _ours(path: Path, mark: str) -> bool:
    """True if the file is missing or was written by the kit (so it may be replaced)."""
    if not path.exists():
        return True
    try:
        return mark in path.read_text(encoding="utf-8-sig", errors="replace")[:4000]
    except OSError:
        return False


def build() -> dict:
    ws = workspace()
    entries = sorted(load(), key=lambda e: str(e.get("date") or "9999"))
    today = now().date()
    rows, ics = [], ["BEGIN:VCALENDAR", "VERSION:2.0", ICS_PRODID, "CALSCALE:GREGORIAN"]
    problems_total = 0
    for e in entries:
        probs = check_entry(e)
        problems_total += bool(probs)
        st = status_of(e, probs)
        src = f"{e.get('source', '')} p. {e.get('page')}" if e.get("source") else "none"
        d = entry_date(e)
        days = (d - today).days if d else None
        rows.append(f"| {e.get('date', '?')} | {days if days is not None else ''} | {e.get('title', '')} | "
                    f"{e.get('kind', '')} | {e.get('employer', '')} | {src} | {st} |")
        if d:
            uid = e.get("id") or str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(e, sort_keys=True)))
            desc = f"{st}. Source: {src}."
            ics += ["BEGIN:VEVENT", f"UID:{uid}@ba-ai-kit", f"DTSTAMP:{now().astimezone(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
                    f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{(d + dt.timedelta(days=1)).strftime('%Y%m%d')}",
                    f"SUMMARY:{_ics_escape(e.get('title', 'Key date'))}", f"DESCRIPTION:{_ics_escape(desc)}", "END:VEVENT"]
    ics.append("END:VCALENDAR")
    page = ["---", 'title: "Key dates and deadlines"', "type: navigation", "curated: no",
            f"as_of: {today.isoformat()}", "sources: []", "---", "", "# Key dates and deadlines", "",
            GENERATED_MARK + " Do not edit by hand. Deadlines are verified against the",
            "controlling document or labeled **Open question**. Check the triggering event, calendar vs work days,",
            "service rules, extensions and exceptions before relying on any deadline.", "",
            "| Date | Days away | What | Kind | Employer | Source | Status |", "|---|---|---|---|---|---|---|", *rows]
    kept = []
    md, cal = ws / "wiki" / "key-dates.md", ws / "exports" / "key-dates.ics"
    # A workspace adopted from prompt 03 may already have its own page or calendar file: never replace those.
    if _ours(md, GENERATED_MARK):
        md.parent.mkdir(exist_ok=True)
        md.write_text("\n".join(page) + "\n", encoding="utf-8")
    else:
        kept.append("wiki/key-dates.md")
    if _ours(cal, ICS_PRODID):
        cal.parent.mkdir(exist_ok=True)
        cal.write_text("\r\n".join(ics) + "\r\n", encoding="utf-8")
    else:
        kept.append("exports/key-dates.ics")
    out = {"entries": len(entries), "with_problems": problems_total}
    if kept:
        out["kept_existing"] = kept  # not made by the kit; left as they are
    return out


def upcoming(days: int = 30) -> list[dict]:
    today = now().date()
    out = []
    for e in load():
        d = entry_date(e)
        if d is None:
            continue
        if 0 <= (d - today).days <= days:
            out.append({**e, "date": d.isoformat(), "days_away": (d - today).days, "status": status_of(e, check_entry(e))})
    return sorted(out, key=lambda x: x["date"])


def main(argv=None) -> None:
    argv = argv or []
    if argv and argv[0] == "check":
        r = check()
        print(json.dumps(r, indent=2))
        sys.exit(1 if r["problems"] else 0)
    print(json.dumps(run_job("key-dates", build)))


if __name__ == "__main__":
    main(sys.argv[1:])
