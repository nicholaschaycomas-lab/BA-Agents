# Plan: the BA AI Kit, a download plus one paste

> **Status: v4, 2026-12-02.** Applies Chay's answers to the 2026-12-02 review
> of v3 (approved 2026-11-28). The decisions are Chay's; this text applies
> them and awaits Chay's read-through. It supersedes
> `website/plans/one-paste-setup-plan.md` (the v3 snapshot); copy it over the
> original in the website project when approved.
>
> Implementation follows section 6 and is led by Claude. The
> `complete-ba-agents-website` heartbeat doesn't build the kit; its part is
> publishing (P7). The two supported apps are **Claude Code** (the Code tab in
> the Claude app) and **ChatGPT Codex**. The website runs on Cloudflare
> (free).

## 0. What changed in v4

| # | Change | Source |
|---|---|---|
| 1 | Assume Smart App Control is **off**; removed its risks and tests. | Chay, 12-02 |
| 2 | The user installs **only the AI app**. Everything else (Python, and anything else a step needs) is installed by the agent, with the user approving in Windows. | Chay, 12-02 |
| 3 | Users are **admins** of their own PC. Installers may ask Windows for admin approval; the user approves. | Chay, 12-02 |
| 4 | The **Daily To Do** and all other AI jobs run in the app used for setup. | Chay, 12-02 |
| 5 | The kit ships **scoped permission files** so the AI app stops asking about each of its own setup commands. | Approved fix |
| 6 | Assume **Defender on default settings** is the only security software. | Chay, 12-02 |
| 7 | No legal-consent or similar prompts: users are trained already. | Chay, 12-02 |
| 8 | Calendar: completeness check before marking removals; stable event keys; time zones; paging not tied to a fixed page size. | Approved fixes |
| 9 | Model files are **version-pinned**. | Understood |
| 10 | Hash wording corrected (section 2). | Chay, 12-02 |
| 11 | No backup policy: users decide what to back up. The kit keeps only the pre-update copy it needs to roll back. | Chay, 12-02 |
| 12 | Rule 8 allows local models **in the kit and internal documents only**; website wording is unchanged. | Chay, 12-02 |
| 13 | "One intake form, then run to completion" confirmed. | Chay, 12-02 |
| 14 | New pastes are prompts 05 and 06; `prompts-src/build.py` now builds any numbered prompt (10 and up included). | Approved; done |
| 15 | Private-vs-public repo (and the update path) deferred until after launch; site and repo public for a short test period. | Chay, 12-02 |
| 16 | **Kit 0.2.0 (2026-12-07):** updates come from GitHub releases (`kit-v*` tags, built and tested by CI); installed kits check nightly and install with hash check and rollback (`updates.mode` auto / notify / off). Calendar Option A (Outlook published ICS link) added before the Power Automate snapshot. Phone importer reads three XML layouts and CSV. Codex skills moved to `.agents/skills`. See `SETUP-RISKS.md` and `LOCAL-LESSONS.md`. | Chay asked for plug and play, 12-07 |

## 1. Goal and how we measure it

**Audience.** Teamsters Business Agents who are not technical and are new to
AI, on Windows, with Claude, ChatGPT or both on a paid plan. Each user is an
admin of their own PC. Defender runs on default settings and is the only
security software. Smart App Control is off.

**What they get.** A working, generic version of Chay's stack:
- an LLM wiki of their contracts, with a daily import;
- capture of email, texts, calls, calendar events and transcripts, plus a
  searchable index;
- local tools: document conversion/OCR, search and optional transcription;
- MCP servers and skills for Claude Code and/or Codex;
- a Daily To Do list;
- a dashboard covering key dates, deadlines, the To Do list and system health.

**What the user touches.** Only three things: the **AI app** (Claude Code or
Codex), the **website**, and **Windows approval prompts** (UAC and the
like). The user never has to find, download or install another desktop
application. Hands-on steps outside those three are limited to web pages
(Power Automate) and the user's phone (its backup app).

**Metric.** A *prompt* is one copy/paste from the website into the AI app.

| When | Website steps (no paste) | Pastes |
|---|---|---|
| Before | Install the AI app, confirm the paid plan, download the kit | 0 |
| Setup | — | **1**: "Set up my AI Workspace" |
| Each release | Download the new kit | **1**: "Update my AI Workspace" (may drop to 0 after launch; section 4) |
| Something breaks | — | **0**: the installed "fix my workspace" skill |

**Also tracked in testing:** typed replies (target: the intake form plus
about 5 "yes" answers in the AI app), Windows approvals (target: 3 or fewer),
setup time (target: under 1 hour before the first wiki reading), and
**Defender detections (target: 0)**.

## 2. What the kit is

