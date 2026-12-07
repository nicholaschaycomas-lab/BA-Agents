---
name: agent-toolbox-handoff
description: "Hands off work that needs Chay's local tools to an agent on Chay's PC (Claude, ChatGPT or Antigravity), by writing a ready-to-paste request. Use when a Teamsters task needs: the Teamsters Wiki (contract briefs, article finder, checked deadline data, citation checks), search by meaning across the wiki, converting a scanned PDF to text, transcribing a recording, searching the email, call and text log, verified legal research (court opinions, NLRB, federal regulations), or quick first-pass labels from the local model. Copilot cannot run these tools itself. Also use it when a scan is unreadable or a question needs more than the SM Contracts files in OneDrive."
---

# Agent-Toolbox handoff

Chay keeps two things on a PC that you (Copilot) cannot reach:

- **The Teamsters Wiki**, a cited knowledge base built from the SM Contracts files.
- **The Agent-Toolbox**, local programs that convert, search, transcribe and check documents.

The agents on the PC can use both: **Claude**, **ChatGPT** and **Antigravity**. When a task needs either one, do what you can from OneDrive yourself, then write a request Chay can paste into one of those agents. Never claim you ran a tool or read the wiki.

## When to hand off

| The task needs | Tool on the PC | Best agent |
|---|---|---|
| Which agreement is in force for a unit, its dates, amendments and time limits | `contract_brief` (wiki-research) | Claude or ChatGPT |
| The text of a contract article, by PDF page | `find_article`, then `source_pages` | Claude or ChatGPT |
| A deadline from the wiki's checked time-limit data, counted in calendar or work days | `time_limit`, then `count_days` | Claude or ChatGPT |
| Checking a draft's citations against the cited pages | `check_citations`, then `source_register` | Claude or ChatGPT |
| Finding passages by meaning when the exact words are unknown | `search` (agent-toolbox) | Claude or ChatGPT |
| A scanned PDF you cannot read clearly | `convert_document` (Docling) | Claude or ChatGPT |
| A recording (meeting, call, voice memo) turned into text | `transcribe_audio` (Whisper) | Antigravity or Claude |
| Images, photos, video, or reading a very large set of files at once | Antigravity's own media handling and 1 million token context | Antigravity |
| Emails, calls and texts with a member, steward or manager | email-log (read-only database) | Claude or ChatGPT |
| Court opinions, NLRB cases | CourtListener | Claude only |
| Federal statutes and regulations (U.S. Code, CFR, Federal Register) | GovInfo | Claude, ChatGPT or Antigravity |
| Deep web research | Antigravity's deep research, or Firecrawl | Antigravity |
| Quick first labels: document type, or action items from notes | `triage_doctype`, `triage_todo` (local Ollama model) | Claude or ChatGPT |

When in doubt, address the request to **Claude**, which has every tool.

## What you can still do yourself

- Read the SM Contracts files in OneDrive and answer from them, following the **teamsters-contract-research** skill.
- Draft letters and notes marked DRAFT.
- Sort, summarize and compare documents you can open.

Hand off only the part that needs the PC. Say in your answer which part is waiting on the handoff.

## How to write the handoff

Put the request in one copyable block, in this shape:

```
To: Claude (or ChatGPT / Antigravity)
From: Copilot, for Chay
Task: <one sentence: what is needed>
Employer / unit: <name, or "none">
Files: <OneDrive paths under Teamsters\SM Contracts, with page numbers if known>
Tools to use: <tool names from the table>
What I already found: <short, cited points: file and page>
Open questions: <what the agent should settle>
Return: <what to send back, e.g. "article text with page cites", "deadline date with the count shown", "transcript summary with times">
Rules: Teamsters-Wiki AGENTS.md applies. Cite file and page for every claim, label inference and open questions, and mark any draft DRAFT. Do not send or file anything. Never copy a Social Security number; write [SSN on file].
```

Keep it short. The agent on the PC can open the files itself, so give paths and pages, not pasted documents.

## Rules that travel with the handoff

- **Results are leads** until checked on the cited page. Tool output, search hits, the dashboard workbooks and local-model labels all count as leads.
- **Only Social Security numbers are sensitive.** Never put one in a handoff; write `[SSN on file]` with the file and page. Member names and case details are ordinary work data and can go in the request.
- **Nothing leaves without Chay.** Neither you nor the agent sends, files, posts or schedules anything.
