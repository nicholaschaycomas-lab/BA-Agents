# Email into AI-Workspace

- **New email, automatically:** the Power Automate flow on website **page 06**
  saves each new message as an `.eml` file in `AI-Workspace\raw\email\inbox`
  (and sent mail in `raw\email\sent`).
- **Older email, once:** prompt 01's method puts exported messages in
  `AI-Workspace\raw\email\history\<folder>\`.

The kit reads `.eml` files anywhere under `raw\email`. Classic Outlook's
`.msg` files and `.pst` archives aren't read in this version: if the user has
only those, record it on NEEDS-YOU (the prompt 01 method can produce `.eml`).

The Communications job runs on weekdays at the times set in the intake, and
the dashboard warns if no new email has arrived for 3 days.
