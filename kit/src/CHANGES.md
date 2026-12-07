# BA AI Kit: changes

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
