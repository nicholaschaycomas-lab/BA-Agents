# P1 spike checklist (second laptop)

Plan section 6, P1. Test kit: `ba-ai-kit-0.2.0.zip` (from the `kit-v0.2.0` release) with prompt 05. Use a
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
- [ ] Codex: MCP servers from `config.toml` visible; skills visible from `AI-Workspace\.agents\skills` (and `~\.agents\skills`). Did Codex ask to trust the folder?
- [ ] Python: which path `winget` used (Program Files or `%LOCALAPPDATA%\Programs`); the Store alias didn't get in the way.
- [ ] Five scheduled tasks created (including "AI Workspace - Update") without a password prompt; each ran once (`schtasks /Run`) and left `"status": "ok"` in `AI-Tools\data\state.json`.
- [ ] Setup time to the first wiki reading: ___ (target: under 1 hour).

## Run things end to end

- [ ] OCR: turn on `features.ocr`, run `setup.py repair` (hash-pinned Docling + models), convert **one scanned PDF**; note the download size and time.
- [ ] One unattended AI job in **each** app (`-m aitools.jobs ai`): what command works, what it asks, whether it can run from Task Scheduler. Record the answer for plan section 7.
- [ ] What Claude Code on Windows needs that the Claude app doesn't include (Git for Windows? anything else?).
- [ ] Calendar Option A: publishing allowed in the tenant? The ICS link imports; recurring meetings, a deleted single occurrence and a moved occurrence show correctly; times right across the time zone.
- [ ] Calendar Option B (`guides/calendar-flow.md`) against a busy calendar: the largest page the connector returns ___; the snapshot ends `complete: true` with the right `event_count`; the Communications job reads it.
- [ ] Email flow (site page 06) drops `.eml` files that the Communications job reads.
- [ ] Phone: a real backup from the test phone imports; note the app, its layout (A, B or C in `guides/phone-export.md`) and the daily file size. Emoji show correctly.
- [ ] Dashboard opens; To Do draft exists; "fix my workspace" runs the health report.

## Update and uninstall

- [ ] Publish the next version as a release (any small change; set `updates.min_age_hours` to 0 on the test PC first): the nightly Update task (or `schtasks /Run`) installs it with no prompt; `AI-Tools\rollback` holds the previous version and copies of the databases; `data\update.json` says ok.
- [ ] Run the update while the Communications job is running: it waits, then installs (or says "postponed"). Run it again with File Explorer open in `AI-Tools\app`: it changes nothing and says "Update not started".
- [ ] Rename `AI-Tools\app` to simulate an interrupted update, then `schtasks /Run` the health task: `run-job.py` puts back `rollback\app` and NEEDS-YOU says so.
- [ ] Prompt 06 by hand (`updates.mode` = `off`) also updates.
- [ ] Force a failing test in a copy and confirm the update rolls back by itself.
- [ ] `setup.py uninstall`: tasks, the kit's registrations and venv gone; your own MCP servers, permissions and skills in AI-Workspace kept; then `uninstall --purge` removes data and config.
- [ ] On a second Windows account whose name has an accent (José), with **no admin rights**: Python `--scope user`, install, and all three MCP servers start in both apps.
- [ ] A path with `&` (e.g. a OneDrive "Smith & Jones" folder) for AI-Workspace: install and the tasks work.

## After

- [ ] Defender protection history still empty. Any SmartScreen or UAC prompt not listed above: screenshot and describe.
- [ ] Redesign anything that failed, then note the answers in `kit/PLAN.md` section 7.
