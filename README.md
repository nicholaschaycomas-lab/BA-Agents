# BA-Agents: AI for Union Reps

A beginner-friendly guide and prompt library to help union business agents
and representatives set up **ChatGPT** and **Claude** and use them for real
work, built for sharing on a login-restricted **Google Site**.

> **AI agents:** start with [`AGENTS.md`](AGENTS.md).

## What's here

| Folder | What it is |
|---|---|
| `site-pages/` | **Google Sites build kit**: the text for each page of the site. Start with `00-HOW-TO-BUILD-THE-GOOGLE-SITE.md`, or paste `00b-BUILD-THE-SITE-WITH-AN-AGENT.md` into a browser agent to have it built for you. |
| `prompts/` | **Copy-and-paste prompts** for Claude Cowork / Claude Code / ChatGPT Codex. |

### Site pages
1. `01-home.md`: overview and "start here"
2. `02-before-you-start.md`: local bylaws/policies, privacy settings, trust-but-verify
3. `03-set-up-claude.md`: account, desktop app, privacy, Cowork, optional Claude Code
4. `04-set-up-chatgpt.md`: account, desktop app, privacy, Codex
5. `05-your-ai-workspace.md`: the dedicated sandbox folder (in union OneDrive)
6. `06-power-automate-email-export.md`: flow that saves every new email as `.eml`
7. `07-prompt-library.md`: descriptions and links for each prompt
8. `08-tips-working-with-ai.md`: how to co-work with AI effectively

### Prompts
- `01-export-outlook-emails.md`: one-time export of existing Outlook email
- `02-export-texts-and-call-logs.md`: interview-driven setup for ongoing text and call log export (iPhone/Android)
- `03-setup-llm-wiki.md`: sets up a Karpathy-style "LLM Wiki" (raw sources → AI-maintained wiki → schema in `CLAUDE.md`/`AGENTS.md`)
- `_SHARED-coworking-rules.md`: the "not technical / interview me first / small steps / never delete" block that's embedded at the top of every prompt. Edit it here, then copy the changes into each prompt.

## Shared folder layout

Every page and prompt assumes the same sandbox inside the user's union OneDrive:

```
AI-Workspace/
  CLAUDE.md, AGENTS.md, index.md, log.md   ← created by the LLM Wiki prompt
  raw/
    email/inbox/    ← Power Automate (new emails)
    email/sent/     ← Power Automate (sent emails)
    email/history/  ← one-time export prompt
    texts/  calls/  ← texts & call logs prompt
    documents/  notes/
  wiki/             ← AI-maintained pages
```
