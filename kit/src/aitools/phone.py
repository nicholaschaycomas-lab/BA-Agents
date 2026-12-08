"""Read phone backups (texts and calls) in every layout seen so far.

Backup apps change their files without warning (Field Guide FG-3). On
Chay's PC the layout changed three times in five weeks (October-November
2026), and each change stopped the import until the reader was fixed. So
this reader accepts all of them and refuses anything else loudly:

  A. SMS Backup & Restore (Android): <smses>/<sms>/<mms>, <calls>/<call>,
     dates in epoch milliseconds, fields as attributes.
  B. Filtered exports: the same element names, dates as local ISO text, and
     `direction`, `name`/`contact`, `duration_seconds` attributes.
  C. Log exports: <sms-log>/<message> and <call-log>/<call>, fields as child
     elements, the other party as <counterpart>.
  D. CSV (iPhone export tools and others): header names are detected.

Also from Chay's repairs:
  * SMS Backup & Restore writes emoji as two XML character references
    (&#55357;&#56832;) that XML parsers reject; they are joined on the fly.
  * A file whose root `count` doesn't match what it holds is partial (the
    app was still writing it, or OneDrive hadn't finished): it is retried.
  * A file changed in the last two minutes is left for the next run.
  * Dual-SIM phones: the SIM slot (`sub_id` / `subscription_id`) marks the
    personal line, so its texts are never stored (FG-7).
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path

CALL_TYPES = {"1": "in", "2": "out", "3": "missed", "4": "voicemail", "5": "rejected", "6": "blocked", "7": "in", "10": "in"}
SMS_BOX = {"1": "in", "2": "out", "3": "out", "4": "out", "5": "out", "6": "out"}
WORDS = {"incoming": "in", "inbound": "in", "received": "in", "in": "in", "outgoing": "out", "outbound": "out",
         "sent": "out", "out": "out", "missed": "missed", "voicemail": "voicemail", "rejected": "rejected",
         "blocked": "blocked"}
ROOTS = {"smses", "calls", "sms-log", "call-log"}
ITEMS = {"sms", "mms", "call", "message"}


class LayoutError(ValueError):
    """The file is not a phone backup layout this kit knows."""


def digits(num: str | None) -> str:
    return re.sub(r"\D", "", num or "")[-10:]


# ---------------------------------------------------------------- emoji fix
_PAIR = re.compile(rb"&#(\d{5});&#(\d{5});")
_LONE = re.compile(rb"&#(5[5-7]\d{3});")


def _fix_refs(chunk: bytes) -> bytes:
    def join(m):
        hi, lo = int(m.group(1)), int(m.group(2))
        if 0xD800 <= hi <= 0xDBFF and 0xDC00 <= lo <= 0xDFFF:
            return b"&#%d;" % (0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00))
        return m.group(0)

    chunk = _PAIR.sub(join, chunk)
    return _LONE.sub(lambda m: b"&#65533;" if 0xD800 <= int(m.group(1)) <= 0xDFFF else m.group(0), chunk)


class SurrogateFixReader(io.RawIOBase):
    """Streams a file, joining surrogate-pair character references."""

    def __init__(self, raw):
        self.raw, self.pending, self.eof = raw, b"", False

    def readable(self):
        return True

    def readinto(self, b):
        while len(self.pending) < len(b) and not self.eof:
            data = self.raw.read(1 << 20)
            if not data:
                self.eof = True
            self.pending += data
        if self.eof:
            ready, self.pending = _fix_refs(self.pending), b""
        else:
            cut = self.pending.rfind(b"&", max(0, len(self.pending) - 24))  # never split a reference
            if cut <= 0:
                cut = len(self.pending)
            ready, self.pending = _fix_refs(self.pending[:cut]), self.pending[cut:]
        n = min(len(b), len(ready))
        b[:n] = ready[:n]
        self.pending = ready[n:] + self.pending
        return n


# ---------------------------------------------------------------- times
def when(value: str | None) -> dt.datetime | None:
    """Epoch ms/s, ISO text or common US formats. Naive = the PC's local time."""
    v = (value or "").strip()
    if not v:
        return None
    if v.lstrip("-").isdigit():
        n = int(v)
        return dt.datetime.fromtimestamp(n / 1000 if n > 10**11 else n, dt.timezone.utc)
    t = None
    try:
        t = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        for fmt in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p", "%m/%d/%Y %H:%M", "%Y-%m-%d %H:%M:%S",
                    "%Y-%m-%d %H:%M", "%b %d, %Y %I:%M:%S %p", "%d %b %Y %H:%M:%S"):
            try:
                t = dt.datetime.strptime(v, fmt)
                break
            except ValueError:
                continue
    if t is None:
        return None
    return t if t.tzinfo else t.astimezone()


# ---------------------------------------------------------------- records
def _name(v: str | None) -> str:
    return "" if (v or "").strip() in ("", "(Unknown)", "null") else v.strip()


