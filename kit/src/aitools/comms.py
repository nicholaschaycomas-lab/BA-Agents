"""Communications index: email, texts, calls, calendar events and transcripts in one SQLite database.

Generic version of Chay's Email & Phone Log Database. Reads only from
AI-Workspace/raw/ and writes only data/comms.db. Raw files are never changed
(except that optional transcription writes a .txt beside a recording).

Inputs:
  raw/email/**.eml                    Power Automate flow (site page 06) or drag-and-drop history
  raw/texts/**.xml, raw/calls/**.xml  phone backups, every layout in phone.py (A, B, C)
  raw/calls/**.csv, raw/texts/**.csv  CSV with detected headers (date, number, name, direction/type, body, duration)
  raw/calendar/*.ics                  a published Outlook calendar link (fetched each run) or any .ics file
  raw/calendar/*.json                 Power Automate calendar snapshots (guides/calendar-flow.md, fallback)
  raw/transcripts/**.txt|.vtt|.srt    transcripts; audio is transcribed first if the feature is on

Personal-line exclusion (Field Guide FG-7): messages and calls with any number
or contact listed in settings phone.personal_numbers / personal_contacts are
not stored at all. On a dual-SIM phone, phone.personal_subscription_ids marks
the personal SIM slot. Calls on that slot are excluded too unless
phone.keep_personal_calls is true; listed personal numbers and contacts are
always excluded.

Lessons from Chay's PC (kit/LOCAL-LESSONS.md): a missing raw folder is an
error, never an empty scan; a file that fails is retried next run and shown
on the health page; the database lives on the local disk (WAL mode, so the
MCP server can read while a scheduled import writes).
"""
from __future__ import annotations

import csv
import datetime as dt
import email
import email.policy
import hashlib
import html
import json
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

from .common import data_dir, load_settings, now, read_json, run_job, workspace, write_json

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


SCHEMA_VERSION = 3


def phone_key(prefix: str, num: str, epoch: int, direction: str | None, body: str | None) -> str:
    """One key per real message or call. Whole seconds, so the same message in two backup layouts
    (one with milliseconds, one without) is one row; the direction and, for texts, a hash of the
    text, so two different messages in the same second (or the same minute, in a CSV) stay two rows."""
    if prefix == "call":
        return f"call:{num}:{epoch}:{direction or ''}"
    norm = re.sub(r"\s+", " ", (body or "")).strip()
    return f"{prefix}:{num}:{epoch}:{direction or ''}:{hashlib.sha1(norm.encode('utf-8')).hexdigest()[:10]}"


def _backup_db(con: sqlite3.Connection, label: str) -> Path | None:
    """A consistent copy of comms.db before a change to stored rows (data/backups/)."""
    try:
        main_file = con.execute("PRAGMA database_list").fetchone()[2]
    except sqlite3.Error:
        return None
    if not main_file:
        return None
    dest = Path(main_file).parent / "backups" / f"comms-before-{label}-{now().strftime('%Y%m%d-%H%M%S')}.db"
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = sqlite3.connect(str(dest))
    with out:
        con.backup(out)
    out.close()
    return dest


