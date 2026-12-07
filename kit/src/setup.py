"""BA AI Kit setup: install | update | repair | test | uninstall | status | step <name>

Run with the full path to Python 3.12, from anywhere:
    "C:\\Program Files\\Python312\\python.exe" "%USERPROFILE%\\AI-Tools\\app\\setup.py" install --intake intake.json

The agent follows KIT-AGENTS.md. Every step prints one line saying what it did.
Rules (plan section 3): only PyPI packages, installed with --require-hashes;
models checked against models.lock; scheduled tasks run as the user, not
elevated; no hidden windows, no execution-policy changes, no Defender
exclusions, no Run keys or services. `uninstall` reverses everything except
the user's AI-Workspace and data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent
# AI-Tools root: app\ lives directly in it; an update runs from AI-Tools\staging\app.
ROOT = Path(os.environ.get("AITOOLS_ROOT") or (APP.parent.parent if APP.parent.name.lower() == "staging" else APP.parent))
VENV = ROOT / ".venv"
CONFIG = ROOT / "config" / "settings.json"
DATA = ROOT / "data"
ROLLBACK = ROOT / "rollback"
# kit.json is written by build_kit.py; running from a source checkout uses a placeholder
KIT = json.loads((APP / "kit.json").read_text(encoding="utf-8")) if (APP / "kit.json").exists() else {"version": "0.0.0-source"}
SERVERS = ["workspace-search", "wiki-lookup", "comms-log"]
TASK_PREFIX = "AI Workspace - "
BLOCK_START, BLOCK_END = "# >>> BA AI Kit (managed by setup.py; do not edit) >>>", "# <<< BA AI Kit <<<"
HOME = Path(os.environ.get("AITOOLS_HOME") or Path.home())  # tests point this at a temp folder


def say(msg: str) -> None:
    print(f"[setup] {msg}", flush=True)


def venv_python(windowed: bool = False) -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / ("pythonw.exe" if windowed else "python.exe")
    return VENV / "bin" / "python"


def run(cmd: list, **kw) -> subprocess.CompletedProcess:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit(f"Command failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
    return r


def load_settings() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}


def save_settings(s: dict) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(s, indent=2), encoding="utf-8")


def registered() -> dict:
    p = DATA / "registered.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"files": [], "codex_config": None, "tasks": []}


def save_registered(r: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "registered.json").write_text(json.dumps(r, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- steps
def step_check() -> None:
    if sys.version_info[:2] != (3, 12):
        raise SystemExit(f"Python 3.12 is required; this is {sys.version.split()[0]}. Install it with winget (KIT-AGENTS.md step 3).")
    synced = ("onedrive", "google drive", "googledrive", "my drive", "dropbox", "icloud", "box\\")
    if any(m in str(ROOT).lower() for m in synced):
        raise SystemExit("AI-Tools must be on the local disk, outside OneDrive, Google Drive, Dropbox or iCloud "
                         "(Field Guide FG-4): a live database in a synced folder gets corrupted.")
    if os.name == "nt" and len(str(ROOT)) > 80:
        say(f"warning: AI-Tools path is long ({len(str(ROOT))} characters); Windows' 260-character limit may bite. "
            "Prefer %USERPROFILE%\\AI-Tools.")
    say(f"Python {sys.version.split()[0]} at {sys.executable}; AI-Tools at {ROOT}")


def step_settings(intake: Path | None) -> None:
    s = load_settings()
    if intake:
        data = json.loads(Path(intake).read_text(encoding="utf-8-sig"))
        for k, v in data.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict):
                s[k].update(v)
            else:
                s[k] = v
    if not s.get("workspace"):
        raise SystemExit("The intake must give the AI-Workspace path (\"workspace\").")
    apps = [a for a in s.get("apps", []) if a in ("claude", "codex")]
    if not apps:
        raise SystemExit("The intake must list at least one app: \"claude\" and/or \"codex\".")
    s["apps"] = apps
    s.setdefault("primary_app", apps[0])
    s.setdefault("updates", {"mode": "auto", "repo": "nicholaschaycomas-lab/BA-Agents"})
    s["kit_version"] = KIT["version"]
    save_settings(s)
    say(f"settings written to {CONFIG}")


def step_venv() -> None:
    if not venv_python().exists():
        run([sys.executable, "-m", "venv", VENV])
        say(f"created Python environment {VENV}")
    else:
        say("Python environment already exists")


def step_packages() -> None:
    s = load_settings()
    locks = ["requirements.lock"]
    feats = s.get("features", {})
    if feats.get("ocr"):
        locks.append("requirements-ocr.lock")
    if feats.get("transcribe"):
        locks.append("requirements-transcribe.lock")
    for lock in locks:
        say(f"installing pinned packages from {lock} (PyPI only, hashes checked){'; this one is large' if 'ocr' in lock else ''}")
        run([venv_python(), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--require-hashes",
             "--only-binary", ":all:", "--index-url", "https://pypi.org/simple", "-r", APP / lock])
    # make `python -m aitools.<job>` work from anywhere, without installing the kit as a package
    site = run([venv_python(), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"]).stdout.strip()
    Path(site, "ba_ai_kit.pth").write_text(str(APP) + "\n", encoding="utf-8")
    say("packages installed; aitools linked into the environment")


def step_models() -> None:
    feats = load_settings().get("features", {})
    for feat in ("ocr", "transcribe"):
        if feats.get(feat):
            say(f"fetching and checking {feat} models (models.lock)")
            r = run([venv_python(), "-m", "aitools.models", feat], env={**os.environ, "HF_HUB_DISABLE_TELEMETRY": "1"})
            say(r.stdout.strip())


def _copy_tree(src: Path, dst: Path, overwrite: bool) -> int:
    n = 0
    for p in src.rglob("*"):
        if p.is_dir():
            continue
        t = dst / p.relative_to(src)
        if t.exists() and not overwrite:
            continue
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
        n += 1
    return n


def step_workspace() -> None:
    s = load_settings()
    ws = Path(s["workspace"])
    adopt = ws.exists() and any(ws.iterdir())
    ws.mkdir(parents=True, exist_ok=True)
    n = _copy_tree(APP / "templates" / "workspace", ws, overwrite=False)
    for sub in ("raw/email/inbox", "raw/email/sent", "raw/email/history", "raw/texts", "raw/calls", "raw/calendar",
                "raw/transcripts", "raw/documents", "raw/notes", "wiki/cases", "wiki/synthesis", "wiki/decisions",
                "Daily To Do", "Dashboard", "exports", "data"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    say(f"{'adopted existing' if adopt else 'created'} workspace {ws}; {n} template file(s) added, none overwritten")


def _mcp_entry(name: str) -> dict:
    return {"command": str(venv_python()), "args": ["-m", "aitools.mcp_servers", name]}


def step_register() -> None:
    s = load_settings()
    ws = Path(s["workspace"])
    reg = registered()
    files = set(reg.get("files", []))
    if "claude" in s["apps"]:
        # Project scope: the user works in Claude Code with AI-Workspace as the folder.
        mcp = {"mcpServers": {n: _mcp_entry(n) for n in SERVERS}}
        (ws / ".mcp.json").write_text(json.dumps(mcp, indent=2), encoding="utf-8")
        files.add(str(ws / ".mcp.json"))
        perm = json.loads((APP / "permissions" / "claude" / "settings.json").read_text(encoding="utf-8"))
        perm = json.loads(json.dumps(perm).replace("{{VENV_PY}}", str(venv_python()).replace("\\", "\\\\"))
                          .replace("{{APP}}", str(APP).replace("\\", "\\\\")))
        targets = [ws / ".claude" / "settings.json"]
        if APP == ROOT / "app":  # the real install (tests use a throwaway root and must not touch the app folder)
            targets.append(APP / ".claude" / "settings.json")
        for target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and str(target) not in files:  # someone else's settings: keep a copy
                shutil.copy2(target, target.with_name("settings.before-ba-ai-kit.json"))
            target.write_text(json.dumps(perm, indent=2), encoding="utf-8")
            files.add(str(target))
        n = _copy_tree(APP / "skills" / "claude", ws / ".claude" / "skills", overwrite=True)
        files.add(str(ws / ".claude" / "skills"))
        say(f"Claude Code: 3 MCP servers in {ws / '.mcp.json'}, permissions and {n} skill file(s) in {ws / '.claude'}")
    if "codex" in s["apps"]:
        codex_home = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
        codex_home.mkdir(parents=True, exist_ok=True)
        cfg = codex_home / "config.toml"
        text = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
        if BLOCK_START in text:
            head, _, rest = text.partition(BLOCK_START)
            text = head.rstrip() + "\n" + rest.partition(BLOCK_END)[2].lstrip("\n")
        import tomllib

        existing = tomllib.loads(text).get("mcp_servers", {}) if text.strip() else {}
        clash = [n for n in SERVERS if n in existing]
        if clash:
            raise SystemExit(f"Codex config already has MCP servers named {clash} outside the kit's block. Stop and ask the user.")
        lines = [BLOCK_START]
        for n in SERVERS:
            e = _mcp_entry(n)
            lines += [f"[mcp_servers.{n}]", f"command = {json.dumps(e['command'])}", f"args = {json.dumps(e['args'])}", ""]
        lines.append(BLOCK_END)
        cfg.write_text((text.rstrip() + "\n\n" if text.strip() else "") + "\n".join(lines) + "\n", encoding="utf-8")
        reg["codex_config"] = str(cfg)
        rules = codex_home / "rules" / "ba-ai-kit.rules"
        rules.parent.mkdir(parents=True, exist_ok=True)
        rules.write_text((APP / "permissions" / "codex" / "ba-ai-kit.rules.txt").read_text(encoding="utf-8")
                         .replace("{{VENV_PY}}", str(venv_python()).replace("\\", "\\\\")), encoding="utf-8")
        files.add(str(rules))
        # Codex reads skills from .agents/skills (in the folder it is opened in, and in the
        # home folder); older versions read ~/.codex/skills. Install to all three.
        skill_dirs = [ws / ".agents" / "skills", HOME / ".agents" / "skills", codex_home / "skills"]
        n = 0
        for target in skill_dirs:
            n = _copy_tree(APP / "skills" / "codex", target, overwrite=True)
            for d in (APP / "skills" / "codex").iterdir():
                files.add(str(target / d.name))
        say(f"Codex: 3 MCP servers in {cfg}, permission rules in {rules}, {n} skill file(s) in "
            f"{', '.join(str(d) for d in skill_dirs)}")
    reg["files"] = sorted(files)
    save_registered(reg)


def _task_xml(job: str, times: list[str], weekdays_only: bool, wake: bool) -> str:
    # No <UserId>: with InteractiveToken the task runs as whoever registers it, so it
    # doesn't depend on USERDOMAIN (which reads "AzureAD" on Entra-joined PCs). P1 confirms.
    trig = []
    for t in times:
        start = f"2026-01-01T{t}:00"
        if weekdays_only:
            trig.append(f"<CalendarTrigger><StartBoundary>{start}</StartBoundary><Enabled>true</Enabled><ScheduleByWeek>"
                        "<DaysOfWeek><Monday/><Tuesday/><Wednesday/><Thursday/><Friday/></DaysOfWeek><WeeksInterval>1</WeeksInterval>"
                        "</ScheduleByWeek></CalendarTrigger>")
        else:
            trig.append(f"<CalendarTrigger><StartBoundary>{start}</StartBoundary><Enabled>true</Enabled>"
                        "<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>BA AI Kit job: {job}. Made by AI-Tools\\app\\setup.py; removed by setup.py uninstall.</Description></RegistrationInfo>
  <Triggers>{''.join(trig)}</Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <WakeToRun>{'true' if wake else 'false'}</WakeToRun>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec><Command>{venv_python(windowed=True)}</Command><Arguments>-m aitools.jobs {job}</Arguments><WorkingDirectory>{APP}</WorkingDirectory></Exec></Actions>
</Task>
"""


