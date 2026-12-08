"""0.2.0: lessons from Chay's PC (kit/LOCAL-LESSONS.md) as tests.

Phone backup layouts A/B/C and CSV, the emoji fix, dual-SIM personal line,
partial and unknown files, missing folders, the published calendar link
(.ics with recurrence, exceptions and Windows zone names), and the updater.
"""
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import zipfile

from aitools import comms, ics, update

from tests.helpers import FIXTURES, KitTestCase

LAYOUTS = FIXTURES / "phone-layouts"
OLD = 1_700_000_000  # an mtime well in the past, so files count as settled


def put(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    os.utime(dst, (OLD, OLD))
    return dst


class PhoneLayoutTests(KitTestCase):
    settings_extra = {"phone": {"type": "android", "personal_numbers": ["+1 555 999 0000"], "personal_contacts": [],
                                "personal_subscription_ids": ["2"]},
                      "features": {"discipline_screen": False}}

    def rows(self, kind=None):
        con = comms.connect()
        q = "SELECT * FROM items" + (" WHERE kind=?" if kind else "") + " ORDER BY ts"
        out = [dict(r) for r in con.execute(q, (kind,) if kind else ())]
        con.close()
        return out

    def test_all_layouts_emoji_and_dedupe(self):
        texts = self.ws / "raw" / "texts"
        for name in ("layout-a-sms-emoji.xml", "layout-b-sms-filtered.xml", "layout-c-sms-log.xml"):
            put(LAYOUTS / name, texts / name)
        put(LAYOUTS / "layout-c-call-log.xml", self.ws / "raw" / "calls" / "layout-c-call-log.xml")
        r = comms.update()
        self.assertEqual(r["errors"], [])
        sms = self.rows("sms")
        bodies = [x["body"] for x in sms]
        self.assertIn("Steward meeting moved to 4 \U0001F44D", bodies)          # surrogate pair joined
        self.assertEqual(bodies.count("Steward meeting moved to 4 \U0001F44D"), 1)  # same message in A and B: one row
        self.assertNotIn("Personal line text", bodies)                            # SIM slot 2 is personal (FG-7)
        self.assertIn("Not yet. Step 2 is due Friday.", bodies)                   # layout C
        c_rows = [x for x in sms if x["body"] == "Did the company answer?"]
        self.assertIn("Lee Park", c_rows[0]["contact"])                           # name borrowed from an earlier record
        calls = self.rows("call")
        self.assertEqual({c["direction"] for c in calls}, {"missed", "out"})
        self.assertTrue(any("312" in c["body"] for c in calls))

    def test_unknown_layout_is_an_error_not_a_skip(self):
        put(LAYOUTS / "unknown-layout.xml", self.ws / "raw" / "texts" / "unknown-layout.xml")
        r = comms.update()
        self.assertTrue(any("unknown phone backup layout" in e for e in r["errors"]))
        r2 = comms.update()  # not marked done: reported again until fixed
        self.assertTrue(any("unknown phone backup layout" in e for e in r2["errors"]))

    def test_partial_file_is_kept_and_retried(self):
        put(LAYOUTS / "truncated-count.xml", self.ws / "raw" / "texts" / "truncated-count.xml")
        r = comms.update()
        self.assertTrue(any("will retry" in w for w in r["warnings"]))
        self.assertEqual(len(self.rows("sms")), 1)
        r2 = comms.update()
        self.assertTrue(any("will retry" in w for w in r2["warnings"]))

    def test_fresh_file_waits_for_next_run(self):
        dst = self.ws / "raw" / "texts" / "layout-c-sms-log.xml"
        shutil.copy(LAYOUTS / "layout-c-sms-log.xml", dst)  # mtime = now: still arriving
        r = comms.update()
        self.assertEqual(r["waiting"], 1)
        self.assertEqual(self.rows("sms"), [])

    def test_missing_folder_is_reported(self):
        shutil.rmtree(self.ws / "raw" / "calls")
        r = comms.update()
        self.assertTrue(any("raw/calls" in e for e in r["errors"]))

    def test_csv_with_other_headers(self):
        p = self.ws / "raw" / "texts" / "iphone-export.csv"
        p.write_text("Date Sent,Phone Number,Contact Name,Type,Text\n"
                     "2026-12-03 09:00:00,(555) 010-0777,Alex Diaz,Received,Shift bid posted\n", encoding="utf-8")
        os.utime(p, (OLD, OLD))
        r = comms.update()
        self.assertEqual(r["errors"], [])
        self.assertEqual(self.rows("sms")[0]["body"], "Shift bid posted")


def ics_text(today: dt.date) -> str:
    """A small Outlook-style published calendar relative to today."""
    monday = today - dt.timedelta(days=today.weekday())
    start = monday - dt.timedelta(weeks=2)
    skip = monday + dt.timedelta(weeks=1)
    moved = monday + dt.timedelta(weeks=2)
    f = "%Y%m%d"
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:Microsoft Exchange Server 2010",
        "BEGIN:VTIMEZONE", "TZID:Pacific Standard Time", "END:VTIMEZONE",
        "BEGIN:VEVENT", "UID:weekly-steward-call", "SUMMARY:Weekly steward call",
        f"DTSTART;TZID=Pacific Standard Time:{start.strftime(f)}T090000",
        f"DTEND;TZID=Pacific Standard Time:{start.strftime(f)}T093000",
        "RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=8",
        f"EXDATE;TZID=Pacific Standard Time:{skip.strftime(f)}T090000",
        "END:VEVENT",
        "BEGIN:VEVENT", "UID:weekly-steward-call", "SUMMARY:Weekly steward call (moved)",
        f"RECURRENCE-ID;TZID=Pacific Standard Time:{moved.strftime(f)}T090000",
        f"DTSTART;TZID=Pacific Standard Time:{moved.strftime(f)}T140000",
        f"DTEND;TZID=Pacific Standard Time:{moved.strftime(f)}T143000",
        "END:VEVENT",
        "BEGIN:VEVENT", "UID:arbitration-1", "SUMMARY:Arbitration hearing\\, Acme",
        f"DTSTART;VALUE=DATE:{(today + dt.timedelta(days=20)).strftime(f)}",
        f"DTEND;VALUE=DATE:{(today + dt.timedelta(days=21)).strftime(f)}",
        "LOCATION:Union hall", "END:VEVENT",
        "END:VCALENDAR", ""])


