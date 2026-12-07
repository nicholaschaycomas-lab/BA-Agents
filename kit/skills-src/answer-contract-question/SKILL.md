---
name: answer-contract-question
description: Answer a question about a union contract (wages, seniority, discipline, grievance steps, any term) with citations to the agreement's page or article. Use when the user asks what a contract says or whether something is allowed.
---

# Answer a contract question

1. Identify the employer and unit. If more than one agreement could apply, say so and ask, or answer for each.
2. Find the **operative** document: check `wiki/START.md` and the employer page, then any later amendment, MOU, side letter or settlement that changes the term (AGENTS.md section 4). Never assume a file is signed or current from its name.
3. Locate the text: `wiki-lookup` `find_article` (by number or title word), then `source_pages` for the exact PDF pages. Use `workspace-search` `search` if the article isn't indexed.
4. Read the cited pages yourself. Quote the controlling words exactly.
5. Answer in this shape:
   - **Short answer** (one or two sentences).
   - **Source says:** quotes with locators (source ID, PDF page, article/section).
   - **Inference:** your reasoning, labeled.
   - **Open questions:** what's unresolved (unsigned status, possible side letters, past practice, missing pages).
   - **Not read:** what you didn't open.
6. If the answer is substantial or reusable, save it as `wiki/synthesis/<slug>.md` with the page header, link it from `wiki/START.md`, and log it.

Never state current law from memory. Never copy an SSN.
