# Prompt: have an AI agent build the Google Site for you (site owner only)

Use this with an agent that can control **your own browser** while you're
signed in to Google, such as **Claude in Chrome** or Claude Desktop/Cowork
with browser access, on a **paid** plan. Sign in to the Google account that
should own the site first, then paste everything below the line.

---

Please build a Google Site for me in my browser, using content that already
exists. I'm not technical, so work in small steps, tell me what you're doing,
and stop to ask me before you **publish**, **share**, or change any access
settings.

**Source content:**
- Page text (one Google Doc per page) is in my Google Drive folder
  "AI for Union Reps - Site Kit" → "Site Page Text (paste into Google Sites)".
  The same text is in https://github.com/nicholaschaycomas-lab/BA-Agents
  under `site-pages/`.
- Follow the build steps in the Doc "00 - How to build the Google Site
  (owner only)". Do **not** put that page itself on the site.
- The prompts are in the Drive subfolder "AI Prompt Library".

**What to do:**
1. Go to sites.google.com and create a **Blank site** named
   "AI for Union Reps: Getting Started". Pick a clean theme (Simple).
2. Create these pages in this order: Home, Before You Start, Set Up Claude,
   Set Up ChatGPT, Your AI Workspace (Sandbox), Auto-Save Your Emails
   (Power Automate), Prompt Library, Tips: Working With AI, Field Guide.
3. For each page, copy the formatted text from the matching Google Doc
   (01–09) into a text box. Then:
   - replace each `[BUTTON: Label → link]` marker with a real **Button**
     (for links to other pages, link to that site page);
   - turn each `[COLLAPSIBLE]` section into a **Collapsible group**;
   - leave `[SCREENSHOT: …]` markers in place, highlighted, so I can add my
     own screenshots later;
   - check that headings, numbered steps, tables, and the Power Automate
     expression came through correctly, and fix anything that didn't.
4. On the Prompt Library page, make each "Open prompt" button link to the
   matching **Google Doc** in "AI Prompt Library" (Prompt 1, 2, 3, 4).
5. Show me the finished site in **Preview** and walk me through each page.
6. **Stop and ask me** before publishing. When I say go:
   - set the published site to **Restricted** (only people I add can view);
   - ask me for the list of emails or the Google Group to add as viewers;
   - publish at a web address I approve (suggest
     `ai-for-union-reps`).
7. Remind me to share the "AI Prompt Library" Drive folder with the same
   people as **Viewer**, and give me the final site link.
