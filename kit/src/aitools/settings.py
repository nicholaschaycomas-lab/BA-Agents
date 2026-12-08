"""Read and change AI-Tools\\config\\settings.json safely.

Agents should use this instead of editing the file by hand: a hand edit in
Windows PowerShell 5.1 can add a byte-order mark or break the JSON, and then
every scheduled job stops.

    python -m aitools.settings check
    python -m aitools.settings get updates.mode
    python -m aitools.settings set updates.mode notify
    python -m aitools.settings set calendar.ics_urls '["https://..."]'   (JSON values are parsed)
    python -m aitools.settings set ai_job_enabled true

The value is read as JSON when it parses (true, 5, ["a"], {"x": 1}),
otherwise as plain text. A copy of the previous file is kept as
settings.previous.json.
"""
from __future__ import annotations

import json
import shutil
import sys

from .common import config_path, write_json


def _raw() -> dict:
    p = config_path()
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("settings.json must hold one JSON object")
    return data


def _parse(value: str):
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def get(key: str):
    cur = _raw()
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def set_value(key: str, value) -> dict:
    s = _raw()
    parts = key.split(".")
    cur = s
    for part in parts[:-1]:
        if not isinstance(cur.get(part), dict):
            cur[part] = {}
        cur = cur[part]
    cur[parts[-1]] = value
    p = config_path()
    if p.exists():
        shutil.copy2(p, p.with_name("settings.previous.json"))
    write_json(p, s)
    return {"set": key}


def check() -> dict:
    p = config_path()
    if not p.exists():
        return {"ok": False, "problem": f"{p} does not exist; run setup.py install"}
    raw = p.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return {"ok": False, "problem": f"{e}", "fix": "Open the file, fix the JSON at that line, or copy back "
                "settings.previous.json or AI-Tools\\rollback\\config\\settings.json."}
    if raw.startswith(b"\xef\xbb\xbf"):
        write_json(p, data)  # rewrite without the byte-order mark
        return {"ok": True, "fixed": "removed a byte-order mark"}
    return {"ok": True}


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["get"] and len(argv) == 2:
        print(json.dumps(get(argv[1]), indent=2, ensure_ascii=False))
    elif argv[:1] == ["set"] and len(argv) == 3:
        print(json.dumps(set_value(argv[1], _parse(argv[2]))))
    elif argv[:1] == ["check"]:
        r = check()
        print(json.dumps(r, indent=2))
        sys.exit(0 if r["ok"] else 1)
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
