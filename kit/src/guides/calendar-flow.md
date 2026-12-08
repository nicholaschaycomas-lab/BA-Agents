# Calendar: getting your Outlook calendar into the AI Workspace

There are two ways. **Use Option A unless your organization blocks it.**

## Option A (recommended, new in 0.2.0): publish a private calendar link

About 3 minutes, no Power Automate, nothing that can break when a flow's
paging changes. This is how Chay's own PC gets its calendar.

1. Open **Outlook on the web** (outlook.office.com) with your work account.
2. **Settings** (gear, top right) → **Calendar** → **Shared calendars**.
3. Under **Publish a calendar**, pick **Calendar**, then **Can view all
   details**, then **Publish**.
4. Two links appear. Copy the **ICS** link (it ends in `.ics`) and paste it
   to the AI. Don't use the HTML link.
5. The AI puts the link in `AI-Tools\config\settings.json` (`calendar.ics_urls`)
   with `python -m aitools.settings set calendar.ics_urls '["<link>"]'` and runs the Communications job once to check it.

**Treat the link like a password.** Anyone who has it can see your calendar
details. It stays only in `AI-Tools\config` on this PC (never in OneDrive,
never in the repository). If it leaks, go back to the same page, choose
**Reset links** (or **Unpublish**), publish again, and give the AI the new link.

**What the kit does with it:** every Communications run downloads the link to
`raw\calendar\feed-1.ics` and reads it: recurring meetings, cancelled and
moved occurrences, all-day events, and Windows time zone names. An event that
disappears from the link is marked removed, never deleted, and only inside
the span the link covers (your organization decides how far back and ahead a
published calendar reaches; Microsoft's default is about six months). If a
download would remove more than a quarter of your events at once, the kit
holds the removals and puts a line on NEEDS-YOU instead.

**If Publish is missing or greyed out,** your organization has turned calendar
publishing off. Use Option B.

Sources: https://support.microsoft.com/en-us/outlook/share-your-calendar-in-outlook-on-the-web
and https://kb.wisc.edu/office365/73250 (both checked 2026-12-07).

## Option B: Power Automate daily snapshot


For calendars in a **work Microsoft 365** account. The flow runs as you, in
the browser, and needs no other app or agent (decision, 2026-11-28). The AI
walks the user through it; each step is a click or a paste.

**What it does:** once a day it reads your calendar from 30 days ago to 180
days ahead, page by page, and saves one JSON file in
`AI-Workspace/raw/calendar/`. The kit's Communications job reads those files.

**Why this design (plan section 2a):**
- It doesn't use the "When an event is added, updated or deleted" trigger,
  which fires for every occurrence of a series, repeats on internal updates,
  and can report events outside its window as deleted.
- It keeps asking for pages until a page comes back short, instead of assuming
  a fixed page size.
- The file says how many events it holds and whether the last page was
  reached (`complete`). The kit only marks events removed from a **complete**
  file, never deletes them, and refuses a removal batch that looks too large.
- The kit matches events on `iCalUId` plus start time, not the connector's
  event ID.

Source: https://learn.microsoft.com/en-us/connectors/office365/ (checked 2026-11-28).

## Build it (about 15 minutes)

1. Go to **make.powerautomate.com**, sign in with your work account.
   **Create → Scheduled cloud flow.** Name: `AI Workspace - Calendar snapshot`.
   Repeat every **1 day**, at a time before your To Do (for example 5:00 AM).
2. Add **Initialize variable** seven times:

   | Name | Type | Value |
   |---|---|---|
   | `windowStart` | String | expression `formatDateTime(addDays(utcNow(), -30), 'yyyy-MM-ddT00:00:00Z')` |
   | `windowEnd` | String | expression `formatDateTime(addDays(utcNow(), 180), 'yyyy-MM-ddT00:00:00Z')` |
   | `pageSize` | Integer | `100` |
   | `skip` | Integer | `0` |
   | `lastCount` | Integer | `100` |
   | `pages` | Integer | `0` |
   | `events` | Array | `[]` |

3. Add **Do until**. Condition: `lastCount` **is less than** `pageSize`.
   (Open "Change limits": Count `200`, Timeout `PT1H`.) Inside it, add in order:
   1. **Get calendar view of events (V3)** (Office 365 Outlook). Calendar id:
      your **Calendar**. Start Time: `windowStart`. End Time: `windowEnd`.
      Show advanced options: **Top Count** = `pageSize`, **Skip Count** =
      `skip`, **Order By** = `start/dateTime`.
   2. **Set variable** `lastCount` = expression
      `length(outputs('Get_calendar_view_of_events_(V3)')?['body/value'])`
   3. **Compose** (rename it `Merged`) = expression
      `union(variables('events'), outputs('Get_calendar_view_of_events_(V3)')?['body/value'])`
   4. **Set variable** `events` = `outputs('Merged')`
   5. **Increment variable** `skip` by `pageSize`.
   6. **Increment variable** `pages` by `1`.
4. After the loop, add **Compose** (rename it `Snapshot`) with this expression
   (copy all of it):

   ```
   setProperty(setProperty(setProperty(setProperty(setProperty(setProperty(json('{}'), 'window_start', variables('windowStart')), 'window_end', variables('windowEnd')), 'pages', variables('pages')), 'event_count', length(variables('events'))), 'events', variables('events')), 'complete', less(variables('lastCount'), variables('pageSize')))
   ```

   `complete` is true only if the loop ended on a short page, not because it
   hit its limit.
5. Add **Create file** (OneDrive for Business). Folder Path:
   `/AI-Workspace/raw/calendar`. File Name (expression):
   `concat('calendar-', formatDateTime(utcNow(), 'yyyy-MM-dd_HHmmss'), '.json')`.
   File Content (expression): `string(outputs('Snapshot'))`.
6. **Save**, then **Test → Manually** and run it. In File Explorer, check
   `AI-Workspace\raw\calendar` for a new file. Tell the AI; it runs the
   Communications job and checks that the file is complete.

## One-time backfill of older events

Save a copy of the flow (**Save As**) named `AI Workspace - Calendar backfill`.
In the copy change `windowStart` to `addDays(utcNow(), -730)` and `windowEnd`
to `addDays(utcNow(), -30)`, raise the Do until Count to `500`, run it once by
hand, then turn the copy **off**.

## If it breaks

- The dashboard shows "Calendar flow: PARTIAL" or "no snapshots": open the
  flow's **run history**, click the failed run, and read the red step.
- Connector blocked by your organization's policy: tell the AI; it records it
  on NEEDS-YOU and the calendar part is skipped (plan open question).
- **P1 checks:** the largest real page the connector returns, and that a busy
  calendar ends with `complete: true` and the right count.
