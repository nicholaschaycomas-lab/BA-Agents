"""Daily import: find new documents, give each a source ID, make a reading copy, queue it for the AI.

Generic version of Chay's daily_import_control.py / add_sources.py.

- Scans AI-Workspace/raw/documents/ (any depth) and raw/notes/.
- Each new file gets an ID (S0001, S0002, ...) keyed on its SHA-256, so a copy
  of a file already cataloged becomes an alias, not a new source.
- Writes the reading copy to data/text/<id>.md.
- Adds the ID to data/reading-queue.json; the AI job reads queued sources into
  wiki pages and marks them done (`python -m aitools.importer done S0004`).
- Regenerates AI-Workspace/wiki/sources.md (generated; never edit by hand).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .common import add_needs_you, data_dir, job_lock, now, read_json, run_job, sha256_file, workspace, write_json
from .convert import SUPPORTED, NeedsOCR, convert_file

SCAN_DIRS = ("raw/documents", "raw/notes")
SKIP_NAMES = {"desktop.ini", "thumbs.db", ".ds_store"}


def catalog_path() -> Path:
    return data_dir() / "catalog.json"


def load_catalog() -> dict:
    return read_json(catalog_path(), {"sources": {}, "by_hash": {}, "next": 1})


def _rel(ws: Path, p: Path) -> str:
    return p.relative_to(ws).as_posix()


def scan(convert: bool = True) -> dict:
    ws = workspace()
    cat = load_catalog()
    queue = read_json(data_dir() / "reading-queue.json", []) or []
    text_dir = data_dir() / "text"
    text_dir.mkdir(exist_ok=True)
    by_path = {s["path"]: s for s in cat["sources"].values()}
    aliases = {a: s for s in cat["sources"].values() for a in s.get("aliases", [])}
    added, aliased, needs_ocr, unsupported, errors, changed = [], [], [], [], [], []

    for d in SCAN_DIRS:
        root = ws / d
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.name.lower() in SKIP_NAMES or p.name.startswith("~$"):
                continue
            rel = _rel(ws, p)
            st = p.stat()
            stamp = [st.st_size, int(st.st_mtime)]
            rec = by_path.get(rel)
            if rec is not None:
                if rec.get("stamp") == stamp:
                    continue
                digest = sha256_file(p)
                rec["stamp"] = stamp
                if digest == rec.get("sha256"):
                    continue  # touched, not changed (or a catalog from before 0.2.1)
                # Same file name, new content (an updated contract): read it again under the same ID.
                if cat["by_hash"].get(rec.get("sha256")) == rec["id"]:
                    cat["by_hash"].pop(rec["sha256"], None)
                rec.update(sha256=digest, bytes=st.st_size, status="new", changed=now().isoformat(timespec="seconds"))
                cat["by_hash"].setdefault(digest, rec["id"])
                changed.append(rec["id"])
                continue
            if rel in aliases:
                owner = aliases[rel]
                al = owner.setdefault("alias_stamps", {})
                if al.get(rel) == stamp:
                    continue
                digest = sha256_file(p)
                al[rel] = stamp
                if digest == owner.get("sha256"):
                    continue
                owner["aliases"].remove(rel)  # the copy now differs from its original: it becomes a source of its own
                al.pop(rel, None)
            if p.suffix.lower() not in SUPPORTED:
                unsupported.append(rel)
                continue
            digest = sha256_file(p)
            if digest in cat["by_hash"]:
                sid = cat["by_hash"][digest]
                cat["sources"][sid].setdefault("aliases", []).append(rel)
                cat["sources"][sid].setdefault("alias_stamps", {})[rel] = stamp
                aliased.append((sid, rel))
                continue
            sid = f"S{cat['next']:04d}"
            cat["next"] += 1
            rec = {"id": sid, "path": rel, "sha256": digest, "bytes": st.st_size, "stamp": stamp,
                   "added": now().isoformat(timespec="seconds"), "status": "new", "text_path": None}
            cat["sources"][sid] = rec
            cat["by_hash"][digest] = sid
            added.append(sid)

    if convert:
        for sid, rec in cat["sources"].items():
            if rec["status"] not in ("new", "needs-ocr", "error"):
                continue
            src = ws / rec["path"]
            if not src.exists():
                rec["status"] = "missing"
                continue
            try:
                out = convert_file(src)
                tp = text_dir / f"{sid}.md"
                tp.write_text(out["text"], encoding="utf-8")
                rec.update(status="converted", method=out["method"], pages=out["pages"],
                           text_path=str(tp.relative_to(data_dir()).as_posix()))
                if sid not in queue:
                    queue.append(sid)
            except NeedsOCR:
                if rec["status"] != "needs-ocr":
                    needs_ocr.append(sid)
                rec["status"] = "needs-ocr"
            except Exception as e:  # noqa: BLE001
                rec["status"] = "error"
                rec["error"] = f"{type(e).__name__}: {e}"
                errors.append(sid)

    write_json(catalog_path(), cat)
    write_json(data_dir() / "reading-queue.json", queue)
    write_register(cat)
    if needs_ocr:
        add_needs_you(f"{len(needs_ocr)} scanned document(s) need the OCR feature: say \"fix my workspace\" "
                      f"and ask to turn on OCR ({', '.join(needs_ocr[:5])}).", "Documents")
    return {"added": len(added), "changed": len(changed), "aliased": len(aliased), "needs_ocr": len(needs_ocr),
            "unsupported": len(unsupported), "errors": len(errors), "queued": len(queue)}


def write_register(cat: dict) -> None:
    ws = workspace()
    lines = ["---", 'title: "Source register"', "type: navigation", "curated: no",
             f"as_of: {now().date().isoformat()}", "sources: []", "---", "",
             "# Source register", "", "Generated by the daily import. Do not edit by hand.", "",
             "| ID | File | Status | Pages | Reading copy |", "|---|---|---|---|---|"]
    for sid in sorted(cat["sources"]):
        r = cat["sources"][sid]
        lines.append(f"| {sid} | {r['path']} | {r['status']} | {r.get('pages') or ''} | {r.get('text_path') or ''} |")
    (ws / "wiki").mkdir(exist_ok=True)
    (ws / "wiki" / "sources.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mark_done(ids: list[str]) -> dict:
    queue = read_json(data_dir() / "reading-queue.json", []) or []
    cat = load_catalog()
    for sid in ids:
        if sid in queue:
            queue.remove(sid)
        if sid in cat["sources"]:
            cat["sources"][sid]["status"] = "read"
            cat["sources"][sid]["read"] = now().isoformat(timespec="seconds")
    write_json(data_dir() / "reading-queue.json", queue)
    write_json(catalog_path(), cat)
    write_register(cat)
    return {"done": ids, "queued": len(queue)}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m aitools.importer")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("scan")
    sub.add_parser("queue")
    d = sub.add_parser("done")
    d.add_argument("ids", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "done":
        with job_lock(wait_seconds=30 * 60):  # not while the daily import rewrites the queue and catalog
            print(json.dumps(mark_done(a.ids)))
    elif a.cmd == "queue":
        q = read_json(data_dir() / "reading-queue.json", []) or []
        cat = load_catalog()
        print(json.dumps([{"id": s, "path": cat["sources"][s]["path"], "text_path": str(data_dir() / cat["sources"][s]["text_path"])} for s in q], indent=2))
    else:
        print(json.dumps(run_job("import", scan)))


if __name__ == "__main__":
    main(sys.argv[1:])
