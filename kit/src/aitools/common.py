"""Paths, settings, run logging and small helpers shared by every aitools job.

Layout (plan section 2):
    <AI-Tools>\\app\\        this kit (replaced whole on update)
    <AI-Tools>\\config\\settings.json
    <AI-Tools>\\data\\       databases, indexes, run state, logs
    <AI-Workspace>\\         the user's material (path in settings.json)

The AI-Tools root is found from this file's location (app\\aitools\\common.py),
or from the AITOOLS_ROOT environment variable (tests use it).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import traceback
from pathlib import Path

LEAD_NOTE = "Machine output. Treat it as a lead and check the source page before relying on it."
SSN_RE = re.compile(r"(?<!\d)(\d{3})[- ]?(\d{2})[- ]?(\d{4})(?!\d)")
SSN_STRICT_RE = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")


def tools_root() -> Path:
    env = os.environ.get("AITOOLS_ROOT")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


def app_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def config_path() -> Path:
    return tools_root() / "config" / "settings.json"


def data_dir() -> Path:
    d = tools_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


DEFAULTS: dict = {
    "kit_version": None,
    "workspace": None,
    "apps": [],
    "primary_app": None,
    "user_name": "",
    "local_number": "",
    "employers": [],
    "outlook": {"power_automate": None, "calendar_source": "unknown"},
    "phone": {"type": "unknown", "work_numbers": [], "personal_numbers": [], "personal_contacts": []},
    "features": {"ocr": False, "transcribe": False, "ollama": False, "discipline_screen": False},
    "schedule": {"pc_on_overnight": False, "import_time": "07:30", "todo_time": "07:45",
                 "comms_times": ["08:00", "12:00", "16:00"], "health_time": "07:40"},
}


def _merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_settings() -> dict:
    p = config_path()
    if p.exists():
        return _merge(DEFAULTS, json.loads(p.read_text(encoding="utf-8")))
    return json.loads(json.dumps(DEFAULTS))


def save_settings(s: dict) -> None:
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    write_json(p, s)


def workspace() -> Path:
    s = load_settings()
    if not s.get("workspace"):
        raise SystemExit("No workspace set. Run setup.py install first.")
    return Path(s["workspace"])


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def today() -> dt.date:
    return dt.date.today()


def mask_ssn(text: str) -> str:
    """Replace anything shaped like an SSN (123-45-6789) with [SSN on file]."""
    return SSN_STRICT_RE.sub("[SSN on file]", text)


def slug(text: str, n: int = 60) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return s[:n] or "item"


def log_run(job: str, status: str, **info) -> dict:
    """Append one line to data/runs.jsonl and update data/state.json (health reads both)."""
    rec = {"job": job, "status": status, "at": now().isoformat(timespec="seconds"), **info}
    with open(data_dir() / "runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    state = read_json(data_dir() / "state.json", {}) or {}
    state[job] = rec
    write_json(data_dir() / "state.json", state)
    return rec


def run_job(job: str, fn, *args, **kwargs):
    """Run fn, log success or failure, return its result. Used by every scheduled entry point."""
    try:
        result = fn(*args, **kwargs) or {}
        log_run(job, "ok", **(result if isinstance(result, dict) else {"result": str(result)}))
        return result
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 - recorded for the health report
        log_run(job, "error", error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-2000:])
        if sys.stderr and sys.stderr.isatty():
            traceback.print_exc()
        return {"error": str(e)}


def add_needs_you(item: str, section: str = "Setup") -> None:
    """Add one line to AI-Workspace/NEEDS-YOU.md unless it is already there."""
    p = workspace() / "NEEDS-YOU.md"
    text = p.read_text(encoding="utf-8") if p.exists() else "# Needs you\n\nSteps only you can do. The To Do list and dashboard show this file.\n"
    line = f"- [ ] {item}"
    if line in text:
        return
    if f"## {section}" not in text:
        text = text.rstrip() + f"\n\n## {section}\n"
    head, _, tail = text.partition(f"## {section}\n")
    text = head + f"## {section}\n" + line + "\n" + tail
    p.write_text(text, encoding="utf-8")


def open_needs_you() -> list[str]:
    try:
        p = workspace() / "NEEDS-YOU.md"
    except SystemExit:
        return []
    if not p.exists():
        return []
    return [ln[6:].strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("- [ ] ")]
