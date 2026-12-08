# Setup risks on a new PC (Claude Code and Codex)

Review of 2026-12-07, kit 0.1.0 → 0.2.0, checked against the code by an
independent audit on 2026-12-08 and corrected in 0.2.1 (rows marked
**0.2.1**). Each row is something that can stop a non-technical BA setting
the kit up on their own Windows PC, or hurt them later, and what the kit does
about it. "P1" means only the second-laptop test can confirm it.

## Before 0.2.0: the biggest gaps

| # | Problem | Who it hits | 0.2.0 |
|---|---|---|---|
| 1 | Prompt 05 pointed at a zip that existed only on the maintainer's laptop; there was no download to give anyone. | Everyone | Releases built and published by CI from `kit-v*` tags; prompts give the release address and check its `.sha256`. **0.2.1:** the 0.2.0 workflow tested without the kit's packages, so it failed and published no files; CI now installs `requirements.lock` first and `setup.py test` stops early with a clear message if packages are missing. |
| 2 | Prompt 05 embedded a hash; any rebuild (new commit, new date) changed the zip, so the pasted hash and the download could disagree. | Everyone | Prompts compare against the `.sha256` published with the release. |
| 3 | No way to ship fixes without each user pasting prompt 06. | Everyone | Nightly Update task with hash check and rollback; `notify` and `off` modes. **0.2.1:** turning updates (or the AI job) off now removes its task; a release that fails twice isn't retried nightly. |
| 4 | Codex skills went to `~/.codex/skills`, which current Codex no longer reads. | Codex | Skills also go to `AI-Workspace\.agents\skills` and `~\.agents\skills`. |
| 5 | `codex exec` refuses to run outside a Git repository. | Codex AI job | `--skip-git-repo-check`. |
| 6 | `claude -p` stops at the first file edit with no one to approve it. | Claude AI job | `--permission-mode acceptEdits` (still limited by the kit's permission file). |
| 7 | Calendar needed a Power Automate flow, which some plans don't license and which took the longest to set up. | Microsoft 365 users | Option A: published ICS link read directly. Option B stays. |

## Install

| # | Risk | 0.2.0 handling |
|---|---|---|
| 8 | Python 3.12 lands in `Program Files` or `%LOCALAPPDATA%\Programs` depending on scope; `python` on PATH may be the Microsoft Store alias that opens the Store. | KIT-AGENTS step 4 lists the places to look and says to ignore `WindowsApps`. Tasks and MCP servers use full paths. |
| 9 | `winget` missing on older or managed PCs. | KIT-AGENTS: install "App Installer" from the Store, or the python.org installer as a fallback. |
| 10 | Claude Code on Windows used to need Git for Windows. | No longer required; noted for P1. |
| 11 | Codex's sandbox blocks network for `pip`. | Permission file plus one approval; P1 records it. |
| 12 | Codex asks to trust the folder before reading `.agents` and `config.toml` project files. | Noted in KIT-AGENTS; answer yes for AI-Workspace. |
| 13 | Opening the repo itself in Claude Code shows the maintainer's `.mcp.json` (nine `npx` servers) and prompts for each. | Users never open the repo; they get the zip. Kept as a maintainer note. |
| 14 | Changing the user's Claude `settings.json` or `.mcp.json` could lose their own settings, servers or skills. | **0.2.1:** the kit merges its entries into both files and records exactly what it added; uninstall removes only those. Skill folders carry a marker; a same-named skill of the user's is never overwritten or deleted. 0.2.0's whole-file copies are put back from the backup. |

## Folders and files

| # | Risk | 0.2.0 handling |
|---|---|---|
| 15 | A SQLite database inside OneDrive, Google Drive or Dropbox gets copied mid-write and corrupts. | `AI-Tools` (tools and databases) stays on the local disk; setup refuses a synced folder and the health report flags one. **0.2.1:** also finds SharePoint libraries synced by OneDrive (their mount points from the registry). FG-K8. |
| 16 | Moving AI-Workspace or AI-Tools breaks scheduled tasks (error 0x8007010B) and relative paths. | Health report finds tasks pointing at an old folder; `setup.py repair` rewrites them. **0.2.1:** `setup.py set-workspace <new path>` moves the kit to a moved AI-Workspace (repair alone recreated the old one). |
| 17 | Export flows keep writing to the old folder after a move. | Health report checks each raw folder's freshness and names the stale one. |
| 18 | Deep OneDrive paths pass Windows' 260-character limit. | Warning at setup for a long AI-Tools path; **0.2.1:** the health report checks `raw`, `wiki` and `Daily To Do` for paths over 240. |
| 19 | Paths with `&` or `'` break when a task runs through `cmd.exe`. | Tasks are XML with the program and arguments separate; no `cmd /c`. **0.2.1:** the XML is escaped too (0.2.0 failed to register a task for a path with `&`). |
| 20 | A job writes while an MCP server reads, giving "database is locked". | WAL mode, busy timeouts, read-only URI for MCP reads. |

## Exports

| # | Risk | 0.2.0 handling |
|---|---|---|
| 21 | Phone backup apps change their XML layout after updates (three layouts seen in one year). | Reads all three plus CSV; unknown layouts are reported, not half-imported. |
| 22 | Emoji saved as broken surrogate pairs make the XML unreadable. | Fixed while reading. |
| 23 | Full daily backups of all texts reach hundreds of MB per day. | Guide says back up new messages only; health report flags folders over 5 GB. |
| 24 | A backup still being written gets imported half-done. | Phone files wait 120 seconds after their last change; a count mismatch is a warning and the file is retried. |
| 25 | Dual-SIM phones mix personal texts into the work index. | `phone.personal_subscription_ids`; calls on the personal SIM kept only if asked. **0.2.1:** listed personal numbers and contacts are always left out, even when personal-SIM calls are kept. |
| 26 | Overlapping backups import the same message twice. | **0.2.1:** keys are number + second + direction (+ a hash of the text), so two different texts in the same second stay apart; schema 3 re-keys stored rows in place and merges duplicates (0.2.0 deleted all texts and re-read files, losing any that had been moved away), after a backup in `data\backups`. |
| 27 | Windows has no time zone database for Python. | Built-in US zones and Windows zone names; no `tzdata` needed. |
| 28 | A calendar feed that only covers a few months makes older events look deleted. | Removals only inside the span the feed covers; a >25% drop is held for review. |
| 29 | The published calendar link is a secret anyone can use, and tenants can turn publishing off. | Stored only in local settings; FG-K6 on resetting it; Option B as fallback. |

## Running every day

| # | Risk | 0.2.0 handling |
|---|---|---|
| 30 | PC asleep or off at job times. | "Run when available"; intake asks when the PC is on. |
| 31 | Tasks created with a fixed user id fail on Microsoft or domain accounts. | Tasks use the interactive user with no stored id or password. |
| 32 | Quiet failures (a job stops importing and nobody notices). | `data/comms-last.json` and the health report surface errors and staleness on the dashboard and in NEEDS-YOU. **0.2.1:** a hand-edited `settings.json` or `key-dates.json` (a byte-order mark from PowerShell 5.1, a typo, a `null` date) no longer stops every job or empties the deadlines silently: it's read with or without the mark, a broken file keeps the last good outputs, and health and the dashboard say what to fix. Agents change settings with `python -m aitools.settings set`. |
| 33 | An update replaces the app while Windows holds it open. | **0.2.1:** tasks start `AI-Tools\run-job.py` with AI-Tools as their folder, never `app\`; jobs run one at a time (`data\jobs.lock`) and the updater waits for them; the swap is two renames (never copy-then-delete, which in 0.2.0 could empty `app\`); if `app\` is in use nothing changes. If the PC dies mid-update, `run-job.py` puts the previous version back before the next job. |

## Found by the 0.2.0 audit (fixed in 0.2.1)

| # | Risk | 0.2.1 handling |
|---|---|---|
| 34 | Windows usernames with accents (José): Python 3.12 reads `.pth` files in the Windows code page, so the MCP servers couldn't import the kit. | The `.pth` line is pure ASCII; MCP entries also set `PYTHONPATH`. |
| 35 | OCR model pinned to a branch name: any upstream commit broke install, repair and every nightly update. | Models fetched at the pinned commit, from the cache first. |
| 36 | Updates were checked against a hash published beside the zip, so a stolen token could ship code to every PC within a day. | Releases looked up by the repository's numeric id; files must be uploaded by the release workflow; a release is installed only once it is 48 hours old; once `kit/src/update-key.txt` exists, every update must carry an Ed25519 signature from the release key. |
| 37 | Missed tasks all start together when the PC wakes and raced on the same files. | One job lock; a job that waits too long is logged as skipped, not failed. |
| 38 | The scheduled AI job couldn't read or write `AI-Tools\data` (outside the workspace). | `--add-dir` for both apps; `additionalDirectories` in the Claude permission file. |
| 39 | Uninstall left every imported email and text, the settings and the calendar link. | `uninstall --purge` removes data, settings, the saved previous version and downloads; tasks are found by name as well as from the registry file. |
| 40 | Two PCs on one OneDrive workspace give documents different IDs and rewrite each other's pages. | The workspace records which PC runs it; a second install stops and asks; `--take-over-workspace` hands it over and the old PC's jobs stop. |
| 41 | Python installs `--scope machine` need an admin. | KIT-AGENTS falls back to `--scope user`. |

## Still open (P1)

- Whether each app reads the permission files without a restart.
- Whether Codex shows `.agents/skills` from AI-Workspace without extra steps.
- Whether a tenant allows publishing calendars, and how far ahead its feed runs.
- Whether unattended Claude and Codex runs work from Task Scheduler.
- Defender and SmartScreen behavior on the downloaded zip.
- A non-admin user (Python per-user install, tasks without elevation).
- A Windows username with accents, end to end (MCP servers start in both apps).
- An update while another job is running, and while a terminal is open in `AI-Tools\app` (the update must wait or change nothing).
- `schtasks` registration without a user id on local, Microsoft and Entra accounts; `schtasks /Query /XML` output decoding.
- `claude -p --add-dir` and `codex exec --add-dir` with the AI-Tools data folder.