class CalendarLinkTests(KitTestCase):
    def feed(self, text):
        p = self.ws / "raw" / "calendar" / "feed-1.ics"
        p.write_text(text, encoding="utf-8")
        return comms.update()

    def events(self):
        con = comms.connect()
        out = [dict(r) for r in con.execute("SELECT key, ts, subject, removed FROM items WHERE kind='calendar' ORDER BY ts")]
        con.close()
        return out

    def test_recurrence_exception_and_move(self):
        today = dt.date.today()
        r = self.feed(ics_text(today))
        self.assertEqual(r["errors"], [])
        evs = self.events()
        weekly = [e for e in evs if e["key"].startswith("cal:weekly-steward-call")]
        self.assertEqual(len(weekly), 7)  # 8 occurrences minus one EXDATE
        moved = [e for e in weekly if "moved" in e["subject"]]
        self.assertEqual(len(moved), 1)
        t = dt.datetime.fromisoformat(moved[0]["ts"])
        self.assertIn(t.hour, (21, 22))  # 2 p.m. Pacific in UTC (PST or PDT)
        self.assertTrue(any(e["subject"] == "Arbitration hearing, Acme" for e in evs))

    def test_event_gone_from_link_is_marked_removed(self):
        today = dt.date.today()
        self.feed(ics_text(today))
        text = ics_text(today)
        a = text.index("BEGIN:VEVENT\r\nUID:arbitration-1")
        b = text.index("END:VEVENT", a) + len("END:VEVENT\r\n")
        self.feed(text[:a] + text[b:])
        arb = [e for e in self.events() if e["key"].startswith("cal:arbitration-1")]
        self.assertEqual(arb[0]["removed"], 1)  # marked, never deleted

    def test_windows_zone_without_zone_database(self):
        z = ics.USZone(-8, True, "America/Los_Angeles")
        summer = dt.datetime(2026, 7, 1, 9, 0, tzinfo=z).astimezone(dt.timezone.utc)
        winter = dt.datetime(2026, 1, 5, 9, 0, tzinfo=z).astimezone(dt.timezone.utc)
        self.assertEqual((summer.hour, winter.hour), (16, 17))


