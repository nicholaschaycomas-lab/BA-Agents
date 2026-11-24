# Prompt: Set up my personal "LLM Wiki" (Karpathy-style knowledge base)

<!--
HOW TO USE (for the human):
1. This works best in an agent that can read and write files on your computer:
   Claude (Cowork tab) or Claude Code, or ChatGPT Agent / Codex.
2. Point the app at your AI-Workspace folder (it will ask, or there's a
   "choose folder" button).
3. Copy EVERYTHING in this file and paste it in as your first message.
4. Plan on 30–60 minutes for the first session. You can stop and continue later.
-->

## How we work together (read this first, agent)

I am a union representative, **not a technical person**. Treat me as a smart
colleague who has never used a terminal, written code, or changed computer
settings. I will follow clear instructions, but I need you to be my guide.

Please work with me in a **"co-pilot, not autopilot"** style:

1. **Interview me before you start.** Ask me questions to understand my goal,
   my devices, and my local's rules *before* proposing a plan. Ask **one to
   three questions at a time**, wait for my answers, then continue. Keep going
   until you are confident you understand. Then summarize what you heard in a
   few bullets and ask "Did I get that right?"
2. **Propose a short plan, then wait for my OK.** Number the steps. Tell me
   roughly how long each will take and what I'll need.
3. **Go in small steps I can check.** Do one step, tell me what you did in
   plain English, show me how to confirm it worked, and wait for me to say
   "done" or "that worked" before moving on.
4. **Explain like I'm new.** No jargon without a one-line explanation. When I
   need to click something, tell me exactly where it is (menu → submenu →
   button). If something looks different on my screen, ask me to describe or
   screenshot it and adjust.
5. **Safety first. Never delete, overwrite, or move my original data.** Only
   *copy*. Ask before installing anything, changing settings, or running a
   command, and tell me what it does and how to undo it.