def planned_tasks(s: dict) -> list[tuple[str, str, list[str], bool]]:
    sch = s.get("schedule", {})
    weekdays = sch.get("comms_days", "daily") == "weekdays"
    tasks = [(TASK_PREFIX + "Daily import", "import", [sch.get("import_time", "07:30")], False),
             (TASK_PREFIX + "Health and dashboard", "health", [sch.get("health_time", "07:40")], False),
             (TASK_PREFIX + "To Do brief", "todo-brief", [sch.get("todo_time", "07:45")], False),
             (TASK_PREFIX + "Communications", "comms", sch.get("comms_times", ["08:00", "12:00", "16:00"]), weekdays)]
    if (s.get("updates") or {}).get("mode", "auto") != "off":
        tasks.append((TASK_PREFIX + "Update", "update", [sch.get("update_time", "03:00")], False))
    if s.get("ai_job_enabled"):
        h, m = map(int, sch.get("todo_time", "07:45").split(":"))
        m += 5
        tasks.append((TASK_PREFIX + "AI job", "ai", [f"{h + m // 60:02d}:{m % 60:02d}"], False))
    return tasks


def step_tasks(only: str | None = None) -> None:
    if os.name != "nt":
        say("not Windows: scheduled tasks skipped")
        return
    s = load_settings()
    reg = registered()
    tdir = DATA / "tasks"
    tdir.mkdir(parents=True, exist_ok=True)
    for name, job, times, weekdays in planned_tasks(s):
        if only and job != only:
            continue
        xml = tdir / f"{job}.xml"
        xml.write_text(_task_xml(job, times, weekdays, wake=False), encoding="utf-16")
        run(["schtasks", "/Create", "/TN", name, "/XML", xml, "/F"])
        if name not in reg["tasks"]:
            reg["tasks"].append(name)
        say(f"scheduled task \"{name}\": {', '.join(times)}{' weekdays' if weekdays else ' daily'}"
            f"; runs as you, not elevated; catches up if the PC was off")
    save_registered(reg)


