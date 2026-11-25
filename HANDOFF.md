# Handoff: project state (2026-11-25)

Branch `claude/ai-adoption-guide-agents-xqlslp` (the repo's only branch).
Everything below is committed and pushed.

## Done in the last session
- **Prompt 3 (LLM Wiki) upgraded** with the owner's Teamsters Wiki rules:
  cited and labeled claims (Source says / Inference / Open question),
  document-status checks, decisions and questions-for-me logs, leads vs.
  findings, DRAFT-only outputs, and a definition of "done". Built-in goals:
  key dates and deadlines (with .ics export), case files with timelines,
  `HANDOFF.md` for picking up between sessions.
- **Prompt 4 (communications index)** added: searchable, scheduled index of
  email, texts, and calls; optional discipline-lead screening, case links,
  personal-line exclusion.
- **Field Guide** (`reference/FIELD-GUIDE.md`, FG-1 to FG-13) added. Shared
  rule 11 sends every prompt's agent to it. Site page
  `site-pages/09-field-guide.md` is generated from it.
- `prompts-src/` plus `build.py`: edit the sources, then run
  `python prompts-src/build.py`.
- Owner chose to **skip** the grievance intake form prompt for now.

## Google Drive ("AI for Union Reps - Site Kit")
- Prompt 1–3 Docs were **updated in place** (same links). Prompt 4 Doc and
  `.md` file are new.
- New Docs uploaded: `09 - Field Guide`, and updated copies of `00`, `00b`,
  `01`, and `07`.
- **Still to do:** trash the outdated duplicates. The trash step was
  interrupted before any file was moved. Old IDs:
  - Site Page Text: 00 `1BBp6fjKER4xclLCVFHIvRD88WW-6BrEWtuFtbQPwG0Q`,
    00b `10xU8RBQGiM1JfhAkLGglES1gF6Cb_YgjkXDAEwSNiv0`,
    01 `135gqDAv3P1OpsbXqSNB0PtaNbXMDlMmJH37casZTQ3Q`,
    07 `1H5ZcR4pXfFLsMtqJ8llT3ynmUYmGqvZlDd9xoH46DkM`
  - AI Prompt Library .md: 01 `1Dl2RhDjH-uWemi5pjKy_bTUfEGfEiRnT`,
    02 `1SYMqMB8Dairz4E_KQ-K2SJTdMYTXqN2A`,
    03 `1Kmz5g-vYOVSfeyS4oZLA878FDvrHjryK`
  - Until then, each of those folders has two files with the same name. The
    newer one (created 2026-11-25) is current.

## Next steps for the owner
1. Tell Codex (building the Google Site) to add the **Field Guide** page
   (Doc `09`), add **Prompt 4** to the Prompt Library page, and re-copy the
   updated Home and Prompt Library text.
2. Make the repo public (or the Field Guide link won't open for agents).
   See `site-pages/00-HOW-TO-BUILD-THE-GOOGLE-SITE.md` section 7.
3. Approve the project MCP servers in `/mcp` and set their API keys
   (README, "Maintainer tools").
4. Later: the grievance intake prompt, bargaining prep, scanned-contract
   OCR, labor-law research, and the advanced multi-agent coordination
   prompt (recommended, not yet built).
