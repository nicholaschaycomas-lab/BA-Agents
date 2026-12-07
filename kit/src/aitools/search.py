"""Workspace search: keyword search (SQLite FTS5, ranked) over wiki pages and document reading copies.

Generic, lighter version of Chay's Agent-Toolbox hybrid search. Results carry
a locator (file plus PDF page or wiki heading). Results are leads: open the
cited page before relying on them.
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

from .common import data_dir, mask_ssn, read_json, run_job, workspace

PAGE_RE = re.compile(r"<!-- page (\d+) -->")
HEAD_RE = re.compile(r"(?m)^(#{1,4} .+)$")
CHUNK = 1800


def db() -> sqlite3.Connection:
    con = sqlite3.connect(str(data_dir() / "search.db"), timeout=60)
    con.execute("PRAGMA busy_timeout=60000")
    con.execute("PRAGMA journal_mode=WAL")  # the search MCP server can read while the import job writes
    con.executescript("""
    CREATE TABLE IF NOT EXISTS docs(path TEXT PRIMARY KEY, mtime REAL, title TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(path UNINDEXED, locator UNINDEXED, title, text, tokenize='porter unicode61');
    """)
    return con


def _chunks(text: str, is_reading_copy: bool):
    """Yield (locator, text). Reading copies split on page markers; wiki pages on headings."""
    if is_reading_copy and PAGE_RE.search(text):
        parts = PAGE_RE.split(text)
        for i in range(1, len(parts), 2):
            page, body = parts[i], parts[i + 1]
            for j in range(0, max(len(body), 1), CHUNK):
                yield f"page {page}", body[j:j + CHUNK + 200]
        return
    pieces = HEAD_RE.split(text)
    heading = "top"
    buf = pieces[0]
    for k in range(1, len(pieces), 2):
        if buf.strip():
            for j in range(0, len(buf), CHUNK):
                yield heading, buf[j:j + CHUNK + 200]
        heading, buf = pieces[k].lstrip("# ").strip(), pieces[k + 1]
    if buf.strip():
        for j in range(0, len(buf), CHUNK):
            yield heading, buf[j:j + CHUNK + 200]


def _title(path: Path, text: str) -> str:
    m = re.search(r'(?m)^title:\s*"?(.+?)"?\s*$', text[:1500]) or re.search(r"(?m)^# (.+)$", text)
    return m.group(1).strip() if m else path.stem


def _targets(ws: Path):
    for p in sorted((ws / "wiki").rglob("*.md")) if (ws / "wiki").exists() else []:
        yield p, f"wiki/{p.relative_to(ws / 'wiki').as_posix()}", False
    cat = read_json(data_dir() / "catalog.json", {"sources": {}})
    for sid, rec in cat.get("sources", {}).items():
        if rec.get("text_path"):
            p = data_dir() / rec["text_path"]
            if p.exists():
                yield p, f"{sid} ({rec['path']})", True


def index(rebuild: bool = False) -> dict:
    ws = workspace()
    con = db()
    if rebuild:
        con.execute("DELETE FROM docs")
        con.execute("DELETE FROM chunks")
    seen, changed = set(), 0
    for p, label, is_copy in _targets(ws):
        seen.add(label)
        mt = p.stat().st_mtime
        r = con.execute("SELECT mtime FROM docs WHERE path=?", (label,)).fetchone()
        if r and r[0] == mt:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        title = _title(p, text)
        con.execute("DELETE FROM chunks WHERE path=?", (label,))
        con.executemany("INSERT INTO chunks(path, locator, title, text) VALUES (?,?,?,?)",
                        [(label, loc, title, body) for loc, body in _chunks(text, is_copy)])
        con.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?)", (label, mt, title))
        changed += 1
    for (label,) in con.execute("SELECT path FROM docs").fetchall():
        if label not in seen:
            con.execute("DELETE FROM chunks WHERE path=?", (label,))
            con.execute("DELETE FROM docs WHERE path=?", (label,))
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
    con.close()
    return {"indexed": changed, "documents": total}


def fts_query(q: str) -> str:
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", q)
    if not words:
        return '""'
    return " OR ".join('"' + w.replace('"', "") + '"' for w in words)


def search(q: str, k: int = 8, where: str = "all") -> list[dict]:
    con = db()
    sql = ("SELECT path, locator, title, snippet(chunks, 3, '[', ']', ' … ', 40) AS snip, bm25(chunks, 0, 0, 2.0, 1.0) AS score "
           "FROM chunks WHERE chunks MATCH ?")
    args: list = [fts_query(q)]
    if where == "wiki":
        sql += " AND path LIKE 'wiki/%'"
    elif where == "documents":
        sql += " AND path NOT LIKE 'wiki/%'"
    sql += " ORDER BY score LIMIT ?"
    args.append(k)
    rows = con.execute(sql, args).fetchall()
    con.close()
    return [{"where": r[0], "locator": r[1], "title": r[2], "snippet": mask_ssn(r[3]), "note": "lead: open the cited page"} for r in rows]


def main(argv=None) -> None:
    argv = argv or []
    if argv and argv[0] == "index":
        print(json.dumps(run_job("search-index", index, rebuild="--rebuild" in argv)))
    elif argv:
        print(json.dumps(search(" ".join(argv)), indent=2))
    else:
        print("usage: python -m aitools.search index [--rebuild] | <words>")


if __name__ == "__main__":
    main(sys.argv[1:])
