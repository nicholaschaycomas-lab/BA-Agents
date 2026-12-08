# BA AI Kit: changes

## 0.2.1 (2026-12-08): fixes from the independent audit of 0.2.0

0.2.0 was never installed anywhere: its release workflow failed, so the
release has no files. Every finding of the audit is fixed here.

- **Release workflow** installs the pinned packages before testing (0.2.0's
  tests failed without them, so nothing was published), validates the
  version, signs the zip when the `KIT_SIGNING_KEY` secret exists, and builds
  only files committed to git.
- **Safe updates.** Tasks start `AI-Tools\run-job.py` with AI-Tools as their
  folder, never `app\`. Jobs take turns (one lock); the update waits for a
  running job or tries again the next night. The swap is two renames: if
  `app\` is in use nothing changes (0.2.0 could copy it away, empty it, and
  still report "rolled back"). Config and databases are copied to
  `rollback\` first. A rollback whose own repair fails says so. If the PC
  dies mid-update, `run-job.py` restores the previous version before the
  next job and NEEDS-YOU says so. A release that fails twice isn't retried
  nightly.
- **Trusted updates.** Releases are found by the repository's numeric id;
  files must be uploaded by the release workflow; a release is installed
  only once it is 48 hours old (`updates.min_age_hours`); once the kit ships
  `update-key.txt`, only Ed25519-signed releases are installed. The zip's own
  version must match the release.
- **Hand-edited files.** `settings.json` and `key-dates.json` are read with
  or without a byte-order mark. A broken file no longer stops every job or
  empties the deadlines: the last good key-dates page and calendar are kept,
  a `null` or missing date is an open question, and health and the dashboard
  say what to fix. New `python -m aitools.settings get|set|check`.
- **Your own files.** The kit merges its entries into `.mcp.json` and
  `.claude\settings.json` and removes only those on uninstall; a same-named
  skill of yours is never overwritten or deleted; an adopted workspace's own
  key-dates page and calendar file are kept. `uninstall --purge` removes
  data, settings (and the calendar link), the saved version and downloads.
- **Windows details.** Usernames with accents (the `.pth` file is ASCII; MCP
  servers get `PYTHONPATH`); `&` in paths (task XML escaped); tasks no longer
  wanted are removed; a To Do time near midnight; console output that
  can't be shown is replaced, not a crash; non-admin Python install.
- **Texts and calls.** Schema 3 re-keys stored rows in place (0.2.0 deleted
  them and re-read the files, losing any that had been moved away), after a
  backup. Two different texts in the same second are two rows. Listed
  personal numbers and contacts are never stored, even when personal-SIM
  calls are kept. Excel (cp1252) CSVs read.
- **Calendar and search** dates are the PC's local days; results show local
  times.
- **Documents.** A changed file is read again under the same ID; Word
  tables (wage schedules) are kept in reading copies.
- **Models** are fetched at the pinned commit, from the cache first, so an
  upstream change can't break install or updates.
- **AI job** gets `--add-dir` for `AI-Tools\data` in both apps.
- `setup.py set-workspace <path>` after moving AI-Workspace; one PC per
  workspace (`--take-over-workspace` to hand over).
- Transcription loads its model once per run and stops retrying a recording
  that failed twice. MCP servers load their modules at start.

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
