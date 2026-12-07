"""Contract article index: where each ARTICLE / SECTION heading starts in each agreement's reading copy.

Generic version of Chay's article_index.py. A reading copy counts as an
agreement when it has at least three ARTICLE headings. Output:
  data/article-index.json             used by the wiki-lookup MCP (find_article)
  AI-Workspace/wiki/article-index.md  generated; never edit by hand
"""
from __future__ import annotations

import json
import re
import sys

from .common import data_dir, now, read_json, run_job, write_json, workspace

ART_RE = re.compile(r"(?im)^\s*(?:#+\s*)?(ARTICLE|ART\.)\s+([0-9]+|[IVXLC]+)\b[\s.:\-–—]*(.{0,80})$")
PAGE_RE = re.compile(r"<!-- page (\d+) -->")


def _roman(s: str) -> int | None:
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    s = s.upper()
    if not s or any(c not in vals for c in s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = vals[c]
        total += -v if i + 1 < len(s) and vals[s[i + 1]] > v else v
    return total


def index_text(text: str) -> list[dict]:
    out, page = [], None
    pos = 0
    marks = [(m.start(), int(m.group(1))) for m in PAGE_RE.finditer(text)]
    for m in ART_RE.finditer(text):
        while pos < len(marks) and marks[pos][0] <= m.start():
            page = marks[pos][1]
            pos += 1
        num = m.group(2)
        n = int(num) if num.isdigit() else _roman(num)
        title = m.group(3).strip(" .:-–—")
        out.append({"article": n, "label": f"Article {num}", "title": title, "page": page})
    # one entry per article number: a table of contents lists headings first, so keep the latest page (the body)
    best: dict = {}
    for a in out:
        if a["article"] is None:
            continue
        best[a["article"]] = a if a["article"] not in best or (a["page"] or 0) > (best[a["article"]]["page"] or 0) else best[a["article"]]
    return [best[k] for k in sorted(best)]


def build() -> dict:
    cat = read_json(data_dir() / "catalog.json", {"sources": {}})
    idx = {}
    for sid, rec in sorted(cat.get("sources", {}).items()):
        if not rec.get("text_path"):
            continue
        p = data_dir() / rec["text_path"]
        if not p.exists():
            continue
        arts = index_text(p.read_text(encoding="utf-8", errors="replace"))
        if len(arts) >= 3:
            idx[sid] = {"path": rec["path"], "articles": arts}
    write_json(data_dir() / "article-index.json", idx)
    lines = ["---", 'title: "Contract article index"', "type: navigation", "curated: no",
             f"as_of: {now().date().isoformat()}", "sources: []", "---", "", "# Contract article index", "",
             "Generated. Do not edit by hand. Page numbers are PDF pages of the reading copy; open the page before citing.", ""]
    for sid, v in idx.items():
        lines += [f"## {sid}: {v['path']}", "", "| Article | Title | PDF page |", "|---|---|---|"]
        lines += [f"| {a['label']} | {a['title']} | {a['page'] or ''} |" for a in v["articles"]]
        lines.append("")
    ws = workspace()
    (ws / "wiki").mkdir(exist_ok=True)
    (ws / "wiki" / "article-index.md").write_text("\n".join(lines), encoding="utf-8")
    return {"agreements": len(idx), "articles": sum(len(v["articles"]) for v in idx.values())}


def find(term: str) -> list[dict]:
    idx = read_json(data_dir() / "article-index.json", {}) or {}
    term_l = term.lower().strip()
    out = []
    for sid, v in idx.items():
        for a in v["articles"]:
            if term_l in a["title"].lower() or term_l in a["label"].lower() or term_l == str(a["article"]):
                out.append({"source": sid, "file": v["path"], **a})
    return out


def main(argv=None) -> None:
    argv = argv or []
    if argv and argv[0] == "find":
        print(json.dumps(find(" ".join(argv[1:])), indent=2))
    else:
        print(json.dumps(run_job("article-index", build)))


if __name__ == "__main__":
    main(sys.argv[1:])
