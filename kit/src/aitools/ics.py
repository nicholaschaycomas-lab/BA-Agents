"""Calendar files in iCalendar (.ics) form: a published Outlook calendar link,
or any .ics file dropped into raw/calendar.

Why: publishing an Outlook calendar gives a private .ics link that the kit
fetches on schedule. No Power Automate flow, no premium connector, nothing
to break when the flow's paging changes. Chay's own PC uses this route
(work-calendar .ics). The Power Automate snapshot (guides/calendar-flow.md)
stays as the fallback for tenants that block publishing.

Standard library only. Handles line folding, TZID (IANA or Windows names,
with a fallback to the PC's own zone because Windows Python has no zone
database unless `tzdata` is installed), all-day events, EXDATE, moved
occurrences (RECURRENCE-ID) and the RRULEs Outlook writes.
"""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone, tzinfo

WINDOWS_TO_IANA = {
    "pacific standard time": "America/Los_Angeles", "mountain standard time": "America/Denver",
    "us mountain standard time": "America/Phoenix", "central standard time": "America/Chicago",
    "eastern standard time": "America/New_York", "us eastern standard time": "America/Indianapolis",
    "alaskan standard time": "America/Anchorage", "hawaiian standard time": "Pacific/Honolulu",
    "atlantic standard time": "America/Halifax", "utc": "UTC", "gmt standard time": "Europe/London",
}

# Standard-time offsets, used only when no zone database is available.
US_STANDARD = {"America/Los_Angeles": (-8, True), "America/Denver": (-7, True), "America/Phoenix": (-7, False),
               "America/Chicago": (-6, True), "America/New_York": (-5, True), "America/Indianapolis": (-5, True),
               "America/Anchorage": (-9, True), "Pacific/Honolulu": (-10, False)}


class USZone(tzinfo):
    """US time zone with the post-2007 daylight saving rule (second Sunday of
    March to first Sunday of November, 2 a.m.). Used on Windows PCs without
    the tzdata package, where zoneinfo knows no zones."""

    def __init__(self, std_hours: int, observes_dst: bool, name: str = ""):
        self.std = timedelta(hours=std_hours)
        self.observes = observes_dst
        self.name = name

    def _in_dst(self, d: datetime) -> bool:
        if not self.observes or d is None:
            return False
        y = d.year
        mar = datetime(y, 3, 8)
        start = mar + timedelta(days=(6 - mar.weekday()) % 7, hours=2)
        nov = datetime(y, 11, 1)
        end = nov + timedelta(days=(6 - nov.weekday()) % 7, hours=2)
        return start <= d.replace(tzinfo=None) < end

    def utcoffset(self, d):
        return self.std + self.dst(d)

    def dst(self, d):
        return timedelta(hours=1) if self._in_dst(d) else timedelta(0)

    def tzname(self, d):
        return self.name


def get_zone(name):
    """tzinfo for an IANA or Windows zone name; None if unknown."""
    if not name:
        return None
    if name.strip().upper() in ("UTC", "Z", "GMT"):
        return timezone.utc
    cleaned = name.strip().strip('"')
    candidates = [c for c in (cleaned, WINDOWS_TO_IANA.get(cleaned.lower())) if c]
    try:
        from zoneinfo import ZoneInfo

        for c in candidates:
            try:
                return ZoneInfo(c)
            except Exception:  # noqa: BLE001 - unknown name, or no zone database on this PC
                continue
    except ImportError:
        pass
    for c in candidates:
        if c in US_STANDARD:
            return USZone(*US_STANDARD[c], name=c)
    return None


def to_utc(dt, zone=None):
    """Naive times are read in `zone`, or in the PC's own local time."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=zone) if zone is not None else dt.astimezone()
    return dt.astimezone(timezone.utc)


def iso_utc(dt):
    return dt.astimezone(timezone.utc).isoformat()


# ---------------------------------------------------------------- ICS parse


def unfold(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def unescape(value: str) -> str:
    return (value.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
            .replace("\\;", ";").replace("\\\\", "\\"))


def parse_prop(line: str):
    # NAME;PARAM=V;PARAM="x:y":VALUE  (colon inside quotes is not the split)
    in_q = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_q = not in_q
        elif ch == ":" and not in_q:
            head, value = line[:i], line[i + 1:]
            break
    else:
        return None, {}, ""
    parts = head.split(";")
    params = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.upper()] = v.strip('"')
    return parts[0].upper(), params, value


def parse_dt(value: str, params: dict, default_zone):
    """Returns (datetime_utc, all_day)."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        d = datetime.strptime(value[:8], "%Y%m%d").date()
        return to_utc(datetime.combine(d, time(0, 0)), default_zone), True
    utc = value.endswith("Z")
    dt = datetime.strptime(value.rstrip("Z")[:15], "%Y%m%dT%H%M%S")
    if utc:
        return dt.replace(tzinfo=timezone.utc), False
    zone = get_zone(params.get("TZID")) or default_zone
    return to_utc(dt, zone), False