def _migrate_phone_keys(con: sqlite3.Connection) -> dict:
    """Re-key stored texts and calls in place (never delete and re-read: the backup files may be gone).
    Rows that turn out to be the same message are merged, and their case links kept."""
    rows = con.execute("SELECT id, key, ts, direction, body FROM items WHERE kind IN ('sms','call','mms') ORDER BY id").fetchall()
    merged = rekeyed = 0
    for r in rows:
        prefix, _, rest = r["key"].partition(":")
        if prefix not in ("sms", "mms", "call") or not r["ts"]:
            continue
        # 0.1.0/0.2.0 keys: sms:<num>:<time>:<dir>, mms:<num>:<time>:<dir>, call:<num>:<time>
        num = rest.rsplit(":", 2)[0] if prefix != "call" else rest.rsplit(":", 1)[0]
        try:
            epoch = int(dt.datetime.fromisoformat(r["ts"]).timestamp())
        except ValueError:
            continue
        new = phone_key(prefix, num, epoch, r["direction"], r["body"])
        if new == r["key"]:
            continue
        other = con.execute("SELECT id FROM items WHERE key=?", (new,)).fetchone()
        if other:
            con.execute("INSERT OR IGNORE INTO case_links SELECT ?, case_page FROM case_links WHERE item_id=?", (other[0], r["id"]))
            con.execute("DELETE FROM case_links WHERE item_id=?", (r["id"],))
            con.execute("DELETE FROM items WHERE id=?", (r["id"],))
            merged += 1
        else:
            con.execute("UPDATE items SET key=? WHERE id=?", (new, r["id"]))
            rekeyed += 1
    con.execute("DELETE FROM case_links WHERE item_id NOT IN (SELECT id FROM items)")
    return {"rekeyed": rekeyed, "merged": merged}


def connect(path: Path | None = None, readonly: bool = False) -> sqlite3.Connection:
    p = Path(path or db_path())
    if readonly:
        con = sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
        con.row_factory = sqlite3.Row
        return con
    con = sqlite3.connect(str(p), timeout=60)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=60000")
    con.execute("PRAGMA journal_mode=WAL")  # readers (MCP server) never block the scheduled writer
    con.executescript(SCHEMA)
    ver = con.execute("PRAGMA user_version").fetchone()[0]
    if ver < SCHEMA_VERSION:
        has_rows = con.execute("SELECT 1 FROM items WHERE kind IN ('sms','call','mms') LIMIT 1").fetchone()
        if has_rows:
            _backup_db(con, f"schema-{SCHEMA_VERSION}")
            with con:
                _migrate_phone_keys(con)
        con.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        con.commit()
    return con


def digits(num: str | None) -> str:
    d = re.sub(r"\D", "", num or "")
    return d[-10:]


class Ctx:
    def __init__(self, settings: dict):
        ph = settings.get("phone", {})
        self.personal_numbers = {digits(n) for n in ph.get("personal_numbers", []) if digits(n)}
        self.personal_contacts = {c.strip().lower() for c in ph.get("personal_contacts", []) if c.strip()}
        self.personal_subs = {str(x) for x in ph.get("personal_subscription_ids", [])}
        self.keep_personal_calls = bool(ph.get("keep_personal_calls", False))
        self.screen = bool(settings.get("features", {}).get("discipline_screen"))

    def is_personal(self, number: str | None, name: str | None, sub=None, numbers=None, kind: str = "sms") -> bool:
        # keep_personal_calls only keeps calls on the personal SIM slot; listed personal
        # numbers and contacts are never stored (FG-7)
        if sub is not None and str(sub) in self.personal_subs and not (kind == "call" and self.keep_personal_calls):
            return True
        nums = [number] + list(numbers or [])
        return any(digits(n) in self.personal_numbers for n in nums if digits(n)) or \
               ((name or "").strip().lower() in self.personal_contacts and bool(name))

    def line(self, sub) -> str | None:
        if not self.personal_subs or sub in (None, "", "-1"):
            return None
        return "personal" if str(sub) in self.personal_subs else "work"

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


def _rel(path: Path, ws: Path) -> str:
    """Path relative to AI-Workspace; files from an extra folder keep their full path."""
    try:
        return path.relative_to(ws).as_posix()
    except ValueError:
        return path.as_posix()


def import_email(con, ctx: Ctx, path: Path, ws: Path) -> int:
    msg = email.message_from_bytes(path.read_bytes(), policy=email.policy.default)
    mid = (msg.get("Message-ID") or "").strip() or f"file:{_rel(path, ws)}"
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
           source_path=_rel(path, ws), lead_flags=ctx.flags(subject, body))
    return 1


# ---------- texts and calls ----------
class PartialFile(Exception):
    """The backup file is incomplete (still being written or synced); retry next run."""


