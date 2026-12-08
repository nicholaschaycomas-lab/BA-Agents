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
import time
import traceback
from contextlib import contextmanager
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


class SettingsError(RuntimeError):
    """config/settings.json exists but can't be read (a typo, or a hand edit that broke the JSON)."""


def load_settings() -> dict:
    p = config_path()
    if p.exists():
        try:
            # utf-8-sig: Windows PowerShell 5.1 and Notepad can save a byte-order mark
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise SettingsError(f"{p} can't be read ({e}). Fix it with `python -m aitools.settings check`, "
                                "or restore AI-Tools\\rollback\\config\\settings.json.") from e
        if not isinstance(data, dict):
            raise SettingsError(f"{p} must hold one JSON object {{...}}")
        return _merge(DEFAULTS, data)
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
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # a name per process, so two writers never share a temp file
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    replace_with_retry(tmp, path)


def replace_with_retry(src: Path, dst: Path, tries: int = 20) -> None:
    """os.replace, retried: on Windows it fails while another process (a reader, Defender) has dst open."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.25)


def read_json(path: Path, default=None):
    """Read a JSON file the kit itself writes. Missing or unreadable gives `default`."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return default


def load_json_strict(path: Path, default=None):
    """Read a JSON file that people or agents edit by hand. Missing gives `default`;
    broken JSON raises ValueError with the line and column, so it is reported, never read as empty."""
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as e:
        raise ValueError(f"{p.name} is not UTF-8 text ({e})") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"{p.name} has a JSON error at line {e.lineno}, column {e.colno}: {e.msg}") from e


# ---------------------------------------------------------------- one job at a time
class LockBusy(RuntimeError):
    """Another kit job held the lock for longer than this job was willing to wait."""


LOCK_ENV = "AITOOLS_LOCK_HELD"


def _try_lock(f) -> bool:
    try:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(f) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


@contextmanager
def job_lock(wait_seconds: float = 90 * 60, poll: float = 5.0):
    """Run kit jobs one at a time (data/jobs.lock).

    When the PC wakes, every missed task starts at once; without this they
    raced on state.json, the catalog and the reading queue, and the updater
    could not move app\ while a job stood in it. The lock is released when
    the process ends, even if it crashes. Processes started while it is held
    (setup.py update, the AI job's own tool calls) inherit AITOOLS_LOCK_HELD
    and don't wait for themselves.
    """
    if os.environ.get(LOCK_ENV) == "1":
        yield
        return
    f = open(data_dir() / "jobs.lock", "a+b")
    deadline = time.monotonic() + wait_seconds
    try:
        while not _try_lock(f):
            if time.monotonic() >= deadline:
                raise LockBusy(f"another kit job was still running after {wait_seconds / 60:.0f} minutes")
            time.sleep(poll)
        os.environ[LOCK_ENV] = "1"
        try:
            yield
        finally:
            os.environ.pop(LOCK_ENV, None)
            _unlock(f)
    finally:
        f.close()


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


def run_job(job: str, fn, *args, lock_wait: float = 90 * 60, **kwargs):
    """Run fn under the job lock, log success or failure, return its result. Used by every scheduled entry point."""
    try:
        with job_lock(lock_wait):
            result = fn(*args, **kwargs) or {}
            log_run(job, "ok", **(result if isinstance(result, dict) else {"result": str(result)}))
        return result
    except LockBusy as e:
        log_run(job, "skipped", error=str(e))
        return {"skipped": str(e)}
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 - recorded for the health report
        log_run(job, "error", error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-2000:])
        if sys.stderr and sys.stderr.isatty():
            traceback.print_exc()
        return {"error": str(e)}


def _needs_you_text(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig") if p.exists() else "# Needs you\n\nSteps only you can do. The To Do list and dashboard show this file.\n"


def clear_needs_you(prefix: str) -> int:
    """Remove open lines that start with `prefix` (the kit's own notices, once they no longer apply)."""
    try:
        p = workspace() / "NEEDS-YOU.md"
    except SystemExit:
        return 0
    if not p.exists():
        return 0
    lines = _needs_you_text(p).splitlines(keepends=True)
    keep = [ln for ln in lines if not ln.startswith("- [ ] " + prefix)]
    if len(keep) != len(lines):
        p.write_text("".join(keep), encoding="utf-8")
    return len(lines) - len(keep)


def add_needs_you(item: str, section: str = "Setup", replace_prefix: str | None = None) -> None:
    """Add one line to AI-Workspace/NEEDS-YOU.md unless it is already there.
    replace_prefix: first remove older open lines starting with it (a notice whose numbers changed)."""
    p = workspace() / "NEEDS-YOU.md"
    line = f"- [ ] {item}"
    if replace_prefix and line not in _needs_you_text(p):
        clear_needs_you(replace_prefix)
    text = _needs_you_text(p)
    if line in text:
        return
    if f"## {section}" not in text:
        text = text.rstrip() + f"\n\n## {section}\n"
    head, _, tail = text.partition(f"## {section}\n")
    text = head + f"## {section}\n" + line + "\n" + tail
    p.write_text(text, encoding="utf-8")


def open_needs_you(ws: Path | None = None) -> list[str]:
    try:
        p = Path(ws or workspace()) / "NEEDS-YOU.md"
    except (SystemExit, SettingsError):
        return []
    if not p.exists():
        return []
    return [ln[6:].strip() for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.startswith("- [ ] ")]
