"""Automatic kit updates (new in 0.2.0).

Each night the "AI Workspace - Update" task asks GitHub for the newest kit
release. If it is newer than the installed kit:

  1. download ba-ai-kit-<version>.zip and its .sha256 from the release;
  2. check the SHA-256 (a mismatch stops everything; nothing is changed);
  3. unpack to AI-Tools\\staging and run the new kit's `setup.py update`,
     which keeps the current version in AI-Tools\\rollback, installs the new
     one, re-runs the tests, and restores the old version if they fail.

AI-Workspace (the user's files) is never touched. The result goes to
data/update.json, the health report and the dashboard.

Settings (config/settings.json, "updates"):
  mode: "auto" (default during the test period), "notify" (only tell the
        user an update is ready: they say "update my workspace"), or "off".
  repo: GitHub repository that publishes kit releases.
The release is made by .github/workflows/kit-release.yml from a `kit-v*`
tag, so what users receive is always a tested, hash-stamped build.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from .common import add_needs_you, app_dir, data_dir, load_settings, now, read_json, run_job, sha256_file, tools_root, write_json

DEFAULT_REPO = "nicholaschaycomas-lab/BA-Agents"
UA = {"User-Agent": "BA-AI-Kit-updater", "Accept": "application/vnd.github+json"}


def installed_version() -> str:
    meta = read_json(app_dir() / "kit.json", {}) or {}
    return meta.get("version", "0.0.0")


def vtuple(v: str) -> tuple:
    nums = re.findall(r"\d+", (v or "").split("+")[0].split("-")[0])
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def _get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def latest_release(repo: str, fetch=_get) -> dict | None:
    """The newest published (not draft, not pre-release) release with a kit zip."""
    data = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases?per_page=20"))
    best = None
    for rel in data:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
        zips = [n for n in assets if re.fullmatch(r"ba-ai-kit-[\w.\-]+\.zip", n)]
        if not zips:
            continue
        version = zips[0][len("ba-ai-kit-"):-len(".zip")]
        sha_name = zips[0] + ".sha256"
        if sha_name not in assets:
            sha_name = f"ba-ai-kit-{version}.sha256"
        if sha_name not in assets:
            continue
        cand = {"version": version, "zip": assets[zips[0]], "sha256_url": assets[sha_name], "tag": rel.get("tag_name")}
        if best is None or vtuple(version) > vtuple(best["version"]):
            best = cand
    return best


def check(fetch=_get) -> dict:
    s = load_settings()
    cfg = s.get("updates", {}) or {}
    mode = cfg.get("mode", "auto")
    out = {"checked": now().isoformat(timespec="seconds"), "installed": installed_version(), "mode": mode}
    if mode == "off":
        out["result"] = "off"
        write_json(data_dir() / "update.json", out)
        return out
    try:
        rel = latest_release(cfg.get("repo") or DEFAULT_REPO, fetch)
    except Exception as e:  # noqa: BLE001 - offline, rate-limited: try again tomorrow
        out.update(result="check-failed", error=f"{type(e).__name__}: {e}")
        write_json(data_dir() / "update.json", out)
        return out
    if not rel:
        out["result"] = "no-release"
    elif vtuple(rel["version"]) <= vtuple(out["installed"]):
        out.update(result="up-to-date", latest=rel["version"])
    else:
        out.update(result="available", latest=rel["version"])
    write_json(data_dir() / "update.json", out)
    if rel and out["result"] == "available":
        out["release"] = rel
    return out


def download(rel: dict, fetch=_get) -> Path:
    dl = tools_root() / "downloads"
    dl.mkdir(parents=True, exist_ok=True)
    zpath = dl / f"ba-ai-kit-{rel['version']}.zip"
    zpath.write_bytes(fetch(rel["zip"], timeout=600))
    expected = fetch(rel["sha256_url"]).decode("utf-8", "replace").split()[0].strip().lower()
    got = sha256_file(zpath)
    if got != expected:
        zpath.unlink(missing_ok=True)
        raise RuntimeError(f"downloaded kit hash {got[:12]}… does not match the release's {expected[:12]}…; nothing changed")
    with zipfile.ZipFile(zpath) as z:
        if z.testzip() is not None:
            raise RuntimeError("downloaded kit zip is damaged; nothing changed")
        bad = [n for n in z.namelist() if n.startswith(("/", "\\")) or ".." in Path(n).parts or not n.startswith("app/")]
        if bad:
            raise RuntimeError(f"unexpected paths in the kit zip ({bad[:3]}); nothing changed")
    return zpath


def kit_python() -> Path:
    venv = tools_root() / ".venv"
    exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return exe if exe.exists() else Path(sys.executable)


def apply(zpath: Path) -> dict:
    root = tools_root()
    staging = root / "staging"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(staging)
    # Windows can't move a folder that a process is "standing in": leave app\ first.
    os.chdir(root)
    log = data_dir() / "logs"
    log.mkdir(parents=True, exist_ok=True)
    out = log / f"update-{now().strftime('%Y%m%d-%H%M%S')}.txt"
    with open(out, "w", encoding="utf-8") as f:
        r = subprocess.run([str(kit_python()), str(staging / "app" / "setup.py"), "update", "--no-tasks"],
                           cwd=str(root), stdout=f, stderr=subprocess.STDOUT, timeout=3600,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        raise RuntimeError(f"update failed its checks and was rolled back; see {out}")
    # Task definitions can change between versions; refresh them (P1: confirm this works while a task runs).
    t = subprocess.run([str(kit_python()), str(root / "app" / "setup.py"), "step", "tasks"], cwd=str(root),
                       capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    shutil.rmtree(staging, ignore_errors=True)
    return {"log": str(out), "tasks_refreshed": t.returncode == 0}


def run(fetch=_get) -> dict:
    res = check(fetch)
    if res.get("result") != "available":
        return {k: v for k, v in res.items() if k != "release"}
    rel = res.pop("release")
    if res["mode"] == "notify":
        add_needs_you(f"Kit {rel['version']} is ready. Say \"update my workspace\" when you have five minutes.", "Updates")
        res["result"] = "notified"
    else:
        try:
            res.update(apply(download(rel, fetch)))
            res["result"] = "updated"
            res["installed"] = rel["version"]
        except Exception as e:  # noqa: BLE001
            res.update(result="update-failed", error=f"{type(e).__name__}: {e}")
    write_json(data_dir() / "update.json", res)
    if res["result"] == "update-failed":
        raise RuntimeError(res["error"])
    return res


def main(argv=None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "check":
        r = run_job("update", lambda: {k: v for k, v in check().items() if k != "release"})
        print(json.dumps(r, indent=2, default=str))
    else:
        print(json.dumps(run_job("update", run), indent=2, default=str))


if __name__ == "__main__":
    main()
