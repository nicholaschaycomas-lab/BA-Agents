"""Communications index: email, texts, calls, calendar events and transcripts in one SQLite database.

Generic version of Chay's Email & Phone Log Database. Reads only from
AI-Workspace/raw/ and writes only data/comms.db. Raw files are never changed
(except that optional transcription writes a .txt beside a recording).

Inputs:
  raw/email/**.eml                    Power Automate flow (site page 06) or drag-and-drop history
  raw/texts/**.xml, raw/calls/**.xml  SMS Backup & Restore style XML (Android)
  raw/calls/**.csv                    columns: date, number, name, type, duration
  raw/texts/**.csv                    columns: date, number, name, direction, body
  raw/calendar/*.json                 calendar snapshots (guides/calendar-flow.md)
  raw/transcripts/**.txt|.vtt|.srt    transcripts; audio is transcribed first if the feature is on

Personal-line exclusion (Field Guide FG-7): messages and calls with any number
or contact listed in settings phone.personal_numbers / personal_contacts are
not stored at all.
"""
from __future__ import annotations

import csv
import datetime as dt
import email
import email.policy
import html
import json
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

from .common import data_dir, load_settings, now, read_json, run_job, workspace

DISCIPLINE_WORDS = ["discipline", "disciplinary", "suspension", "suspended", "termination", "terminated",
                    "fired", "write-up", "written warning", "final warning", "investigatory", "weingarten",
                    "last chance", "corrective action", "grievance"]