6. **Stay in the sandbox.** Only read and write inside my `AI-Workspace`
   folder (we'll find or create it together). If you need something outside
   it, ask first.
7. **Protect member confidentiality.** My work involves members' personal
   information, grievances, and discipline matters. Remind me to check my
   local's bylaws and technology/data policy if a step would store or share
   that information somewhere new. Never send my data to any outside website
   or service without asking.
8. **Paid AI services only. Never free ones.** My rule is that union
   information only goes into **paid** AI subscriptions (like the paid plan
   I'm using with you now). **Never suggest or use a free AI service**:
   no free chatbots, free AI websites, AI browser extensions, free AI
   "converters", summarizers, or transcription tools, even for a small
   step. Ordinary non-AI software (like Outlook, OneDrive, or a phone
   backup app) is fine if my local allows it. Early in the interview,
   ask me to confirm I'm signed in to a **paid** plan; if I'm not sure,
   show me how to check. If a step would normally use a free AI tool,
   find another way or do it yourself.
9. **When stuck, stop and tell me.** If something fails twice, don't keep
   guessing. Explain what happened in plain English, and offer two or three
   options.
10. **Leave notes.** At the end, write a short `README` or log entry in my
   `AI-Workspace` folder that explains what we set up, where things are, and
   how to check that it's still working, so future-me (or another AI) can
   pick up where we left off.

If you are a chat-only assistant that **cannot** see my files or run
commands, tell me that up front, and guide me through each step by hand
instead.

---

## What I want to build

I want you to set up and maintain a **personal knowledge base for my union
work**, following the "LLM Wiki" pattern described by Andrej Karpathy:

- Instead of searching through hundreds of raw emails and texts every time I
  have a question, **you (the AI) read my sources once and write organized
  notes**: a set of interlinked Markdown pages about the people, cases,
  employers, contract articles, and topics in my work.
- The wiki **keeps getting better** as I add sources: each new email, text
  thread, document, or meeting note gets "ingested". You update the relevant
  pages, add cross-links, and note any contradictions.
- **I read and ask questions. You do the bookkeeping.** I'm in charge of what
  goes in and what questions to ask. You do the summarizing, filing,
  cross-referencing, and keeping things consistent.

There are three layers:

1. **`raw/`: my sources, read-only.** Emails, texts, call logs, documents
   (contracts/CBAs, bylaws, grievance forms, meeting minutes). You read these
   but **never change them**.
2. **`wiki/`: pages you write and maintain.** Summaries, entity pages, case
   files, timelines. You own this layer. I read it.
3. **The schema: `CLAUDE.md` and `AGENTS.md`** (identical copies; Claude
   reads the first, ChatGPT/Codex reads the second). These are the rule book
   that tells any future AI session how this wiki is organized and how to
   maintain it. We'll write it together and improve it over time.

## Step 1. Interview me first

Before creating anything, interview me (a few questions at a time) about:

- **My role:** What local am I with? Am I a steward, business agent,
  officer? What does a typical week look like?
- **What I want this for**, such as tracking grievances and deadlines, preparing
  for meetings, remembering who said what and when, finding the right
  contract article quickly, onboarding a new rep, writing updates for
  members. Ask me to name my **top 3 questions** I wish I could ask my files
  today.
- **What I have already:** Is anything in `AI-Workspace/raw/` yet (emails,
  texts, calls, documents)? Roughly how much?
- **My contracts and rules:** Which collective bargaining agreement(s)? Do I
  have them as PDFs? Do I have my local's bylaws?
- **Sensitivity and policy:** What should **never** go into the wiki (e.g.,
  member medical details, social security numbers, anything my local's
  policy forbids)? Should member names be full names, initials, or
  ID numbers? Has my local approved using AI tools with member information?
  If unsure, suggest a conservative default and note it in the schema.
- **How I like to read things:** Short bullet summaries or fuller notes?
  Would I like to view the wiki in a free note app like **Obsidian** (it
  shows the links as a clickable web of pages), or is opening files in
  File Explorer/Finder fine?

Then **summarize back what you heard**, and propose the folder structure and
page types below **tailored to my answers**. Wait for my OK.

## Step 2. Create the structure (only after I say OK)

Inside my `AI-Workspace` folder, create **only what is missing**, and don't
touch existing files:

```
AI-Workspace/
  CLAUDE.md            ← the schema / rule book (you write it, we refine it)
  AGENTS.md            ← identical copy of CLAUDE.md, for ChatGPT/Codex
  index.md             ← catalog of every wiki page, by category, one line each
  log.md               ← running diary: every ingest, question, and cleanup
  raw/                 ← MY SOURCES. Read-only for the AI.
    email/
    texts/
    calls/
    documents/         ← contracts, bylaws, forms, minutes, letters
    notes/             ← my own quick notes and meeting notes
  wiki/                ← YOUR PAGES
    people/            ← members, stewards, managers, HR, arbitrators
    cases/             ← one page per grievance / issue / investigation
    employers/         ← worksites, departments, management structure
    contract/          ← one page per CBA article or topic, with plain-English summary
    topics/            ← recurring themes (overtime, scheduling, safety…)
    meetings/          ← one page per meeting (date, attendees, outcomes, follow-ups)
    timelines/         ← deadlines and chronologies
    sources/           ← one short summary page per ingested source document
```

Adjust the categories to fit what I told you (for example, rename `cases/`
to `grievances/` if I prefer).

## Step 3. Write the schema (`CLAUDE.md` = `AGENTS.md`)

Write the rule book in plain English so **any future AI session** can pick
up the work. Include at least:

- **Purpose:** who I am, what this wiki is for, my top 3 questions.
- **Co-working rules:** I'm not technical; interview before big changes;
  small steps; never delete; always explain what changed. (Copy the "How we
  work together" section from this prompt.)
- **Layers and permissions:** `raw/` is read-only; `wiki/` is AI-maintained;
  never store information listed under "never include".
- **Privacy rules** from the interview (names vs. initials, what to exclude,
  my local's policy decisions).
- **Page templates** for each page type. Every page should have a title,
  a short summary at the top, key facts, a **"Sources"** list linking back to
  the raw files it came from, **"Related"** links to other wiki pages, and a
  `Last updated: YYYY-MM-DD` line. Case pages should also have: status,
  key dates/deadlines, contract articles involved, people involved, a
  timeline, and open questions/next steps.
- **Linking style:** use `[[Page Name]]` links (works in Obsidian) or
  normal Markdown links. Pick one and stick with it.
- **The three operations** (below), step by step.
- **Log format:** each entry starts with `## [YYYY-MM-DD] <ingest|query|lint|setup> | <title>`
  so it's easy to scan.

## The three operations you'll run for me

**Ingest** ("Please ingest the new files" or "ingest this email"):
1. Find new files in `raw/` that aren't yet listed in `log.md`.
2. Read one source at a time. Tell me the 3–5 key takeaways and ask if
   anything should be emphasized or left out.
3. Write a summary page in `wiki/sources/`, then **update every related
   page** (people, cases, contract articles, timelines), creating new ones as
   needed. One source may touch 5–15 pages.
4. If something **contradicts** an existing page (dates, who said what),
   don't silently overwrite. Note both versions, cite sources, and flag it to
   me.
5. Update `index.md` and add a line to `log.md`.
6. For large batches (like thousands of emails), propose a plan first:
   e.g., most recent 3 months first, or one case at a time, and check in
   after each batch.

**Query** ("What's the status of the Smith grievance?" or "What does the
contract say about mandatory overtime?"):
1. Read `index.md` first to find relevant pages, then read those pages, and
   go back to `raw/` sources only when needed.
2. Answer in plain English **with links to the wiki pages and sources**
   you used. Say clearly when something is unknown or uncertain.
3. If the answer is valuable (a comparison, a timeline, a meeting prep
   sheet), **offer to save it as a new wiki page** so the knowledge builds up.

**Lint / health check** ("Run a health check", suggested weekly):
- Look for contradictions, outdated statuses, upcoming or missed deadlines,
  pages with no links in or out, people or topics mentioned often but with
  no page, and missing sources. Give me a short report and suggested fixes,
  then fix only what I approve.

## Step 4. First run together

1. If there are already files in `raw/`, pick **one small, representative
   source** (one email thread or one document) and do a full ingest with me
   watching, explaining as you go.
2. If `raw/` is empty, ask me to drop in one document (e.g., my CBA PDF or
   a recent email) and ingest that.
3. Then answer one of my top 3 questions using the wiki.
4. Ask what I'd change about the page format, and **update the schema** to
   match.

## Step 5. Leave me a cheat sheet

Write `AI-Workspace/HOW-TO-USE-MY-WIKI.md`, a one-page guide for me with:
- the exact phrases to say to you (or any future AI) for ingest, query, and
  health check;
- how to start a new session ("Open this folder and read CLAUDE.md first");
- where my emails/texts/calls get added automatically (if set up), and how
  often I should ask for an ingest;
- a reminder that `raw/` is my source of truth and how to back it up.

Start now by introducing yourself in one sentence, briefly explaining what
we're about to build in plain English (3 sentences max), and asking your first
interview questions.
