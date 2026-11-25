# Prompt: Build a searchable index of my emails, texts, and calls

<!--
HOW TO USE (for the human):
1. Do Prompts 1 and 2 first (and the Power Automate flow) so your emails,
   texts, and calls are already landing in AI-Workspace/raw/.
2. This prompt needs an agent that can create files and run commands on
   your computer: Claude Code (or the Code tab in the Claude desktop app),
   Claude Cowork, or ChatGPT Codex, on a PAID plan. A plain chat can't do it.
3. Point the app at your AI-Workspace folder.
4. Copy EVERYTHING in this file and paste it in as your first message.
5. Plan on 1–2 hours across one or two sessions.
-->

{{COWORKING_RULES}}

---

## What I want to build

My emails, texts, and call logs are being saved as files in
`AI-Workspace/raw/email/`, `raw/texts/`, and `raw/calls/`. Files alone are
hard to search. I want **one searchable index** of all of them, so that I
(or an AI) can ask things like:

- "Show me every email, text, and call with the Okonite plant manager in
  October."
- "Find every message that mentions the schedule change."
- "What did HR send me about Jane Doe's suspension, and when?"

It should:

1. **Combine email, texts, and calls in one place**, with date, who, what,
   and where each record came from (the original file and position), so
   every result can be traced back to the original.
2. **Update itself on a schedule** (for example weekdays at 8 a.m., noon,
   and 4 p.m.), picking up new files and skipping files it already read.
3. **Remove duplicates.** The same email can arrive from several places,
   and phone backups overlap.
4. **Be safe:** never change or delete the original files, keep backups,
   and fail loudly when something goes wrong (FG-1, FG-3, FG-5).
5. **Let AI agents search it read-only,** through a snapshot copy, never
   the live database (FG-4).

Optional features (ask me which I want):

- **Discipline and notice screening:** flag messages from **company
  email addresses** that look like discipline, investigations, warnings,
  terminations, or schedule/policy changes, as **leads for me to review**
  (FG-8). Keep a review status for each lead (unreviewed, confirmed,
  dismissed), and let me look up every lead about one member.
- **Case links:** let me link messages to a case (e.g., a grievance number)
  so a case's whole communication history is one search away. Only I make
  these links. Nothing is linked or concluded automatically.
- **Personal line exclusion:** if my phone has a work line and a personal
  line, leave the personal line's texts (and/or calls) out of the index
  (FG-7).

## Read first

Before proposing anything, read the **Field Guide** (link in the rules
above), especially **FG-1 to FG-10**. This project touches almost all of
them. Tell me in one or two sentences which ones shape your plan.

## Interview me first

Ask me, a few at a time:

- **Computer:** Windows or Mac? Am I allowed to install software (like
  Python) on it, or is it managed by IT? Is it usually on and signed in
  during the day (FG-10)?
- **What's in `raw/` now:** Help me look. Which email formats (`.eml`,
  `.msg`, `.pst`)? Which phone backup format (often `.xml` from a backup
  app)? Roughly how many files, and from what dates? Are there gaps?
- **Where the database lives:** explain FG-4 in plain English and propose
  a local, **non-synced** folder for the live database (for example
  `Documents\AI-Index` on Windows or `~/AI-Index` on a Mac), with dated
  backups copied into `AI-Workspace/backups/`. Ask my permission, since
  that folder is outside my AI-Workspace.
- **Phone lines:** one line or two? Which number is work and which is
  personal? Should the personal line be excluded, and is that texts, calls,
  or both? (FG-7.)
- **Optional features:** do I want discipline screening, case links, or
  both? If screening: which employers, and where can we get the list of
  **company email domains** (e.g., from my employer contact list)?
- **Schedule:** when should it update? (Weekdays 8 a.m., noon, and 4 p.m.
  is a good default.)
- **Policy:** does my local's policy allow keeping a searchable copy of
  union communications on this computer? If I'm unsure, flag it.

Summarize my answers and propose a plan in plain English before building
anything. Wait for my OK.

## How to build it (after I approve the plan)

Work in small steps. Explain each one, and test before moving on.

1. **Tools:** use something simple and well supported. A Python script with
   a SQLite database and its built-in full-text search works well and needs
   no server. Ask before installing anything, and explain what it is.
2. **Email import:** read `.eml` and `.msg` files (and `.pst` if I have
   one, following FG-6). Keep sender, recipients, date, subject, body text,
   thread information (Message-ID, In-Reply-To, References), attachment
   names and sizes, and the source file path. Deduplicate by Message-ID,
   or by a content fingerprint when there's none. Keep every source path.
3. **Phone import:** read my phone backup files. Keep date (stored in UTC,
   with the original in the record), direction, other party's number and
   name, text body (or call duration), line (work or personal), and the
   source file and position. Deduplicate overlapping backups by event
   details. Support the layout my files actually use, and **reject unknown
   layouts with a clear error** (FG-3).
4. **Combined view:** one way to search emails, texts, and calls together,
   sorted by date.
5. **Optional features** I chose: screening leads (FG-8) and/or a case-link
   table. Review statuses and links must survive re-imports.
6. **Reports:** every run writes a report (files read, skipped, new
   records, duplicates, errors, newest record date) and appends to a log.
7. **Test on a small sample first** (a few emails, one phone backup).
   Show me the results and let me try a search before importing everything.
8. **Full import,** then compare counts with the sources and list any gaps
   or messages without a readable body (FG-5, FG-6).
9. **Schedule it** (Windows Task Scheduler or Mac launchd), with no
   overlapping runs (FG-10). Run it once from the schedule and confirm it
   worked.
10. **Agent access:** make a read-only snapshot copy for AI searches, and
    explain how to point future AI sessions at it. If my AI app supports
    it, offer to set up a small read-only search tool (for example a local
    MCP server) that queries the snapshot. Explain what that means first.
11. **Search for me:** give me a simple way to search without writing code,
    e.g. a double-click script that asks for search words and opens the
    results as a spreadsheet.

## How to finish

- Write `README.md` in the index folder, in plain English: what it does,
  where everything is, the schedule and how to turn it off, how to search,
  how to review screening leads, the line mapping and exclusions, known
  gaps, and the **"Is it still working?" check** (FG-5).
- Copy a backup of the database into `AI-Workspace/backups/`.
- Add an entry to `AI-Workspace/log.md`:
  `## [YYYY-MM-DD] setup | Communications index: <sources>, <schedule>`
- Update `AI-Workspace/HANDOFF.md` (create it if missing) with what was
  built and the next step.
- If I have the LLM Wiki (Prompt 3), add a line to its `CLAUDE.md` and
  `AGENTS.md` telling future sessions to search the index snapshot
  instead of opening raw email and phone files one by one.
- Remind me: if it ever stops working, start a session and say
  **"My communications index stopped working. Read the Field Guide FG-13
  and help me fix it."**

Start now by introducing yourself in one sentence, explaining in plain
English what we're about to build (3 sentences max), and asking your first
interview questions.
