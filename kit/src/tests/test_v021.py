"""0.2.1: the fixes from the 0.2.0 audit, as tests.

Update, rollback and the launcher's self-heal; uninstall keeping the user's
own files; hand-edited JSON with a byte-order mark or a bad entry; the job
lock; the texts/calls migration; personal calls; duplicates; Word tables;
Excel CSVs; changed documents; release checks and signatures; model pins;
calendar days in local time; moving the workspace; two PCs on one workspace.
"""
import datetime as dt
import importlib.util
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from aitools import comms, common, ed25519, health, importer, jobs, keydates, todo, update

from tests.helpers import APP, KitTestCase
from tests.test_setup_and_rules import load_setup
from tests.test_v020 import fake_release

BOM = "\ufeff"


def fake_app(folder: Path, version: str) -> Path:
    (folder / "aitools").mkdir(parents=True)
    (folder / "setup.py").write_text("# old kit\n", encoding="utf-8")
    (folder / "kit.json").write_text(json.dumps({"version": version}), encoding="utf-8")
    (folder / "aitools" / "jobs.py").write_text("# old\n", encoding="utf-8")
    return folder


class Args:
    no_tasks = True
    remove_data = False
    purge = False
    take_over_workspace = False


class UpdateAndRollbackTests(KitTestCase):
    def setUp(self):
        super().setUp()
        self.setup = load_setup()
        self.live = fake_app(self.root / "app", "0.0.1")
        self.cwd = os.getcwd()
        (self.root / "data").mkdir(exist_ok=True)
        con = sqlite3.connect(str(self.root / "data" / "comms.db"))
        con.execute("CREATE TABLE t(x)")
        con.execute("INSERT INTO t VALUES (1)")
        con.commit()
        con.close()
        os.environ["AITOOLS_UPDATE_LOCK_WAIT"] = "1"

    def tearDown(self):
        os.chdir(self.cwd)
        for k in ("AITOOLS_TEST_REPAIR_EXIT", "AITOOLS_UPDATE_LOCK_WAIT", common.LOCK_ENV):
            os.environ.pop(k, None)
        super().tearDown()

    def version(self, folder: Path) -> str:
        return json.loads((folder / "kit.json").read_text(encoding="utf-8"))["version"]

    def test_successful_update_keeps_previous_version_and_databases(self):
        os.environ["AITOOLS_TEST_REPAIR_EXIT"] = "0"
        self.setup.cmd_update(Args())
        self.assertTrue((self.live / "aitools" / "update.py").exists())          # the new kit is live
        self.assertEqual(self.version(self.root / "rollback" / "app"), "0.0.1")  # the old one is kept
        self.assertTrue((self.root / "rollback" / "data" / "comms.db").exists())  # databases copied first
        self.assertTrue((self.root / "rollback" / "config" / "settings.json").exists())
        self.assertFalse((self.root / "data" / "update-state.json").exists())
        self.assertFalse((self.root / "app.new").exists())

    def test_app_in_use_changes_nothing(self):
        os.environ["AITOOLS_TEST_REPAIR_EXIT"] = "0"
        real = os.rename

        def locked(src, dst):
            if Path(src) == self.live:
                raise PermissionError(32, "in use")  # what Windows says when a process stands in app\
            return real(src, dst)

        with mock.patch("os.rename", side_effect=locked), mock.patch("time.sleep"):
            with self.assertRaises(SystemExit) as cm:
                self.setup.cmd_update(Args())
        self.assertIn("Update not started", str(cm.exception))
        self.assertEqual(self.version(self.live), "0.0.1")                  # untouched, not emptied (the 0.2.0 bug)
        self.assertTrue((self.live / "aitools" / "jobs.py").exists())
        self.assertFalse((self.root / "app.new").exists())
        self.assertFalse((self.root / "data" / "update-state.json").exists())

    def test_failed_checks_roll_back(self):
        os.environ["AITOOLS_TEST_REPAIR_EXIT"] = "1,0"  # the new kit's checks fail; the restored one's pass
        s = json.loads((self.root / "config" / "settings.json").read_text())
        with self.assertRaises(SystemExit) as cm:
            self.setup.cmd_update(Args())
        self.assertIn("rolled back", str(cm.exception))
        self.assertEqual(self.version(self.live), "0.0.1")
        self.assertEqual(json.loads((self.root / "config" / "settings.json").read_text()), s)
        self.assertEqual(list(self.root.glob("app.failed-*")), [])
        self.assertFalse((self.root / "data" / "update-state.json").exists())

    def test_rollback_whose_own_repair_fails_says_so(self):
        os.environ["AITOOLS_TEST_REPAIR_EXIT"] = "1,1"
        with self.assertRaises(SystemExit) as cm:
            self.setup.cmd_update(Args())
        self.assertIn("its own repair also failed", str(cm.exception))  # never a plain "rolled back"
        self.assertEqual(self.version(self.live), "0.0.1")

    def test_busy_lock_postpones_the_update(self):
        os.environ["AITOOLS_TEST_REPAIR_EXIT"] = "0"
        holder = subprocess.Popen([sys.executable, "-c", (
            "import sys,time; sys.path.insert(0, sys.argv[1]);"
            "from aitools.common import job_lock\nwith job_lock(5):\n    print('held', flush=True); time.sleep(30)"),
            str(APP)], stdout=subprocess.PIPE, text=True, env={**os.environ, "AITOOLS_ROOT": str(self.root)})
        try:
            self.assertEqual(holder.stdout.readline().strip(), "held")
            with mock.patch.object(common.time, "sleep"):
                with self.assertRaises(SystemExit) as cm:
                    self.setup.cmd_update(Args())
            self.assertIn("Update not started", str(cm.exception))
            self.assertEqual(self.version(self.live), "0.0.1")
        finally:
            holder.kill()
            holder.wait()
            holder.stdout.close()


