"""Daily import, reading copies, search, article index and key dates on the synthetic agreements."""
import datetime as dt
import json

from aitools import articles, importer, keydates, search
from aitools.common import data_dir, read_json

from tests.helpers import KitTestCase


class DocumentTests(KitTestCase):
    def test_import_makes_paged_reading_copies_and_queue(self):
        self.add_documents()
        r = importer.scan()
        self.assertEqual(r["added"], 2)
        self.assertEqual(r["errors"], 0)
        cat = importer.load_catalog()
        acme = next(v for v in cat["sources"].values() if "acme" in v["path"])
        self.assertEqual(acme["status"], "converted")
        self.assertEqual(acme["method"], "pypdf")
        self.assertEqual(acme["pages"], 4)
        text = (data_dir() / acme["text_path"]).read_text(encoding="utf-8")
        self.assertIn("<!-- page 3 -->", text)
        self.assertIn("ten (10) working days", text)
        self.assertEqual(len(read_json(data_dir() / "reading-queue.json")), 2)
        self.assertIn("| S0001 |", (self.ws / "wiki" / "sources.md").read_text(encoding="utf-8"))

    def test_duplicate_file_becomes_alias_and_rescan_is_quiet(self):
        self.add_documents()
        importer.scan()
        src = next((self.ws / "raw" / "documents" / "Acme Freight").glob("*.pdf"))
        (self.ws / "raw" / "documents" / "copy-of-acme.pdf").write_bytes(src.read_bytes())
        r = importer.scan()
        self.assertEqual((r["added"], r["aliased"]), (0, 1))
        self.assertEqual(importer.scan()["added"], 0)

    def test_mark_done_empties_queue(self):
        self.add_documents()
        importer.scan()
        importer.mark_done(["S0001"])
        self.assertEqual(read_json(data_dir() / "reading-queue.json"), ["S0002"])
        self.assertEqual(importer.load_catalog()["sources"]["S0001"]["status"], "read")

    def test_text_files_and_unsupported(self):
        self.add_documents(as_pdf=False)
        (self.ws / "raw" / "documents" / "scan.xyz").write_text("x")
        r = importer.scan()
        self.assertEqual((r["added"], r["unsupported"]), (2, 1))

    def test_search_finds_page_locator(self):
        self.add_documents()
        importer.scan()
        search.index()
        hits = search.search("grievance working days writing")
        self.assertTrue(hits)
        top = hits[0]
        self.assertIn("S0001", top["where"])
        self.assertEqual(top["locator"], "page 3")
        self.assertTrue(search.search("Start here", where="wiki"))

    def test_article_index_handles_arabic_and_roman(self):
        self.add_documents()
        importer.scan()
        r = articles.build()
        self.assertEqual(r["agreements"], 2)
        hits = articles.find("grievance")
        pages = {(h["source"], h["page"]) for h in hits}
        self.assertIn(("S0001", 3), pages)
        self.assertTrue(any(h["label"] == "Article IV" for h in hits))
        self.assertIn("Article 7", (self.ws / "wiki" / "article-index.md").read_text(encoding="utf-8"))

    def test_key_dates_check_quotes_and_ics(self):
        self.add_documents()
        importer.scan()
        soon = (dt.date.today() + dt.timedelta(days=5)).isoformat()
        entries = [
            {"id": "kd-1", "title": "Acme CBA expires", "date": "2028-06-30", "kind": "contract-expiration",
             "source": "S0001", "page": 4, "quote": "shall remain in full force and effect through June 30, 2028"},
            {"id": "kd-2", "title": "Rivera step 2 due", "date": soon, "kind": "grievance-deadline"},
            {"id": "kd-3", "title": "Wrong page", "date": "2027-01-01", "kind": "deadline",
             "source": "S0001", "page": 1, "quote": "within ten (10) working days"},
        ]
        (self.ws / "data" / "key-dates.json").write_text(json.dumps(entries), encoding="utf-8")
        chk = keydates.check()
        self.assertEqual(list(chk["problems"]), ["kd-3"])
        keydates.build()
        page = (self.ws / "wiki" / "key-dates.md").read_text(encoding="utf-8")
        self.assertIn("Source says", page)
        self.assertIn("Open question (no source quote yet)", page)
        ics = (self.ws / "exports" / "key-dates.ics").read_text(encoding="utf-8")
        self.assertEqual(ics.count("BEGIN:VEVENT"), 3)
        self.assertIn("DTSTART;VALUE=DATE:20280630", ics)
        up = keydates.upcoming(14)
        self.assertEqual([u["id"] for u in up], ["kd-2"])
        self.assertTrue(up[0]["status"].startswith("Open question"))