The kit is one zip, about 1–5 MB, of **plain text files only**: Python code,
Markdown, JSON/TOML and HTML. It's served from the gated website, within the
Cloudflare free limit of 25 MiB per file. The paste names the kit version and
its SHA-256, so the agent can confirm the download is complete and is the
expected version. (Because the hash is published on the same site as the
zip, it doesn't protect against a compromised website; the site's access
controls do that.)

**Two folders** on the user's PC:

```
C:\Users\<user>\AI-Tools\           local disk, outside OneDrive (FG-4)
  app\                              the kit; replaced whole on each update
    KIT-AGENTS.md                   the agent's setup and run instructions
    FIELD-GUIDE.md
    setup.py                        install / update / repair / test / uninstall
    requirements.lock               exact versions, hash-pinned
    models.lock                     pinned model revisions and their hashes
    permissions\                    scoped permission files for each app (section 3, rule 7)
    aitools\                        importer, convert, search index, comms index,
                                    key dates and checkers, article index, health,
                                    dashboard, Daily To Do, MCP servers
    skills\claude\  skills\codex\
    templates\workspace\            AGENTS.md = CLAUDE.md, wiki skeleton, status, log
    tests\  fixtures\               synthetic local: public CBAs, fake email and phone exports
  .venv\                            created by setup
  config\settings.json              written from the intake
  data\                             comms.db, search indexes, run state, logs
  rollback\                         the previous app\ and config\, kept until the next update passes its tests

<OneDrive>\AI-Workspace\            the user's material; updates never touch it
  raw\ (email, texts, calls, calendar, transcripts, documents, notes)  wiki\  Daily To Do\  Dashboard\
```