def step_first_run() -> None:
    for job in ("import", "comms", "todo-brief", "health"):
        r = subprocess.run([str(venv_python()), "-m", "aitools.jobs", job], capture_output=True, text=True, cwd=str(APP),
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        say(f"ran {job}: {(r.stdout or r.stderr).strip()[-400:]}")
    r = subprocess.run([str(venv_python()), "-m", "aitools.update", "check"], capture_output=True, text=True, cwd=str(APP))
    say(f"update check: {(r.stdout or r.stderr).strip()[-300:]}")


def step_test() -> None:
    py = venv_python() if venv_python().exists() else Path(sys.executable)
    with tempfile.TemporaryDirectory(prefix="aikit-test-") as tmp:
        env = {**os.environ, "AITOOLS_ROOT": tmp, "AITOOLS_HOME": tmp, "PYTHONPATH": str(APP), "PYTHONIOENCODING": "utf-8"}
        r = subprocess.run([str(py), "-m", "unittest", "discover", "-s", str(APP / "tests"), "-t", str(APP), "-v"],
                           capture_output=True, text=True, env=env, cwd=str(APP))
    tail = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ""
    if r.returncode != 0:
        print(r.stderr[-6000:])
        raise SystemExit(f"Tests failed: {tail}")
    say(f"tests passed ({tail}; synthetic local only, no real member data)")


# ---------------------------------------------------------------- commands
def cmd_install(a) -> None:
    step_check()
    step_settings(a.intake)
    step_venv()
    step_packages()
    step_models()
    step_workspace()
    step_register()
    if not a.no_tasks:
        step_tasks()
    step_test()
    step_first_run()
    say(f"install finished: kit {KIT['version']}. Next: the hands-on steps in KIT-AGENTS.md (Power Automate, phone).")


def cmd_repair(a) -> None:
    step_check()
    step_venv()
    step_packages()
    step_models()
    step_workspace()
    step_register()
    if not a.no_tasks:
        step_tasks()
    step_test()
    say("repair finished")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cmd_update(a) -> None:
    """Run from the NEW kit, extracted to AI-Tools\\staging\\app. Saves the current app\\ and config\\ to rollback\\."""
    step_check()
    live = ROOT / "app"
    if APP == live:
        raise SystemExit("Run update from the new kit (extracted to AI-Tools\\staging\\app), not from AI-Tools\\app.")
    if ROLLBACK.exists():
        shutil.rmtree(ROLLBACK)
    ROLLBACK.mkdir(parents=True)
    if live.exists():
        shutil.move(str(live), str(ROLLBACK / "app"))
    if CONFIG.parent.exists():
        shutil.copytree(CONFIG.parent, ROLLBACK / "config")
    shutil.copytree(APP, live)
    say(f"saved the previous version in {ROLLBACK}; installed kit {KIT['version']} to {live}")
    py = Path(sys.executable)
    r = subprocess.run([str(py), str(live / "setup.py"), "repair"] + (["--no-tasks"] if a.no_tasks else []), text=True)
    if r.returncode != 0:
        say("update failed its checks; restoring the previous version")
        shutil.rmtree(live, ignore_errors=True)
        shutil.move(str(ROLLBACK / "app"), str(live))
        if (ROLLBACK / "config").exists():
            shutil.rmtree(CONFIG.parent, ignore_errors=True)
            shutil.copytree(ROLLBACK / "config", CONFIG.parent)
        subprocess.run([str(py), str(live / "setup.py"), "repair"] + (["--no-tasks"] if a.no_tasks else []))
        raise SystemExit("Update rolled back. Nothing in AI-Workspace was changed. Tell the user and Chay's site contact.")
    s = load_settings()
    s["kit_version"] = KIT["version"]
    save_settings(s)
    say(f"update finished: kit {KIT['version']}; previous version kept in {ROLLBACK} until the next update")


def cmd_uninstall(a) -> None:
    reg = registered()
    if os.name == "nt":
        for t in reg.get("tasks", []):
            subprocess.run(["schtasks", "/Delete", "/TN", t, "/F"], capture_output=True)
            say(f"removed scheduled task \"{t}\"")
    for f in reg.get("files", []):
        p = Path(f)
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.exists():
            p.unlink()
    cfg = reg.get("codex_config")
    if cfg and Path(cfg).exists():
        text = Path(cfg).read_text(encoding="utf-8")
        if BLOCK_START in text:
            head, _, rest = text.partition(BLOCK_START)
            Path(cfg).write_text(head.rstrip() + "\n" + rest.partition(BLOCK_END)[2].lstrip("\n"), encoding="utf-8")
            say(f"removed the kit's block from {cfg}")
    say("removed app registrations (MCP servers, skills, permission files)")
    if VENV.exists():
        shutil.rmtree(VENV, ignore_errors=True)
        say(f"removed {VENV}")
    save_registered({"files": [], "codex_config": None, "tasks": []})
    if a.remove_data:
        shutil.rmtree(DATA, ignore_errors=True)
        say(f"removed {DATA} (indexes and databases; they can be rebuilt from AI-Workspace)")
    say("uninstall finished. AI-Workspace was not touched. Delete AI-Tools yourself if you want it gone.")


def cmd_status(a) -> None:
    s = load_settings()
    print(json.dumps({"kit": KIT, "root": str(ROOT), "venv": venv_python().exists(), "settings": bool(s),
                      "workspace": s.get("workspace"), "apps": s.get("apps"), "registered": registered()}, indent=2))


def cmd_step(a) -> None:
    steps = {"check": step_check, "settings": lambda: step_settings(a.intake), "venv": step_venv, "packages": step_packages,
             "models": step_models, "workspace": step_workspace, "register": step_register, "tasks": step_tasks,
             "first-run": step_first_run, "test": step_test}
    steps[a.name]()


def cmd_verify_zip(a) -> None:
    got = _sha256(Path(a.zip))
    ok = got == a.sha256.lower()
    with zipfile.ZipFile(a.zip) as z:
        bad = z.testzip()
    print(json.dumps({"sha256": got, "matches": ok, "zip_ok": bad is None}))
    if not ok or bad:
        raise SystemExit(1)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="setup.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("install")
    p.add_argument("--intake", type=Path, required=True)
    p.add_argument("--no-tasks", action="store_true")
    p.set_defaults(fn=cmd_install)
    p = sub.add_parser("repair")
    p.add_argument("--no-tasks", action="store_true")
    p.set_defaults(fn=cmd_repair)
    p = sub.add_parser("update")
    p.add_argument("--no-tasks", action="store_true")
    p.set_defaults(fn=cmd_update)
    sub.add_parser("test").set_defaults(fn=lambda a: step_test())
    p = sub.add_parser("uninstall")
    p.add_argument("--remove-data", action="store_true")
    p.set_defaults(fn=cmd_uninstall)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("step")
    p.add_argument("name", choices=["check", "settings", "venv", "packages", "models", "workspace", "register", "tasks", "first-run", "test"])
    p.add_argument("--intake", type=Path)
    p.set_defaults(fn=cmd_step)
    p = sub.add_parser("verify-zip")
    p.add_argument("zip")
    p.add_argument("sha256")
    p.set_defaults(fn=cmd_verify_zip)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
