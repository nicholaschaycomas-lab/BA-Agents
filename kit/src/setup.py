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
import datetime as dt
import platform
import tempfile
import time
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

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
LAUNCHER = ROOT / "run-job.py"  # outside app\, so tasks never stand in the folder an update swaps
KIT_SKILL_MARK = ".ba-ai-kit-skill"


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
    if not CONFIG.exists():
        return {}
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8-sig"))  # -sig: a byte-order mark from PowerShell 5.1
    except json.JSONDecodeError as e:
        raise SystemExit(f"{CONFIG} has a JSON error at line {e.lineno}, column {e.colno}: {e.msg}. Fix that line "
                         f"(or copy back settings.previous.json / rollback\\config\\settings.json) and run this again.")


def save_settings(s: dict) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(s, indent=2), encoding="utf-8")


EMPTY_REG = {"files": [], "skills": [], "mcp_json": [], "claude_settings": {}, "codex_config": None, "tasks": []}


def registered() -> dict:
    p = DATA / "registered.json"
    r = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    return {**json.loads(json.dumps(EMPTY_REG)), **r}


def save_registered(r: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "registered.json").write_text(json.dumps(r, indent=2), encoding="utf-8")


def _decode(b: bytes) -> str:
    """schtasks output: UTF-16 with /XML on some builds, the console code page otherwise."""
    if b.startswith((b"\xff\xfe", b"\xfe\xff")) or b[1:2] == b"\x00":
        return b.decode("utf-16", "replace")
    for enc in ("utf-8", "mbcs" if os.name == "nt" else "latin-1"):
        try:
            return b.decode(enc)
        except (UnicodeDecodeError, LookupError):
            pass
    return b.decode("latin-1")


