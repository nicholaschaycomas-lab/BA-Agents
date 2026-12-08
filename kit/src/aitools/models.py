"""Fetch the optional local models at the revisions and hashes pinned in models.lock.

Runs inside the kit's venv after the OCR or transcription packages are
installed. Each file comes from its official host (Hugging Face) through
huggingface_hub, into the normal Hugging Face cache, and is then checked:
  - it is fetched at the pinned commit (never a moving branch name), from the
    local cache when it is already there, and the snapshot folder must be
    that commit, and
  - every file's SHA-256 must match.
A file that fails is deleted and setup stops. Jobs then run with
HF_HUB_OFFLINE=1, so nothing is fetched later without a check.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .common import app_dir, sha256_file


def lock() -> dict:
    return json.loads((app_dir() / "models.lock").read_text(encoding="utf-8"))


def fetch(feature: str) -> dict:
    from huggingface_hub import hf_hub_download

    results = []
    for m in lock()["models"]:
        if m["feature"] != feature:
            continue
        for f in m["files"]:
            # Ask for the pinned commit itself, not a branch such as "main": a later upstream commit
            # (even a README edit) must not break install, repair and every nightly update.
            # Use the copy already in the cache when there is one; it is hash-checked below.
            try:
                p = Path(hf_hub_download(repo_id=m["repo"], filename=f["path"], revision=m["commit"], local_files_only=True))
            except Exception:  # noqa: BLE001 - not cached yet
                p = Path(hf_hub_download(repo_id=m["repo"], filename=f["path"], revision=m["commit"]))
            commit = p.parents[len(Path(f["path"]).parts) - 1].name
            ok_commit = commit == m["commit"]
            digest = sha256_file(p)
            ok_hash = digest == f["sha256"]
            if not (ok_commit and ok_hash):
                try:
                    p.resolve().unlink()
                except OSError:
                    pass
                raise SystemExit(f"Model check failed for {m['repo']}/{f['path']}: commit {commit} "
                                 f"(pinned {m['commit']}), sha256 {digest[:12]}... (pinned {f['sha256'][:12]}...). "
                                 "Stop and tell the user; the kit needs an update.")
            results.append({"repo": m["repo"], "file": f["path"], "ok": True})
    return {"feature": feature, "files": len(results)}


if __name__ == "__main__":
    print(json.dumps(fetch(sys.argv[1] if len(sys.argv) > 1 else "ocr")))
