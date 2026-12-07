---
name: draft-grievance-step
description: Draft a grievance, step appeal, information request or related letter as a DRAFT for the Business Agent to review. Use when the user asks to write or prepare a grievance or letter. Never sends or files anything.
---

# Draft a grievance step

1. Open the case page in `wiki/cases/` (create it from `_template.md` if missing). Gather the facts, dates and the member's name from the case page, `comms-log` and documents, with locators.
2. Identify the provisions violated (answer-contract-question skill) and the deadline for this step (check-deadline skill).
3. Write the draft to `wiki/cases/drafts/<case-slug>-<step>-DRAFT-YYYY-MM-DD.md`:
   - first line: **DRAFT: not sent. For the Business Agent's review.**
   - the employer's required form or format, if the contract sets one;
   - statement of facts (dated), provisions violated (quoted), remedy requested (make whole, rescind, back pay, any other relief appropriate);
   - a **Sources** list and an **Open questions** list at the end.
4. Link the draft from the case page's Drafts section and add its due date to `data/key-dates.json`.
5. Tell the user the deadline, what still needs their judgment, and that you haven't sent or filed anything.

Never send email, submit forms or file anything. Never copy an SSN.