Users decide for themselves what to back up. The kit doesn't create backups
beyond `rollback\`.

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
- **AI jobs** run in the **app used for setup**: reading new documents into
  wiki pages, and the morning Daily To Do. If the user has both apps, the other
  one gets the MCP servers and skills but runs no scheduled jobs. How Claude
  Code runs an AI job unattended is an open question for P1 (section 7).

## 2a. Features and skills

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

**Calendar capture.** A second Power Automate flow, using the standard Office
365 Outlook connector:
- a daily **Recurrence** trigger, then **Get calendar view of events (V3)** for
  30 days back to 180 days ahead, then **Create file** (one dated JSON
  snapshot) in `AI-Workspace\raw\calendar\`;
- **paging:** request pages with Top Count / Skip Count and keep going until a
  page comes back shorter than requested. Don't assume a fixed maximum page
  size; P1 measures the real one with a busy calendar;
- **completeness:** the snapshot records the window, the page count and the
  total event count, and ends with a `complete: true` marker written only
  after the last page. The importer treats a snapshot without the marker, or
  with a count that doesn't match its contents, as **partial**: it adds and
  updates events from it but marks nothing removed;
- **matching:** the importer keys each event on its `iCalUId` plus its
  occurrence start time, not the connector's event ID (which can change when
  an event moves between calendars, and differs per occurrence of a series).
  It stores each time with its time zone (the connector returns UTC);
- **removals:** an event missing from a newer **complete** snapshot, inside the
  shared date window, is marked removed, never deleted;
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
and needs no second agent.

## 3. Install and security rules (the build enforces these)

The aim is that nothing in the kit or the setup triggers Defender (default
settings) or SmartScreen.

1. **No executable or script-host files in the kit.** No `.exe .dll .ps1 .psm1
   .bat .cmd .vbs .js .wsf .hta .lnk .scr .msi`. `build_kit.py` fails on
   anything outside an allowlist of extensions (.py .md .json .toml .html .css
   .txt .csv .eml .xml .lock).
2. **The user installs nothing by hand except the AI app.** The agent installs
   everything else with **`winget`** (Microsoft's, signed), choosing signed
   packages from the default source:
   - **Python 3.12** (signed by the Python Software Foundation), for all users;
   - anything else a supported step needs (for example, anything Claude Code on
     Windows requires that the Claude app doesn't include, if P1 finds any);
   - optionally **Ollama** (signed).

   Installers may ask Windows for admin approval. The user approves them in
   Windows; that is one of the three things the user touches.
   After installing Python, the agent calls it by its **full path**, because the
   agent's already-open shell doesn't see the new PATH.
3. **Packages come only from PyPI, through `pip install --require-hashes -r
   requirements.lock`.** That means exact versions and verified hashes, and no
   other download sources. The one exception is model files from their
   official hosts (Docling and Whisper models), fetched at the **revision and
   hash pinned in `models.lock`**; setup checks each file's hash before use.
4. **Patterns that are never used anywhere:**
   - in commands: `-ExecutionPolicy Bypass`, `-WindowStyle Hidden`, encoded
     commands, download-and-run (`iwr | iex`, `curl | sh`);
   - in Windows: Defender exclusions, Run keys or Startup-folder entries,
     services. Admin approval is used only for `winget` installers (rule 2).
5. **Scheduled tasks:**
   - each runs as the current user, not elevated;
   - each action is `pythonw.exe -m aitools.<job>` from the venv;
   - names are plain, such as `AI Workspace - Daily import`;
   - the agent creates them one at a time and tells the user each one.
6. **Visible and reversible.** `setup.py uninstall` removes the tasks, the app
   registrations and the venv. It leaves AI-Workspace and `data\` alone unless
   the user asks.
7. **Scoped permissions.** The kit ships a permission file for each app that
   pre-approves only the kit's own commands (for example `python setup.py *`
   and `python -m aitools.*`, run from `AI-Tools\app`), so the AI app doesn't
   ask about each one. It allows nothing else; installs, `winget` and
   anything outside `AI-Tools` still ask. For Codex, the same file allows
   network access for `pip` during setup only. P1 confirms where each app reads
   these files and whether they take effect without restarting the session.

## 4. The user's journey

1. **Website pages (no paste):** install the AI app and confirm a paid plan
   (pages 03/04), then download the kit and save it to Downloads. The page
   shows what to expect: a few Windows approvals and a few "Allow?" questions
   from the AI app.
2. **Paste 1, "Set up my AI Workspace":**
   - **Intake.** The agent finds the zip, checks its SHA-256, and runs one
     intake form: apps, OneDrive path, Outlook / Power Automate, phone type and
     work-vs-personal line (FG-7), employers and where their contracts are,
     where the calendar lives, discipline-lead screening on or off, morning To
     Do time, whether the PC is on overnight, and optional features. It
     confirms a summary with the user, then runs to completion.
   - **Install.** It extracts the zip to `AI-Tools\app` (with a "yes"), installs
     Python with `winget` (a Windows approval), and runs `setup.py install` by
     full path. That creates the venv, installs pinned packages and models,
     writes `settings.json`, and puts the permission files in place.
   - **Workspace and registration.** `setup.py` creates or adopts AI-Workspace
     from the templates, and registers the MCP servers and skills in each
     installed app.
   - **Scheduled jobs.** It creates the Windows tasks, and the AI jobs in the
     app used for setup. It runs each once with the user watching, so the user
     approves permissions while the agent is there.
   - **Tests.** `setup.py test` runs against the bundled synthetic local; all
     tests must pass.
   - **Hands-on steps.** The agent walks the user through the Power Automate
     flows (email and calendar, in the browser) and the phone export (on the
     phone), from prompts 01 and 02 and site page 06. Anything not finished
     goes on **`NEEDS-YOU.md`**, which shows in the To Do list and on the
     dashboard.
   - **First wiki reading.** It starts the first reading of the user's
     contracts. This is an AI job and can continue over a day through the
     scheduler.
   - **Wrap-up.** It opens the dashboard and leaves the cheat sheet.
3. **Updates.** The user downloads the new kit, then makes paste 2: "Update my
   AI Workspace (version N, hash H)". `setup.py update` saves the current
   version in `rollback\`, replaces `app\`, migrates `config` and `data`,
   re-registers, and re-runs the tests; on failure it restores `rollback\`.

   **Deferred decision (Chay, 2026-12-02):** whether the repo stays private
   or public, and so whether updates need a paste, is decided **after the
   site is live**. Options then: (a) private repo, 1 paste per update; (b)
   public repo, no paste, with the gate protecting the website but not the
   content; (c) an update check against the gated site, which needs a
   per-user sign-in for the agent (new work). Until then, updates use the
   1-paste path.

   **Test period (Chay, 2026-12-02):** for a short time while Chay tests with
   a few colleagues, **both the site and the repo are public**. Everything in
   both must stay free of member data, credentials and Chay's private paths
   (the kit's fixtures are synthetic). The Field Guide's GitHub link works
   for agents during this period.
4. **Problems.** The user types "fix my workspace". The skill follows the FG-13
   order: run the health report, explain it, and fix only with the user's OK.

## 5. Shared rules v2 (in the kit's `KIT-AGENTS.md`)

These apply to the kit and internal documents. The website's prompts and pages
keep their current wording.

- **Interview style.** One intake form, then run to completion. Stop only for
  installs, sign-ins, steps only the user can do, and anything that failed
  twice.
- **Rule 8.** Paid AI accounts only, and **no free cloud AI services**. Local
  models that send nothing off the PC (Docling, Whisper, Ollama) are allowed,
  if the user's local allows them.
- **Rule 7 stays** (check your local's bylaws and data policy). Add the SSN
  rule: never copy an SSN; write "[SSN on file]" with its location.
- **Rule 11.** The Field Guide ships in the kit; the GitHub link is a fallback.
- **New rule.** Follow the section 3 rules. Never work around a security
  warning: stop and explain it.

## 6. Chay's build plan (maintainer side)

Per Chay's rules: Claude splits the work into goals, a Sonnet 5.5
medium-effort subagent does each goal after its approach is approved, goals
run one at a time, and Claude verifies each goal before ticking it.

| Phase | Work | Done when |
|---|---|---|
| **P1 Spike (second laptop)** | Clean Windows user who is an admin, Defender defaults, Smart App Control off. **Run things end to end, not just install them:** download a test zip from a gated preview; `winget` Python (count the Windows approvals); hash-pinned `pip` install of Docling, then **convert one scanned PDF**; a scheduled task running `pythonw.exe` from a venv, created the way setup will create it; MCP and skill registration in **Claude Code and Codex** (confirm each app's locations); the permission files (where each app reads them; whether they apply without a restart; the real count of "Allow?" prompts); **one unattended AI job in each app**; what Claude Code on Windows needs that the Claude app doesn't include; the calendar flow against a busy calendar (real page size, completeness marker) | Every step works with **0 entries in Defender's protection history** and no SmartScreen prompts; any failures redesigned |
| P2 Generic package | `aitools` extracted from Chay's code, one goal per component (importer, convert/search, comms index incl. calendar and transcripts, key dates + checkers + .ics, article index, MCP servers, health + dashboard, Daily To Do), each with tests | All component tests pass on the synthetic local |
| P3 Setup | `setup.py` (install, update, repair, test, uninstall), `KIT-AGENTS.md`, the nine skills for both apps, the permission files for both apps, `models.lock`, the calendar flow guide, templates, rules v2, new Field Guide entries (antivirus warnings, unattended permissions, usage limits) | `setup.py test` passes on Chay's laptop in a throwaway folder |
| P4 Fixtures | Synthetic local: 2 public CBAs, fake `.eml` set, fake SMS, call, calendar and transcript files; **no real member data** | Committed |
| P5 Build + release tooling | `build_kit.py` in BA-Agents: extension allowlist, the same zip every build, SHA-256, version stamp; prompts 05/06 generated with the version and hash filled in | Same commit → same hash |
| **P6 Dry runs (second laptop)** | Fresh admin Windows user each time: Claude Code only, Codex only, both; then an update from N to N+1 | 1 paste; tests pass; typed replies, Windows approvals and time recorded; **0 Defender detections** |
| P7 Publish | `workflows.json` entries, the kit as a gated download, preview → Chay approves → Codex publishes (`PUBLISHING.md`) | Live behind the domain gate |
| P8 Pilot | 1–2 BAs, with Chay on call | Both done with 1 paste and no security prompts |
| Later | Private-vs-public decision and update path (section 4), after launch; Mac; add-ons (reMarkable, labor-law research MCPs) | — |

Left out of v1: the multi-agent board, Muse, Gemini, Grok, reMarkable OCR, the
usage tracker, the claude.ai dashboard copy, CourtListener, GovInfo and
Firecrawl.

## 7. Risks and open questions

- **Unattended AI jobs in Claude Code (Open question).** Claude Code's cloud
  routines can't see the user's OneDrive. A local, scheduled run needs a way to
  start Claude Code unattended with only the kit's permissions. P1 must find
  and test it; if there's none, Claude-only users run the morning To Do by
  typing "build my To Do" until there is.
- **Permission files (Open question).** Whether each app picks them up mid-
  session, or the user has to reopen the app in `AI-Tools\app` once. P1
  decides; a reopen adds one step to the journey.
- **Codex network access.** Codex's default sandbox blocks network access, so
  `pip` fails until it's allowed. The permission file covers setup; P1
  confirms.
- **Download size at setup.** Docling with PyTorch (CPU) is about 1–2 GB from
  PyPI, plus models. Setup warns about the time, and Docling is optional for
  users whose contracts are already text PDFs.
- **Usage limits** on Pro/Plus plans can pause the first wiki reading; the
  scheduler resumes it, and the dashboard shows "paused until …".
- **Power Automate licensing** varies by local's Microsoft 365 plan; fallback:
  an Outlook rule or a periodic manual export (prompt 01).
- **Calendar flow (Open question).** Option A (published ICS link) needs only a link, but tenants can turn publishing off. Option B is not yet built or tested; a local's tenant
  policy may block the connector. P1 runs it once end to end.
- **PC asleep** at scheduled times (Chay's KI-03): the intake asks, and tasks
  are set to run when the PC is usually on, with "run when available".
- **Assumptions to recheck at the pilot:** users are admins, Defender defaults
  are the only security software, Smart App Control is off. If a pilot PC
  differs, record it rather than redesigning in advance.
