---
name: fix-my-workspace
description: Diagnose and repair the AI Workspace when something isn't working (jobs not running, missing To Do, stale dashboard, missing MCP tools, errors). Use when the user says "fix my workspace" or "something's broken", or the dashboard shows a problem.
---

# Fix my workspace

Follow the Field Guide's FG-13 order (`AI-Tools\app\FIELD-GUIDE.md`).

1. Run the health report: the kit's Python with `-m aitools.health report` (pre-approved). Read `AI-Tools\data\health.json`.
2. Explain each failing or warning item to the user in plain words, and what you propose to do.
3. Fix only with the user's OK, one item at a time:
   - missing tasks, MCP servers, skills or environment: `"%USERPROFILE%\AI-Tools\.venv\Scripts\python.exe" "%USERPROFILE%\AI-Tools\app\setup.py" repair` (if the environment is gone, use `C:\Program Files\Python312\python.exe`);
   - a failed job: run it once (`-m aitools.jobs <job>`) and read the error;
   - scanned documents needing OCR: with the user's OK, set `features.ocr` to true in `AI-Tools\config\settings.json` and run `setup.py repair` (a large download; warn first);
   - email or calendar flow stale: open the flow's run history with the user (site page 06; `AI-Tools\app\guides\calendar-flow.md`);
   - PC asleep at job times: suggest new times, update `schedule` in settings, then run `setup.py step tasks`;
   - workspace or AI-Tools moved, or tasks point at an old folder: run `setup.py repair` from the new place (it rewrites tasks, MCP servers and skills);
   - the database is in a synced folder (OneDrive, Google Drive, Dropbox): move `AI-Tools` back to the local disk (`%USERPROFILE%\AI-Tools`) and run `setup.py repair`; never sync the database;
   - texts or calls stale: check the phone backup app still saves to the folder in `phone` settings and that the file layout is one the kit reads (`AI-Tools\app\guides\phone-export.md`); `AI-Tools\data\comms-last.json` lists the last errors;
   - calendar link stale or rejected: the published link may have been reset or turned off; walk the user through publishing a new one (`guides\calendar-flow.md` Option A) and put it in `calendar.ics_urls`;
   - kit update failed: read the newest `AI-Tools\data\logs\update-*.txt`; the old version is already back, so the user can keep working.
4. Rerun the health report and show the result.
5. Never work around a security warning (Defender, SmartScreen, UAC): stop and explain it. Never change Defender, the execution policy, or anything outside `AI-Tools` and `AI-Workspace` without asking.
6. If two tries fail, write what you found in `NEEDS-YOU.md` and suggest contacting the site's support contact.
