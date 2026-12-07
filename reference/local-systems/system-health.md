# System-Health dashboard

## Purpose

Chay runs many automations: daily imports, nightly indexing, handwriting
capture, email and call logging, weekly agent reviews. System-Health answers
"is everything still working?" in one page, so a silent failure is caught in
days instead of weeks. It reads; it never fixes anything. It is the original
of the kit's health + dashboard part.

## Parts

| Part | What it does |
|---|---|
| `registry\systems.json` | One entry per system: owner agent, status (watch, paused, one_time), the checks to run, plain-word thresholds and matching machine rules, known issues |
| `check_health.py` | Runs every read-only check in the registry, grades each system green, yellow, red, unknown or paused, and writes `state\health.json` plus one line per run to `state\history.jsonl`. Standard-library Python, about 15 to 20 seconds. Never runs a check marked `read_only: false`. |
| Project tracker | Per project: active, quiet or missing; open, stale and blocked task-board cards; cards waiting on Chay; latest report from any agent |
| Agent reports | Antigravity writes a weekly report on what scripts can't check, and Codex deep-checks one system a week in rotation. Their findings are shown as "agent lead, not confirmed" and never change a system's status. |
| Usage tracker | Reads local logs for Claude, Codex and Antigravity usage windows and limit blocks. Never contacts a service. Yellow at 70%, red at 90% or when blocked. |
| `dashboard\build_dashboard.py` | Builds `index.html` (opens locally) and `artifact.html` (same page for a private claude.ai artifact) from `health.json`. Plain-language verdict: "All working", "Needs a look", "Some checks could not run" or "Needs repair". |
| `attention\build_attention.py` | Builds a "needs attention" Markdown list (details not read for this page) |

### Grading rules worth copying

- **Unknown is not green.** If a needed check cannot run (missing file,
  timeout, task not found) the system is `unknown`, with the reason.
- **Laptop sleep grace.** Systems that need the laptop awake get 3 extra hours
  before a late run counts against them, and weekend hours can be excluded.
- **Proxy evidence is capped.** If the only evidence is a file's modified time
  rather than a real run record, a red result is lowered to yellow.
- Status pills use shape as well as color, so the page reads without color.

## Schedule

| Time | Job | How |
|---|---|---|
| Daily 06:45 | System Health Daily: `run_daily.ps1` (check, dashboard, attention list) | Windows task |
| Daily 07:00 | Claude task: write usage and task-list readings, rerun, republish the dashboard artifact only if a status changed (`publish_check.py`) | Claude scheduled task |
| Sunday 19:00 | Antigravity weekly report | Windows task |
| Wednesday 09:00 | Codex rotation deep check | Codex app automation |

The Windows tasks run as Chay, only while logged on, not elevated, and catch
up after sleep. `run_daily.ps1` and the weekly job share a lock file so they
never overlap.

`SCHEDULING.md` still says these jobs are "not registered", but daily logs
exist from 2026-11-26 through 2026-12-07 and a weekly Antigravity log from
2026-12-01, so at least the two Windows tasks are running. Whether the Claude
daily task and the Codex automation were created was not checked
**(unverified)**.

## Fit with a Business Agent's work

A rep can't watch logs. The dashboard turns dozens of jobs into one sentence
and a short list, so Chay knows before the morning review whether the email
log, the wiki import or the handwriting capture missed a night, and therefore
whether a "nothing new" result can be trusted before a grievance deadline.

## For the kit

The kit's version should keep: a registry of plain-word thresholds, read-only
checks, unknown-is-not-green, sleep grace, and a single verdict page. It
should drop the multi-agent reports and per-agent usage reading, which depend
on Chay's own accounts.
