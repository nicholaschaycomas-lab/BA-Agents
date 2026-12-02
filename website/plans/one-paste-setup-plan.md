# Plan: the BA AI Kit, a download plus one paste

> **Status: APPROVED by Chay, 2026-11-28 (v3).** Implementation follows section
> 6 and is led by Claude. The `complete-ba-agents-website` heartbeat does not
> build the kit; its part is publishing (P7). Website scope stays as recorded in
> `PROJECT-STATE.md`, including its 2026-11-28 decision that Claude workflows run
> in **Claude Code**, not Cowork; "Claude" in this plan means Claude Code.
>
> v2 replaces the "agent writes everything from specs" design of v1 with a
> prebuilt, downloadable kit (Chay, 2026-11-26). Chay's answers: the kit is small
> and served from the gated website, with packages downloaded at setup; it must
> not trigger antivirus; the user typing "yes" to agent safety prompts is fine;
> Chay has a second laptop for testing.
>
> v3 (2026-11-28, Chay: "Let's add them") adds the skills list, the prompt 3 and
> prompt 4 features, the contract article index, transcripts in the comms
> database, and calendar capture (section 2a).

## 1. Goal and how we measure it

**Audience.** Teamsters Business Agents who are not technical and are new to AI,
on Windows, with Claude, ChatGPT or both on a paid plan.

**What they get.** A working, generic version of Chay's stack:
- an LLM wiki of their contracts, with a daily import;
- capture of email, texts, calls, calendar events and transcripts, plus a
  searchable index;
- local tools: document conversion/OCR, search and optional transcription;
- MCP servers and skills for Claude and/or ChatGPT;
- a Daily To Do list;
- a dashboard covering key dates, deadlines, the To Do list and system health.

**Metric.** A *prompt* is one copy/paste from the website into the AI app.

| When | Website steps (no paste) | Pastes |
|---|---|---|
| Before | Install the AI app, confirm the paid plan, download the kit | 0 |
| Setup | — | **1**: "Set up my AI Workspace" |
| Each release | Download the new kit | **1**: "Update my AI Workspace" (0 once the repo is public) |
| Something breaks | — | **0**: the installed "fix my workspace" skill |

**Also tracked in testing:** typed replies (target: the intake form plus about 5
"yes" answers), setup time (target: under 1 hour before the first wiki reading),
and **antivirus detections (target: 0)**.

## 2. What the kit is

The kit is one zip, about 1–5 MB, of **plain text files only**: Python code,
Markdown, JSON/TOML and HTML. It is served from the gated website, within the
Cloudflare free limit of 25 MiB per file. The paste names the kit version and
its SHA-256, so the agent checks it got the right file.

**Two folders** on the user's PC:

```
C:\Users\<user>\AI-Tools\              local disk, outside OneDrive (FG-4)
  app\                                 the kit; replaced whole on each update
    KIT-AGENTS.md                      the agent's setup and run instructions
    FIELD-GUIDE.md
    setup.py                           install / update / repair / test, run with `py`
    requirements.lock                  exact versions, hash-pinned
    aitools\                           importer, convert, search index, comms index,
                                       key dates and checkers, article index, health, dashboard,
                                       Daily To Do, MCP servers
    skills\claude\  skills\codex\
    templates\workspace\               AGENTS.md = CLAUDE.md, wiki skeleton, status, log
    tests\  fixtures\                  synthetic local: public CBAs, fake email and phone exports
  .venv\                               created by setup
  config\settings.json                 written from the intake
  data\                                comms.db, search indexes, run state, logs
  backups\

<OneDrive>\AI-Workspace\               the user's material; updates never touch it
  raw\ (email, texts, calls, calendar, transcripts, documents, notes)   wiki\   Daily To Do\   Dashboard\
```

**Where each part comes from in Chay's stack:**

