# Phone texts and calls into AI-Workspace

Use the method from **prompt 02** (texts and call logs) on the website. The kit
reads whatever that method produces, if it lands in:

- `AI-Workspace\raw\texts\` and `AI-Workspace\raw\calls\`

Formats the kit reads:

| Format | Typical source | Folder |
|---|---|---|
| XML with `<sms>`, `<mms>`, `<call>` records | Android backup apps such as SMS Backup & Restore, set to back up to OneDrive on a schedule | `raw\texts\`, `raw\calls\` |
| CSV with columns `date, number, name, direction, body` | other exports, or files the AI converts | `raw\texts\` |
| CSV with columns `date, number, name, type, duration` | call-log exports | `raw\calls\` |

**Personal line (FG-7).** Numbers and contacts listed as personal in the
intake are never stored. To change the list, edit `phone` in
`AI-Tools\config\settings.json`, then run the kit's Python with
`-m aitools.comms --full`, which also removes anything already stored from
those numbers. Or say "fix my workspace".

**iPhone on Windows** has fewer options (prompt 02 explains them). If none is
practical, record it on NEEDS-YOU and skip texts for now.

The phone part is hands-on: the user does it on the phone while the AI
explains each tap. Anything unfinished goes on NEEDS-YOU.