AUDIO = {".m4a", ".mp3", ".wav", ".mp4", ".aac", ".ogg", ".wma"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,            -- email | sms | call | calendar | transcript
  key TEXT NOT NULL UNIQUE,      -- stable key used for upserts
  ts TEXT,                       -- ISO time with offset (UTC for calendar)
  end_ts TEXT,
  tz TEXT,
  contact TEXT, direction TEXT, subject TEXT, body TEXT, location TEXT,
  source_path TEXT,
  removed INTEGER DEFAULT 0, removed_at TEXT,
  lead_flags TEXT,
  updated TEXT
);
CREATE INDEX IF NOT EXISTS items_kind_ts ON items(kind, ts);
CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, mtime REAL, size INTEGER, done TEXT);
CREATE TABLE IF NOT EXISTS case_links(item_id INTEGER, case_page TEXT, PRIMARY KEY(item_id, case_page));
CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5(subject, body, contact, content='items', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS items_ai AFTER INSERT ON items BEGIN
  INSERT INTO items_fts(rowid, subject, body, contact) VALUES (new.id, new.subject, new.body, new.contact); END;
CREATE TRIGGER IF NOT EXISTS items_ad AFTER DELETE ON items BEGIN
  INSERT INTO items_fts(items_fts, rowid, subject, body, contact) VALUES ('delete', old.id, old.subject, old.body, old.contact); END;
CREATE TRIGGER IF NOT EXISTS items_au AFTER UPDATE ON items BEGIN
  INSERT INTO items_fts(items_fts, rowid, subject, body, contact) VALUES ('delete', old.id, old.subject, old.body, old.contact);
  INSERT INTO items_fts(rowid, subject, body, contact) VALUES (new.id, new.subject, new.body, new.contact); END;
"""


def db_path() -> Path:
    return data_dir() / "comms.db"


def connect(path: Path | None = None) -> sqlite3.Connection:
    con = sqlite3.connect(str(path or db_path()))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def digits(num: str | None) -> str:
    d = re.sub(r"\D", "", num or "")
    return d[-10:]


class Ctx:
    def __init__(self, settings: dict):
        ph = settings.get("phone", {})
        self.personal_numbers = {digits(n) for n in ph.get("personal_numbers", []) if digits(n)}
        self.personal_contacts = {c.strip().lower() for c in ph.get("personal_contacts", []) if c.strip()}
        self.screen = bool(settings.get("features", {}).get("discipline_screen"))

    def is_personal(self, number: str | None, name: str | None) -> bool:
        return (digits(number) in self.personal_numbers and bool(digits(number))) or \
               ((name or "").strip().lower() in self.personal_contacts and bool(name))

    def flags(self, *texts: str | None) -> str | None:
        if not self.screen:
            return None
        blob = " ".join(t or "" for t in texts).lower()
        hits = sorted({w for w in DISCIPLINE_WORDS if w in blob})
        return ",".join(hits) or None


def upsert(con, **row) -> int:
    row.setdefault("updated", now().isoformat(timespec="seconds"))
    cols = ",".join(row)
    qs = ",".join("?" for _ in row)
    upd = ",".join(f"{c}=excluded.{c}" for c in row if c != "key")
    con.execute(f"INSERT INTO items({cols}) VALUES ({qs}) ON CONFLICT(key) DO UPDATE SET {upd}", list(row.values()))
    return con.execute("SELECT id FROM items WHERE key=?", (row["key"],)).fetchone()[0]


def _changed(con, p: Path) -> bool:
    st = p.stat()
    r = con.execute("SELECT mtime,size FROM files WHERE path=?", (str(p),)).fetchone()
    return not r or r["mtime"] != st.st_mtime or r["size"] != st.st_size


def _mark(con, p: Path) -> None:
    st = p.stat()
    con.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?)", (str(p), st.st_mtime, st.st_size, now().isoformat()))


# ---------- email ----------
def _email_body(msg) -> str:
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    text = part.get_content()
    if part.get_content_type() == "text/html":
        text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", "", text)))
    return re.sub(r"[ \t]+", " ", text).strip()


def import_email(con, ctx: Ctx, path: Path, ws: Path) -> int:
    msg = email.message_from_bytes(path.read_bytes(), policy=email.policy.default)
    mid = (msg.get("Message-ID") or "").strip() or f"file:{path.relative_to(ws).as_posix()}"
    try:
        ts = parsedate_to_datetime(msg.get("Date")).isoformat() if msg.get("Date") else None
    except (TypeError, ValueError):
        ts = None
    sender, to = str(msg.get("From", "")), str(msg.get("To", ""))
    folder = path.parent.name.lower()
    direction = "out" if folder in ("sent", "sent items") else "in"
    body = _email_body(msg)
    subject = str(msg.get("Subject", ""))
    upsert(con, kind="email", key=f"email:{mid}", ts=ts, contact=to if direction == "out" else sender,
           direction=direction, subject=subject, body=body[:20000],
           source_path=path.relative_to(ws).as_posix(), lead_flags=ctx.flags(subject, body))
    return 1


# ---------- texts and calls ----------
def _ms_to_iso(ms: str | None) -> str | None:
    try:
        return dt.datetime.fromtimestamp(int(ms) / 1000, dt.timezone.utc).astimezone().isoformat()
    except (TypeError, ValueError):
        return None


CALL_TYPES = {"1": "in", "2": "out", "3": "missed", "4": "voicemail", "5": "rejected", "6": "blocked"}


def import_phone_xml(con, ctx: Ctx, path: Path, ws: Path) -> int:
    n = 0
    rel = path.relative_to(ws).as_posix()
    for _, el in ET.iterparse(str(path), events=("end",)):
        tag = el.tag
        if tag == "sms":
            num, name = el.get("address"), el.get("contact_name")
            if not ctx.is_personal(num, name):
                body = el.get("body") or ""
                ts = _ms_to_iso(el.get("date"))
                direction = "in" if el.get("type") == "1" else "out"
                upsert(con, kind="sms", key=f"sms:{digits(num)}:{el.get('date')}:{direction}", ts=ts,
                       contact=f"{name or ''} {num or ''}".strip(), direction=direction, subject=None,
                       body=body, source_path=rel, lead_flags=ctx.flags(body))
                n += 1
            el.clear()
        elif tag == "mms":
            num, name = el.get("address"), el.get("contact_name")
            if not ctx.is_personal(num, name):
                texts = [p.get("text") for p in el.iter("part") if p.get("ct") == "text/plain" and p.get("text")]
                body = "\n".join(texts)
                direction = "in" if el.get("msg_box") == "1" else "out"
                date = el.get("date")
                upsert(con, kind="sms", key=f"mms:{digits(num)}:{date}:{direction}", ts=_ms_to_iso(date),
                       contact=f"{name or ''} {num or ''}".strip(), direction=direction, body=body,
                       source_path=rel, lead_flags=ctx.flags(body))
                n += 1
            el.clear()
        elif tag == "call":
            num, name = el.get("number"), el.get("contact_name")
            if not ctx.is_personal(num, name):
                direction = CALL_TYPES.get(el.get("type") or "", "unknown")
                upsert(con, kind="call", key=f"call:{digits(num)}:{el.get('date')}", ts=_ms_to_iso(el.get("date")),
                       contact=f"{name or ''} {num or ''}".strip(), direction=direction,
                       body=f"duration {el.get('duration') or '?'} s", source_path=rel)
                n += 1
            el.clear()
    return n


def _parse_local(s: str) -> str | None:
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%m/%d/%Y %I:%M %p", "%m/%d/%Y %H:%M"):
        try:
            return dt.datetime.strptime(s, fmt).astimezone().isoformat()
        except ValueError:
            continue
    try:
        return dt.datetime.fromisoformat(s).isoformat()
    except ValueError:
        return None


def import_phone_csv(con, ctx: Ctx, path: Path, ws: Path, kind: str) -> int:
    n = 0
    rel = path.relative_to(ws).as_posix()
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            num, name = row.get("number"), row.get("name")
            if ctx.is_personal(num, name):
                continue
            ts = _parse_local(row.get("date", ""))
            if kind == "call":
                upsert(con, kind="call", key=f"call:{digits(num)}:{ts}", ts=ts, contact=f"{name or ''} {num or ''}".strip(),
                       direction=(row.get("type") or "unknown").lower(), body=f"duration {row.get('duration') or '?'}",
                       source_path=rel)
            else:
                body = row.get("body", "")
                direction = (row.get("direction") or "unknown").lower()
                upsert(con, kind="sms", key=f"sms:{digits(num)}:{ts}:{direction}", ts=ts,
                       contact=f"{name or ''} {num or ''}".strip(), direction=direction, body=body,
                       source_path=rel, lead_flags=ctx.flags(body))
            n += 1
    return n


# ---------- calendar ----------
def _cal_time(v) -> tuple[str | None, str | None]:
    """Return (ISO time, time zone name). The connector returns UTC; keep the zone it states."""
    if isinstance(v, dict):
        raw, tz = v.get("dateTime"), v.get("timeZone") or "UTC"
    else:
        raw, tz = v, "UTC"
    if not raw:
        return None, tz
    s = str(raw).strip().replace("Z", "+00:00")
    s = re.sub(r"(\.\d{6})\d+", r"\1", s)  # Graph sends 7 fractional digits
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return str(raw), tz
    if t.tzinfo is None and tz.upper() in ("UTC", "COORDINATED UNIVERSAL TIME"):
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.isoformat(), tz


def calendar_key(ev: dict) -> str | None:
    uid = ev.get("iCalUId") or ev.get("icaluid") or ev.get("iCalUid")
    start, _ = _cal_time(ev.get("start") or ev.get("startWithTimeZone"))
    if not uid or not start:
        return None
    return f"cal:{uid}:{start}"


def snapshot_is_complete(snap: dict) -> bool:
    events = snap.get("events")
    return (snap.get("complete") is True and isinstance(events, list)
            and isinstance(snap.get("event_count"), int) and snap["event_count"] == len(events))


def import_calendar_snapshot(con, path: Path, ws: Path) -> dict:
    snap = json.loads(path.read_text(encoding="utf-8-sig"))
    events = snap.get("events") or []
    complete = snapshot_is_complete(snap)
    rel = path.relative_to(ws).as_posix()
    seen = set()
    for ev in events:
        key = calendar_key(ev)
        if not key:
            continue
        seen.add(key)
        start, tz = _cal_time(ev.get("start") or ev.get("startWithTimeZone"))
        end, _ = _cal_time(ev.get("end") or ev.get("endWithTimeZone"))
        loc = ev.get("location")
        if isinstance(loc, dict):
            loc = loc.get("displayName")
        org = ev.get("organizer")
        if isinstance(org, dict):
            org = (org.get("emailAddress") or {}).get("name") or json.dumps(org)
        body = ev.get("bodyPreview") or ev.get("body") or ""
        if isinstance(body, dict):
            body = body.get("content", "")
        cancelled = bool(ev.get("isCancelled"))
        upsert(con, kind="calendar", key=key, ts=start, end_ts=end, tz=tz, contact=org,
               subject=ev.get("subject"), body=str(body)[:5000], location=loc, source_path=rel,
               removed=1 if cancelled else 0, removed_at=now().isoformat(timespec="seconds") if cancelled else None)
    removed = 0
    if complete and snap.get("window_start") and snap.get("window_end"):
        ws_, we_ = _cal_time(snap["window_start"])[0], _cal_time(snap["window_end"])[0]
        rows = con.execute("SELECT id,key,ts FROM items WHERE kind='calendar' AND removed=0").fetchall()
        in_window, gone = 0, []
        for r in rows:
            if not r["ts"]:
                continue
            try:
                inside = dt.datetime.fromisoformat(ws_) <= dt.datetime.fromisoformat(r["ts"]) < dt.datetime.fromisoformat(we_)
            except (TypeError, ValueError):
                inside = False
            if inside:
                in_window += 1
                if r["key"] not in seen:
                    gone.append(r["id"])
        # Guard: a snapshot that would remove a large share of the window is more likely a paging problem.
        if len(gone) > max(5, in_window // 4):
            return {"events": len(seen), "complete": complete, "removed": 0, "held": len(gone)}
        for rid in gone:
            con.execute("UPDATE items SET removed=1, removed_at=? WHERE id=?", (now().isoformat(timespec="seconds"), rid))
        removed = len(gone)
    return {"events": len(seen), "complete": complete, "removed": removed}


# ---------- transcripts ----------
def _clean_caption(text: str) -> str:
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s == "WEBVTT" or s.isdigit() or "-->" in s:
            continue
        out.append(s)
    return "\n".join(out)


def transcribe_audio(path: Path) -> Path | None:
    try:
        from .transcribe import transcribe
    except ImportError:
        return None
    return transcribe(path)


def import_transcript(con, path: Path, ws: Path) -> int:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".vtt", ".srt"):
        text = _clean_caption(text)
    ts = dt.datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
    if m:
        ts = dt.datetime.fromisoformat(m.group(1)).astimezone().isoformat()
    upsert(con, kind="transcript", key=f"transcript:{path.relative_to(ws).as_posix()}", ts=ts,
           subject=path.stem, body=text[:200000], source_path=path.relative_to(ws).as_posix())
    return 1


# ---------- case links ----------
def link_cases(con, ws: Path) -> int:
    """Link items to case pages. A case page lists match terms in its frontmatter: `match: ["Jane Doe", "G-2026-014"]`."""
    cases_dir = ws / "wiki" / "cases"
    if not cases_dir.exists():
        return 0
    n = 0
    for page in cases_dir.glob("*.md"):
        if page.name.startswith("_"):
            continue
        head = page.read_text(encoding="utf-8", errors="replace")[:3000]
        m = re.search(r"(?m)^match:\s*(\[.*\])\s*$", head)
        if not m:
            continue
        try:
            terms = [t for t in json.loads(m.group(1)) if isinstance(t, str) and len(t) >= 3]
        except json.JSONDecodeError:
            continue
        for t in terms:
            q = '"' + t.replace('"', '""') + '"'
            for r in con.execute("SELECT rowid FROM items_fts WHERE items_fts MATCH ?", (q,)):
                con.execute("INSERT OR IGNORE INTO case_links VALUES (?,?)", (r[0], page.name))
                n += 1
    return n


def update(full: bool = False) -> dict:
    ws = workspace()
    ctx = Ctx(load_settings())
    con = connect()
    if full:  # apply the current personal-line list to what is already stored (FG-7)
        for n in ctx.personal_numbers:
            con.execute("DELETE FROM items WHERE kind IN ('sms','call') AND contact LIKE ?", (f"%{n}%",))
        for c in ctx.personal_contacts:
            con.execute("DELETE FROM items WHERE kind IN ('sms','call') AND lower(contact) LIKE ?", (f"{c}%",))
        con.commit()
    counts = {"email": 0, "sms": 0, "call": 0, "calendar": 0, "transcript": 0, "skipped": 0, "errors": []}
    raw = ws / "raw"

    def files(sub: str, exts: tuple[str, ...]):
        d = raw / sub
        if not d.exists():
            return []
        return sorted(p for p in d.rglob("*") if p.is_file() and p.suffix.lower() in exts and (full or _changed(con, p)))

    jobs = [("email", ("email",), (".eml",)), ("phone", ("texts", "calls"), (".xml", ".csv"))]
    for name, subs, exts in jobs:
        for sub in subs:
            for p in files(sub, exts):
                try:
                    if name == "email":
                        counts["email"] += import_email(con, ctx, p, ws)
                    elif p.suffix.lower() == ".xml":
                        k = import_phone_xml(con, ctx, p, ws)
                        counts["sms" if sub == "texts" else "call"] += k
                    else:
                        counts["call" if sub == "calls" else "sms"] += import_phone_csv(con, ctx, p, ws, "call" if sub == "calls" else "sms")
                    _mark(con, p)
                except Exception as e:  # noqa: BLE001
                    counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
            con.commit()
    for p in files("calendar", (".json",)):
        try:
            r = import_calendar_snapshot(con, p, ws)
            counts["calendar"] += r["events"]
            if r.get("held"):
                counts["errors"].append(f"{p.name}: would remove {r['held']} events; held for review (possible paging problem)")
                try:
                    from .common import add_needs_you
                    add_needs_you(f"Calendar snapshot {p.name} looked incomplete ({r['held']} events would vanish). "
                                  "Check the calendar flow's run history (guides/calendar-flow.md).", "Calendar")
                except SystemExit:
                    pass
            _mark(con, p)
        except Exception as e:  # noqa: BLE001
            counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
        con.commit()
    if load_settings().get("features", {}).get("transcribe"):
        tdir = raw / "transcripts"
        for p in (sorted(tdir.rglob("*")) if tdir.exists() else []):
            if p.suffix.lower() in AUDIO and not p.with_suffix(".txt").exists():
                try:
                    transcribe_audio(p)
                except Exception as e:  # noqa: BLE001
                    counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
    for p in files("transcripts", (".txt", ".vtt", ".srt")):
        counts["transcript"] += import_transcript(con, p, ws)
        _mark(con, p)
    con.commit()
    counts["case_links"] = link_cases(con, ws)
    con.commit()
    counts["total_items"] = con.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    con.close()
    counts["errors"] = counts["errors"][:20]
    return counts


def main(argv=None) -> None:
    full = "--full" in (argv or [])
    print(json.dumps(run_job("comms", update, full=full), indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
