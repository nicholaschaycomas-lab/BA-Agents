"""Build the BA AI Kit zip (plan section 6, P5).

Usage (from the repository root):
    python kit/build_kit.py 0.1.0

What it does:
  1. Stages kit/src as app/, adds the nine skills for both apps (from
     kit/skills-src), the Field Guide (reference/FIELD-GUIDE.md plus
     kit/field-guide-additions.md) and kit.json (version, source commit).
  2. Enforces the extension allowlist (plan section 3, rule 1); fails on
     anything else.
  3. Writes a deterministic zip (sorted names, fixed timestamps and
     permissions, LF line endings except .eml), so the same commit gives the
     same SHA-256.
  4. Writes kit/dist/ba-ai-kit-<version>.zip, its .sha256, and prompts 05/06
     with the version and hash filled in (prompts-src/, then prompts/ through
     prompts-src/build.py).
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
KIT = REPO / "kit"
ALLOWED = {".py", ".md", ".json", ".toml", ".html", ".css", ".txt", ".csv", ".eml", ".xml", ".lock"}
FORBIDDEN = {".exe", ".dll", ".ps1", ".psm1", ".bat", ".cmd", ".vbs", ".js", ".wsf", ".hta", ".lnk", ".scr", ".msi"}
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
MAX_BYTES = 25 * 1024 * 1024  # Cloudflare Workers static asset limit (25 MiB)


def source_commit() -> str:
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "kit", "reference"], cwd=REPO, capture_output=True, text=True).stdout.strip()
        return rev + ("+uncommitted" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def source_files() -> list[Path]:
    """Only files committed to git: a stray file in the working copy (a real intake.json, a test
    database) must never ship in the public kit. Outside a git checkout, every file is used."""
    src = KIT / "src"
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", "kit/src"], cwd=REPO, capture_output=True, check=True).stdout
        tracked = [REPO / n for n in out.decode("utf-8").split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        tracked = []
    if not tracked:
        tracked = [p for p in src.rglob("*") if p.is_file()]
    return sorted(p for p in tracked if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def collect(version: str, built: str) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for p in source_files():
        files["app/" + p.relative_to(KIT / "src").as_posix()] = p.read_bytes()
    for skill in sorted((KIT / "skills-src").iterdir()):
        body = (skill / "SKILL.md").read_bytes()
        for app in ("claude", "codex"):
            files[f"app/skills/{app}/{skill.name}/SKILL.md"] = body
    guide = (REPO / "reference" / "FIELD-GUIDE.md").read_text(encoding="utf-8").rstrip() + "\n"
    guide += (KIT / "field-guide-additions.md").read_text(encoding="utf-8")
    files["app/FIELD-GUIDE.md"] = guide.encode("utf-8")
    meta = {"name": "BA AI Kit", "version": version, "built": built, "source_commit": source_commit(),
            "plan": "kit/PLAN.md v4 (2026-12-02)", "python": "3.12", "platform": "Windows 64-bit"}
    files["app/kit.json"] = (json.dumps(meta, indent=2) + "\n").encode("utf-8")
    return files


def check(files: dict[str, bytes]) -> None:
    problems = []
    for name in files:
        ext = Path(name).suffix.lower()
        if ext in FORBIDDEN or ext not in ALLOWED:
            problems.append(f"{name}: extension {ext or '(none)'} not allowed")
    skills = {n.split("/")[3] for n in files if n.startswith("app/skills/claude/")}
    if len(skills) != 9:
        problems.append(f"expected 9 skills, found {len(skills)}")
    if problems:
        raise SystemExit("Build refused:\n  " + "\n  ".join(problems))


def normalize(name: str, data: bytes) -> bytes:
    if name.endswith(".eml"):
        return data
    return data.replace(b"\r\n", b"\n")


def build_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 0
            z.writestr(info, normalize(name, files[name]), compresslevel=9)
    return buf.getvalue()


def write_prompts(version: str, zip_name: str, sha: str, size_mb: str) -> list[Path]:
    out = []
    for tpl in sorted((KIT / "prompt-templates").glob("*.md")):
        text = tpl.read_text(encoding="utf-8")
        for k, v in {"VERSION": version, "ZIP": zip_name, "SHA256": sha, "SIZE_MB": size_mb}.items():
            text = text.replace("{{" + k + "}}", v)
        dst = REPO / "prompts-src" / tpl.name
        dst.write_text(text, encoding="utf-8", newline="\n")
        out.append(dst)
    subprocess.run([sys.executable, str(REPO / "prompts-src" / "build.py")], cwd=REPO, check=True)
    return out


def main(argv: list[str]) -> None:
    if not argv or not re.fullmatch(r"\d+\.\d+\.\d+", argv[0]):
        raise SystemExit("usage: python kit/build_kit.py <version, e.g. 0.1.0> [--date YYYY-MM-DD] [--no-prompts]")
    version = argv[0]
    built = argv[argv.index("--date") + 1] if "--date" in argv else "2026-12-02"
    files = collect(version, built)
    check(files)
    data = build_zip(files)
    if len(data) > MAX_BYTES:
        raise SystemExit(f"zip is {len(data)} bytes, over the 25 MiB per-file limit")
    sha = hashlib.sha256(data).hexdigest()
    dist = KIT / "dist"
    dist.mkdir(exist_ok=True)
    zip_name = f"ba-ai-kit-{version}.zip"
    (dist / zip_name).write_bytes(data)
    (dist / f"{zip_name}.sha256").write_text(f"{sha}  {zip_name}\n", encoding="utf-8")
    stage = dist / "stage"
    shutil.rmtree(stage, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(stage)
    size_mb = f"{len(data) / 2**20:.1f}"
    prompts = [] if "--no-prompts" in argv else write_prompts(version, zip_name, sha, size_mb)
    print(json.dumps({"zip": str(dist / zip_name), "bytes": len(data), "files": len(files), "sha256": sha,
                      "staged": str(stage / "app"), "prompts": [str(p.relative_to(REPO)) for p in prompts]}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
