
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