def _phone_row(con, ctx: Ctx, rec: dict, rel: str) -> bool:
    kind = rec["kind"]
    if ctx.is_personal(rec["number"], rec["name"], rec["sub"], rec["numbers"], kind="call" if kind == "call" else "sms"):
        return False
    t = rec["time"].astimezone()
    epoch = int(rec["time"].timestamp())  # whole seconds: the same message in two layouts gets one key
    num = digits(rec["number"]) or rec["number"]
    name = rec["name"]
    if not name and num:
        r = con.execute("SELECT contact FROM items WHERE kind IN ('sms','call') AND contact LIKE ? AND contact NOT LIKE ? "
                        "ORDER BY ts DESC LIMIT 1", (f"%{num[-7:]}", f"{num[-7:]}%")).fetchone()
        if r:
            name = r["contact"].rsplit(" ", 1)[0]
    contact = f"{name} {rec['number']}".strip()
    line = ctx.line(rec["sub"])
    if kind == "call":
        dur = rec["duration"] or "?"
        body = f"duration {dur} s" + (f"; {line} line" if line else "")
        upsert(con, kind="call", key=phone_key("call", num, epoch, rec["direction"], None), ts=t.isoformat(), contact=contact,
               direction=rec["direction"], body=body, source_path=rel)
    else:
        body = rec["body"] or ""
        upsert(con, kind="sms", key=phone_key(kind, num, epoch, rec["direction"], body), ts=t.isoformat(), contact=contact,
               direction=rec["direction"], subject=None, body=body, source_path=rel, lead_flags=ctx.flags(body))
    return True


def import_phone_xml(con, ctx: Ctx, path: Path, ws: Path) -> int:
    from .phone import read_xml

    rel = path.relative_to(ws).as_posix()
    stats: dict = {}
    n = sum(1 for rec in read_xml(path, stats) if _phone_row(con, ctx, rec, rel))
    if stats.get("expected") is not None and stats["expected"] != stats.get("seen"):
        con.commit()  # keep what was read; the file is retried next run
        raise PartialFile(f"file says {stats['expected']} records but holds {stats.get('seen')}; will retry next run")
    return n


def import_phone_csv(con, ctx: Ctx, path: Path, ws: Path, kind: str) -> int:
    from .phone import read_csv

    rel = path.relative_to(ws).as_posix()
    return sum(1 for rec in read_csv(path, kind) if _phone_row(con, ctx, rec, rel))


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


RAW_SUBS = ("email", "texts", "calls", "calendar", "transcripts")
SETTLE_SECONDS = 120  # a file changed this recently may still be arriving (phone app, OneDrive)


def fetch_calendar_links(settings: dict, ws: Path) -> list[str]:
    """Download each published calendar link to raw/calendar/feed-<n>.ics."""
    import urllib.request

    errors = []
    folder = ws / "raw" / "calendar"
    for i, url in enumerate(settings.get("calendar", {}).get("ics_urls", []) or [], start=1):
        url = (url or "").strip().replace("webcal://", "https://", 1)
        if not url:
            continue
        target = folder / f"feed-{i}.ics"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BA-AI-Kit calendar sync"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read()
            if b"BEGIN:VCALENDAR" not in body[:4000]:
                errors.append(f"calendar link {i} did not return a calendar (was it unpublished or reset?)")
                continue
            folder.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".part")
            tmp.write_bytes(body)
            tmp.replace(target)
        except Exception as e:  # noqa: BLE001
            errors.append(f"calendar link {i} could not be fetched: {type(e).__name__}: {e}")
    return errors


