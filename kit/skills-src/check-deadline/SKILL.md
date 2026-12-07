---
name: check-deadline
description: Work out and verify a deadline (grievance filing, step appeal, arbitration demand, information request response) from the controlling contract language. Use when the user asks "when is X due" or "did we miss the deadline".
---

# Check a deadline

1. Find the controlling provision (steps 1-4 of the answer-contract-question skill). Quote it exactly with its locator.
2. From the text, establish each of these, citing where each comes from or marking it **Open question**:
   - the triggering event (occurrence, knowledge, receipt of answer, meeting date);
   - calendar days or work days (and what counts as a work day);
   - how service or filing must be made (in writing, to whom, by what method);
   - extensions (mutual written agreement?) and exceptions;
   - what happens if it is missed (waiver, default, deemed settled).
3. Get the trigger date from the case page, the user, or `comms-log` (cite the record). Count the days and show the count; list the days one by one if work days are involved.
4. State the result as **Source says** only when every element above is sourced; otherwise label the date **Open question** and say what's missing.
5. Add or update the entry in `data/key-dates.json` (kind `grievance-deadline` or similar, with source, page and the exact quote). Then run the kit's Python with `-m aitools.keydates check` (pre-approved) and fix any quote it can't find from the source, never by loosening the quote.
6. Remind the user to confirm with the local's own rules before relying on it.
