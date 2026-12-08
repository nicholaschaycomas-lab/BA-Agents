"""setup.py registration and uninstall (in a throwaway home), task XML, and the kit's security rules."""
import importlib.util
import json
import os
import re
import tomllib
import xml.etree.ElementTree as ET

from tests.helpers import APP, KitTestCase

ALLOWED = {".py", ".md", ".json", ".toml", ".html", ".css", ".txt", ".csv", ".eml", ".xml", ".lock"}  # plan section 3, rule 1
FORBIDDEN_TEXT = [r"ExecutionPolicy\s+Bypass", r"WindowStyle\s+Hidden", r"iwr\s*\|", r"Invoke-Expression", r"\|\s*iex\b",
                  r"curl[^\n|]*\|\s*(sh|bash)", r"Add-MpPreference", r"Set-MpPreference", r"CurrentVersion\\Run\b",
                  r"-EncodedCommand", r"New-Service", r"sc\.exe\s+create"]


def load_setup():
    spec = importlib.util.spec_from_file_location("kit_setup_under_test", APP / "setup.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SetupTests(KitTestCase):
    def test_register_and_uninstall_leave_no_trace(self):
        setup = load_setup()
        codex_cfg = self.home / ".codex" / "config.toml"
        codex_cfg.parent.mkdir(parents=True)
        codex_cfg.write_text('model = "gpt-x"\n\n[mcp_servers.other]\ncommand = "x"\n', encoding="utf-8")
        setup.step_register()
        setup.step_register()  # idempotent: one block, not two
        cfg = tomllib.loads(codex_cfg.read_text(encoding="utf-8"))
        self.assertEqual(set(cfg["mcp_servers"]), {"other", "workspace-search", "wiki-lookup", "comms-log"})
        self.assertEqual(codex_cfg.read_text(encoding="utf-8").count(setup.BLOCK_START), 1)
        self.assertEqual(cfg["mcp_servers"]["wiki-lookup"]["args"], ["-m", "aitools.mcp_servers", "wiki-lookup"])
        mcp = json.loads((self.ws / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(set(mcp["mcpServers"]), {"workspace-search", "wiki-lookup", "comms-log"})
        perm = json.loads((self.ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("{{", json.dumps(perm))
        self.assertEqual(len(list((self.ws / ".claude" / "skills").glob("*/SKILL.md"))), 9)
        self.assertEqual(len(list((self.home / ".codex" / "skills").glob("*/SKILL.md"))), 9)
        self.assertEqual(len(list((self.home / ".agents" / "skills").glob("*/SKILL.md"))), 9)  # where Codex looks now
        self.assertEqual(len(list((self.ws / ".agents" / "skills").glob("*/SKILL.md"))), 9)
        rules = (self.home / ".codex" / "rules" / "ba-ai-kit.rules").read_text(encoding="utf-8")
        self.assertNotIn("{{", rules)
        setup.cmd_uninstall(type("A", (), {"remove_data": False, "purge": False})())
        self.assertEqual(tomllib.loads(codex_cfg.read_text(encoding="utf-8"))["mcp_servers"], {"other": {"command": "x"}})
        self.assertFalse((self.ws / ".mcp.json").exists())
        self.assertFalse((self.home / ".codex" / "skills" / "build-todo").exists())
        self.assertFalse((self.home / ".agents" / "skills" / "build-todo").exists())
        self.assertTrue((self.ws / "wiki" / "START.md").exists())  # the workspace is never removed

    def test_codex_name_clash_stops(self):
        setup = load_setup()
        cfg = self.home / ".codex" / "config.toml"
        cfg.parent.mkdir(parents=True)
        cfg.write_text('[mcp_servers.wiki-lookup]\ncommand = "theirs"\n', encoding="utf-8")
        with self.assertRaises(SystemExit):
            setup.step_register()

    def test_task_xml_is_unelevated_and_visible(self):
        setup = load_setup()
        xml = setup._task_xml("comms", ["08:00", "12:00"], True, False)
        root = ET.fromstring(xml.replace('encoding="UTF-16"', ""))
        ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
        self.assertEqual(root.find(".//t:RunLevel", ns).text, "LeastPrivilege")
        self.assertEqual(root.find(".//t:StartWhenAvailable", ns).text, "true")
        self.assertEqual(len(root.findall(".//t:CalendarTrigger", ns)), 2)
        if os.name == "nt":  # pythonw.exe exists only on Windows
            self.assertIn("pythonw", root.find(".//t:Command", ns).text)
        self.assertIsNone(root.find(".//t:UserId", ns))  # runs as whoever registers it
        args = root.find(".//t:Arguments", ns).text
        self.assertTrue(args.endswith('run-job.py" comms'), args)       # the launcher outside app\
        self.assertEqual(root.find(".//t:WorkingDirectory", ns).text, str(setup.ROOT))  # never app\ (updates swap it)
        self.assertIsNone(root.find(".//t:Hidden", ns))

    def test_workspace_step_never_overwrites(self):
        setup = load_setup()
        (self.ws / "wiki" / "START.md").write_text("mine", encoding="utf-8")
        setup.step_workspace()
        self.assertEqual((self.ws / "wiki" / "START.md").read_text(encoding="utf-8"), "mine")
        self.assertTrue((self.ws / "raw" / "calendar").is_dir())


class KitRulesTests(KitTestCase):
    def test_only_allowed_file_types(self):
        bad = [p for p in APP.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() not in ALLOWED]
        self.assertEqual(bad, [])

    def test_no_forbidden_patterns_in_code(self):
        hits = []
        for p in APP.rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or p.name == "test_setup_and_rules.py":
                continue
            if p.suffix.lower() not in {".py", ".json", ".toml"} and not p.name.endswith(".rules.txt"):
                continue  # Markdown may name these patterns in order to forbid them
            text = p.read_text(encoding="utf-8", errors="replace")
            if p.parent.name in ("claude", ".claude") and p.name == "settings.json":  # its deny list names them in order to block them
                d = json.loads(text)
                self.assertIn("deny", d["permissions"])
                d["permissions"].pop("deny")
                text = json.dumps(d)
            hits += [f"{p.name}: {pat}" for pat in FORBIDDEN_TEXT if re.search(pat, text, re.I)]
        self.assertEqual(hits, [])

    def test_locks_are_hash_pinned(self):
        for lock in APP.glob("requirements*.lock"):
            text = lock.read_text(encoding="utf-8")
            pins = re.findall(r"(?m)^([A-Za-z0-9_.\-]+)==", text)
            self.assertTrue(pins, lock.name)
            blocks = re.split(r"(?m)^(?=[A-Za-z0-9_.\-]+==)", text)[1:]
            self.assertTrue(all("--hash=sha256:" in b for b in blocks), lock.name)
            self.assertNotIn("--index-url", text)
            self.assertNotIn("git+", text)

    def test_models_lock_complete(self):
        m = json.loads((APP / "models.lock").read_text(encoding="utf-8"))
        for model in m["models"]:
            self.assertRegex(model["commit"], r"^[0-9a-f]{40}$")
            for f in model["files"]:
                self.assertRegex(f["sha256"], r"^[0-9a-f]{64}$")

    def test_no_ssn_in_templates_or_skills(self):
        pat = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")
        for d in ("templates", "skills"):
            for p in (APP / d).rglob("*.md"):
                self.assertIsNone(pat.search(p.read_text(encoding="utf-8")), p)
