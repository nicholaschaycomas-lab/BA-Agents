"""Dashboard: one static HTML page in AI-Workspace/Dashboard/index.html.

Shows health, NEEDS-YOU, today's To Do, key dates and deadlines, the reading
queue and recent communications. No scripts and no network: open it in any
browser. Rebuilt by the health job.
"""
from __future__ import annotations

import html
import json
import sys

from .common import data_dir, load_settings, now, open_needs_you, read_json, workspace
from .keydates import upcoming
from .todo import latest_list, recent_comms

CSS = """
:root{--bg:#fbfbfa;--fg:#1d1d1b;--muted:#62625d;--card:#fff;--line:#e3e2dd;--ok:#2f7d4f;--warn:#a86a00;--fail:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#171716;--fg:#ececea;--muted:#a3a39d;--card:#21211f;--line:#34342f;--ok:#6cc08b;--warn:#e0a640;--fail:#f08279}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,Segoe UI,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px}h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{color:var(--muted);margin:0 0 20px}.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;overflow-x:auto}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:4px 6px;border-top:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;border-top:0}.ok{color:var(--ok)}.warn{color:var(--warn)}.fail{color:var(--fail)}
.pill{font-weight:700;text-transform:uppercase;font-size:12px}ul{margin:0;padding-left:20px}pre{white-space:pre-wrap;margin:0;font:inherit}
"""


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def build(ws=None, s: dict | None = None) -> dict:
    """ws and s are given when settings.json is broken (the health job still shows that on the dashboard)."""
    ws = ws or workspace()
    s = s if s is not None else load_settings()
    health = read_json(data_dir() / "health.json", {"overall": "unknown", "items": []}) or {}
    needs = open_needs_you(ws)
    todo = latest_list(ws=ws)
    todo_text = todo.read_text(encoding="utf-8") if todo else "No To Do list yet."
    try:
        dates, dates_error = upcoming(60), ""
    except Exception as e:  # noqa: BLE001 - broken key dates or settings: show it, still write the page
        dates, dates_error = [], str(e)
    queue = read_json(data_dir() / "reading-queue.json", []) or []
    try:
        comms = recent_comms(24 * 7)
    except Exception:  # noqa: BLE001 - the dashboard must still be written
        comms = {}

    h_rows = "".join(f"<tr><td>{esc(i['name'])}</td><td class='pill {esc(i['status'])}'>{esc(i['status'])}</td>"
                     f"<td>{esc(i['detail'])}{('<br><em>' + esc(i['fix']) + '</em>') if i.get('fix') and i['status'] != 'ok' else ''}</td></tr>"
                     for i in health.get("items", []))
    d_rows = "".join(f"<tr><td>{esc(d['date'])}</td><td>{esc(d['days_away'])}</td><td>{esc(d.get('title'))}</td>"
                     f"<td>{esc(d.get('employer'))}</td><td>{esc(d['status'])}</td></tr>" for d in dates) \
        or (f"<tr><td colspan=5 class='fail'>Key dates can't be read: {esc(dates_error)}</td></tr>" if dates_error
            else "<tr><td colspan=5>No key dates in the next 60 days.</td></tr>")
    c_counts = ", ".join(f"{k}: {v}" for k, v in (comms.get("counts") or {}).items()) or "none"
    flagged = "".join(f"<li>{esc(f['ts'])[:16]} {esc(f['kind'])} {esc(f['contact'])}: {esc(f['lead_flags'])} (lead)</li>"
                      for f in comms.get("flagged_leads", [])) if comms.get("available") else ""
    needs_html = "".join(f"<li>{esc(n)}</li>" for n in needs) or "<li>Nothing.</li>"

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Workspace dashboard</title><style>{CSS}</style></head><body><main>
<h1>AI Workspace</h1><p class="sub">{esc(s.get('user_name'))} &middot; updated {esc(now().strftime('%Y-%m-%d %H:%M'))} &middot;
overall health: <span class="pill {esc(health.get('overall'))}">{esc(health.get('overall'))}</span></p>
<div class="grid">
<section><h2>Needs you</h2><ul>{needs_html}</ul></section>
<section><h2>Today's To Do ({esc(todo.name if todo else 'none')})</h2><pre>{esc(todo_text)}</pre></section>
<section><h2>Key dates and deadlines (next 60 days)</h2><table><tr><th>Date</th><th>Days</th><th>What</th><th>Employer</th><th>Status</th></tr>{d_rows}</table></section>
<section><h2>Documents and communications</h2><p>{len(queue)} document(s) waiting to be read into the wiki.</p>
<p>Last 7 days: {esc(c_counts)}</p>{('<p>Discipline leads (keyword matches, check them):</p><ul>' + flagged + '</ul>') if flagged else ''}</section>
<section style="grid-column:1/-1"><h2>System health</h2><table><tr><th>Part</th><th>Status</th><th>Detail</th></tr>{h_rows}</table></section>
</div></main></body></html>"""
    out = ws / "Dashboard" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return {"dashboard": str(out)}


def main(argv=None) -> None:
    print(json.dumps(build()))


if __name__ == "__main__":
    main(sys.argv[1:])
