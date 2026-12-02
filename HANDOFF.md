# Handoff: project state (2026-12-02)

Branch `claude/ai-adoption-guide-agents-xqlslp` (the repo's only branch).

## Done this session
- Reviewed the BA AI Kit plan (v3) and applied Chay's answers as **v4** in
  `kit/PLAN.md`. Decisions are Chay's; the text awaits Chay's read-through.
  When approved, copy it over `plans/one-paste-setup-plan.md` in the
  website project (the repo's `website/plans/` file is a read-only snapshot).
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

## Open decisions for Chay (from `kit/PLAN.md`)
1. Update path: keep the repo private (1 paste per update), make it public
   (gate protects the site, not the content), or build a signed-in update
   check against the gated site.
2. P1 will answer: how Claude Code runs AI jobs unattended; whether permission
   files apply without reopening the app.

## Still pending from earlier
- Approve the project MCP servers in `/mcp` and set their keys (README,
  "Maintainer tools").
- Google Drive "AI for Union Reps - Site Kit" still holds Google Sites-era
  copies of the pages, including the two removed build guides. Not updated
  this session.
