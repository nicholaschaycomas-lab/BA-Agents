"""Communications index: email, texts, calls, transcripts, personal-line exclusion, case links, calendar rules."""
import json
import shutil

from aitools import comms

from tests.helpers import FIXTURES, KitTestCase


class CommsTests(KitTestCase):
    def counts(self):
        con = comms.connect()
        out = {r["kind"]: r["n"] for r in con.execute("SELECT kind, COUNT(*) n FROM items GROUP BY kind")}
        con.close()
        return out

    def test_email_texts_calls_transcripts(self):
        self.add_comms()
        r = comms.update()
        self.assertEqual(r["errors"], [])
        c = self.counts()
        self.assertEqual(c["email"], 2)
        self.assertEqual(c["sms"], 3)          # 2 work texts + 1 MMS; the personal text is excluded
        self.assertEqual(c["call"], 2)         # 1 XML work call + 1 CSV call; the personal call is excluded
        self.assertEqual(c["transcript"], 1)
        con = comms.connect()
        self.assertEqual(con.execute("SELECT COUNT(*) FROM items WHERE contact LIKE '%9990000%'").fetchone()[0], 0)
        sent = con.execute("SELECT direction, body FROM items WHERE kind='email' AND direction='out'").fetchone()
        self.assertIn("requests all records", sent["body"])
        self.assertNotIn("<p>", sent["body"])
        flagged = con.execute("SELECT COUNT(*) FROM items WHERE lead_flags IS NOT NULL").fetchone()[0]
        self.assertGreaterEqual(flagged, 2)
        tr = con.execute("SELECT body FROM items WHERE kind='transcript'").fetchone()["body"]
        self.assertNotIn("-->", tr)
        con.close()

    def test_rerun_is_idempotent(self):
        self.add_comms()
        comms.update()
        before = self.counts()
        comms.update(full=True)
        self.assertEqual(self.counts(), before)

    def test_full_rerun_purges_newly_personal_number(self):
        self.add_comms()
        comms.update()
        s = json.loads((self.root / "config" / "settings.json").read_text())
        s["phone"]["personal_numbers"].append("555-010-0222")
        (self.root / "config" / "settings.json").write_text(json.dumps(s))
        comms.update(full=True)
        self.assertEqual(self.counts()["sms"], 2)

    def test_case_links(self):
        self.add_comms()
        (self.ws / "wiki" / "cases" / "rivera-acme-warning.md").write_text(
            '---\ntitle: "Case: Rivera v. Acme"\nmatch: ["Jordan Rivera", "G-2026-014"]\ncase_status: open\n---\n', encoding="utf-8")
        r = comms.update()
        self.assertGreaterEqual(r["case_links"], 4)

    def calendar(self, *names):
        d = self.ws / "raw" / "calendar"
        d.mkdir(parents=True, exist_ok=True)
        for n in names:
            shutil.copy2(FIXTURES / "calendar" / n, d / n)
        return comms.update()

    def active_cal(self):
        con = comms.connect()
        rows = con.execute("SELECT key, removed FROM items WHERE kind='calendar' ORDER BY key").fetchall()
        con.close()
        return {r["key"]: r["removed"] for r in rows}

    def test_calendar_complete_snapshots_mark_removed_never_delete(self):
        self.calendar("calendar-2026-12-01_050000.json")
        first = self.active_cal()
        self.assertEqual(len(first), 6)
        self.assertEqual(sum(first.values()), 0)
        self.assertIn("cal:uid-weekly:2026-12-08T15:00:00+00:00", first)  # one key per occurrence, stored in UTC
        self.calendar("calendar-2026-12-02_050000.json")
        after = self.active_cal()
        self.assertEqual(len(after), 7)                    # moved meeting = new key; nothing deleted
        self.assertEqual(after["cal:uid-board:2026-12-04T16:00:00+00:00"], 1)
        self.assertEqual(after["cal:uid-step1:2026-12-03T17:00:00+00:00"], 1)
        self.assertEqual(after["cal:uid-step1:2026-12-03T18:00:00+00:00"], 0)

    def test_calendar_partial_snapshot_removes_nothing(self):
        self.calendar("calendar-2026-12-01_050000.json")
        snap = json.loads((FIXTURES / "calendar" / "calendar-2026-12-02_050000.json").read_text())
        for variant in ({"complete": False}, {"event_count": 99}):
            p = self.ws / "raw" / "calendar" / f"calendar-partial-{len(variant)}-{list(variant)[0]}.json"
            p.write_text(json.dumps({**snap, **variant}))
            comms.update()
            self.assertEqual(sum(self.active_cal().values()), 0, variant)

    def test_calendar_mass_removal_is_held(self):
        self.calendar("calendar-2026-12-01_050000.json")
        snap = json.loads((FIXTURES / "calendar" / "calendar-2026-12-01_050000.json").read_text())
        p = self.ws / "raw" / "calendar" / "calendar-z-empty.json"
        p.write_text(json.dumps({**snap, "events": [], "event_count": 0}))
        r = comms.update()
        self.assertEqual(sum(self.active_cal().values()), 0)
        self.assertTrue(any("held for review" in e for e in r["errors"]))
        self.assertIn("Calendar snapshot", (self.ws / "NEEDS-YOU.md").read_text(encoding="utf-8"))