# ---------------------------------------------------------------- steps
def synced_roots() -> list[str]:
    """Folders that OneDrive (personal, work, and SharePoint libraries synced with it) keeps in sync."""
    roots = [os.environ.get(k) for k in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer")]
    if os.name == "nt":
        try:
            import winreg

            base = r"Software\SyncEngines\Providers\OneDrive"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                        try:
                            roots.append(winreg.QueryValueEx(sub, "MountPoint")[0])
                        except OSError:
                            pass
        except OSError:
            pass
    return [r for r in roots if r]


def in_synced_folder(path: Path) -> bool:
    low = str(path).lower()
    names = ("onedrive", "google drive", "googledrive", "my drive", "dropbox", "icloud", "box\\", "sharepoint")
    if any(m in low for m in names):
        return True
    for r in synced_roots():
        r = str(r).rstrip("\\/").lower()
        if low == r or low.startswith(r + "\\") or low.startswith(r + "/"):
            return True
    return False


def step_check() -> None:
    if sys.version_info[:2] != (3, 12):
        raise SystemExit(f"Python 3.12 is required; this is {sys.version.split()[0]}. Install it with winget (KIT-AGENTS.md step 4).")
    if in_synced_folder(ROOT):
        raise SystemExit("AI-Tools must be on the local disk, outside OneDrive, SharePoint, Google Drive, Dropbox or iCloud "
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
    # An "import" line, all ASCII: Python 3.12 reads .pth files in the Windows code page, which
    # garbles a plain UTF-8 path such as C:\Users\Jose-with-an-accent\..., so aitools would not import.
    line = f"import sys; p = {ascii(str(APP))}; p in sys.path or sys.path.append(p)\n"
    Path(site, "ba_ai_kit.pth").write_text(line, encoding="ascii")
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


def workspace_owner(ws: Path) -> dict:
    p = ws / "data" / "kit-owner.json"
    try:
        return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    except json.JSONDecodeError:
        return {}


def step_workspace(take_over: bool = False) -> None:
    s = load_settings()
    ws = Path(s["workspace"])
    adopt = ws.exists() and any(ws.iterdir())
    ws.mkdir(parents=True, exist_ok=True)
    # One PC runs the kit's jobs for a workspace. A second PC on the same OneDrive would give
    # documents different source IDs and both would rewrite the same generated pages.
    owner, me = workspace_owner(ws), platform.node()
    if owner.get("computer") and owner["computer"].lower() != me.lower() and not take_over:
        raise SystemExit(f"This AI-Workspace is already run by the kit on the computer \"{owner['computer']}\" "
                         f"(since {str(owner.get('since', ''))[:10]}). Two PCs can't both run it. Ask the user: is that "
                         "computer retired or being replaced? If yes, run this again with --take-over-workspace "
                         "(that PC's jobs then stop by themselves).")
    n = _copy_tree(APP / "templates" / "workspace", ws, overwrite=False)
    for sub in ("raw/email/inbox", "raw/email/sent", "raw/email/history", "raw/texts", "raw/calls", "raw/calendar",
                "raw/transcripts", "raw/documents", "raw/notes", "wiki/cases", "wiki/synthesis", "wiki/decisions",
                "Daily To Do", "Dashboard", "exports", "data"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    if owner.get("computer", "").lower() != me.lower() or owner.get("ai_tools") != str(ROOT):
        (ws / "data" / "kit-owner.json").write_text(json.dumps(
            {"computer": me, "ai_tools": str(ROOT), "since": dt.datetime.now().isoformat(timespec="seconds")}, indent=2),
            encoding="utf-8")
    say(f"{'adopted existing' if adopt else 'created'} workspace {ws}; {n} template file(s) added, none overwritten")


def _mcp_entry(name: str) -> dict:
    # PYTHONPATH: the servers start in AI-Workspace (or Codex's folder), not in app\, so they must not
    # depend on the .pth file alone. (No "cwd": a server standing in app\ would block updates.)
    return {"command": str(venv_python()), "args": ["-m", "aitools.mcp_servers", name], "env": {"PYTHONPATH": str(APP)}}


def _load_json_file(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        d = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path} isn't valid JSON (line {e.lineno}): fix it or move it aside, then run setup again. "
                         "Nothing was changed.")
    if not isinstance(d, dict):
        raise SystemExit(f"{path} isn't a JSON object; fix it or move it aside, then run setup again.")
    return d


def _merge_mcp_json(path: Path, reg: dict) -> None:
    """Add the kit's three servers to AI-Workspace\\.mcp.json, keeping the user's own servers."""
    data = _load_json_file(path)
    servers = data.setdefault("mcpServers", {})
    ours_before = str(path) in reg["mcp_json"] or str(path) in reg["files"]
    clash = [n for n in SERVERS if n in servers and not ours_before]
    if clash:
        raise SystemExit(f"{path} already has MCP servers named {clash}. Stop and ask the user.")
    if path.exists() and not ours_before:
        backup = path.with_name(".mcp.before-ba-ai-kit.json")
        if not backup.exists():
            shutil.copy2(path, backup)
    for n in SERVERS:
        servers[n] = _mcp_entry(n)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if str(path) in reg["files"]:
        reg["files"].remove(str(path))  # 0.2.0 registered the whole file
    if str(path) not in reg["mcp_json"]:
        reg["mcp_json"].append(str(path))


def _unmerge_mcp_json(path: Path) -> None:
    if not path.exists():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        say(f"left {path} alone: it isn't valid JSON")
        return
    servers = data.get("mcpServers") or {}
    for n in SERVERS:
        servers.pop(n, None)
    if not servers and set(data) <= {"mcpServers"}:
        path.unlink()
    else:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")


PERM_LISTS = (("permissions", "allow"), ("permissions", "deny"), ("permissions", "additionalDirectories"),
              ("enabledMcpjsonServers",))


def _get_list(d: dict, keys: tuple) -> list:
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    return d.setdefault(keys[-1], [])


def _merge_claude_settings(target: Path, perm: dict, reg: dict) -> None:
    """Add the kit's permission entries to a Claude Code settings.json, keeping the user's own.
    The entries the kit added are recorded so uninstall removes exactly those."""
    key = str(target)
    backup = target.with_name("settings.before-ba-ai-kit.json")
    if key in reg["files"]:  # 0.2.0 replaced the whole file: start again from the user's original
        reg["files"].remove(key)
        cur = _load_json_file(backup) if backup.exists() else {}
    else:
        cur = _load_json_file(target)
        if target.exists() and key not in reg["claude_settings"] and not backup.exists():
            shutil.copy2(target, backup)
    _remove_claude_entries(cur, reg["claude_settings"].get(key) or {})
    added = {}
    for keys in PERM_LISTS:
        want = perm
        for k in keys:
            want = (want or {}).get(k) if isinstance(want, dict) else None
        if not want:
            continue
        have = _get_list(cur, keys)
        new = [x for x in want if x not in have]
        have.extend(new)
        added["/".join(keys)] = new
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    reg["claude_settings"][key] = added


def _remove_claude_entries(cur: dict, added: dict) -> None:
    for path, items in added.items():
        keys = tuple(path.split("/"))
        d = cur
        for k in keys[:-1]:
            d = d.get(k) if isinstance(d, dict) else None
        if isinstance(d, dict) and isinstance(d.get(keys[-1]), list):
            d[keys[-1]] = [x for x in d[keys[-1]] if x not in items]
            if not d[keys[-1]]:
                d.pop(keys[-1])
    if isinstance(cur.get("permissions"), dict) and not cur["permissions"]:
        cur.pop("permissions")


def _unmerge_claude_settings(target: Path, added: dict) -> None:
    if not target.exists():
        return
    try:
        cur = json.loads(target.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        say(f"left {target} alone: it isn't valid JSON")
        return
    _remove_claude_entries(cur, added)
    if cur:
        target.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    else:
        target.unlink()


def _is_kit_skill(folder: Path, reg: dict) -> bool:
    return (folder / KIT_SKILL_MARK).exists() or str(folder) in reg["files"] or str(folder.parent) in reg["files"]


def _install_skills(src: Path, target_root: Path, reg: dict, skipped: list) -> int:
    """Copy each kit skill folder, but never over a same-named skill the user made themselves."""
    n = 0
    for d in sorted(src.iterdir()):
        t = target_root / d.name
        if t.exists() and not _is_kit_skill(t, reg):
            skipped.append(str(t))
            continue
        if t.exists():
            shutil.rmtree(t)
        shutil.copytree(d, t)
        (t / KIT_SKILL_MARK).write_text(f"Installed by the BA AI Kit {KIT['version']}; removed by setup.py uninstall.\n",
                                        encoding="utf-8")
        if str(t) not in reg["skills"]:
            reg["skills"].append(str(t))
        n += 1
    return n


def _render_perm() -> dict:
    perm = json.loads((APP / "permissions" / "claude" / "settings.json").read_text(encoding="utf-8"))
    j = lambda p: str(p).replace("\\", "\\\\")  # noqa: E731 - escape for the JSON text
    return json.loads(json.dumps(perm).replace("{{VENV_PY}}", j(venv_python())).replace("{{APP}}", j(APP))
                      .replace("{{DATA}}", j(DATA)))


def step_register() -> None:
    s = load_settings()
    ws = Path(s["workspace"])
    reg = registered()
    skipped: list[str] = []
    if "claude" in s["apps"]:
        # Project scope: the user works in Claude Code with AI-Workspace as the folder.
        _merge_mcp_json(ws / ".mcp.json", reg)
        perm = _render_perm()
        _merge_claude_settings(ws / ".claude" / "settings.json", perm, reg)
        if APP == ROOT / "app":  # the kit's own folder (tests use a throwaway root and must not touch the app folder)
            (APP / ".claude").mkdir(exist_ok=True)
            (APP / ".claude" / "settings.json").write_text(json.dumps(perm, indent=2), encoding="utf-8")
        legacy = str(ws / ".claude" / "skills")
        n = _install_skills(APP / "skills" / "claude", ws / ".claude" / "skills", reg, skipped)
        if legacy in reg["files"]:
            reg["files"].remove(legacy)  # 0.2.0 registered (and uninstall deleted) the whole folder
        say(f"Claude Code: 3 MCP servers added to {ws / '.mcp.json'}, permissions merged into "
            f"{ws / '.claude' / 'settings.json'}, {n} skill(s) in {ws / '.claude' / 'skills'}")
    if "codex" in s["apps"]:
        codex_home = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
        codex_home.mkdir(parents=True, exist_ok=True)
        cfg = codex_home / "config.toml"
        text = cfg.read_text(encoding="utf-8-sig") if cfg.exists() else ""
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
            lines += [f"[mcp_servers.{n}]", f"command = {json.dumps(e['command'])}", f"args = {json.dumps(e['args'])}",
                      f"env = {{ PYTHONPATH = {json.dumps(e['env']['PYTHONPATH'])} }}", ""]
        lines.append(BLOCK_END)
        cfg.write_text((text.rstrip() + "\n\n" if text.strip() else "") + "\n".join(lines) + "\n", encoding="utf-8")
        reg["codex_config"] = str(cfg)
        rules = codex_home / "rules" / "ba-ai-kit.rules"
        rules.parent.mkdir(parents=True, exist_ok=True)
        rules.write_text((APP / "permissions" / "codex" / "ba-ai-kit.rules.txt").read_text(encoding="utf-8")
                         .replace("{{VENV_PY}}", str(venv_python()).replace("\\", "\\\\")), encoding="utf-8")
        if str(rules) not in reg["files"]:
            reg["files"].append(str(rules))
        # Codex reads skills from .agents/skills (in the folder it is opened in, and in the
        # home folder); older versions read ~/.codex/skills. Install to all three.
        skill_dirs = [ws / ".agents" / "skills", HOME / ".agents" / "skills", codex_home / "skills"]
        n = 0
        for target in skill_dirs:
            n = _install_skills(APP / "skills" / "codex", target, reg, skipped)
        for f in list(reg["files"]):  # 0.2.0 listed skill folders as plain files
            if f in reg["skills"]:
                reg["files"].remove(f)
        say(f"Codex: 3 MCP servers in {cfg}, permission rules in {rules}, {n} skill(s) in "
            f"{', '.join(str(d) for d in skill_dirs)}")
    if skipped:
        say(f"warning: kept the user's own skill folder(s) with the same name as a kit skill: {', '.join(skipped)}. "
            "Tell the user; the kit's version of those skills is not installed there.")
    reg["files"] = sorted(set(reg["files"]))
    save_registered(reg)


def _unregister_apps(reg: dict) -> None:
    """Remove exactly what the kit added to the apps' folders and settings (used by uninstall and set-workspace)."""
    for p in reg.get("mcp_json", []):
        _unmerge_mcp_json(Path(p))
    for target, added in (reg.get("claude_settings") or {}).items():
        _unmerge_claude_settings(Path(target), added)
    for f in reg.get("skills", []):
        p = Path(f)
        if p.is_dir() and _is_kit_skill(p, reg):
            shutil.rmtree(p, ignore_errors=True)
    for f in reg.get("files", []):
        p = Path(f)
        if p.name == "settings.json" and p.parent.name == ".claude":  # 0.2.0 replaced the whole file
            backup = p.with_name("settings.before-ba-ai-kit.json")
            if backup.exists():
                shutil.copy2(backup, p)
                backup.unlink()
            elif p.exists():
                p.unlink()
        elif p.name == ".mcp.json":
            _unmerge_mcp_json(p)
        elif p.is_dir():
            if p.name == "skills":  # 0.2.0 registered the whole skills folder: remove only kit skills in it
                for d in (APP / "skills" / "claude").iterdir():
                    shutil.rmtree(p / d.name, ignore_errors=True)
            elif (p / "SKILL.md").exists():
                shutil.rmtree(p, ignore_errors=True)
        elif p.exists():
            p.unlink()
    for p in reg.get("claude_settings") or {}:  # backups of the user's own settings are no longer needed
        b = Path(p).with_name("settings.before-ba-ai-kit.json")
        if b.exists() and Path(p).exists():
            b.unlink()
    cfg = reg.get("codex_config")
    if cfg and Path(cfg).exists():
        text = Path(cfg).read_text(encoding="utf-8-sig")
        if BLOCK_START in text:
            head, _, rest = text.partition(BLOCK_START)
            Path(cfg).write_text(head.rstrip() + "\n" + rest.partition(BLOCK_END)[2].lstrip("\n"), encoding="utf-8")
            say(f"removed the kit's block from {cfg}")


def _task_xml(job: str, times: list[str], weekdays_only: bool, wake: bool) -> str:
    # No <UserId>: with InteractiveToken the task runs as whoever registers it, so it
    # doesn't depend on USERDOMAIN (which reads "AzureAD" on Entra-joined PCs). P1 confirms.
    # The task starts AI-Tools\run-job.py with AI-Tools as its folder, never app\ (updates swap app\).
    x = escape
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
    limit = "PT4H" if job == "update" else "PT2H"
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>BA AI Kit job: {x(job)}. Made by AI-Tools\\app\\setup.py; removed by setup.py uninstall.</Description></RegistrationInfo>
  <Triggers>{''.join(trig)}</Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <WakeToRun>{'true' if wake else 'false'}</WakeToRun>
    <ExecutionTimeLimit>{limit}</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec><Command>{x(str(venv_python(windowed=True)))}</Command><Arguments>{x(f'"{LAUNCHER}" {job}')}</Arguments><WorkingDirectory>{x(str(ROOT))}</WorkingDirectory></Exec></Actions>
</Task>
"""


def _clock(hhmm: str, plus_minutes: int = 0) -> str:
    h, m = map(int, hhmm.split(":"))
    total = (h * 60 + m + plus_minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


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
        tasks.append((TASK_PREFIX + "AI job", "ai", [_clock(sch.get("todo_time", "07:45"), 5)], False))
    return tasks


def existing_kit_tasks() -> list[str]:
    """Every "AI Workspace - ..." task in Task Scheduler (also ones an older kit made and forgot)."""
    if os.name != "nt":
        return []
    r = subprocess.run(["schtasks", "/Query", "/FO", "CSV", "/NH"], capture_output=True)
    import csv
    import io

    names = set()
    for row in csv.reader(io.StringIO(_decode(r.stdout))):
        if row and row[0].lstrip("\\").startswith(TASK_PREFIX) and "\\" not in row[0].lstrip("\\"):
            names.add(row[0].lstrip("\\"))
    return sorted(names)


def install_launcher() -> None:
    shutil.copy2(APP / "run_job.py", LAUNCHER)


def step_tasks(only: str | None = None) -> None:
    install_launcher()
    if os.name != "nt":
        say("not Windows: scheduled tasks skipped")
        return
    s = load_settings()
    reg = registered()
    tdir = DATA / "tasks"
    tdir.mkdir(parents=True, exist_ok=True)
    plan = planned_tasks(s)
    for name, job, times, weekdays in plan:
        if only and job != only:
            continue
        xml = tdir / f"{job}.xml"
        xml.write_text(_task_xml(job, times, weekdays, wake=False), encoding="utf-16")
        run(["schtasks", "/Create", "/TN", name, "/XML", xml, "/F"])
        if name not in reg["tasks"]:
            reg["tasks"].append(name)
        say(f"scheduled task \"{name}\": {', '.join(times)}{' weekdays' if weekdays else ' daily'}"
            f"; runs as you, not elevated; catches up if the PC was off")
    if not only:  # a task that is no longer wanted (AI job off, updates off, renamed) is removed, not left running
        wanted = {n for n, *_ in plan}
        for name in sorted(set(reg["tasks"]) | set(existing_kit_tasks())):
            if name not in wanted:
                subprocess.run(["schtasks", "/Delete", "/TN", name, "/F"], capture_output=True)
                say(f"removed scheduled task \"{name}\" (no longer wanted)")
        reg["tasks"] = sorted(wanted)
    save_registered(reg)


def step_first_run() -> None:
    install_launcher()
    for job in ("import", "comms", "todo-brief", "health"):
        r = subprocess.run([str(venv_python()), str(LAUNCHER), job], capture_output=True, text=True, cwd=str(ROOT),
                           encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        say(f"ran {job}: {(r.stdout or r.stderr).strip()[-400:]}")
    r = subprocess.run([str(venv_python()), "-m", "aitools.update", "check"], capture_output=True, text=True, cwd=str(ROOT),
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONPATH": str(APP), "PYTHONIOENCODING": "utf-8"})
    say(f"update check: {(r.stdout or r.stderr).strip()[-300:]}")


def step_test() -> None:
    py = venv_python() if venv_python().exists() else Path(sys.executable)
    missing = subprocess.run([str(py), "-c", "import pypdf, docx"], capture_output=True, text=True)
    if missing.returncode != 0:
        raise SystemExit(f"Tests need the kit's packages, which {py} doesn't have ({missing.stderr.strip().splitlines()[-1:]}). "
                         "Run setup.py repair (or, in CI, pip install -r requirements.lock) first.")
    with tempfile.TemporaryDirectory(prefix="aikit-test-") as tmp:
        env = {**os.environ, "AITOOLS_ROOT": tmp, "AITOOLS_HOME": tmp, "PYTHONPATH": str(APP), "PYTHONIOENCODING": "utf-8"}
        env.pop("AITOOLS_LOCK_HELD", None)
        r = subprocess.run([str(py), "-m", "unittest", "discover", "-s", str(APP / "tests"), "-t", str(APP), "-v"],
                           capture_output=True, text=True, env=env, cwd=str(APP), encoding="utf-8", errors="replace")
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
    step_workspace(take_over=a.take_over_workspace)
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
    step_workspace(take_over=getattr(a, "take_over_workspace", False))
    step_register()
    if not a.no_tasks:
        step_tasks()
    else:
        install_launcher()
    step_test()
    say("repair finished")


def cmd_set_workspace(a) -> None:
    """The user moved AI-Workspace: point the kit at the new place and move its registrations there."""
    new = Path(a.path).expanduser()
    if not new.is_dir():
        raise SystemExit(f"{new} is not a folder. Move AI-Workspace first, then run this with its new path.")
    reg = registered()
    s = load_settings()
    old = s.get("workspace")
    _unregister_apps(reg)
    if old and Path(old) != new:
        # the moved folder carries the kit's entries with it: take those out too, then register afresh
        moved = json.loads(json.dumps(reg).replace(json.dumps(str(old))[1:-1], json.dumps(str(new))[1:-1]))
        moved["codex_config"] = None
        _unregister_apps(moved)
    save_registered({**reg, "mcp_json": [], "claude_settings": {}, "skills": [],
                     "files": [f for f in reg["files"] if f.endswith(".rules")]})
    s["workspace"] = str(new)
    save_settings(s)
    step_workspace(take_over=True)
    step_register()
    say(f"workspace moved: {old} -> {new}. The scheduled jobs use the new place from their next run.")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _rename(src: Path, dst: Path, tries: int = 6) -> bool:
    """os.rename only, retried: Defender or an indexer can hold a file for a moment. Never copy-then-delete,
    which on Windows can empty a folder that is in use and then fail (that is how 0.2.0 could lose app\\)."""
    for i in range(tries):
        try:
            os.rename(src, dst)
            return True
        except OSError:
            if i < tries - 1:
                time.sleep(1 + i)
    return False


def _snapshot_databases(dest: Path) -> list[str]:
    """Consistent copies of the kit's databases (SQLite backup API), so a version that changes them can be undone."""
    import sqlite3

    done = []
    dbs = sorted(DATA.glob("*.db")) if DATA.exists() else []
    need = sum(p.stat().st_size for p in dbs)
    if dbs and shutil.disk_usage(str(ROOT)).free < 2 * need + (1 << 30):
        say("warning: not enough free disk space to keep a copy of the databases before this update")
        return done
    dest.mkdir(parents=True, exist_ok=True)
    for p in dbs:
        src = sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True, timeout=60)
        dst = sqlite3.connect(str(dest / p.name))
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
        done.append(p.name)
    return done


def _write_state(phase: str, **info) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "update-state.json").write_text(json.dumps(
        {"phase": phase, "pid": os.getpid(), "to": KIT["version"], "at": dt.datetime.now().isoformat(timespec="seconds"),
         **info}, indent=2), encoding="utf-8")


def _clear_state() -> None:
    try:
        (DATA / "update-state.json").unlink()
    except FileNotFoundError:
        pass


_test_repairs = 0


def _repair_live(live: Path, no_tasks: bool) -> int:
    global _test_repairs
    if os.environ.get("AITOOLS_TEST_REPAIR_EXIT") is not None and os.environ.get("AITOOLS_ROOT"):
        # tests: stand in for the (slow, networked) repair; "1,0" = the new kit fails, the old one passes
        codes = os.environ["AITOOLS_TEST_REPAIR_EXIT"].split(",")
        _test_repairs += 1
        return int(codes[min(_test_repairs, len(codes)) - 1])
    return subprocess.run([sys.executable, str(live / "setup.py"), "repair"] + (["--no-tasks"] if no_tasks else []),
                          cwd=str(ROOT)).returncode


def cmd_update(a) -> None:
    """Run from the NEW kit, extracted to AI-Tools\\staging\\app.

    1. Copy the new kit to app.new and save config\\ and the databases in rollback\\ (nothing live touched yet).
    2. Swap with two renames: app -> rollback\\app, app.new -> app. If app\\ is in use, stop: nothing changed.
    3. Run the new kit's repair (packages, registrations, tests). If it fails, swap back and repair the old one.
    data\\update-state.json says where it got to; if the PC dies part way, AI-Tools\\run-job.py puts the old
    version back before the next job runs.
    """
    step_check()
    live = ROOT / "app"
    if APP == live:
        raise SystemExit("Run update from the new kit (extracted to AI-Tools\\staging\\app), not from AI-Tools\\app.")
    os.chdir(ROOT)
    os.environ["AITOOLS_ROOT"] = str(ROOT)
    sys.path.insert(0, str(APP))
    from aitools.common import LockBusy, job_lock

    try:
        with job_lock(wait_seconds=float(os.environ.get("AITOOLS_UPDATE_LOCK_WAIT", 15 * 60))):
            _update(a, live)
    except LockBusy as e:
        raise SystemExit(f"Update not started: {e}. Nothing changed; try again later.")


def _update(a, live: Path) -> None:
    old_version = (json.loads((live / "kit.json").read_text(encoding="utf-8")).get("version")
                   if (live / "kit.json").exists() else None)
    new = ROOT / "app.new"
    if new.exists():
        shutil.rmtree(new)
    shutil.copytree(APP, new, ignore=shutil.ignore_patterns("__pycache__"))
    if ROLLBACK.exists():
        shutil.rmtree(ROLLBACK, ignore_errors=True)
        if ROLLBACK.exists() and not _rename(ROLLBACK, ROOT / f"rollback.old-{dt.datetime.now():%Y%m%d%H%M%S}"):
            shutil.rmtree(new, ignore_errors=True)
            raise SystemExit("Update not started: the old rollback folder is in use. Nothing changed; try again later.")
    ROLLBACK.mkdir(parents=True)
    if CONFIG.parent.exists():
        shutil.copytree(CONFIG.parent, ROLLBACK / "config")
    dbs = _snapshot_databases(ROLLBACK / "data")
    _write_state("swapping", **{"from": old_version})
    if live.exists() and not _rename(live, ROLLBACK / "app"):
        shutil.rmtree(new, ignore_errors=True)
        _clear_state()
        raise SystemExit("Update not started: AI-Tools\\app is in use (a terminal, File Explorer or a job is open in it). "
                         "Nothing changed; it will try again next night.")
    if not _rename(new, live):
        if (ROLLBACK / "app").exists():
            _rename(ROLLBACK / "app", live)
        _clear_state()
        raise SystemExit("Update stopped: couldn't put the new version in place; the previous version is still installed.")
    say(f"saved the previous version ({old_version}) and {len(dbs)} database copy(ies) in {ROLLBACK}; "
        f"installed kit {KIT['version']} to {live}")
    _write_state("repairing", **{"from": old_version})
    if _repair_live(live, a.no_tasks) == 0:
        s = load_settings()
        s["kit_version"] = KIT["version"]
        save_settings(s)
        _clear_state()
        say(f"update finished: kit {KIT['version']}; previous version kept in {ROLLBACK} until the next update")
        return
    say("update failed its checks; restoring the previous version")
    _write_state("rolling-back", **{"from": old_version})
    failed = ROOT / f"app.failed-{dt.datetime.now():%Y%m%d%H%M%S}"
    if not (_rename(live, failed) and _rename(ROLLBACK / "app", live)):
        # leave update-state.json: run-job.py sees a dead updater and restores rollback\app before the next job
        raise SystemExit("Update failed and the previous version could not be put back right now. The next scheduled "
                         "job will put it back by itself. Tell the user and the site contact.")
    if (ROLLBACK / "config").exists():
        for f in (ROLLBACK / "config").iterdir():
            if f.is_file():
                shutil.copy2(f, CONFIG.parent / f.name)
    r = _repair_live(live, a.no_tasks)
    shutil.rmtree(failed, ignore_errors=True)
    _clear_state()
    if r != 0:
        raise SystemExit(f"Update failed; the previous version ({old_version}) is back in place, but its own repair also "
                         "failed. Run setup.py repair from AI-Tools\\app and read the error. Tell the user and the site contact.")
    raise SystemExit(f"Update to {KIT['version']} failed its checks and was rolled back to {old_version}. "
                     "Nothing in AI-Workspace was changed. Tell the user and the site contact.")


def cmd_uninstall(a) -> None:
    reg = registered()
    if os.name == "nt":
        for t in sorted(set(reg.get("tasks", [])) | set(existing_kit_tasks())):
            subprocess.run(["schtasks", "/Delete", "/TN", t, "/F"], capture_output=True)
            say(f"removed scheduled task \"{t}\"")
    _unregister_apps(reg)
    say("removed the kit's app registrations (its MCP servers, skills and permission entries; the user's own are kept)")
    if VENV.exists():
        shutil.rmtree(VENV, ignore_errors=True)
        say(f"removed {VENV}")
    LAUNCHER.unlink(missing_ok=True)
    save_registered(json.loads(json.dumps(EMPTY_REG)))
    if a.remove_data or a.purge:
        shutil.rmtree(DATA, ignore_errors=True)
        say(f"removed {DATA} (indexes and databases, including every imported email and text; they can be rebuilt "
            "from AI-Workspace)")
    if a.purge:
        for name in ("config", "rollback", "staging", "downloads", "app.new"):
            shutil.rmtree(ROOT / name, ignore_errors=True)
        for p in list(ROOT.glob("app.failed-*")) + list(ROOT.glob("app.broken-*")) + list(ROOT.glob("rollback.old-*")):
            shutil.rmtree(p, ignore_errors=True)
        say("removed settings (including any calendar link), the saved previous version, downloads and staging")
    else:
        say(f"kept {CONFIG.parent} (settings, including any calendar link) and {ROLLBACK}; "
            "run uninstall --purge to remove them too")
    say("uninstall finished. AI-Workspace's own files were not touched. Delete the AI-Tools folder yourself "
        "if you want it gone.")


def cmd_status(a) -> None:
    s = load_settings()
    print(json.dumps({"kit": KIT, "root": str(ROOT), "venv": venv_python().exists(), "settings": bool(s),
                      "workspace": s.get("workspace"), "apps": s.get("apps"), "registered": registered()}, indent=2))


def cmd_step(a) -> None:
    steps = {"check": step_check, "settings": lambda: step_settings(a.intake), "venv": step_venv, "packages": step_packages,
             "models": step_models, "workspace": lambda: step_workspace(take_over=a.take_over_workspace), "register": step_register, "tasks": step_tasks,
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
    p.add_argument("--take-over-workspace", action="store_true",
                   help="the workspace was run by another (retired) PC; this PC takes over")
    p.set_defaults(fn=cmd_install)
    p = sub.add_parser("repair")
    p.add_argument("--no-tasks", action="store_true")
    p.add_argument("--take-over-workspace", action="store_true")
    p.set_defaults(fn=cmd_repair)
    p = sub.add_parser("set-workspace")
    p.add_argument("path")
    p.set_defaults(fn=cmd_set_workspace)
    p = sub.add_parser("update")
    p.add_argument("--no-tasks", action="store_true")
    p.set_defaults(fn=cmd_update)
    sub.add_parser("test").set_defaults(fn=lambda a: step_test())
    p = sub.add_parser("uninstall")
    p.add_argument("--remove-data", action="store_true")
    p.add_argument("--purge", action="store_true", help="also remove data, settings, the saved previous version and downloads")
    p.set_defaults(fn=cmd_uninstall)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("step")
    p.add_argument("name", choices=["check", "settings", "venv", "packages", "models", "workspace", "register", "tasks", "first-run", "test"])
    p.add_argument("--take-over-workspace", action="store_true")
    p.add_argument("--intake", type=Path)
    p.set_defaults(fn=cmd_step)
    p = sub.add_parser("verify-zip")
    p.add_argument("zip")
    p.add_argument("sha256")
    p.set_defaults(fn=cmd_verify_zip)
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console must not crash on a path it can't show
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    a.fn(a)


if __name__ == "__main__":
    main()