def load_launcher(root: Path):
    shutil.copy2(APP / "run_job.py", root / "run-job.py")
    spec = importlib.util.spec_from_file_location("launcher_under_test", root / "run-job.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LauncherTests(KitTestCase):
    def test_restores_app_after_an_interrupted_update(self):
        fake_app(self.root / "rollback" / "app", "0.0.1")
        (self.root / "rollback" / "config").mkdir(parents=True)
        (self.root / "rollback" / "config" / "settings.json").write_text('{"old": true}', encoding="utf-8")
        (self.root / "app").mkdir()  # emptied
        launcher = load_launcher(self.root)
        launcher.heal()
        self.assertEqual(json.loads((self.root / "app" / "kit.json").read_text())["version"], "0.0.1")
        self.assertTrue((self.root / "data" / "self-heal.json").exists())
        self.assertTrue(json.loads((self.root / "config" / "settings.json").read_text())["old"])

    def test_dead_updater_is_undone_but_a_live_one_is_waited_for(self):
        fake_app(self.root / "rollback" / "app", "0.0.1")
        fake_app(self.root / "app", "0.0.2")
        (self.root / "data").mkdir(exist_ok=True)
        state = self.root / "data" / "update-state.json"
        launcher = load_launcher(self.root)
        state.write_text(json.dumps({"phase": "repairing", "pid": os.getpid()}), encoding="utf-8")
        self.assertEqual(launcher.update_state(), "running")    # this process is alive: wait, don't touch
        launcher.heal()
        self.assertEqual(json.loads((self.root / "app" / "kit.json").read_text())["version"], "0.0.2")
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        state.write_text(json.dumps({"phase": "repairing", "pid": dead.pid}), encoding="utf-8")
        self.assertEqual(launcher.update_state(), "interrupted")
        launcher.heal()
        self.assertEqual(json.loads((self.root / "app" / "kit.json").read_text())["version"], "0.0.1")
        self.assertFalse(state.exists())

    def test_job_turns_the_note_into_a_needs_you_line(self):
        (self.root / "data").mkdir(exist_ok=True)
        (self.root / "data" / "self-heal.json").write_text(json.dumps({"what": "Put back", "at": "2026-12-08T03:00"}))
        jobs.report_self_heal()
        self.assertIn("Put back", (self.ws / "NEEDS-YOU.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / "data" / "self-heal.json").exists())


class InstallUninstallTests(KitTestCase):
    def test_users_own_servers_skills_and_permissions_survive(self):
        setup = load_setup()
        (self.ws / ".mcp.json").write_text(json.dumps({"mcpServers": {"mine": {"command": "x"}}}), encoding="utf-8")
        own_skill = self.ws / ".claude" / "skills" / "my-own-skill"
        own_skill.mkdir(parents=True)
        (own_skill / "SKILL.md").write_text("mine", encoding="utf-8")
        same_name = self.home / ".agents" / "skills" / "handoff"
        same_name.mkdir(parents=True)
        (same_name / "SKILL.md").write_text("my own handoff", encoding="utf-8")
        (self.ws / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"allow": ["Bash(git status)"]}, "model": "x"}), encoding="utf-8")
        setup.step_register()
        setup.step_register()
        mcp = json.loads((self.ws / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(set(mcp["mcpServers"]), {"mine", "workspace-search", "wiki-lookup", "comms-log"})
        self.assertEqual(mcp["mcpServers"]["comms-log"]["env"]["PYTHONPATH"], str(setup.APP))
        perm = json.loads((self.ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertIn("Bash(git status)", perm["permissions"]["allow"])
        self.assertEqual(perm["permissions"]["allow"].count("mcp__comms-log__search"), 1)  # not added twice
        self.assertEqual(perm["permissions"]["additionalDirectories"], [str(setup.DATA)])
        self.assertEqual((same_name / "SKILL.md").read_text(encoding="utf-8"), "my own handoff")  # not overwritten
        setup.cmd_uninstall(Args())
        self.assertEqual(json.loads((self.ws / ".mcp.json").read_text(encoding="utf-8")),
                         {"mcpServers": {"mine": {"command": "x"}}})
        self.assertEqual(json.loads((self.ws / ".claude" / "settings.json").read_text(encoding="utf-8")),
                         {"permissions": {"allow": ["Bash(git status)"]}, "model": "x"})
        self.assertTrue((own_skill / "SKILL.md").exists())
        self.assertTrue((same_name / "SKILL.md").exists())
        self.assertFalse((self.ws / ".claude" / "skills" / "build-todo").exists())
        self.assertTrue((self.root / "config" / "settings.json").exists())  # kept without --purge

    def test_upgrade_from_020_registry_and_purge(self):
        setup = load_setup()
        # what 0.2.0 left: the whole .claude\skills folder and the settings file registered, the user's original backed up
        (self.ws / ".claude" / "skills" / "build-todo").mkdir(parents=True)
        (self.ws / ".claude" / "skills" / "mine").mkdir(parents=True)
        (self.ws / ".claude" / "settings.json").write_text('{"permissions": {"allow": ["kit-only"]}}', encoding="utf-8")
        (self.ws / ".claude" / "settings.before-ba-ai-kit.json").write_text('{"theme": "dark"}', encoding="utf-8")
        (self.root / "data").mkdir()
        (self.root / "data" / "registered.json").write_text(json.dumps({
            "files": [str(self.ws / ".claude" / "skills"), str(self.ws / ".claude" / "settings.json"), str(self.ws / ".mcp.json")],
            "codex_config": None, "tasks": []}), encoding="utf-8")
        setup.step_register()
        perm = json.loads((self.ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(perm["theme"], "dark")
        self.assertNotIn("kit-only", perm["permissions"]["allow"])
        a = Args()
        a.purge = True
        setup.cmd_uninstall(a)
        self.assertEqual(json.loads((self.ws / ".claude" / "settings.json").read_text(encoding="utf-8")), {"theme": "dark"})
        self.assertTrue((self.ws / ".claude" / "skills" / "mine").exists())
        self.assertFalse((self.root / "config").exists())
        self.assertFalse((self.root / "data").exists())

    def test_task_xml_escapes_and_launcher_path(self):
        setup = load_setup()
        setup.ROOT = Path("C:/Users/Pat & Lee/AI-Tools")
        setup.LAUNCHER = setup.ROOT / "run-job.py"
        xml = setup._task_xml("import", ["07:30"], False, False)
        root = ET.fromstring(xml.replace('encoding="UTF-16"', ""))  # parses: & was escaped
        ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
        self.assertIn("Pat & Lee", root.find(".//t:WorkingDirectory", ns).text)
        self.assertEqual(setup._clock("23:58", 5), "00:03")
        s = {"schedule": {"todo_time": "23:58"}, "ai_job_enabled": True, "updates": {"mode": "off"}}
        names = {n for n, *_ in setup.planned_tasks(s)}
        self.assertNotIn("AI Workspace - Update", names)  # off: not planned, so step_tasks removes it
        self.assertIn(["00:03"], [t[2] for t in setup.planned_tasks(s) if t[1] == "ai"])

    def test_pth_line_is_ascii_and_works_for_accented_names(self):
        setup = load_setup()
        setup.APP = Path("C:/Users/José Peña/AI-Tools/app")
        line = f"import sys; p = {ascii(str(setup.APP))}; p in sys.path or sys.path.append(p)\n"
        line.encode("ascii")
        before = list(sys.path)
        try:
            exec(line)  # what site.py does with an "import" line
            self.assertIn(str(setup.APP), sys.path)
        finally:
            sys.path[:] = before
        self.assertIn("ascii(str(APP))", (APP / "setup.py").read_text(encoding="utf-8"))

    def test_set_workspace_moves_registrations(self):
        setup = load_setup()
        setup.step_register()
        new = self.tmp / "Moved" / "AI-Workspace"
        shutil.copytree(self.ws, new)
        setup.cmd_set_workspace(type("A", (), {"path": str(new)})())
        self.assertEqual(json.loads((self.root / "config" / "settings.json").read_text())["workspace"], str(new))
        self.assertTrue((new / ".claude" / "skills" / "build-todo" / "SKILL.md").exists())
        self.assertFalse((self.ws / ".claude" / "skills" / "build-todo").exists())
        self.assertFalse((self.ws / ".mcp.json").exists())

    def test_second_pc_is_refused_and_stops_old_jobs(self):
        setup = load_setup()
        (self.ws / "data").mkdir(exist_ok=True)
        (self.ws / "data" / "kit-owner.json").write_text(json.dumps({"computer": "OLD-LAPTOP"}), encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            setup.step_workspace()
        self.assertIn("OLD-LAPTOP", str(cm.exception))
        self.assertIsNotNone(jobs.other_pc_owns_workspace())
        setup.step_workspace(take_over=True)
        self.assertEqual(json.loads((self.ws / "data" / "kit-owner.json").read_text())["computer"], platform.node())
        self.assertIsNone(jobs.other_pc_owns_workspace())


class HandEditedJsonTests(KitTestCase):
    def test_settings_with_bom_still_load_and_broken_settings_show_on_dashboard(self):
        cfg = self.root / "config" / "settings.json"
        cfg.write_text(BOM + cfg.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(common.load_settings()["user_name"], "Test BA")
        health.health_and_dashboard()  # records the workspace path while settings are good
        cfg.write_text('{"workspace": ', encoding="utf-8")
        with self.assertRaises(RuntimeError):
            health.health_and_dashboard()
        h = json.loads((self.root / "data" / "health.json").read_text(encoding="utf-8"))
        self.assertEqual(h["overall"], "fail")
        self.assertIn("Settings file", (self.ws / "Dashboard" / "index.html").read_text(encoding="utf-8"))

    def test_settings_cli_removes_bom(self):
        from aitools import settings

        cfg = self.root / "config" / "settings.json"
        cfg.write_text(BOM + cfg.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(settings.check()["fixed"], "removed a byte-order mark")
        settings.set_value("updates.mode", "notify")
        self.assertFalse(cfg.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertEqual(settings.get("updates.mode"), "notify")

    def test_key_dates_with_bom_and_a_tbd_entry(self):
        (self.ws / "data").mkdir(exist_ok=True)
        soon = (dt.date.today() + dt.timedelta(days=3)).isoformat()
        entries = [{"id": "kd-1", "title": "Step 2 answer due", "date": soon, "kind": "deadline"},
                   {"id": "kd-2", "title": "Arbitration date", "date": None}, "not an entry"]
        (self.ws / "data" / "key-dates.json").write_text(BOM + json.dumps(entries), encoding="utf-8")
        r = keydates.build()
        self.assertEqual(r["entries"], 3)
        self.assertIn("Step 2 answer due", (self.ws / "exports" / "key-dates.ics").read_text(encoding="utf-8"))
        self.assertEqual([e["id"] for e in keydates.upcoming(14)], ["kd-1"])
        self.assertIn("kd-2", keydates.check()["problems"])
        todo.brief()
        health.report(check_tasks=False)

    def test_broken_key_dates_keep_last_good_outputs(self):
        (self.ws / "data").mkdir(exist_ok=True)
        kd = self.ws / "data" / "key-dates.json"
        kd.write_text(json.dumps([{"id": "kd-1", "title": "CBA expires", "date": "2027-06-30"}]), encoding="utf-8")
        keydates.build()
        good = (self.ws / "exports" / "key-dates.ics").read_text(encoding="utf-8")
        kd.write_text('[{"id": "kd-1", "date": "2027-06-30",}]', encoding="utf-8")
        r = jobs.do_import()
        self.assertIn("error", r["key_dates"])
        self.assertEqual((self.ws / "exports" / "key-dates.ics").read_text(encoding="utf-8"), good)
        items = {i["name"]: i for i in health.collect(check_tasks=False)}
        self.assertEqual(items["Key dates"]["status"], "fail")
        b = todo.brief()
        self.assertIn("can't be read", Path(b["list"]).read_text(encoding="utf-8"))

    def test_adopted_workspace_calendar_file_is_kept(self):
        (self.ws / "exports").mkdir(exist_ok=True)
        (self.ws / "exports" / "key-dates.ics").write_text("BEGIN:VCALENDAR\r\nPRODID:-//Me//EN\r\nEND:VCALENDAR\r\n")
        r = keydates.build()
        self.assertEqual(r["kept_existing"], ["exports/key-dates.ics"])
        self.assertIn("-//Me//EN", (self.ws / "exports" / "key-dates.ics").read_text())


class LockTests(KitTestCase):
    def test_second_job_waits_then_is_skipped(self):
        holder = subprocess.Popen([sys.executable, "-c", (
            "import sys,time; sys.path.insert(0, sys.argv[1]);"
            "from aitools.common import job_lock\nwith job_lock(5):\n    print('held', flush=True); time.sleep(30)"),
            str(APP)], stdout=subprocess.PIPE, text=True, env={**os.environ, "AITOOLS_ROOT": str(self.root)})
        try:
            self.assertEqual(holder.stdout.readline().strip(), "held")
            r = common.run_job("comms", lambda: {"ran": True}, lock_wait=0.5)
            self.assertIn("skipped", r)
            state = json.loads((self.root / "data" / "state.json").read_text())
            self.assertEqual(state["comms"]["status"], "skipped")
            self.assertEqual(health.collect(check_tasks=False)[0]["status"], "ok")
        finally:
            holder.kill()
            holder.wait()
            holder.stdout.close()
        self.assertEqual(common.run_job("comms", lambda: {"ran": True}, lock_wait=5), {"ran": True})

    def test_nested_tools_do_not_wait_for_their_own_job(self):
        with common.job_lock(1):
            self.assertEqual(os.environ.get(common.LOCK_ENV), "1")
            with common.job_lock(0.1):  # e.g. `importer done` called by the AI job
                pass
        self.assertIsNone(os.environ.get(common.LOCK_ENV))


class CommsFixTests(KitTestCase):
    settings_extra = {"phone": {"type": "android", "personal_numbers": ["+1 555 999 0000"], "personal_contacts": ["Mom"],
                                "personal_subscription_ids": ["2"], "keep_personal_calls": True},
                      "features": {"discipline_screen": False}}

    def test_keep_personal_calls_still_drops_listed_numbers(self):
        ctx = comms.Ctx(common.load_settings())
        self.assertTrue(ctx.is_personal("+15559990000", None, sub="1", kind="call"))
        self.assertTrue(ctx.is_personal("+15551112222", "Mom", sub="1", kind="call"))
        self.assertFalse(ctx.is_personal("+15551112222", "Steward", sub="2", kind="call"))  # personal SIM, kept
        self.assertTrue(ctx.is_personal("+15551112222", "Steward", sub="2", kind="sms"))

    def test_two_texts_in_the_same_second_are_two_rows(self):
        csvf = self.ws / "raw" / "texts" / "export.csv"
        csvf.write_text("date,number,direction,body\n2026-12-01 09:00,5551234567,in,I was suspended\n"
                        "2026-12-01 09:00,5551234567,in,Call me back\n", encoding="cp1252")
        os.utime(csvf, (1_700_000_000, 1_700_000_000))
        comms.update()
        con = comms.connect()
        bodies = {r[0] for r in con.execute("SELECT body FROM items WHERE kind='sms'")}
        con.close()
        self.assertEqual(bodies, {"I was suspended", "Call me back"})

    def test_excel_cp1252_csv(self):
        csvf = self.ws / "raw" / "calls" / "calls.csv"
        csvf.write_bytes("date,number,name,type,duration\n2026-12-01 09:00,5551234567,Jos\xe9 Pe\xf1a,out,30\n".encode("cp1252"))
        os.utime(csvf, (1_700_000_000, 1_700_000_000))
        r = comms.update()
        self.assertEqual([e for e in r["errors"] if "calls.csv" in e], [])
        con = comms.connect()
        self.assertIn("José Peña", con.execute("SELECT contact FROM items WHERE kind='call'").fetchone()[0])
        con.close()

    def test_upgrade_keeps_texts_whose_files_are_gone(self):
        (self.root / "data").mkdir(exist_ok=True)
        db = self.root / "data" / "comms.db"
        con = sqlite3.connect(str(db))
        con.executescript(comms.SCHEMA)
        ts = "2026-11-02T09:15:00-05:00"
        rows = [(1, "sms", "sms:5551234567:1762092900123:in", ts, "Lee 5551234567", "in", "Step 2 is Friday"),
                (2, "sms", "sms:5551234567:1762092900:in", ts, "Lee 5551234567", "in", "Step 2 is Friday"),  # same, other layout
                (3, "call", "call:5551234567:1762092900", ts, "Lee 5551234567", "missed", "duration 0 s")]
        con.executemany("INSERT INTO items(id, kind, key, ts, contact, direction, body) VALUES (?,?,?,?,?,?,?)", rows)
        con.execute("INSERT INTO case_links VALUES (1, 'rivera.md')")
        con.execute("PRAGMA user_version=2")
        con.commit()
        con.close()
        con = comms.connect()  # migrates; the raw files are long gone (moved out of OneDrive)
        items = con.execute("SELECT id, kind, body FROM items ORDER BY id").fetchall()
        links = con.execute("SELECT * FROM case_links").fetchall()
        con.close()
        self.assertEqual([(r[1], r[2]) for r in items], [("sms", "Step 2 is Friday"), ("call", "duration 0 s")])
        self.assertEqual([tuple(x) for x in links], [(items[0][0], "rivera.md")])
        self.assertTrue(list((self.root / "data" / "backups").glob("comms-before-schema-3-*.db")))


class DocumentFixTests(KitTestCase):
    def test_word_tables_are_kept(self):
        import docx

        d = docx.Document()
        d.add_paragraph("Appendix A Wages")
        t = d.add_table(rows=2, cols=2)
        t.cell(0, 0).text, t.cell(0, 1).text = "Classification", "Rate"
        t.cell(1, 0).text, t.cell(1, 1).text = "Driver", "$31.50"
        folder = self.ws / "raw" / "documents" / "Acme"
        folder.mkdir(parents=True)
        d.save(str(folder / "wages.docx"))
        importer.scan()
        text = (self.root / "data" / "text" / "S0001.md").read_text(encoding="utf-8")
        self.assertIn("| Driver | $31.50 |", text)

    def test_changed_document_is_read_again(self):
        folder = self.ws / "raw" / "documents" / "Acme"
        folder.mkdir(parents=True)
        f = folder / "cba.txt"
        f.write_text("Article 1 Old text\n", encoding="utf-8")
        importer.scan()
        importer.mark_done(["S0001"])
        f.write_text("Article 1 New text, signed 2026\n", encoding="utf-8")
        os.utime(f, (time.time() + 5, time.time() + 5))
        r = importer.scan()
        self.assertEqual(r["changed"], 1)
        self.assertIn("New text", (self.root / "data" / "text" / "S0001.md").read_text(encoding="utf-8"))
        self.assertIn("S0001", json.loads((self.root / "data" / "reading-queue.json").read_text()))
        self.assertEqual(importer.scan()["changed"], 0)


class ReleaseCheckTests(KitTestCase):
    def test_only_ci_uploads_old_enough_matching_releases(self):
        self.assertEqual(update.check(fake_release("99.0.0", uploader={"login": "someone"}))["result"], "no-release")
        recent = dt.datetime.now(dt.timezone.utc).isoformat()
        r = update.check(fake_release("99.0.0", published=recent))
        self.assertEqual(r["result"], "no-release")
        self.assertIn("published less than", r["not_yet"][0])
        bad_tag = {"tag_name": "kit-v99.1.0-rc1", "draft": False, "prerelease": False, "published_at": "2026-01-01T00:00:00Z",
                   "assets": []}
        self.assertEqual(update.check(fake_release("99.0.0", extra=[bad_tag]))["latest"], "99.0.0")
        rel = update.check(fake_release("99.0.0", zip_version="98.0.0"))["release"]
        with self.assertRaises(RuntimeError):
            update.download(rel, fake_release("99.0.0", zip_version="98.0.0"))
        self.assertIn("/repositories/1469701842/", update.releases_url({}))

    def test_signature_required_once_the_kit_has_a_key(self):
        sk, other = bytes(range(32)), bytes(range(1, 33))
        with mock.patch.object(update, "release_key", return_value=ed25519.public_key(sk)):
            rel = update.check(fake_release("99.0.0", sign_with=sk))["release"]
            self.assertTrue(update.download(rel, fake_release("99.0.0", sign_with=sk)).exists())
            rel = update.check(fake_release("99.0.0", sign_with=other))["release"]
            with self.assertRaises(RuntimeError):
                update.download(rel, fake_release("99.0.0", sign_with=other))
            self.assertEqual(update.check(fake_release("99.0.0"))["result"], "no-release")  # unsigned: ignored

    def test_release_that_failed_twice_is_not_retried_and_notice_clears(self):
        with mock.patch.object(update, "apply", side_effect=RuntimeError("tests failed")):
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    update.run(fake_release("99.0.0"))
            self.assertEqual(update.run(fake_release("99.0.0"))["result"], "skipped-failed")
        self.assertIn("failed to install twice", (self.ws / "NEEDS-YOU.md").read_text(encoding="utf-8"))
        update.check(fake_release("0.0.0"))
        self.assertNotIn("Kit update:", (self.ws / "NEEDS-YOU.md").read_text(encoding="utf-8"))

    def test_models_are_fetched_at_the_pinned_commit(self):
        calls = []

        def fake_download(repo_id, filename, revision, local_files_only=False):
            calls.append(revision)
            raise RuntimeError("stop")

        fake = type(sys)("huggingface_hub")
        fake.hf_hub_download = fake_download
        with mock.patch.dict(sys.modules, {"huggingface_hub": fake}):
            from aitools import models
            with self.assertRaises(RuntimeError):
                models.fetch("ocr")
        self.assertTrue(calls and all(len(c) == 40 for c in calls))  # a commit, never "main"


@unittest.skipIf(os.name == "nt", "time.tzset is POSIX only")
class LocalDayTests(KitTestCase):
    def test_calendar_days_are_local(self):
        from aitools.mcp_servers import SERVERS

        old = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()
        try:
            con = comms.connect()
            comms.upsert(con, kind="calendar", key="cal:x:1", ts="2026-12-02T01:00:00+00:00", subject="Evening meeting")
            con.commit()
            con.close()
            srv = SERVERS["comms-log"]()
            r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": "calendar", "arguments": {"start": "2026-12-01", "end": "2026-12-02"}}})
            rows = json.loads(r["result"]["content"][0]["text"])
            self.assertEqual([x["subject"] for x in rows], ["Evening meeting"])  # 8 p.m. Dec 1 in New York
            self.assertTrue(rows[0]["ts_local"].startswith("2026-12-01 20:00"))
        finally:
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            time.tzset()