def parse_ics(text: str, default_zone) -> list[dict]:
    events, cur, stack = [], None, []
    for line in unfold(text):
        if not line:
            continue
        name, params, value = parse_prop(line)
        if name == "BEGIN":
            stack.append(value.upper())
            if value.upper() == "VEVENT":
                cur = {"exdates": [], "props": {}}
            continue
        if name == "END":
            if stack:
                stack.pop()
            if value.upper() == "VEVENT" and cur is not None:
                events.append(cur)
                cur = None
            continue
        if cur is None or (stack and stack[-1] != "VEVENT"):
            continue
        if name in ("DTSTART", "DTEND", "RECURRENCE-ID"):
            try:
                cur[name], cur[name + "_allday"] = parse_dt(value, params, default_zone)
                if name == "DTSTART":
                    cur["tzid"] = params.get("TZID", "UTC" if value.endswith("Z") else "")
            except ValueError:
                pass
        elif name == "EXDATE":
            for v in value.split(","):
                try:
                    cur["exdates"].append(parse_dt(v, params, default_zone)[0])
                except ValueError:
                    pass
        elif name == "DURATION":
            cur["DURATION"] = value
        elif name in ("UID", "SUMMARY", "LOCATION", "DESCRIPTION", "RRULE", "STATUS", "ORGANIZER", "TRANSP"):
            cur[name] = unescape(value)
    return events


def parse_duration(text: str) -> timedelta:
    m = re.fullmatch(r"([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", text or "")
    if not m:
        return timedelta(0)
    sign = -1 if m.group(1) == "-" else 1
    w, d, h, mi, s = (int(x or 0) for x in m.groups()[1:])
    return sign * timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def expand(ev: dict, start_win: datetime, end_win: datetime, zone) -> list[datetime]:
    """Occurrence starts (UTC) inside the window. Handles the RRULEs Outlook
    writes: DAILY/WEEKLY/MONTHLY/YEARLY with INTERVAL, COUNT, UNTIL, BYDAY,
    BYMONTHDAY. Recurrence is computed in local wall-clock time so a weekly
    9 a.m. meeting stays at 9 a.m. across daylight saving changes."""
    start = ev.get("DTSTART")
    if start is None:
        return []
    rule = ev.get("RRULE")
    if not rule:
        return [start] if start_win <= start <= end_win or (start <= end_win and ev.get("DTEND", start) >= start_win) else []
    parts = dict(p.split("=", 1) for p in rule.split(";") if "=" in p)
    freq = parts.get("FREQ", "")
    interval = max(1, int(parts.get("INTERVAL", "1") or 1))
    count = int(parts["COUNT"]) if parts.get("COUNT", "").isdigit() else None
    until = None
    if parts.get("UNTIL"):
        try:
            until = parse_dt(parts["UNTIL"], {}, zone)[0]
        except ValueError:
            until = None
    tz = get_zone(ev.get("tzid")) or zone
    local_start = start.astimezone(tz) if tz else start
    wall = local_start.replace(tzinfo=None)
    byday = [DAYS[d[-2:]] for d in parts.get("BYDAY", "").split(",") if d[-2:] in DAYS]
    bymonthday = [int(x) for x in parts.get("BYMONTHDAY", "").split(",") if x.lstrip("-").isdigit()]
    exdates = set(ev.get("exdates", []))
    out: list[datetime] = []
    n = 0
    hard_stop = end_win + timedelta(days=1)

    def emit(local_wall: datetime) -> bool:
        nonlocal n
        occ = to_utc(local_wall, tz) if tz else local_wall.replace(tzinfo=timezone.utc)
        if occ < start:
            return True
        if until and occ > until:
            return False
        n += 1
        if count is not None and n > count:
            return False
        if occ not in exdates and start_win <= occ <= end_win:
            out.append(occ)
        return occ <= hard_stop

    if freq == "DAILY":
        cur = wall
        while emit(cur):
            cur += timedelta(days=interval)
    elif freq == "WEEKLY":
        days = sorted(byday or [wall.weekday()])
        week0 = wall - timedelta(days=wall.weekday())
        k = 0
        go = True
        while go:
            base = week0 + timedelta(weeks=k * interval)
            for d in days:
                if not emit(base + timedelta(days=d)):
                    go = False
                    break
            k += 1
    elif freq == "MONTHLY":
        k = 0
        go = True
        while go:
            y, m = divmod(wall.month - 1 + k * interval, 12)
            y += wall.year
            m += 1
            candidates = []
            if byday and parts.get("BYDAY"):
                for spec in parts["BYDAY"].split(","):
                    num = spec[:-2]
                    wd = DAYS.get(spec[-2:])
                    if wd is None:
                        continue
                    days_in = [date(y, m, dd) for dd in range(1, 32) if _valid(y, m, dd) and date(y, m, dd).weekday() == wd]
                    pos = int(num or parts.get("BYSETPOS", "0") or 0)
                    if pos and days_in:
                        idx = pos - 1 if pos > 0 else pos
                        if -len(days_in) <= idx < len(days_in):
                            candidates.append(days_in[idx])
                    else:
                        candidates.extend(days_in)
            else:
                for dd in bymonthday or [wall.day]:
                    if dd < 0:
                        last = max(x for x in range(28, 32) if _valid(y, m, x))
                        dd = last + 1 + dd
                    if _valid(y, m, dd):
                        candidates.append(date(y, m, dd))
            for c in sorted(candidates):
                if not emit(datetime.combine(c, wall.time())):
                    go = False
                    break
            k += 1
            if k > 1200:
                break
    elif freq == "YEARLY":
        k = 0
        while True:
            y = wall.year + k * interval
            if _valid(y, wall.month, wall.day) and not emit(wall.replace(year=y)):
                break
            k += 1
            if k > 200:
                break
    else:
        return [start] if start_win <= start <= end_win else []
    return out


