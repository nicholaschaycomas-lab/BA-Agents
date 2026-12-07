---
name: add-document
description: Add a new document (contract, side letter, MOU, settlement, policy, letter) to the wiki, or read the next documents waiting in the reading queue. Use when the user says "add this document" or "read the new files", and during the scheduled AI job.
---

# Add a new document

1. If the user gave a file outside the workspace, copy it into `raw/documents/<employer>/` (never move or rename the original). Then run the import now: the kit's Python with `-m aitools.jobs import` (pre-approved).
2. Get the queue: `wiki-lookup` `reading_queue`. Take the oldest first, at most 3 per run during the scheduled job.
3. For each, read its reading copy (the path in the queue). It saves tokens, but quote and cite by the original's pages (the page markers match the PDF pages).
4. Decide its category (AGENTS.md section 4): signed agreement, draft, TA, proposal, side letter, MOU, settlement, policy, correspondence. Look for signatures, dates and ratification language. If it's unclear, use `signed: "unknown"` and add an **Open question**.
5. Write or update its pages: an agreement page (term dates, parties, unit, key articles with page locators), the employer page, and `wiki/START.md`. Record anything it changes in an earlier document. Add key dates (expiration, reopeners, deadlines) to `data/key-dates.json` with exact quotes.
6. Mark it read: the kit's Python with `-m aitools.importer done <ID>`. Update `wiki/status.md` and append to `wiki/log.md`.
7. Report what the document is, what changed, open questions, and what you didn't read.

Scans marked "needs OCR" can't be read yet. Tell the user; the fix-my-workspace skill can turn on OCR.