def record(el) -> dict | None:
    """One phone record as a plain dict: kind, time, direction, number,
    name, body, duration, sub (SIM slot), numbers (all endpoints)."""
    tag, a = el.tag, dict(el.attrib)
    if tag == "message" or (tag in ("sms", "call") and not a and len(el)):  # layout C
        a = {c.tag: (c.text or "") for c in el}
        kind = "call" if tag == "call" else "sms"
        number = a.get("counterpart") or a.get("number") or a.get("address") or ""
        return {"kind": kind, "time": when(a.get("date") or a.get("timestamp") or a.get("time")),
                "direction": WORDS.get((a.get("direction") or a.get("type") or "").lower(), "unknown"),
                "number": number, "name": _name(a.get("contact") or a.get("name")),
                "body": a.get("body") or a.get("text") or "",
                "duration": a.get("duration_seconds") or a.get("duration") or "",
                "sub": a.get("sub_id") or a.get("subscription_id"), "numbers": [number]}
    if tag == "call":
        number = a.get("number", "")
        t = a.get("type", "")
        return {"kind": "call", "time": when(a.get("date")),
                "direction": CALL_TYPES.get(t) or WORDS.get((a.get("direction") or "").lower(), "unknown"),
                "number": number, "name": _name(a.get("contact_name") or a.get("name") or a.get("contact")),
                "body": "", "duration": a.get("duration_seconds") or a.get("duration") or "",
                "sub": a.get("subscription_id") or a.get("sub_id"), "numbers": [number]}
    if tag == "sms":
        number = a.get("address", "")
        return {"kind": "sms", "time": when(a.get("date")),
                "direction": SMS_BOX.get(a.get("type", "")) or WORDS.get((a.get("direction") or "").lower(), "unknown"),
                "number": number, "name": _name(a.get("contact_name") or a.get("name") or a.get("contact")),
                "body": a.get("body", ""), "duration": "", "sub": a.get("sub_id") or a.get("subscription_id"),
                "numbers": [number]}
    if tag == "mms":
        texts = [p.get("text") for p in el.iter("part") if p.get("ct") == "text/plain" and p.get("text") not in (None, "null")]
        media = [p.get("ct") for p in el.iter("part") if p.get("ct") not in ("text/plain", "application/smil", None)]
        addrs = [x.get("address", "") for x in el.iter("addr") if x.get("address") not in (None, "", "insert-address-token")]
        number = a.get("address") or "; ".join(sorted(set(addrs)))
        body = "\n".join(texts) + (f"\n[{len(media)} attachment(s): {', '.join(sorted(set(media)))}]" if media else "")
        return {"kind": "mms", "time": when(a.get("date")), "direction": SMS_BOX.get(a.get("msg_box", ""), "unknown"),
                "number": number, "name": _name(a.get("contact_name")), "body": body.strip(), "duration": "",
                "sub": a.get("sub_id") or a.get("subscription_id"), "numbers": [number] + addrs}
    return None


def read_xml(path: Path, stats: dict):
    """Yield phone records from one XML backup. Fills stats["expected"] (the
    file's own count, if any) and stats["seen"]; raises LayoutError for an
    unknown layout."""
    expected, seen, depth, root = None, 0, 0, None
    with open(path, "rb") as raw:
        stream = io.BufferedReader(SurrogateFixReader(raw), buffer_size=1 << 20)
        for event, el in ET.iterparse(stream, events=("start", "end")):
            if event == "start":
                depth += 1
                if root is None:
                    root = el.tag
                    if root not in ROOTS:
                        raise LayoutError(f"unknown phone backup layout <{root}> (Field Guide FG-3): "
                                          "the backup app may have changed its format")
                    c = el.get("count", "")
                    expected = int(c) if c.isdigit() else None
                continue
            depth -= 1
            if depth == 1 and el.tag in ITEMS:
                seen += 1
                rec = record(el)
                el.clear()
                stats.update(expected=expected, seen=seen)
                if rec and rec["time"] is not None:
                    yield rec
    stats.update(expected=expected, seen=seen)


CSV_COLS = {
    "date": ("date", "time", "timestamp", "date/time", "datetime", "sent", "received", "date sent"),
    "number": ("number", "phone", "address", "phone number", "from/to", "counterpart", "contact number"),
    "name": ("name", "contact", "contact name", "sender name"),
    "body": ("body", "text", "message", "content"),
    "direction": ("direction", "type", "status"),
    "duration": ("duration", "duration_seconds", "duration (sec)", "seconds"),
}


def _csv_encoding(path: Path) -> str:
    """UTF-8 (with or without a byte-order mark), else the Windows code page Excel uses when it saves a CSV."""
    with open(path, "rb") as f:
        head = f.read()
    try:
        head.decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"


def read_csv(path: Path, kind: str):
    with open(path, newline="", encoding=_csv_encoding(path), errors="replace") as f:
        reader = csv.DictReader(f)
        heads = {(h or "").strip().lower(): h for h in (reader.fieldnames or [])}
        col = {}
        for field, names in CSV_COLS.items():
            for n in names:
                if n in heads:
                    col[field] = heads[n]
                    break
        if "date" not in col or "number" not in col:
            raise LayoutError("CSV needs a date column and a number (or phone) column")
        for row in reader:
            def g(field):
                return (row.get(col[field]) or "").strip() if field in col else ""

            t = when(g("date"))
            if t is None:
                continue
            number = g("number")
            yield {"kind": kind, "time": t, "direction": WORDS.get(g("direction").lower(), g("direction").lower() or "unknown"),
                   "number": number, "name": _name(g("name")), "body": g("body"), "duration": g("duration"),
                   "sub": None, "numbers": [number]}