def _valid(y, m, d) -> bool:
    try:
        date(y, m, d)
        return True
    except ValueError:
        return False




def events(text: str, window: tuple[datetime, datetime], zone) -> list[dict]:
    """One dict per occurrence inside the window: uid, start, end (UTC
    datetimes), summary, location, description, organizer, cancelled, all_day."""
    evs = parse_ics(text, zone)
    overrides = {(e["UID"], e["RECURRENCE-ID"]): e for e in evs if e.get("RECURRENCE-ID") is not None and e.get("UID")}
    out = []
    for ev in evs:
        if ev.get("RECURRENCE-ID") is not None or not ev.get("UID") or ev.get("DTSTART") is None:
            continue
        dur = (ev["DTEND"] - ev["DTSTART"]) if ev.get("DTEND") else parse_duration(ev.get("DURATION", ""))
        for occ in expand(ev, window[0], window[1], zone):
            src = overrides.pop((ev["UID"], occ), None)
            if src is not None:
                start = src.get("DTSTART", occ)
                end = src.get("DTEND") or start + dur
                out.append(_occurrence(ev["UID"], occ, start, end, src))
            else:
                out.append(_occurrence(ev["UID"], occ, occ, occ + dur, ev))
    for (uid, rid), ev in overrides.items():  # moved occurrences whose original date was outside the window
        start = ev.get("DTSTART", rid)
        if window[0] <= start <= window[1]:
            out.append(_occurrence(uid, rid, start, ev.get("DTEND") or start, ev))
    return out


def _occurrence(uid, occ, start, end, ev) -> dict:
    return {
        "uid": uid, "occurrence": occ, "start": start, "end": end,
        "summary": ev.get("SUMMARY", ""), "location": ev.get("LOCATION", ""),
        "description": ev.get("DESCRIPTION", ""),
        "organizer": re.sub(r"(?i)^mailto:", "", ev.get("ORGANIZER", "")),
        "cancelled": ev.get("STATUS", "").upper() == "CANCELLED",
        "all_day": bool(ev.get("DTSTART_allday")),
    }
