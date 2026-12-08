"""Launcher for the scheduled tasks. setup.py copies it to AI-Tools\\run-job.py,
outside app\\, and every "AI Workspace - ..." task runs:

    <AI-Tools>\\.venv\\Scripts\\pythonw.exe "<AI-Tools>\\run-job.py" <job>

with AI-Tools (not app\\) as its working folder, so no task "stands in" app\\
while an update swaps it.

Before starting the job it checks that app\\ is whole. If an update was cut
off (PC shut down, process killed) and left app\\ missing or half-installed,
it puts the previous version back from rollback\\app and leaves a note that
the job turns into a NEEDS-YOU line. Standard library only, and kept small:
it has to work when app\\ doesn't.
"""
import datetime as dt
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "app")
ROLLBACK_APP = os.path.join(ROOT, "rollback", "app")
DATA = os.path.join(ROOT, "data")
STATE = os.path.join(DATA, "update-state.json")
STALE_HOURS = 4  # an update still "in progress" after this long was cut off


def whole(app):
    return all(os.path.isfile(os.path.join(app, *p)) for p in (("setup.py",), ("kit.json",), ("aitools", "jobs.py")))


def note(what):
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "self-heal.json"), "w", encoding="utf-8") as f:
        json.dump({"what": what, "at": dt.datetime.now().isoformat(timespec="seconds")}, f)


def rename(src, dst, tries=10):
    for i in range(tries):
        try:
            os.rename(src, dst)
            return True
        except OSError:
            time.sleep(1 + i)
    return False


def alive(pid):
    if not pid:
        return False
    if os.name == "nt":
        import ctypes

        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def update_state():
    """None, "running" (an updater is working: wait) or "interrupted" (it died part way)."""
    try:
        with open(STATE, encoding="utf-8") as f:
            st = json.load(f)
        age = (time.time() - os.path.getmtime(STATE)) / 3600
    except (OSError, ValueError):
        return None
    if alive(st.get("pid")) and age < STALE_HOURS:
        return "running"
    return "interrupted"


def wait_for_update(limit_s=3 * 3600):
    end = time.time() + limit_s
    while update_state() == "running" and time.time() < end:
        time.sleep(30)


def interrupted_update():
    return update_state() == "interrupted"


def heal():
    if whole(APP) and not interrupted_update():
        return
    if not whole(ROLLBACK_APP):
        return  # nothing to restore from; the job fails and health reports it
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if os.path.exists(APP) and not rename(APP, os.path.join(ROOT, "app.broken-" + stamp)):
        return
    if rename(ROLLBACK_APP, APP):
        cfg = os.path.join(ROOT, "rollback", "config", "settings.json")
        if os.path.isfile(cfg):
            import shutil

            os.makedirs(os.path.join(ROOT, "config"), exist_ok=True)
            shutil.copy2(cfg, os.path.join(ROOT, "config", "settings.json"))
        try:
            os.remove(STATE)
        except OSError:
            pass
        note("A kit update was interrupted, so the previous version was put back")


def main():
    if len(sys.argv) < 2:
        print("usage: run-job.py <job>", file=sys.stderr)
        sys.exit(2)
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    wait_for_update()
    heal()
    sys.path.insert(0, APP)
    from aitools.jobs import main as job_main

    job_main(sys.argv[1:])


if __name__ == "__main__":
    main()
