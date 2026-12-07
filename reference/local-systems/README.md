# Local systems: how Chay's own setup works

These pages describe four tools that run on Chay's own Windows laptop. They
are the working originals behind parts of the BA AI Kit plan
(`kit/PLAN.md`, "Where each part comes from in Chay's stack"). They are
reference for maintainers and agents building the kit. They are **not** setup
instructions for other reps, and nothing here is installed by the kit as is.

| Page | What it is | Kit part it feeds |
|---|---|---|
| [agent-toolbox-search.md](agent-toolbox-search.md) | Agent-Toolbox: local conversion, transcription and hybrid search, including contract search | convert + search, `workspace-search` MCP |
| [codex-prompts-mcp.md](codex-prompts-mcp.md) | A small MCP server that lets Claude Code ask Codex a question or post into a Codex chat | none yet (multi-agent, left out of v1) |
| [remarkable-ocr.md](remarkable-ocr.md) | Daily capture of handwritten reMarkable notes, capped at 40 backlog pages a day | deferred add-on |
| [system-health.md](system-health.md) | Registry, checker and dashboard that say which automations are working | health + dashboard |

## Conventions on these pages

- `<workspace>` is the folder that holds all of Chay's AI projects. Chay's
  real paths, account names and member data are left out on purpose, because
  this repository is public during the test period.
- Each fact comes from the tool's own README, script or log as of
  2026-12-07. Anything that was not checked is marked **(unverified)**.
- Rules that every one of these tools follows, and that the kit should keep:
  - **Every output is a lead.** An agent checks the source page before it
    quotes or cites anything.
  - **The local model only proposes.** It never decides whether a document is
    signed, ratified, operative or superseded.
  - **No outward actions.** None of these tools sends, posts or uploads
    anything, except where a page says a hosted service is called.
  - **Social Security numbers are never copied** into any output. Tools mask
    them as `[SSN on file]`.
