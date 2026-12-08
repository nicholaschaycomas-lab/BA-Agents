"""Automatic kit updates (new in 0.2.0).

Each night the "AI Workspace - Update" task asks GitHub for the newest kit
release. If it is newer than the installed kit:

  1. download ba-ai-kit-<version>.zip and its .sha256 from the release;
  2. check the SHA-256, the release key's signature (when the kit has a key),
     that the files were uploaded by the release workflow, and that the
     release is at least `min_age_hours` old (a mismatch stops everything;
     nothing is changed);
  3. unpack to AI-Tools\\staging and run the new kit's `setup.py update`,
     which keeps the current version in AI-Tools\\rollback, installs the new
     one, re-runs the tests, and restores the old version if they fail.

AI-Workspace (the user's files) is never touched. The result goes to
data/update.json, the health report and the dashboard.

Settings (config/settings.json, "updates"):
  mode: "auto" (default during the test period), "notify" (only tell the
        user an update is ready: they say "update my workspace"), or "off".
  repo / repo_id: GitHub repository that publishes kit releases (looked up by its numeric id).
  min_age_hours: install a release only once it is this old (default 48).
  require_ci_upload: only files uploaded by the release workflow (default true).
A release that fails twice on this PC is not retried until a newer one
appears or the user runs `python -m aitools.update run --force`.
The release is made by .github/workflows/kit-release.yml from a `kit-v*`
tag, so what users receive is always a tested, hash-stamped build.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from .common import (add_needs_you, app_dir, clear_needs_you, data_dir, load_settings, now, read_json, run_job,
                     sha256_file, tools_root, write_json)

DEFAULT_REPO = "nicholaschaycomas-lab/BA-Agents"
# The repository's permanent numeric id. Releases are looked up by id, not by name, so a renamed or
# re-registered account name can never serve kit updates.
DEFAULT_REPO_ID = 1469701842
CI_UPLOADER = "github-actions[bot]"
UA = {"User-Agent": "BA-AI-Kit-updater", "Accept": "application/vnd.github+json"}
VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
NOTICE_PREFIX = "Kit update: "


def installed_version() -> str:
    meta = read_json(app_dir() / "kit.json", {}) or {}
    return meta.get("version", "0.0.0")


def vtuple(v: str) -> tuple:
    nums = re.findall(r"\d+", (v or "").split("+")[0].split("-")[0])
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def release_key() -> bytes | None:
    """The kit's release public key (app/update-key.txt). When the kit ships one, every update must be signed with it."""
    p = app_dir() / "update-key.txt"
    if not p.exists():
        return None
    hexkey = "".join(ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#"))
    return bytes.fromhex(hexkey) if hexkey else None


def _get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _settings_cfg() -> dict:
    cfg = dict(load_settings().get("updates") or {})
    cfg.setdefault("mode", "auto")
    cfg.setdefault("min_age_hours", 48)
    cfg.setdefault("require_ci_upload", True)
    return cfg


def releases_url(cfg: dict) -> str:
    rid = cfg.get("repo_id")
    if not rid and (cfg.get("repo") or DEFAULT_REPO) == DEFAULT_REPO:
        rid = DEFAULT_REPO_ID
    if rid:
        return f"https://api.github.com/repositories/{int(rid)}/releases?per_page=20"
    return f"https://api.github.com/repos/{cfg['repo']}/releases?per_page=20"


def _age_hours(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600


def latest_release(cfg: dict, fetch=_get, skipped: list | None = None) -> dict | None:
    """The newest release that passes every rule: published (not draft or pre-release), tag kit-v<X.Y.Z>,
    a zip and .sha256 (and .sig when the kit has a release key) uploaded by the release workflow,
    and older than min_age_hours (time for a bad release to be noticed and pulled)."""
    if isinstance(cfg, str):  # older callers passed the repository name
        cfg = {"repo": cfg}
    data = json.loads(fetch(releases_url(cfg)))
    need_sig = release_key() is not None
    best = None
    skipped = skipped if skipped is not None else []
    for rel in data:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        tag = rel.get("tag_name") or ""
        version = tag[len("kit-v"):] if tag.startswith("kit-v") else ""
        if not VERSION_RE.fullmatch(version):
            continue
        assets = {a["name"]: a for a in rel.get("assets", [])}
        zip_name = f"ba-ai-kit-{version}.zip"
        names = [zip_name, zip_name + ".sha256"] + ([zip_name + ".sig"] if need_sig else [])
        if any(n not in assets for n in names):
            continue
        if cfg.get("require_ci_upload", True) and any((assets[n].get("uploader") or {}).get("login") != CI_UPLOADER for n in names):
            skipped.append(f"{version}: files not uploaded by the release workflow")
            continue
        age = _age_hours(rel.get("published_at"))
        min_age = float(cfg.get("min_age_hours", 48) or 0)
        if min_age and (age is None or age < min_age):
            skipped.append(f"{version}: published less than {min_age:.0f} hours ago")
            continue
        cand = {"version": version, "tag": tag, "zip": assets[zip_name]["browser_download_url"],
                "sha256_url": assets[zip_name + ".sha256"]["browser_download_url"],
                "sig_url": assets[zip_name + ".sig"]["browser_download_url"] if need_sig else None}
        if best is None or vtuple(version) > vtuple(best["version"]):
            best = cand
    return best


def failed_versions() -> dict:
    return read_json(data_dir() / "update-failed.json", {}) or {}


def check(fetch=_get) -> dict:
    cfg = _settings_cfg()
    mode = cfg["mode"]
    out = {"checked": now().isoformat(timespec="seconds"), "installed": installed_version(), "mode": mode}
    if mode == "off":
        out["result"] = "off"
        write_json(data_dir() / "update.json", out)
        return out
    skipped: list = []
    try:
        rel = latest_release(cfg, fetch, skipped)
    except Exception as e:  # noqa: BLE001 - offline, rate-limited: try again tomorrow
        out.update(result="check-failed", error=f"{type(e).__name__}: {e}")
        write_json(data_dir() / "update.json", out)
        return out
    if skipped:
        out["not_yet"] = skipped[:5]
    if not rel:
        out["result"] = "no-release"
    elif vtuple(rel["version"]) <= vtuple(out["installed"]):
        out.update(result="up-to-date", latest=rel["version"])
    else:
        out.update(result="available", latest=rel["version"])
    if out["result"] in ("up-to-date", "no-release"):
        try:
            clear_needs_you(NOTICE_PREFIX)
        except Exception:  # noqa: BLE001
            pass
    write_json(data_dir() / "update.json", out)
    if rel and out["result"] == "available":
        out["release"] = rel
    return out


def download(rel: dict, fetch=_get) -> Path:
    dl = tools_root() / "downloads"
    dl.mkdir(parents=True, exist_ok=True)
    zpath = dl / f"ba-ai-kit-{rel['version']}.zip"
    part = zpath.with_name(zpath.name + ".part")
    part.write_bytes(fetch(rel["zip"], timeout=600))
    expected = fetch(rel["sha256_url"]).decode("utf-8", "replace").split()[0].strip().lower()
    got = sha256_file(part)
    if got != expected:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"downloaded kit hash {got[:12]}… does not match the release's {expected[:12]}…; nothing changed")
    key = release_key()
    if key is not None:
        from .ed25519 import signed_message, verify

        sig_text = fetch(rel["sig_url"]).decode("ascii", "replace").split()
        try:
            sig = bytes.fromhex(sig_text[0]) if sig_text else b""
        except ValueError:
            sig = b""
        if not verify(key, signed_message(rel["version"], got), sig):
            part.unlink(missing_ok=True)
            raise RuntimeError("the kit download is not signed with the kit's release key; nothing changed")
    with zipfile.ZipFile(part) as z:
        if z.testzip() is not None:
            raise RuntimeError("downloaded kit zip is damaged; nothing changed")
        bad = [n for n in z.namelist() if n.startswith(("/", "\\")) or ":" in n or ".." in Path(n).parts
               or "\\" in n or not n.startswith("app/")]
        if bad:
            raise RuntimeError(f"unexpected paths in the kit zip ({bad[:3]}); nothing changed")
        try:
            meta = json.loads(z.read("app/kit.json"))
        except (KeyError, json.JSONDecodeError):
            meta = {}
        if meta.get("version") != rel["version"]:
            raise RuntimeError(f"the zip says it is kit {meta.get('version')}, the release says {rel['version']}; nothing changed")
    os.replace(part, zpath)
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
    # Never stand in app\ (Windows can't rename a folder a process is in).
    os.chdir(root)
    log = data_dir() / "logs"
    log.mkdir(parents=True, exist_ok=True)
    out = log / f"update-{now().strftime('%Y%m%d-%H%M%S')}.txt"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "AITOOLS_ROOT": str(root)}
    try:
        return _run_update(root, staging, out, env)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _run_update(root: Path, staging: Path, out: Path, env: dict) -> dict:
    with open(out, "w", encoding="utf-8") as f:
        # No timeout: killing setup.py part way would skip its own rollback. The task's 4-hour limit
        # and run-job.py's check for an interrupted update cover a hang.
        r = subprocess.run([str(kit_python()), str(staging / "app" / "setup.py"), "update", "--no-tasks"],
                           cwd=str(root), stdout=f, stderr=subprocess.STDOUT, env=env,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        tail = out.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] or [""]
        raise RuntimeError(f"{tail[0][:300]} (log: {out})")
    # Task definitions can change between versions; refresh them from the new kit.
    t = subprocess.run([str(kit_python()), str(root / "app" / "setup.py"), "step", "tasks"], cwd=str(root),
                       capture_output=True, text=True, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {"log": str(out), "tasks_refreshed": t.returncode == 0}


def run(fetch=_get, force: bool = False) -> dict:
    res = check(fetch)
    if res.get("result") != "available":
        return {k: v for k, v in res.items() if k != "release"}
    rel = res.pop("release")
    failed = failed_versions()
    if res["mode"] == "notify":
        add_needs_you(f"{NOTICE_PREFIX}kit {rel['version']} is ready. Say \"update my workspace\" when you have five minutes.",
                      "Updates", replace_prefix=NOTICE_PREFIX)
        res["result"] = "notified"
    elif failed.get(rel["version"], {}).get("count", 0) >= 2 and not force:
        # Don't retry a release that failed twice on this PC every night; a newer one, or the user, can.
        res["result"] = "skipped-failed"
        add_needs_you(f"{NOTICE_PREFIX}kit {rel['version']} failed to install twice, so the previous version is still in use. "
                      "Say \"fix my workspace\".", "Updates", replace_prefix=NOTICE_PREFIX)
    else:
        try:
            res.update(apply(download(rel, fetch)))
            res["result"] = "updated"
            res["installed"] = rel["version"]
            res["restart_apps"] = True  # open AI apps still run the old MCP servers until reopened
            clear_needs_you(NOTICE_PREFIX)
        except Exception as e:  # noqa: BLE001
            if "Update not started" in str(e):
                # another job was running or app\ was in use: the installed kit is untouched; try again tomorrow
                res.update(result="postponed", error=f"{type(e).__name__}: {e}")
                write_json(data_dir() / "update.json", res)
                return res
            res.update(result="update-failed", error=f"{type(e).__name__}: {e}")
            f = failed.setdefault(rel["version"], {"count": 0})
            f["count"] += 1
            f["last"] = now().isoformat(timespec="seconds")
            f["error"] = res["error"][:300]
            write_json(data_dir() / "update-failed.json", failed)
    write_json(data_dir() / "update.json", res)
    if res["result"] == "update-failed":
        raise RuntimeError(res["error"])
    return res


def main(argv=None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "check":
        r = run_job("update", lambda: {k: v for k, v in check().items() if k != "release"}, lock_wait=60)
        print(json.dumps(r, indent=2, default=str))
    else:
        force = "--force" in argv
        print(json.dumps(run_job("update", run, force=force, lock_wait=15 * 60), indent=2, default=str))


if __name__ == "__main__":
    main()
