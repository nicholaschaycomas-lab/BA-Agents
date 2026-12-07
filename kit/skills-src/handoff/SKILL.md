---
name: handoff
description: Save a handoff at the end of a session, or pick up where we left off at the start of one. Use when the user says "save a handoff", "we're done for today", "pick up where we left off", or "what were we doing".
---

# Save a handoff / pick up where we left off

**Save:** add a new entry at the top of `HANDOFF.md`, just below the title:

    ## YYYY-MM-DD HH:MM: <one-line topic>
    - Done: ...
    - In progress: ... (files, case pages)
    - Next: ...
    - Open questions: ...
    - Not read: ...

Also append one line to `wiki/log.md`.

**Pick up:** read the newest `HANDOFF.md` entry, `NEEDS-YOU.md` and today's To Do. Summarize them in five lines or fewer, then ask which item to start (or continue the "Next" item if the user already said).
