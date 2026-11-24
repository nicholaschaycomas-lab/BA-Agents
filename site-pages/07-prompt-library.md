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
for you**: pages for members, cases/grievances, employers, contract
articles, meetings, and deadlines, all linked together. Then you can just ask
questions like *"What's the status of every open grievance at the
warehouse?"* or *"Prep me for Thursday's labor-management meeting."*

This is based on a method described by AI researcher **Andrej Karpathy**:
rather than searching raw files every time, the AI keeps a living wiki
that gets smarter each time you add something.

**When to use it:** after you have some files in your AI Workspace
(even just your contract PDF is enough to start).

**Time:** 30–60 minutes for the first session.

**After setup, just say:**
- *"Ingest the new files."* (adds new emails/texts/docs to the wiki)
- *"[Any question about your work]"* (answers from your wiki, with sources)
- *"Run a health check."* (finds contradictions, stale info, missed deadlines)

[BUTTON: Open prompt: Set up my LLM Wiki → (Google Doc link)]

---

## Suggested order

1. **Auto-Save Your Emails** (Power Automate page)
2. Prompt 1: **Export my Outlook emails** (your history)
3. Prompt 2: **Texts and call logs**
4. Prompt 3: **LLM Wiki**, which brings it all together

You can do Prompt 3 first with just a few documents, and add the rest later.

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
> workflow I want to set up (Outlook email export, texts and call logs, or
> the LLM Wiki) and follow the matching prompt in `prompts/`. Don't change
> anything in my folder until you've interviewed me and I've approved a
> plan.

If your agent can't browse the web, download the repository instead:
on the GitHub page, click **Code → Download ZIP**, unzip it **outside**
your AI-Workspace folder, and give your agent the path.

[BUTTON: View the repository → https://github.com/nicholaschaycomas-lab/BA-Agents]
