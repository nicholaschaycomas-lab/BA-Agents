---
name: build-todo
description: Build today's Daily To Do list from deadlines, open cases, new messages, the calendar and unfinished items. Use when the user says "build my To Do", each morning, and during the scheduled AI job.
---

# Build the Daily To Do

1. Refresh the brief: the kit's Python with `-m aitools.todo` (pre-approved). Read `AI-Tools\data\todo-brief.md`.
2. Read yesterday's list (named in the brief) and today's draft in `Daily To Do/YYYY-MM-DD.md`.
3. Rewrite today's file:
   - `# Daily To Do, <weekday> <date>`
   - **Today's calendar** (from the brief; removed events left out).
   - **Deadlines**: the next 14 days, soonest first, each with its status. A deadline marked Open question says so.
   - **Needs you**: every open NEEDS-YOU item.
   - **Cases**: each open case's next step.
   - **Follow up**: new messages that need a reply (cite the record); discipline flags as leads.
   - **Carried over**: unfinished items from yesterday, unless done.
   Use `- [ ]` checkboxes, one action per line, verb first, with the source or case page.
4. Keep it short: about 20 items at most; put the rest under "Later".
5. Don't delete the user's own lines or ticks. Don't send anything.
