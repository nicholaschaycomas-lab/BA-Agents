
---

## Kit entries (BA AI Kit, added 2026-12-02)

### FG-K1: A security warning appears (Defender, SmartScreen, an unexpected UAC prompt)

**Stop.** Don't click past it and don't let the AI work around it. The kit is
built so none should appear: it contains only text files, installs software
only through `winget` from Microsoft's default source, and never changes
Defender or the execution policy. Expected approvals are only the `winget`
installers (Python; Ollama if chosen). Anything else: take a screenshot, tell
the AI to stop and explain, and contact the site's support contact. To see what
Defender did: Windows Security → Virus & threat protection → Protection
history.

### FG-K2: The AI keeps asking "Allow?" for its own commands

The kit ships permission files that pre-approve only its own commands
(`AI-Tools\app\permissions\README.md`). If the app still asks each time, it
may need reopening once in AI-Workspace so it reads them. Don't approve
"always allow" for commands you don't recognize, and never for installs.

### FG-K3: Usage limits pause the work

Pro and Plus plans have usage limits. The first reading of many contracts can
hit them. Nothing is lost: the reading queue keeps its place, the scheduled
job (or your next "add the new documents") carries on, and the dashboard shows
how many documents are waiting.

### FG-K4: Jobs didn't run because the PC was asleep

Scheduled tasks are set to "run as soon as possible after a missed start", so
they run when the PC wakes. If they still miss, say "fix my workspace" and
pick times when the PC is usually on.

### FG-K5: The kit updated itself overnight

From 0.2.0 the "AI Workspace - Update" task checks for a new kit each night,
checks its fingerprint (SHA-256) and installs it. If a check fails the old
version comes back by itself. The dashboard shows the version and the last
check. To stop automatic updates, say "turn kit updates to notify only" (the
AI sets `updates.mode` to `notify`). Your AI-Workspace files are never
changed by an update.

### FG-K6: The published calendar link

The quickest calendar feed is Outlook's published ICS link. Anyone who has
the link can read your calendar, so treat it like a password: don't paste it
in email or chat, and if it leaks, use "Reset links" in Outlook's Shared
calendars settings and give the AI the new one. Some organizations turn
publishing off; then use the Power Automate snapshot (Option B in
`guides/calendar-flow.md`).

### FG-K7: Texts or calls stopped importing

Phone backup apps change their file layout after updates. The kit reads the
common layouts and says on the dashboard when a file isn't one it knows.
Keep the original file and say "fix my workspace". Large daily backups
(hundreds of MB) slow everything down: back up only new messages, or keep
fewer days, as `guides/phone-export.md` explains.

### FG-K8: Don't keep the database in OneDrive or Google Drive

`AI-Tools` (the tools and the database) lives on the local disk on purpose.
Sync apps can copy a database while it is being written, and the copy breaks.
Only AI-Workspace (your documents and notes) goes in OneDrive.
