# BA-Agents: AI for Union Reps

A beginner-friendly guide and prompt library to help union business agents
and representatives set up **ChatGPT** and **Claude** and use them for real
work. The website is a login-restricted Cloudflare site (free tier) built
from this repository; see `website/` for the publishing notes.

> **AI agents:** start with [`AGENTS.md`](AGENTS.md).

## What's here

| Folder | What it is |
|---|---|
| `site-pages/` | Text for each page of the website (setup guides, Power Automate, prompt library, tips, Field Guide). |
| `kit/` | `PLAN.md`: the BA AI Kit plan (v4), a download plus one paste that sets up the whole workspace. |
| `copilot/` | Chay's Microsoft 365 Copilot set: `COPILOT-SOUL.md` (instructions) and eight skills for Local 986 work. |
| `website/` | Copies of the website project's notes (scope, publishing runbook, workflow manifest, the BA AI Kit plan). Read-only here. |
| `prompts/` | **Copy-and-paste prompts** for Claude Code or ChatGPT Codex. Generated, don't edit directly (see below). |
| `prompts-src/` | Prompt sources plus `build.py`, which inserts the shared co-working rules into each prompt and builds the Field Guide site page. |
| `reference/` | `FIELD-GUIDE.md`: known problems and safeguards. Every prompt tells the agent to read it. |

### Site pages
1. `01-home.md`: overview and "start here"
2. `02-before-you-start.md`: local bylaws/policies, privacy settings, trust-but-verify
3. `03-set-up-claude.md`: account, Claude app, privacy, Claude Code
4. `04-set-up-chatgpt.md`: account, desktop app, privacy, Codex
5. `05-your-ai-workspace.md`: the dedicated sandbox folder (in union OneDrive)
6. `06-power-automate-email-export.md`: flow that saves every new email as `.eml`
7. `07-prompt-library.md`: descriptions and links for each prompt
8. `08-tips-working-with-ai.md`: how to co-work with AI effectively
9. `09-field-guide.md`: the Field Guide (generated from `reference/FIELD-GUIDE.md`)

### Prompts
- `01-export-outlook-emails.md`: one-time export of existing Outlook email
- `02-export-texts-and-call-logs.md`: interview-driven setup for ongoing text and call log export (iPhone/Android)
- `03-setup-llm-wiki.md`: sets up a Karpathy-style "LLM Wiki" (raw sources → AI-maintained wiki → schema in `CLAUDE.md`/`AGENTS.md`), with cited and labeled claims, document-status checks, key dates and deadlines, case timelines, and session handoffs
- `04-build-communications-index.md`: one searchable, self-updating index of email, texts, and calls, with optional discipline-lead screening, case links, and personal-line exclusion
- `_SHARED-coworking-rules.md`: the "not technical / interview me first / small steps / never delete / paid AI only / read the Field Guide" block that's embedded at the top of every prompt.

**Editing prompts:** edit `prompts-src/<NN>-*.md` (or `_SHARED-coworking-rules.md`, or `reference/FIELD-GUIDE.md`), then run `python prompts-src/build.py`. Don't edit `prompts/<NN>-*.md` or `site-pages/09-field-guide.md` directly; they're overwritten by the build.

## Maintainer tools: MCP servers

`.mcp.json` sets up these MCP servers for anyone working on this repo in
Claude Code. They're tools for maintaining the guide, not something union
reps need. Claude Code asks you to approve them the first time you open
the project (or run `/mcp`).

| Server | What it's for | Needs |
|---|---|---|
| `context7` | Up-to-date library/API docs | optional `CONTEXT7_API_KEY` (higher rate limits) |
| `playwright` | Browser automation and testing | nothing |
| `chrome-devtools` | Drive and inspect a local Chrome | Chrome installed |
| `firecrawl` | Web scraping/crawling | `FIRECRAWL_API_KEY` |
| `github` | GitHub repos, issues, PRs (GitHub's hosted server) | `GITHUB_PERSONAL_ACCESS_TOKEN` |
| `serena` | Semantic code navigation and editing (`.serena/` holds its project config) | `uv` installed |
| `dbhub` | SQL database access | `DBHUB_DSN` (defaults to an empty in-memory SQLite) |
| `shadcn` | shadcn/ui component registry | nothing |
| `task-master-ai` | Task planning from a PRD | at least one of `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `PERPLEXITY_API_KEY` (paid accounts) |

Set keys as environment variables in your shell, never in `.mcp.json`. The
config reads them with `${VAR}` placeholders, so no secrets are committed.

## Shared folder layout

Every page and prompt assumes the same sandbox inside the user's union OneDrive:

```
AI-Workspace/
  CLAUDE.md, AGENTS.md, HANDOFF.md, log.md ← created by the LLM Wiki prompt
  raw/
    email/inbox/    ← Power Automate (new emails)
    email/sent/     ← Power Automate (sent emails)
    email/history/  ← one-time export prompt
    texts/  calls/  ← texts & call logs prompt
    documents/  notes/
  wiki/             ← AI-maintained pages (cases, deadlines, decisions, …)
  backups/
(outside OneDrive)  AI-Index/  ← live communications database (Prompt 4, FG-4)
```
