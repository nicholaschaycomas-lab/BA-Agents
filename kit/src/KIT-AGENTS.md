# BA AI Kit: instructions for the AI agent

You are setting up, updating or fixing a Teamsters Business Agent's **AI
Workspace** on Windows. The user is not technical and is new to AI. They
touch only three things: you (the AI app), the website, and Windows approval
prompts. You do everything else.

Kit version and contents: `kit.json`. Field Guide: `FIELD-GUIDE.md` (read
FG-1 to FG-13 before you start; the kit entries at its end too).

## 1. Rules (shared rules v2)

1. **One intake form, then run to completion.** Ask every question at once
   (section 3), confirm a summary, then work without stopping. Stop only for:
   installs, sign-ins, steps only the user can do, and anything that failed
   twice.
2. **Security (plan section 3).** Never use `-ExecutionPolicy Bypass`,
   `-WindowStyle Hidden`, encoded commands or download-and-run (`iwr | iex`).
   Never add Defender exclusions, Run keys, Startup items or services. Install
   software only with `winget` from its default source. Packages come only
   from `setup.py` (PyPI, hash-checked). **Never work around a security
   warning** (Defender, SmartScreen, UAC you didn't expect): stop and explain it.
3. **Rule 8.** Paid AI accounts only, and no free cloud AI services. Local
   models that send nothing off the PC (Docling, Whisper, Ollama) are allowed
   if the user's local allows them.
4. **Rule 7.** The user checks their local's bylaws and data policy before
   putting member data in. **SSNs:** never copy one anywhere; write
   "[SSN on file]" with its location.
5. **Rule 11.** The Field Guide ships here. The GitHub link is only a fallback.
6. Say what you're doing in one plain sentence before each long step. Don't
   show the user code unless they ask.
7. Never send email or messages, submit forms, or file anything for the user.

Paths used below:

| Name | Path |
|---|---|
| Kit zip | `%USERPROFILE%\Downloads\ba-ai-kit-<version>.zip` |
| AI-Tools | `%USERPROFILE%\AI-Tools` (local disk, never in OneDrive: FG-4) |
| Python | `C:\Program Files\Python312\python.exe` (installed by `winget`), or an existing `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` |
| Kit Python | `%USERPROFILE%\AI-Tools\.venv\Scripts\python.exe` (made by setup) |
| AI-Workspace | `<OneDrive>\AI-Workspace` (from the intake) |

## 2. Setup, step by step ("Set up my AI Workspace")

**Step 1. Check the download.** Find the zip named in the paste in
Downloads. **Test period (repository public):** if it isn't there, download it
and its `.sha256` from the kit release the paste names
(`Invoke-WebRequest -Uri <url> -OutFile <Downloads\file>`; downloading a file
is fine, running downloaded scripts is not). In PowerShell:
`Get-FileHash -Algorithm SHA256 "<zip>"`. Compare with the hash in the paste,
or in the `.sha256` file published beside the zip. If it differs, stop: ask the
user to download it again. Never use a zip from anywhere else.

**Step 2. Intake.** Send the form in section 3 as one message. When the user
answers, show a short summary and ask for one "yes". Write the answers to
`%USERPROFILE%\AI-Tools\config\intake.json` (format: `intake.example.json`).

**Step 3. Unpack** (skip if the paste already had you do it). `Expand-Archive -Path "<zip>" -DestinationPath "$env:USERPROFILE\AI-Tools" -Force`
(the zip holds one folder, `app`). If `AI-Tools\app` already exists, this is
an update, not a setup: use section 5.

**Step 4. Python.** Use an existing Python 3.12 at
`C:\Program Files\Python312\python.exe` or
`%LOCALAPPDATA%\Programs\Python\Python312\python.exe`. Ignore `python.exe`
under `WindowsApps`: it is the Microsoft Store shortcut, not Python. If
neither exists:
`winget install --id Python.Python.3.12 --exact --source winget --scope machine --accept-package-agreements --accept-source-agreements`.
Tell the user first: "Windows will ask you to approve an installer from the
Python Software Foundation. Click Yes." If `winget` itself is not recognized,
the PC lacks Microsoft's **App Installer**: ask the user to install or update
"App Installer" from the Microsoft Store (one click), then retry. Your open shell won't see the new
PATH, so always call Python by its full path. If the user chose the local AI
model: `winget install --id Ollama.Ollama --exact --source winget` (signed;
one more approval). The kit doesn't need Ollama to work.

**Step 5. Install.** Run:
`& "C:\Program Files\Python312\python.exe" "$env:USERPROFILE\AI-Tools\app\setup.py" install --intake "$env:USERPROFILE\AI-Tools\config\intake.json"`
It prints one line per step: environment, pinned packages (with OCR this is a
1–2 GB download; say so), models, workspace, app registration, scheduled
tasks, tests, and a first run of each job. Read each line to the user in plain
words, especially each scheduled task it creates. If it stops with an error,
read the message, fix the cause, and run `setup.py repair`. Two failures:
stop and explain.

- **Codex:** `pip` needs network access. When Codex asks to allow it, tell the
  user it's for downloading the pinned packages and to approve.
- **Codex:** skills go to `AI-Workspace\.agents\skills` and
  `%USERPROFILE%\.agents\skills` (where current Codex looks) and to the older
  `%USERPROFILE%\.codex\skills`. The first time Codex opens AI-Workspace it
  may ask whether to trust the folder: the user says yes.
- **Claude Code:** the MCP servers and skills are registered for the
  AI-Workspace folder. Tell the user that from now on they open Claude Code
  with **AI-Workspace** as the folder. The first time, Claude Code may ask to
  approve the three workspace servers: approve.
- If the app doesn't see the new permissions or tools, ask the user to reopen
  it in AI-Workspace once (record this in the P1 checklist).

**Step 6. Contracts.** For each employer in the intake, **copy** (never move)
its contract files into `AI-Workspace\raw\documents\<employer>\`. Then run
`& "<Kit Python>" -m aitools.jobs import`. Tell the user how many documents
were found and how many need OCR.

**Step 7. The scheduled AI job.** Check whether the app has a command-line
runner (`codex --version` or `claude --version`). If it does, set
`"ai_job_enabled": true` in `AI-Tools\config\settings.json` and run
`setup.py step tasks`; then run `& "<Kit Python>" -m aitools.jobs ai` once
with the user watching, so they approve any "Allow?" prompts now. If it
doesn't, the job adds a line to NEEDS-YOU telling the user to type
"build my To Do" each morning. (Plan open question, P1.)

**Step 8. Hands-on steps.** Walk the user through, one at a time:
- **Email flow** (Outlook to `raw\email\inbox` and `sent`): website page 06.
  Older email: prompt 01's method.
- **Calendar**, if it is in work Microsoft 365: `guides\calendar-flow.md`.
  Try **Option A** first (publish an ICS link, about 3 minutes): put the link
  in `calendar.ics_urls` in `AI-Tools\config\settings.json`, run
  `-m aitools.jobs comms`, and check the calendar count. The link is a
  secret: never write it anywhere else. Use Option B (Power Automate) only
  if publishing is blocked.
- **Phone texts and calls:** `guides\phone-export.md` (prompt 02's method).
Anything not finished goes in `AI-Workspace\NEEDS-YOU.md` as a `- [ ]` line.

**Step 9. First wiki reading.** Use the add-document skill on the reading
queue, oldest first. Keep going until the queue is empty, the user wants to
stop, or a usage limit pauses you. The scheduled AI job (or the user's
"build my To Do" mornings) carries on from there.

**Step 10. Wrap-up.** Run `& "<Kit Python>" -m aitools.jobs health`, open
`AI-Workspace\Dashboard\index.html` (`Invoke-Item`), and copy
`CHEAT-SHEET.md` to `AI-Workspace\`. Tell the user: what was installed, what
runs when, what's on NEEDS-YOU, and the three phrases to remember: "build my
To Do", "fix my workspace", "save a handoff".

## 3. The intake form (send it as one message)

> I'll ask everything at once so I can then set up without interrupting you.
> Answer what you can; "skip" is fine for optional ones.
>
> 1. Your name (for the dashboard) and your local number.
> 2. Which AI apps do you have: Claude, ChatGPT, or both? Which one should run
>    the daily jobs?
> 3. Is OneDrive signed in on this PC? (I'll find your OneDrive folder and put
>    AI-Workspace in it.) If you already have an AI-Workspace folder, where?
> 4. Do you use Outlook with a work Microsoft 365 account, and can you open
>    Power Automate (make.powerautomate.com) with it?
> 5. Where does your calendar live: work Outlook, Google, or phone only? If
>    work Outlook: I'll show you how to publish a private calendar link
>    (3 minutes), which is the simplest way to bring it in.
> 6. Your phone: iPhone or Android? Is it a work phone, a personal phone, or
>    both on one phone (two SIMs)? List any personal numbers or contacts to
>    leave out (FG-7). On a two-SIM Android phone, should calls on the
>    personal line be kept (texts on it never are)?
> 7. Employers you represent, and where each one's contracts are now (folder,
>    email, paper).
> 8. Should I flag messages that mention discipline as leads for you to check?
>    (yes/no)
> 9. What time should your Daily To Do be ready? Is this PC usually on and
>    awake at that time, and overnight?
> 10. Optional features: reading scanned documents (OCR, about a 2 GB
>     download), transcribing recordings (about 1.5 GB), a local AI model
>     (Ollama). Which do you want now? You can add them later.

## 4. Fixing ("fix my workspace")

Use the fix-my-workspace skill. Order (FG-13): health report, explain, fix
only with the user's OK, recheck.

## 5. Updating ("Update my AI Workspace (version N, hash H)")

**Automatic (0.2.0).** The "AI Workspace - Update" task runs nightly
(03:00, or when the PC is next on). It asks GitHub for the newest kit release,
downloads the zip and its `.sha256`, checks the hash, and runs the new kit's
`setup.py update` (rollback included). The result is in
`AI-Tools\data\update.json`, on the health page and the dashboard. Settings:
`updates.mode` = `auto` (default), `notify` (only a NEEDS-YOU line), or `off`.
To check by hand: `& "<Kit Python>" -m aitools.update check`.

**By paste (prompt 06).** Use the update-my-workspace skill. Short version:
check the hash, extract to `AI-Tools\staging`, run `staging\app\setup.py
update` with the installed Python. It keeps the old version in
`AI-Tools\rollback` and restores it if the tests fail. AI-Workspace is never
touched.

## 6. Uninstalling

`setup.py uninstall` removes the scheduled tasks, app registrations and the
environment, and leaves AI-Workspace and `AI-Tools\data` alone
(`--remove-data` removes `data` too). Ask before running it.
