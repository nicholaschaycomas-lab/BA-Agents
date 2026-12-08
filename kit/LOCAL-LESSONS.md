# Lessons from the maintainer's own setup

The kit is a cleaner rebuild of workflows that ran for months on one BA's PC.
Each row is a problem that setup hit and fixed by hand, and where the kit
handles it now. Where the kit does it differently, the "Better way" column
says why. No private details: paths, names and numbers are generic.

| Local problem and fix | Kit 0.2.1 | Better way? |
|---|---|---|
| Communications database corrupted while in a synced cloud folder; rebuilt from raw exports. | Databases live in `AI-Tools` on the local disk; warnings if synced. | Yes: prevent rather than repair. |
| Moving the workspace broke every scheduled task and relative path. | Full paths everywhere; health report finds stale tasks; `repair` rewrites them after an AI-Tools move; `setup.py set-workspace` after an AI-Workspace move. | Same idea, automated. |
| Email export flow kept saving to the old folder after a move. | Freshness check per raw folder; `email.extra_folders` for a second drop folder. | |
| Phone backup app changed layout three times; each broke the importer. | One reader for three XML layouts and CSV; unknown layouts reported. | Yes: no code change needed for known layouts. |
| Emoji broke XML parsing; fixed with a pre-pass. | Same fix, built into the reader. | |
| Full daily text backups grew to hundreds of MB each. | Guide: back up new messages only; size warning. | |
| Personal texts on a dual-SIM phone mixed into work search. | `personal_subscription_ids`; personal-SIM calls off by default; listed personal numbers never stored. | |
| `cmd.exe` mangled paths with `&` and `'`. | Task XML with separate program and arguments, escaped. | |
| MCP search failed with "locked" while the import ran. | WAL, busy timeout, read-only reads. | |
| Jobs missed while the PC slept. | Run when available; times chosen at intake. | |
| Python without time zone data gave wrong calendar times. | Built-in zone rules; no extra package. | |
| Calendar removals wiped events outside the exported range. | Removals only within the feed's span, with a size guard. | |
| Daily import ran many steps with its own retry logic and logs per step. | One ledger-based import job, one state file, one health report; jobs take turns (one lock) so the state file isn't written by two at once. | Yes: simpler to support remotely. |
| Health checks and dashboard were separate scripts with their own schedules. | One "Health and dashboard" task; the dashboard reads `health.json`. | Yes. |
| Scheduled-task docs said tasks weren't registered while logs showed them running. | Health report asks Task Scheduler whether each task (including the AI job, when on) exists and points at the current folder and launcher, and reads each job's last status from `data/state.json`. | Yes: the report is the source of truth. |
| Updates were copied by hand. | Nightly updates from releases: hash, release-workflow upload and (once the key exists) signature checked; 48-hour wait; swap by rename with rollback and self-repair after an interrupted update. | Yes. |
| Copilot skills and the "SOUL" instructions are specific to one local. | Kept separately in `copilot/`; the kit's nine skills are generic. | Kept apart on purpose. |
| Contract search and other personal tools (reMarkable OCR, research wiki) | Not in the kit; documented in `reference/local-systems/`. | Add later if pilots ask. |
