# Phone texts and calls into AI-Workspace

Use the method from **prompt 02** (texts and call logs) on the website. The kit
reads whatever that method produces, if it lands in:

- `AI-Workspace\raw\texts\` and `AI-Workspace\raw\calls\`

Formats the kit reads (0.2.0 reads every layout seen on Chay's PC, because
backup apps change format without warning, FG-3):

| Layout | Typical source | Folder |
|---|---|---|
| XML `<smses>` / `<calls>` with attributes, dates in milliseconds | SMS Backup & Restore (Android), scheduled backup to OneDrive | `raw\texts\`, `raw\calls\` |
| The same, with ISO dates and `direction` / `duration_seconds` | filtered or converted exports | `raw\texts\`, `raw\calls\` |
| XML `<sms-log>` / `<call-log>` with child elements and `<counterpart>` | log-style exports | `raw\texts\`, `raw\calls\` |
| CSV; headers detected (date/time, number/phone, name/contact, direction/type, body/text, duration) | iPhone export tools, other apps | `raw\texts\`, `raw\calls\` |

A file in any other layout is **reported on the health page**, not skipped
in silence. A file that says it holds more records than it does (still being
written, or OneDrive hadn't finished) is read, kept, and read again next run.
Files changed in the last two minutes wait for the next run. Emoji that
Android backups write as broken character pairs are repaired on import.

**Size (lesson from Chay's PC).** A full daily backup of every text, with
pictures, grew to about 350 MB a day. In the backup app, look for settings
that skip MMS pictures and videos, or that back up only messages since the
last backup, and use them. The kit de-duplicates overlapping backups, so
either way works; the health page warns when phone backups pass 5 GB. Once a
file has been imported, it can be moved out of OneDrive to save space (the
database keeps the records, and kit updates re-key stored records in place
rather than re-reading the files).

**Two lines on one phone (dual SIM).** Each Android record carries the SIM
slot (`sub_id`). During setup, the AI finds which slot is the personal line
(by looking at a few of your own messages with you) and puts it in
`phone.personal_subscription_ids`. Texts on that slot are never stored.
Calls on the personal line are left out too unless you choose
`phone.keep_personal_calls` (a grievance call can come in on either line:
FG-7).

**Personal line (FG-7).** Numbers and contacts listed as personal in the
intake are never stored. To change the list, edit `phone` in
`AI-Tools\config\settings.json`, then run the kit's Python with
`-m aitools.comms --full`, which also removes anything already stored from
those numbers. Or say "fix my workspace".

**iPhone on Windows** has fewer options (prompt 02 explains them). If none is
practical, record it on NEEDS-YOU and skip texts for now.

The phone part is hands-on: the user does it on the phone while the AI
explains each tap. Anything unfinished goes on NEEDS-YOU.
