# Handoff: project state (2026-12-02)

Branch `claude/ai-adoption-guide-agents-xqlslp` (the repo's only branch).

## Done this session
- Reviewed the BA AI Kit plan (v3) and applied Chay's answers as **v4** in
  `kit/PLAN.md`. Decisions are Chay's; the text awaits Chay's read-through.
  Chay approved copying it over the original on 2026-12-02 (see below).
- **Claude Code or Codex only:** removed Cowork from the four prompt sources,
  the README, and site pages 01, 03, 04, 05 and 07 (the source handoff in
  `website/content/PUBLISHING.md`). Page 03 now sets up Claude Code through
  the Code tab in the Claude app, with no terminal install. Prompts rebuilt;
  only their opening instructions changed.
- **Cloudflare site:** removed the obsolete Google Sites build guides
  (`site-pages/00-*.md`, `00b-*.md`); README updated.
- `prompts-src/build.py` now builds any numbered prompt (05, 06, 10 and up),
  as `PUBLISHING.md` asked before workflow 10.

## For the website agent (Codex)
- Prepare the preview from this branch's latest commit (the one that adds
  `kit/PLAN.md`). The catalog's four workflows and the Field Guide are
  unchanged except for the opening instructions noted above.

## Decisions and open questions (from `kit/PLAN.md`)
- Private-vs-public repo and the update path: **deferred until after the site
  is live** (Chay, 2026-12-02). For a short test period with a few
  colleagues, the site and the repo are both public, so keep both free of
  member data, credentials and private paths.
- P1 will answer: how Claude Code runs AI jobs unattended; whether permission
  files apply without reopening the app.
- The v4 plan still needs copying over the original in the website project
  (`plans/one-paste-setup-plan.md` on Chay's PC). Cloud sessions can't reach
  that folder; an agent on the PC has to do it.

## Still pending from earlier
- Approve the project MCP servers in `/mcp` and set their keys (README,
  "Maintainer tools").
- Google Drive "AI for Union Reps - Site Kit" still holds Google Sites-era
  copies of the pages, including the two removed build guides. Not updated
  this session.
