# reMarkable handwriting capture (daily OCR)

## Purpose

Chay takes handwritten notes on a reMarkable tablet: meetings, member calls,
grievance and bargaining notes. This job turns that handwriting into
searchable Markdown every morning, before the daily wiki import, so the notes
become sources the wiki and the To Do review can cite. It runs in
Agent-Toolbox as `toolbox.remarkable_ocr`.

## How it works

1. **Sync.** `remarkable-capture.ps1` opens the reMarkable desktop app so it
   syncs from the cloud (and closes it again if the script started it), then
   reads the app's local copy of every notebook.
2. **Find what changed.** Each page is a separate `.rm` file. The script
   hashes every page and queues only pages whose handwriting changed since
   their last successful capture.
3. **Skip what isn't notes.** Ebooks, PDFs with no handwriting (which is how
   contracts are excluded), the trash, and set folders (Ebooks, Templates,
   Getting Started, Archive, Planners).
4. **Draw and read.** Each page is drawn to a PNG. Annotated PDF pages get two
   images: the ink alone, and the ink over the printed page for context.
   **Antigravity** transcribes up to 4 pages per call; if it fails, **Codex**
   (`codex exec -i`) is the backup reader. Each reply gives the transcription,
   a summary, action items and the people named.
5. **Link people.** Full names are looked up in the email/call/text log from
   3 days before to 1 day after the page was written, and the matching
   contacts are listed in the note.
6. **Mask.** Anything shaped like a Social Security number becomes
   `[SSN on file]`.
7. **Write.** One Markdown note per document per day goes into a "Handwritten
   Notes\<year>" folder inside Chay's contracts library, which the 06:00 wiki
   import catalogs. For edited pages the note shows only the new lines. A
   summary lands in `Daily To Do\Ready for Chay\` for the morning review.

## The 40-page daily cap

The first full backfill (2026-11-25) used up both readers' usage limits after
71 pages: Antigravity's for about 5 days and Codex's for about 3. So on
2026-11-26 Chay set a cap:

- `--backfill-cap 40`: at most **40 pages older than 3 days** are read per
  calendar day, counted across all runs (`backfill_done` in `state.json`).
- Pages edited in the **last 3 days are always read**, outside the cap.
- The point is to leave Antigravity and Codex usage for other work.

When a reader reports a used-up limit (429, RESOURCE_EXHAUSTED, "usage
limit") it is paused until the reset time in its message (`blocked` in
`state.json`), and the page is not counted as failed. With both readers
paused, a run exits at once without opening the app. A page that fails 3
times on the same content waits until it is edited again. System-Health reads
the same `blocked` field as its usage-limit hint.

## Schedule

| Windows task | Time | Budget |
|---|---|---|
| reMarkable Notes Capture | 05:30, before the 06:00 wiki import | 25 min |
| reMarkable Notes Backfill | 01:00, for the one-time backlog | 230 min |

Both run `remarkable-capture.ps1 -BackfillCap 40`. A named mutex stops the two
from running at the same time when the laptop wakes and both catch up; the
second waits up to 60 minutes, then exits cleanly. Logs:
`logs\remarkable-<date>.log`.

By hand: `python -m toolbox.remarkable_ocr --dry-run` lists the queue;
`--only "<folder or name>"`, `--limit N`, `--minutes M` and `--no-sync`
narrow a run.

## Status on 2026-12-07

The day's log shows 95 notebooks with handwriting and **314 pages still
queued**, none edited in the last 3 days. Antigravity was paused by its usage
limit, so the 40 backlog pages allowed that day were waiting for it and no
pages were read. At 40 pages a day the backlog needs about 8 more reading days
once Antigravity is available. (Whether Codex should pick up backlog pages
while Antigravity is paused is a question for Chay; today it only reads recent
pages then.)

## Fit with a Business Agent's work

Handwritten notes from a grievance meeting or a member call become dated,
searchable sources with the contacts from that week listed beside them, and
action items reach the morning To Do review. The transcription is a lead:
check the page image before quoting it.

The kit plan defers reMarkable to a later add-on.
