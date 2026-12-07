# P1 spike checklist (second laptop)

Plan section 6, P1. Test kit: `ba-ai-kit-0.1.0.zip` with prompt 05. Use a
**fresh Windows user who is an admin**, Defender on defaults, Smart App
Control off. Record each answer and the time taken.

**Pass condition:** every step works with **0 entries in Defender's protection
history** (Windows Security → Virus & threat protection → Protection history)
and no SmartScreen prompts.

## Before

- [ ] Fresh admin user created; Defender protection history is empty.
- [ ] Claude (Code tab) and/or ChatGPT Codex installed, signed in to a paid plan.
- [ ] Zip downloaded from the gated preview into Downloads (note the browser and any download warning).

## Setup with one paste (prompt 05)

- [ ] Paste count: 1. Typed replies: ___ (target: intake + about 5 "yes").
- [ ] SHA-256 check passed in the app.
- [ ] `winget` Python 3.12: Windows approvals ___ (target: 3 or fewer overall).
- [ ] `setup.py install` finished; note any step that failed and the fix.
- [ ] Codex: how network access for `pip` was approved (one "Allow?"?).
- [ ] "Allow?" prompts from the app during setup: ___. Did the permission files apply without reopening the app? Claude: ___ Codex: ___
- [ ] Exact permission-rule syntax that worked (Claude `settings.json`, Codex `.rules`); fix the kit's files if needed.
- [ ] Claude Code: MCP servers from `AI-Workspace\.mcp.json` approved and visible; skills visible in AI-Workspace.
- [ ] Codex: MCP servers from `config.toml` and skills in `~\.codex\skills` visible.
- [ ] Four scheduled tasks created; each ran once (`schtasks /Run`) and left `"status": "ok"` in `AI-Tools\data\state.json`.
- [ ] Setup time to the first wiki reading: ___ (target: under 1 hour).

## Run things end to end

- [ ] OCR: turn on `features.ocr`, run `setup.py repair` (hash-pinned Docling + models), convert **one scanned PDF**; note the download size and time.
- [ ] One unattended AI job in **each** app (`-m aitools.jobs ai`): what command works, what it asks, whether it can run from Task Scheduler. Record the answer for plan section 7.
- [ ] What Claude Code on Windows needs that the Claude app doesn't include (Git for Windows? anything else?).
- [ ] Calendar flow (`guides/calendar-flow.md`) against a busy calendar: the largest page the connector returns ___; the snapshot ends `complete: true` with the right `event_count`; the Communications job reads it.
- [ ] Email flow (site page 06) drops `.eml` files that the Communications job reads.
- [ ] Dashboard opens; To Do draft exists; "fix my workspace" runs the health report.

## Update and uninstall

- [ ] Build 0.1.1 (any small change), paste prompt 06: the update passes; `AI-Tools\rollback` holds 0.1.0.
- [ ] Force a failing test in a copy and confirm the update rolls back by itself.
- [ ] `setup.py uninstall`: tasks, registrations and venv gone; AI-Workspace untouched.

## After

- [ ] Defender protection history still empty. Any SmartScreen or UAC prompt not listed above: screenshot and describe.
- [ ] Redesign anything that failed, then note the answers in `kit/PLAN.md` section 7.
