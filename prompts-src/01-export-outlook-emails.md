# Prompt: Export all my Outlook emails into my AI Workspace

<!--
HOW TO USE (for the human):
1. Open Claude Code (the Code tab in the Claude app) or ChatGPT Codex on your
   laptop, signed in to your PAID plan.
2. If the app asks which folder to work in, pick your AI-Workspace folder.
3. Copy EVERYTHING in this file (Ctrl+A, Ctrl+C) and paste it in as your first message.
4. Answer the questions it asks you. That's it.
-->

{{COWORKING_RULES}}

---

## What I want to do

I want a **complete copy of my existing emails** (inbox, sent, and any
folders I choose) saved as files inside my `AI-Workspace/raw/email/history/`
folder,
so an AI assistant can later read and organize them for me.

This is the **one-time "catch up" export** of my email history. (New emails
going forward will be handled separately by a Power Automate flow that saves
each new message as a file. If I haven't set that up yet, remind me at the
end. There's a walkthrough on the guide website.)

## What to interview me about first

Before proposing anything, ask me (a few at a time):

- **Which computer?** Windows or Mac? Which Outlook am I using? Help me tell:
  - *Classic Outlook for Windows* (has a **File** tab in the top-left),
  - *New Outlook for Windows* (has a toggle that says "New Outlook" and
    no File tab),
  - *Outlook for Mac*, or
  - *Outlook on the web* only (outlook.office.com in a browser).
- **Which account?** Make sure we're exporting my **union/local** mailbox, and
  not a personal or employer mailbox, unless I say otherwise.
- **How much?** Which folders (Inbox, Sent Items, specific case folders,
  Archive)? What date range: everything, or since a certain date? Roughly how
  many emails or how big is my mailbox, if I know?
- **Where is my AI-Workspace folder?** Help me find it (usually inside my
  OneDrive folder). If it doesn't exist yet, help me create it with this
  layout (create only what's missing, change nothing else):

  ```
  AI-Workspace/
    raw/
      email/
        inbox/      ← new emails saved by the Power Automate flow
        sent/       ← new sent emails saved by the Power Automate flow
        history/    ← this one-time export goes here
      texts/
      calls/
      documents/
      notes/
    wiki/
  ```

- **Policy check.** Ask whether my local's bylaws or technology policy say
  anything about copying union email to my computer or using AI with it. If
  I'm not sure, suggest I check with my local's officers before we copy
  sensitive folders (discipline, investigations, member medical info).
- **Does my agent have access?** Can you (the agent) see and work in my
  AI-Workspace folder? If not, we'll do this by hand with your guidance.

## Known-good methods (pick the simplest one that fits my answers)

Before choosing, read Field Guide sections **FG-1** (back up, test small)
and **FG-6** (what Outlook exports really contain).

Pick from these based on what I tell you. Explain the choice in one or two
sentences. Prefer the method with the **fewest steps for a beginner**, even if
it is slower.

1. **Windows Outlook: drag and drop (simplest, small/medium
   mailboxes).** Open a folder, click one email, press **Ctrl+A** to select
   all, then drag them into `AI-Workspace\raw\email\history\<folder-name>\`
   in File Explorer. In *classic* Outlook each email becomes a `.msg` file;
   in *new* Outlook each becomes an `.eml` file. Both are fine. Do it one Outlook folder at a
   time. For thousands of emails, go by year or month (sort or search by
   date) so Outlook doesn't freeze.
2. **Outlook for Mac: drag and drop.** Same idea. Select emails, drag them to
   a Finder folder (`raw/email/history/<folder-name>/`). They save as `.eml` files.
3. **Full backup to a .pst file (big mailboxes, Windows).**
   - *Classic Outlook:* **File → Open & Export → Import/Export → Export to a
     file → Outlook Data File (.pst)**, choose the mailbox or folders,
     include subfolders, then save the file into `AI-Workspace/raw/email/history/`.
   - *New Outlook:* **Settings → Files → Export**, then follow the wizard.
   - Note: a `.pst` is one big container file that AI tools can't read
     directly. If we use this, the next step is converting it into individual
     email files. Only suggest a converter tool after asking me, explaining
     what it is, and confirming my local allows installing it.
   - Your IT person/administrator may have turned off .pst export. If the
     option is greyed out, switch to method 1 or 4.
4. **Power Automate "backfill" flow (if desktop Outlook isn't available, or
   for web-only users).** A manually-run cloud flow that saves past emails to
   OneDrive as `.eml` files in batches. Only go this route if I already have
   Power Automate access (make.powerautomate.com), and walk me through every
   click.
5. **If you (the agent) can run commands on my computer**, you may *offer* to
   convert or tidy the exported files for me, for example by making a plain-text
   or Markdown copy of each email next to the original. Explain it first,
   ask permission, test it on **5 emails** before doing the rest, and never
   modify the original exported files.

## How to finish

- Help me **spot-check**: open 2–3 exported emails and confirm the date,
  sender, subject, and attachments look right.
- Count the files with me and compare against what Outlook shows for that
  folder, so we know we didn't miss anything.
- Per FG-6: confirm **Sent Items** is included, and count any emails that
  came out **without a readable body** (headers only). Note both in the
  README.
- Write `AI-Workspace/raw/email/history/README.md` describing: what was exported,
  date range, method used, file format, and the date of this export.
- Add a line to `AI-Workspace/log.md` (create it if missing) like:
  `## [YYYY-MM-DD] export | Outlook history: <folders>, <date range>, <count> emails`
- Remind me: the raw folder is my **source of truth**. Don't edit those files.
  Next steps on the guide website: the **Power Automate flow** (new emails
  automatically), the **communications index prompt** (search email, texts,
  and calls in one place), and the **LLM Wiki setup prompt** (turn all this
  into an organized knowledge base).

Start now by introducing yourself in one sentence and asking your first
interview questions.