| Kit part | Chay's original |
|---|---|
| importer | `daily_import_control.py` / `add_sources.py` |
| convert + search | Agent-Toolbox |
| comms index (email, texts, calls, calendar, transcripts) | Email & Phone Log DB |
| contract article index | `article_index.py` |
| `wiki-lookup` MCP | wiki-research |
| `comms-log` MCP | email-log |
| `workspace-search` MCP | agent-toolbox search |
| health + dashboard | System-Health |
| Daily To Do | Muse → ChatGPT → 3 AM review, collapsed into one agent step |

Each part is stripped of member data, Chay's paths and Chay's multi-agent
details.

**Two kinds of scheduled job:**
- **Script jobs** run as Windows tasks with no AI and no usage limits: scan for
  new files, convert, index, communications update, health check, dashboard
  rebuild.
- **AI jobs** run in the AI app's own scheduler: reading new documents into wiki
  pages, and the morning Daily To Do. If the user has both apps, only one app is
  the scheduler; the other is the reviewer.

## 2a. Features and skills added in v3

**Wiki (from prompt 3):**
- case files with timelines;
- key dates and deadlines, with a calendar export (`exports\key-dates.ics`) for
  Outlook; grievance deadlines are verified or labeled **Open question**;
- session handoffs (`HANDOFF.md`);
- a contract article index.

**Communications (from prompt 4):**
- optional discipline-lead screening (results are leads, FG-8);
- links from messages to case files;
- personal-line exclusion (FG-7), set from the intake;
- calendar events and transcripts in the same database.

**Skills, each for both apps:**
1. answer a contract question, with citations;
2. check a deadline;
3. draft a grievance step (DRAFT only, never sent);
4. add a new document;
5. update a case file and timeline;
6. build the Daily To Do;
7. save a handoff / pick up where we left off;
8. fix my workspace;
9. update my workspace.

