# Setup risks on a new PC (Claude Code and Codex)

Review of 2026-12-07, kit 0.1.0 → 0.2.0. Each row is something that can
stop a non-technical BA setting the kit up on their own Windows PC, and what
0.2.0 does about it. "P1" means only the second-laptop test can confirm it.

## Before 0.2.0: the biggest gaps

| # | Problem | Who it hits | 0.2.0 |
|---|---|---|---|
| 1 | Prompt 05 pointed at a zip that existed only on the maintainer's laptop; there was no download to give anyone. | Everyone | Releases built and published by CI from `kit-v*` tags; prompts give the release address and check its `.sha256`. |
| 2 | Prompt 05 embedded a hash; any rebuild (new commit, new date) changed the zip, so the pasted hash and the download could disagree. | Everyone | Prompts compare against the `.sha256` published with the release. |
| 3 | No way to ship fixes without each user pasting prompt 06. | Everyone | Nightly Update task with hash check and rollback; `notify` and `off` modes. |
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
| 14 | Changing the user's Claude `settings.json` could lose their own settings. | Backed up to `settings.before-ba-ai-kit.json` first. |

## Folders and files

| # | Risk | 0.2.0 handling |
|---|---|---|
| 15 | A SQLite database inside OneDrive, Google Drive or Dropbox gets copied mid-write and corrupts. | `AI-Tools` (tools and databases) stays on the local disk; setup and health report warn if it's in a synced folder. FG-K8. |
| 16 | Moving AI-Workspace or AI-Tools breaks scheduled tasks (error 0x8007010B) and relative paths. | Health report finds tasks pointing at an old folder; `setup.py repair` rewrites them. |
| 17 | Export flows keep writing to the old folder after a move. | Health report checks each raw folder's freshness and names the stale one. |
| 18 | Deep OneDrive paths pass Windows' 260-character limit. | Warning at setup and in the health report for paths over 240. |
| 19 | Paths with `&` or `'` break when a task runs through `cmd.exe`. | Tasks are XML with the program and arguments separate; no `cmd /c`. |
| 20 | A job writes while an MCP server reads, giving "database is locked". | WAL mode, busy timeouts, read-only URI for MCP reads. |

## Exports

| # | Risk | 0.2.0 handling |
|---|---|---|
| 21 | Phone backup apps change their XML layout after updates (three layouts seen in one year). | Reads all three plus CSV; unknown layouts are reported, not half-imported. |
| 22 | Emoji saved as broken surrogate pairs make the XML unreadable. | Fixed while reading. |
| 23 | Full daily backups of all texts reach hundreds of MB per day. | Guide says back up new messages only; health report flags folders over 5 GB. |
| 24 | A backup still being written gets imported half-done. | Phone files wait 120 seconds after their last change; a count mismatch is a warning and the file is retried. |
| 25 | Dual-SIM phones mix personal texts into the work index. | `phone.personal_subscription_ids`; personal calls kept only if asked. |
| 26 | Overlapping backups import the same message twice. | Stable keys per message; schema 2 re-reads once to clean old duplicates. |
| 27 | Windows has no time zone database for Python. | Built-in US zones and Windows zone names; no `tzdata` needed. |
| 28 | A calendar feed that only covers a few months makes older events look deleted. | Removals only inside the span the feed covers; a >25% drop is held for review. |
| 29 | The published calendar link is a secret anyone can use, and tenants can turn publishing off. | Stored only in local settings; FG-K6 on resetting it; Option B as fallback. |

## Running every day

| # | Risk | 0.2.0 handling |
|---|---|---|
| 30 | PC asleep or off at job times. | "Run when available"; intake asks when the PC is on. |
| 31 | Tasks created with a fixed user id fail on Microsoft or domain accounts. | Tasks use the interactive user with no stored id or password. |
| 32 | Quiet failures (a job stops importing and nobody notices). | `data/comms-last.json` and the health report surface errors and staleness on the dashboard and in NEEDS-YOU. |
| 33 | An update replaces the app while Windows holds it open. | The updater moves out of the app folder first and restores the old copy if any check fails. |

## Still open (P1)

- Whether each app reads the permission files without a restart.
- Whether Codex shows `.agents/skills` from AI-Workspace without extra steps.
- Whether a tenant allows publishing calendars, and how far ahead its feed runs.
- Whether unattended Claude and Codex runs work from Task Scheduler.
- Defender and SmartScreen behavior on the downloaded zip.
