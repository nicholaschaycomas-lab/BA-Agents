# Copilot skills (Chay's Microsoft 365 Copilot set)

These are the exact skills and instructions Chay runs in Microsoft 365
Copilot for Teamsters Local 986 work. They are kept here as the source copy.
The working copy lives on Chay's PC in `Agent-Toolbox\copilot-skills`.

Copilot covers the Microsoft 365 side: Outlook, Teams, the calendar, Word,
Excel and the `Teamsters\SM Contracts` files in OneDrive. Work that needs the
Teamsters Wiki or the Agent-Toolbox on the PC is handed to Claude, ChatGPT or
Antigravity with the `agent-toolbox-handoff` skill.

These are a different set from the nine generic skills planned for the BA AI
Kit (`kit/PLAN.md`), which are for Claude Code and Codex.

## What's here

| File | What it is |
|---|---|
| `COPILOT-SOUL.md` | Copilot's instructions: who it works for, hard lines, tone, its lane among the agents. Ends with a **short version** for a character-limited instructions box. |
| `skills/teamsters-contract-research/` | Core rules and the SM Contracts folder map: cite every claim, check document status, keep units separate, deadlines, drafts. |
| `skills/grievance-intake/` | Turns a member's problem into a DRAFT case file and Grievance Case Status Form. |
| `skills/information-request-drafting/` | DRAFT requests for information to an employer, and follow-up on what was answered. |
| `skills/meeting-prep-and-recap/` | One-page brief before a meeting; DRAFT minutes and actions after. |
| `skills/member-notices/` | Plain-language DRAFT notices to members and stewards, with Spanish on request. |
| `skills/bargaining-workbench/` | Survey tallies, language comparisons and contract costing. |
| `skills/steward-quick-answers/` | Short, cited DRAFT replies to stewards, with a triage note for Chay. |
| `skills/agent-toolbox-handoff/` | Paste-ready requests for the agents on Chay's PC. |

## Uploading a skill to Copilot

Copilot takes each skill as a zip that holds one folder with its `SKILL.md`
(for example `member-notices.zip` contains `member-notices/SKILL.md`). The
zips aren't kept in the repo. To build one in PowerShell from the `skills`
folder:

```powershell
Compress-Archive -Path .\member-notices -DestinationPath .\member-notices.zip -Force
```

## Keeping it in sync

Edit the skill where you use it, then copy the changed `SKILL.md` (or
`COPILOT-SOUL.md`) here so both copies match. These files hold no member
names, Social Security numbers or credentials; keep it that way, since this
repository is public during the test period.