CI = {"login": "github-actions[bot]"}
LONG_AGO = "2026-01-01T00:00:00Z"


def fake_release(version: str, good_hash: bool = True, uploader=CI, published=LONG_AGO, sign_with: bytes | None = None,
                 zip_version: str | None = None, extra: list | None = None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("app/kit.json", json.dumps({"version": zip_version or version}))
        z.writestr("app/setup.py", "print('stub')\n")
    data = buf.getvalue()
    digest = hashlib.sha256(data).hexdigest() if good_hash else "0" * 64
    assets = [{"name": f"ba-ai-kit-{version}.zip", "browser_download_url": "https://example.invalid/zip", "uploader": uploader},
              {"name": f"ba-ai-kit-{version}.zip.sha256", "browser_download_url": "https://example.invalid/sha", "uploader": uploader}]
    sig = b""
    if sign_with is not None:
        from aitools import ed25519
        sig = ed25519.sign(sign_with, ed25519.signed_message(version, hashlib.sha256(data).hexdigest())).hex().encode()
        assets.append({"name": f"ba-ai-kit-{version}.zip.sig", "browser_download_url": "https://example.invalid/sig",
                       "uploader": uploader})
    releases = [{"tag_name": f"kit-v{version}", "draft": False, "prerelease": False, "published_at": published,
                 "assets": assets},
                {"tag_name": "kit-v9.9.9", "draft": True, "prerelease": False, "assets": []}] + (extra or [])

    def fetch(url, timeout=60):
        if "api.github.com" in url:
            return json.dumps(releases).encode()
        if url.endswith("/sig"):
            return sig
        return data if url.endswith("/zip") else f"{digest}  ba-ai-kit-{version}.zip\n".encode()

    return fetch


class UpdateTests(KitTestCase):
    def test_version_compare(self):
        self.assertGreater(update.vtuple("0.10.0"), update.vtuple("0.9.9"))
        self.assertEqual(update.vtuple("0.2.0+abc"), (0, 2, 0))

    def test_check_finds_newer_release(self):
        r = update.check(fake_release("99.0.0"))
        self.assertEqual(r["result"], "available")
        self.assertEqual(r["latest"], "99.0.0")
        self.assertEqual(update.check(fake_release("0.0.0"))["result"], "up-to-date")  # source checkout reports 0.0.0

    def test_download_checks_hash(self):
        rel = update.check(fake_release("99.0.0"))["release"]
        z = update.download(rel, fake_release("99.0.0"))
        self.assertTrue(z.exists())
        rel = update.check(fake_release("99.0.0", good_hash=False))["release"]
        with self.assertRaises(RuntimeError):
            update.download(rel, fake_release("99.0.0", good_hash=False))

    def test_notify_mode_asks_the_user(self):
        s = json.loads((self.root / "config" / "settings.json").read_text())
        s["updates"] = {"mode": "notify"}
        (self.root / "config" / "settings.json").write_text(json.dumps(s))
        r = update.run(fake_release("99.0.0"))
        self.assertEqual(r["result"], "notified")
        self.assertIn("99.0.0", (self.ws / "NEEDS-YOU.md").read_text(encoding="utf-8"))

    def test_offline_check_is_not_fatal(self):
        def offline(url, timeout=60):
            raise OSError("no network")
        self.assertEqual(update.check(offline)["result"], "check-failed")
