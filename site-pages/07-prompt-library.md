# Prompt Library

These are ready-made instructions you **copy and paste** into Claude
(Cowork or Claude Code) or ChatGPT (Codex). Each one:

- tells the AI that **you're not technical** and need clear, step-by-step
  help,
- has the AI **interview you first** to understand your goal, devices, and
  your local's rules,
- has the AI work in **small steps you check**, and **never delete** anything,
- keeps everything inside your **AI-Workspace** folder.

## How to use a prompt

1. Click the button to open the prompt.
2. Select all of it (**Ctrl+A** on Windows / **Cmd+A** on Mac), then copy it
   (**Ctrl+C** / **Cmd+C**).
3. Open Claude **Cowork** (or Claude Code, or ChatGPT **Codex**), **signed
   in to your paid account**, with your **AI-Workspace** folder selected.
   Never paste these into a free AI service.
4. Paste it (**Ctrl+V** / **Cmd+V**) as your first message and press Enter.
5. Answer the AI's questions. You can stop anytime and continue later.

---

## 📥 1. Export all my Outlook emails

**What it does:** walks you through making a complete copy of your existing
emails (all folders, any date range) into `AI-Workspace/raw/email`. It figures out which
version of Outlook you have and picks the simplest method.

**When to use it:** once, to catch up on your email history. (New emails are
handled by the **Auto-Save Your Emails** flow.)

**Time:** 15–60 minutes, depending on mailbox size.

[BUTTON: Open prompt: Export my Outlook emails → (Google Doc link)]

---

## 📱 2. Continuously export my texts and call logs

**What it does:** interviews you about your phone (iPhone or Android, which
apps, who issued it) and finds the best way **for your setup** to keep a
regular, automatic copy of your text messages and call history in
`AI-Workspace/raw/texts` and `raw/calls`. If fully automatic isn't possible,
it sets up the simplest weekly routine instead.

**When to use it:** once to set up. Have your phone with you.

**Time:** 20–45 minutes.

[BUTTON: Open prompt: Export my texts and call logs → (Google Doc link)]

---

## 🧠 3. Set up my LLM Wiki (personal knowledge base)

**What it does:** builds the system I use. The AI reads your emails, texts,
contracts, and notes, and **writes and maintains an organized set of notes
for you**: pages for cases/grievances, employers, contracts, people,
meetings, and deadlines, all linked together, with every fact traced back to
its source. Then you can just ask questions like *"What's the status of
every open grievance at the warehouse?"* or *"Prep me for Thursday's
labor-management meeting."*

It's also built to:
- **track contract key dates and grievance deadlines** (with an optional
  calendar file for Outlook), checking how each deadline is counted;
- keep a **case file and dated timeline for each grievance**, and draft the
  next step for you to review (it never sends or files anything);
- **pick up where you left off**: it keeps a handoff note so any new AI
  session can continue your work.

This is based on a method described by AI researcher **Andrej Karpathy**:
rather than searching raw files every time, the AI keeps a living wiki
that gets smarter each time you add something.

**When to use it:** after you have some files in your AI Workspace
(even just your contract PDF is enough to start).

**Time:** 45–90 minutes for the first session.

**After setup, just say:**
- *"Ingest the new files."* (adds new emails/texts/docs to the wiki)
- *"[Any question about your work]"* (answers from your wiki, with sources)
- *"Open a case for…"* / *"Build the timeline for…"* / *"Draft the Step 1
  grievance for…"*
- *"What deadlines are coming up?"*
- *"Run a health check."* (finds missed deadlines, contradictions, stale info)

[BUTTON: Open prompt: Set up my LLM Wiki → (Google Doc link)]

---

## 🔎 4. Build a searchable index of my emails, texts, and calls

**What it does:** turns the email, text, and call files you've been saving
into **one searchable index** that updates itself on a schedule. Ask
things like *"Show me every email, text, and call with the plant manager in
October"* and get results that link back to the originals. Options:
flagging possible discipline notices from company email addresses for you
to review, linking messages to a case, and leaving your personal phone line
out.

**When to use it:** after Prompts 1 and 2 are saving your emails, texts,
and calls. Needs an agent that can run commands on your computer (Claude
Code, Cowork, or Codex). A plain chat won't work.

**Time:** 1–2 hours, across one or two sessions.

[BUTTON: Open prompt: Build my communications index → (Google Doc link)]

---

## 🧰 The Field Guide (your agent reads this for you)

Every prompt tells your AI to read the **Field Guide** before it builds or
fixes anything automatic. It's a list of real problems and how to avoid
them, like moved folders breaking schedules or phone backup apps changing
their file format. **If something stops working**, open the Field Guide
page and use the "Something stopped working?" prompt at the top.

[BUTTON: Open the Field Guide → Field Guide page]

---

## Suggested order

1. **Auto-Save Your Emails** (Power Automate page)
2. Prompt 1: **Export my Outlook emails** (your history)
3. Prompt 2: **Texts and call logs**
4. Prompt 4: **Communications index** (makes it all searchable)
5. Prompt 3: **LLM Wiki**, which brings it all together

You can do Prompt 3 first with just a few documents, and add the rest later.
Prompt 4 is optional but makes the wiki much faster with large mailboxes.

---

## 🛠️ For experienced users: let your agent read the repository

All of these prompts and pages live in one GitHub repository:

**https://github.com/nicholaschaycomas-lab/BA-Agents**

If you're comfortable with agents, skip the copy-paste: open your agent
(Claude Code, Cowork, or Codex, **paid plan**) in your AI-Workspace
folder and paste this:

> Read the GitHub repository https://github.com/nicholaschaycomas-lab/BA-Agents,
> starting with `AGENTS.md`, then `README.md` and
> `prompts/_SHARED-coworking-rules.md`. Follow those rules. Then ask me which
> workflow I want to set up (Outlook email export, texts and call logs,
> communications index, or the LLM Wiki) and follow the matching prompt in
> `prompts/`, reading `reference/FIELD-GUIDE.md` as it directs. Don't change
> anything in my folder until you've interviewed me and I've approved a
> plan.

If your agent can't browse the web, download the repository instead:
on the GitHub page, click **Code → Download ZIP**, unzip it **outside**
your AI-Workspace folder, and give your agent the path.

[BUTTON: View the repository → https://github.com/nicholaschaycomas-lab/BA-Agents]
