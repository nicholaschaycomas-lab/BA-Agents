# BA AI Kit: changes

## 0.2.0 (2026-12-07): plug-and-play fixes before the P1 spike

From an in-depth review of what breaks on a new PC (`kit/SETUP-RISKS.md`) and
the fixes in the maintainer's own setup (`kit/LOCAL-LESSONS.md`).

- **Automatic updates.** New "AI Workspace - Update" task (03:00) checks the
  GitHub releases, verifies the zip's SHA-256, installs with rollback and
  records the result in `data/update.json`. `updates.mode`: auto, notify, off.
  Releases are built and tested by CI from `kit-v*` tags.
- **Calendar Option A:** Outlook's published ICS link, read directly (recurring
  events, exceptions, cancellations, Windows time zone names, no tzdata
  needed). Removals only inside the span the feed covers. Power Automate
  snapshot stays as Option B.
- **Phone:** reads three XML layouts (SMS Backup & Restore style, filtered
  export, `<sms-log>`/`<call-log>`) and CSV; fixes broken emoji; marks a
  personal SIM on dual-SIM phones; waits for files still being written;
  reports unknown or cut-off files instead of importing half. Duplicates
  across overlapping backups are dropped (schema 2; texts and calls are
  re-read once).
- **Codex:** skills installed to `.agents/skills` (workspace and home) where
  current Codex looks; unattended runs use `--skip-git-repo-check`.
- **Claude Code:** unattended runs use `--permission-mode acceptEdits`; finds
  `claude` in more install places; settings backed up before changes.
- **Databases:** WAL mode and busy timeouts so the MCP servers can read while
  a job writes; the setup and health report warn if `AI-Tools` is in a synced
  folder or paths are near the Windows 260-character limit.
- **Tasks:** created without a fixed user id (works on local, Microsoft and
  domain accounts); health report finds tasks that point at an old folder.
- **Health report:** new checks for import errors, stale texts or calls,
  oversized phone backups, calendar link age and kit update status.
- **Setup instructions:** where Python 3.12 may already be, ignoring the
  Microsoft Store alias, what to do if `winget` is missing, downloading the
  kit from the release with its `.sha256` file.
- `email.extra_folders` for more than one email drop folder;
  `schedule.comms_days` (daily or weekdays).

## 0.1.0 (2026-12-02): first build, for the P1 spike

Built from plan v4 (`kit/PLAN.md`, 2026-12-02). **Not yet tested on a clean
PC**; the P1 spike on the second laptop is its first real run. Untested parts
are marked "P1" in the files.

- `setup.py`: install, update (with rollback), repair, test, uninstall,
  status, single steps, zip hash check.
- `aitools`: daily import with reading copies (pypdf / python-docx; Docling for
  scans when OCR is on), search index (SQLite FTS5), communications index
  (email `.eml`, Android XML and CSV texts and calls, calendar snapshots with
  the completeness and removal rules, transcripts), key dates with quote checks
  and an Outlook `.ics`, contract article index, health report, dashboard,
  Daily To Do brief and draft, scheduled AI job (experimental).
- Three MCP servers (workspace-search, wiki-lookup, comms-log), standard
  library only.
- Nine skills for Claude Code and Codex; scoped permission files for both.
- Pinned packages (`requirements*.lock`, PyPI, hashes) and models
  (`models.lock`).
- Workspace templates, calendar-flow guide, cheat sheet, synthetic test local.