def import_calendar_ics(con, path: Path, ws: Path, settings: dict) -> dict:
    """One .ics file. A fetched link (feed-<n>.ics) is a complete view of its
    window, so events gone from it are marked removed (never deleted), with
    the same guard as complete JSON snapshots."""
    from . import ics

    cal = settings.get("calendar", {})
    nowu = dt.datetime.now(dt.timezone.utc)
    window = (nowu - dt.timedelta(days=int(cal.get("days_back", 30))), nowu + dt.timedelta(days=int(cal.get("days_ahead", 180))))
    zone = ics.get_zone(settings.get("timezone")) if settings.get("timezone") else None
    rel = path.relative_to(ws).as_posix()
    seen, starts = set(), []
    for ev in ics.events(path.read_text(encoding="utf-8", errors="replace"), window, zone):
        key = f"cal:{ev['uid']}:{ics.iso_utc(ev['occurrence'])}"
        seen.add(key)
        starts.append(ev["start"])
        upsert(con, kind="calendar", key=key, ts=ics.iso_utc(ev["start"]), end_ts=ics.iso_utc(ev["end"]), tz="UTC",
               contact=ev["organizer"] or None, subject=ev["summary"], body=ev["description"][:5000],
               location=ev["location"], source_path=rel, removed=1 if ev["cancelled"] else 0,
               removed_at=now().isoformat(timespec="seconds") if ev["cancelled"] else None)
    removed, held = 0, 0
    if path.name.startswith("feed-"):
        rows = con.execute("SELECT id, key, ts FROM items WHERE kind='calendar' AND removed=0 AND source_path=?", (rel,)).fetchall()
        # Only judge removals inside the span the link actually covers: Exchange limits how
        # far back and ahead a published calendar goes, and that limit is set by the tenant.
        if not starts:
            return {"events": 0, "removed": 0, "held": 0}
        lo = ics.iso_utc(max(window[0], min(starts)))
        hi = ics.iso_utc(min(window[1], max(starts)))
        inside = [r for r in rows if r["ts"] and lo <= r["ts"] <= hi]
        gone = [r["id"] for r in inside if r["key"] not in seen]
        if len(gone) > max(5, len(inside) // 4):
            held = len(gone)
        else:
            for rid in gone:
                con.execute("UPDATE items SET removed=1, removed_at=? WHERE id=?", (now().isoformat(timespec="seconds"), rid))
            removed = len(gone)
    return {"events": len(seen), "removed": removed, "held": held}


def update(full: bool = False) -> dict:
    ws = workspace()
    settings = load_settings()
    ctx = Ctx(settings)
    con = connect()
    if full:  # apply the current personal-line list to what is already stored (FG-7)
        for n in ctx.personal_numbers:
            con.execute("DELETE FROM items WHERE kind IN ('sms','call') AND contact LIKE ?", (f"%{n}%",))
        for c in ctx.personal_contacts:
            con.execute("DELETE FROM items WHERE kind IN ('sms','call') AND lower(contact) LIKE ?", (f"{c}%",))
        con.commit()
    counts = {"email": 0, "sms": 0, "call": 0, "calendar": 0, "transcript": 0, "skipped": 0, "waiting": 0,
              "errors": [], "warnings": []}
    raw = ws / "raw"
    # A configured folder that is missing is an error, never an empty scan:
    # on Chay's PC a moved folder went unnoticed for two weeks (FG-2).
    for sub in RAW_SUBS:
        if not (raw / sub).is_dir():
            counts["errors"].append(f"folder missing: raw/{sub} (was it moved or renamed? FG-2)")
    extra_email = [Path(p) for p in settings.get("email", {}).get("extra_folders", []) or []]
    for p in extra_email:
        if not p.is_dir():
            counts["errors"].append(f"email folder in settings is missing: {p} (FG-2)")
    fresh = now().timestamp() - SETTLE_SECONDS

    def files(folder: Path, exts: tuple[str, ...], settle: bool = False):
        if not folder.is_dir():
            return []
        out = []
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in exts or not (full or _changed(con, p)):
                continue
            if settle and p.stat().st_mtime > fresh:
                counts["waiting"] += 1  # still arriving; next run
                continue
            out.append(p)
        return out

    for folder in [raw / "email"] + [p for p in extra_email if p.is_dir()]:
        for p in files(folder, (".eml",)):
            try:
                counts["email"] += import_email(con, ctx, p, ws)
                _mark(con, p)
            except Exception as e:  # noqa: BLE001
                counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
        con.commit()
    from .phone import LayoutError

    for sub in ("texts", "calls"):
        for p in files(raw / sub, (".xml", ".csv"), settle=True):
            try:
                if p.suffix.lower() == ".xml":
                    counts["sms" if sub == "texts" else "call"] += import_phone_xml(con, ctx, p, ws)
                else:
                    counts["call" if sub == "calls" else "sms"] += import_phone_csv(con, ctx, p, ws, "call" if sub == "calls" else "sms")
                _mark(con, p)
            except PartialFile as e:
                counts["warnings"].append(f"{p.name}: {e}")
            except (LayoutError, ET.ParseError) as e:
                counts["errors"].append(f"{p.name}: {e}")
            except Exception as e:  # noqa: BLE001
                counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
            con.commit()
    if settings.get("calendar", {}).get("ics_urls"):
        counts["errors"] += fetch_calendar_links(settings, ws)
    cal_dir = raw / "calendar"
    feeds = sorted(cal_dir.glob("feed-*.ics")) if cal_dir.is_dir() else []
    for p in feeds + [f for f in files(cal_dir, (".json", ".ics")) if f not in feeds]:
        try:
            if p.suffix.lower() == ".ics":
                r = import_calendar_ics(con, p, ws, settings)
            else:
                r = import_calendar_snapshot(con, p, ws)
            counts["calendar"] += r["events"]
            if r.get("held"):
                counts["errors"].append(f"{p.name}: would remove {r['held']} events; held for review (possible paging problem)")
                try:
                    from .common import add_needs_you
                    what = f"Calendar {'link' if p.suffix.lower() == '.ics' else 'snapshot'} {p.name} looked incomplete"
                    add_needs_you(f"{what} ({r['held']} events would vanish). "
                                  "Check the calendar link or flow (guides/calendar-flow.md).", "Calendar", replace_prefix=what)
                except SystemExit:
                    pass
            _mark(con, p)
        except Exception as e:  # noqa: BLE001
            counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
        con.commit()
    if settings.get("features", {}).get("transcribe"):
        tdir = raw / "transcripts"
        tried = read_json(data_dir() / "transcribe-failed.json", {}) or {}
        for p in (sorted(tdir.rglob("*")) if tdir.exists() else []):
            if p.suffix.lower() in AUDIO and not p.with_suffix(".txt").exists():
                if tried.get(str(p), 0) >= 2:
                    continue  # failed twice: reported once, not retried (and timed out) on every run
                try:
                    transcribe_audio(p)
                except Exception as e:  # noqa: BLE001
                    tried[str(p)] = tried.get(str(p), 0) + 1
                    counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}"
                                            + ("; not retried again" if tried[str(p)] >= 2 else ""))
        write_json(data_dir() / "transcribe-failed.json", tried)
    for p in files(raw / "transcripts", (".txt", ".vtt", ".srt")):
        try:
            counts["transcript"] += import_transcript(con, p, ws)
            _mark(con, p)
        except Exception as e:  # noqa: BLE001
            counts["errors"].append(f"{p.name}: {type(e).__name__}: {e}")
    con.commit()
    counts["case_links"] = link_cases(con, ws)
    con.commit()
    counts["total_items"] = con.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    con.close()
    counts["errors"] = counts["errors"][:20]
    counts["warnings"] = counts["warnings"][:20]
    # errors are kept for the health report instead of failing the whole job
    write_json(data_dir() / "comms-last.json", {"at": now().isoformat(timespec="seconds"), "errors": counts["errors"],
                                                "warnings": counts["warnings"]})
    return counts


def main(argv=None) -> None:
    full = "--full" in (argv or [])
    print(json.dumps(run_job("comms", update, full=full), indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
