# Email into AI-Workspace

- **New email, automatically:** the Power Automate flow on website **page 06**
  saves each new message as an `.eml` file in `AI-Workspace\raw\email\inbox`
  (and sent mail in `raw\email\sent`).
- **Older email, once:** prompt 01's method puts exported messages in
  `AI-Workspace\raw\email\history\<folder>\`.

The kit reads `.eml` files anywhere under `raw\email`. Classic Outlook's
`.msg` files and `.pst` archives aren't read in this version: if the user has
only those, record it on NEEDS-YOU (the prompt 01 method can produce `.eml`).

If the flow writes somewhere else (an older folder, a shared mailbox folder),
add that folder to `email.extra_folders` in `AI-Tools\config\settings.json`.
A listed folder that goes missing is an error on the health page: on Chay's
PC the export kept writing to a moved folder for two weeks before anyone
noticed.

The Communications job runs every day at the times set in the intake (set
`schedule.comms_days` to `"weekdays"` to skip weekends), and the dashboard
warns if no new email has arrived for 3 days.