**Calendar capture.** A second Power Automate flow, using the standard Office 365
Outlook connector:
- a daily **Recurrence** trigger, then **Get calendar view of events (V3)** for
  30 days back to 180 days ahead, then **Create file** (one dated JSON snapshot)
  in `AI-Workspace\raw\calendar\`;
- paged with Top Count / Skip Count, because the action returns at most 256
  events;
- the importer upserts by event ID. An event missing from a newer snapshot,
  inside the shared date window, is marked removed, never deleted;
- a one-time backfill run covers older events;
- not the "added, updated or deleted" trigger: it fires for every occurrence of
  a series, repeats on internal updates, and can report events outside its
  window as deleted;
- source: https://learn.microsoft.com/en-us/connectors/office365/ (checked
  2026-11-28).

This covers calendars held in the work Microsoft 365 account. The intake asks
where the user's calendar lives; Google or phone-only calendars need another
route (**Open question**).

**Decision (Chay, 2026-11-28).** The kit uses this flow, which runs as the user
and needs no second agent. Chay's own system exports the calendar through Muse,
Chay's designated digital assistant; Chay does not expect other Business Agents
to set up a multi-agent workflow.

## 3. Antivirus rules (the build enforces these)

The aim is that nothing in the kit or the setup looks like malware to Defender,
SmartScreen, Smart App Control or a typical endpoint-security tool.

1. **No executable or script-host files in the kit.** No `.exe .dll .ps1 .psm1
   .bat .cmd .vbs .js .wsf .hta .lnk .scr .msi`. `build_kit.py` fails on
   anything outside an allowlist of extensions (.py .md .json .toml .html .css
   .txt .csv .eml .xml .lock).
2. **Run code only through signed programs that are already trusted:**
   - `winget`, which is Microsoft's, installs **Python 3.12** (signed by the
     Python Software Foundation) and, optionally, **Ollama** (signed).
   - Everything else runs as `py` / `python.exe` / `pythonw.exe` from that
     install or the kit's venv.
   - **No uv** unless the spike shows its exe is signed and passes Smart App
     Control.
   - Because nothing is executed directly by Windows, the download's
     "Mark of the Web" doesn't matter, and **no `Unblock-File`** is needed.
3. **Packages come only from PyPI, through `pip install --require-hashes -r
   requirements.lock`.** That means exact versions and verified hashes, and no
   other download sources. The one exception is model files from their
   official hosts (Docling and Whisper models), fetched by the libraries
   themselves.
4. **Patterns that are never used anywhere:**
   - in commands: `-ExecutionPolicy Bypass`, `-WindowStyle Hidden`, encoded
     commands, download-and-run (`iwr | iex`);
   - in Windows: admin rights / UAC elevation, Defender exclusions, Run keys or
     Startup-folder entries, services.
5. **Scheduled tasks:**
   - each runs as the current user, not elevated;
   - each action is `pythonw.exe -m aitools.<job>` from the venv;
   - names are plain, such as `AI Workspace - Daily import`;
   - the agent creates them one at a time and tells the user each one.
6. **Visible and reversible.** `setup.py uninstall` removes the tasks, the app
   registrations and the venv. It leaves AI-Workspace and `data\` alone unless
   the user asks.

## 4. The user's journey

1. **Website pages (no paste):** install the app and confirm a paid plan (pages
   03/04), then download the kit and save it to Downloads. The page shows what
   to expect: one Python install and a few "Allow?" questions from the AI app.
2. **Paste 1, "Set up my AI Workspace":**
   - **Intake.** The agent finds the zip, checks its SHA-256, and runs one
     intake form: local, apps, OneDrive path, Outlook / Power Automate, phone
     type and work-vs-personal line (FG-7), employers and where their contracts
     are, where the calendar lives, discipline-lead screening on or off,
     morning To Do time, whether the PC is on overnight, and optional
     features. It confirms a summary with the user.
   - **Install.** It extracts the zip to `AI-Tools\app` (with a "yes") and
     installs Python with `winget` (with a "yes"). It then runs `py setup.py
     install`, which creates the venv, installs pinned packages and writes
     `settings.json`.
   - **Workspace and registration.** `setup.py` creates or adopts AI-Workspace
     from the templates, and registers the MCP servers and skills in each
     installed app.
   - **Scheduled jobs.** It creates the Windows tasks and the app's scheduled AI
     jobs. It runs each once with the user watching, so the user approves
     permissions while the agent is there.
   - **Tests.** `setup.py test` runs against the bundled synthetic local; all
     tests must pass.
   - **Hands-on steps.** The agent walks the user through the Power Automate
     flows (email and calendar) and phone export (from prompts 01, 02 and site
     page 06). Anything not
     finished goes on **`NEEDS-YOU.md`**, which shows in the To Do list and on
     the dashboard.
   - **First wiki reading.** It starts the first reading of the user's
     contracts. This is an AI job and can continue over a day through the
     scheduler.
   - **Wrap-up.** It opens the dashboard and leaves the cheat sheet.
3. **Updates.** The user downloads the new kit, then makes paste 2: "Update my
   AI Workspace (version N, hash H)". `setup.py update` backs up, replaces
   `app\`, migrates `config` and `data`, re-registers, and re-runs the tests.
   When the repo is public, the "update my workspace" skill fetches and checks
   the release itself, so no paste is needed.
4. **Problems.** The user types "fix my workspace". The skill follows the FG-13
   order: run the health report, explain it, and fix only with the user's OK.

## 5. Shared rules v2 (changes to `prompts/_SHARED-coworking-rules.md`)

- **Interview style.** One intake form, then run to completion. Stop only for
  installs, sign-ins, steps only the user can do, and anything that failed
  twice.
- **Rule 8.** Paid AI accounts only, and **no free cloud AI services**. Local
  models that send nothing off the PC (Docling, Whisper, Ollama) are allowed, if
  the user's local allows them.
- **Rule 7 stays** (check your local's bylaws and data policy). Add the SSN rule:
  never copy an SSN; write "[SSN on file]" with its location.
- **Rule 11.** The Field Guide ships in the kit; the GitHub link is a fallback
  once the repo is public.
- **New rule.** Follow the section 3 antivirus rules. Never work around a
  security warning: stop and explain it.

## 6. Chay's build plan (maintainer side)

Per Chay's rules: Claude splits the work into goals, a Sonnet 5.5 medium-effort
subagent does each goal after its approach is approved, goals run one at a time,
and Claude verifies each goal before ticking it.

| Phase | Work | Done when |
|---|---|---|
| **P1 Spike (second laptop)** | Clean Windows user, Defender defaults, Smart App Control state recorded. Test: download a test zip from a gated preview; `winget` Python; hash-pinned `pip` install of Docling; a scheduled task running `pythonw.exe` from a venv; MCP and skill registration in Claude desktop and Codex (confirm Codex's skill and config locations); creating an app scheduled job from inside a session | Every step works with **0 entries in Defender's protection history** and no SmartScreen or SAC prompts; any failures redesigned |
| P2 Generic package | `aitools` extracted from Chay's code, one goal per component (importer, convert/search, comms index incl. calendar and transcripts, key dates + checkers + .ics, article index, MCP servers, health + dashboard, Daily To Do), each with tests | All component tests pass on the synthetic local |
| P3 Setup | `setup.py` (install, update, repair, test, uninstall), `KIT-AGENTS.md`, the nine skills for both apps, the calendar flow guide, templates, rules v2, new Field Guide entries (antivirus warnings, unattended permissions, usage limits) | `setup.py test` passes on Chay's laptop in a throwaway folder |
| P4 Fixtures | Synthetic local: 2 public CBAs, fake `.eml` set, fake SMS, call, calendar and transcript files; **no real member data** | Committed |
| P5 Build + release tooling | `build_kit.py` in BA-Agents: extension allowlist, the same zip every build, SHA-256, version stamp; prompts 05/06 generated with the version and hash filled in | Same commit → same hash |
| **P6 Dry runs (second laptop)** | Fresh Windows user each time: Claude only, ChatGPT only, both; then an update from N to N+1 | 1 paste; tests pass; typed replies and time recorded; **0 antivirus detections** |
| P7 Publish | `workflows.json` entries, the kit as a gated download, preview → Chay approves → Codex publishes (PUBLISHING.md) | Live behind the domain gate |
| P8 Pilot | 1–2 BAs, with Chay on call | Both done with 1 paste and no security prompts |
| Later | Repo public → update skill fetches releases; Mac; add-ons (reMarkable, labor-law research MCPs) | — |

Left out of v1: the multi-agent board, Muse, Gemini, Grok, reMarkable OCR, the
usage tracker, the claude.ai dashboard copy, CourtListener, GovInfo and
Firecrawl.

## 7. Risks and open questions

- **Locals' own security software and IT rules (Open question).** A union-issued
  laptop may block `winget` or Python, or require IT approval. The site should
  say so up front, and the intake asks "Is this a union-managed computer?" P8
  should include at least one managed laptop if possible.
- **Smart App Control.** If it is on, unsigned files that Windows runs directly
  are blocked. The rule-1 design avoids that, but P1 must confirm that `pythonw`
  from a venv (a copied launcher) is allowed.
- **Download size at setup.** Docling with PyTorch (CPU) is about 1–2 GB from
  PyPI, plus models. Setup warns about the time, and Docling is optional for
  users whose contracts are already text PDFs.
- **Usage limits** on Pro/Plus plans can pause the first wiki reading; the
  scheduler resumes it, and the dashboard shows "paused until …".
- **Power Automate licensing** varies by local's Microsoft 365 plan; fallback:
  an Outlook rule or a periodic manual export (prompt 01).
- **Calendar flow (Open question).** Not yet built or tested; a local's tenant
  policy may block the connector. P1 or P2 must run it once end to end.
- **PC asleep** at scheduled times (Chay's KI-03): the intake asks, and tasks
  are set to run when the PC is usually on, with "run when available".
