---
name: update-my-workspace
description: Install a new version of the BA AI Kit, by hand or by checking on the automatic update, with rollback if its checks fail. Use when the user pastes "Update my AI Workspace", asks to update the kit, or the dashboard says an update is waiting.
---

# Update my workspace

From 0.2.0 the kit updates itself: the "AI Workspace - Update" task checks the
official releases each night, checks the download's SHA-256 (and its
signature, once the kit has a release key), that the release workflow
uploaded it and that it is at least 48 hours old, installs it with rollback,
and records the result in `AI-Tools\data\update.json`. Settings
`updates.mode` (`-m aitools.settings get updates.mode`) is `auto` (default),
`notify` (only tell the user) or `off`. After an update the user reopens
their AI app.

## Check or update now

Run the kit's Python with `-m aitools.update check` (it only checks) or
`-m aitools.jobs update` (it installs if a newer kit is out). Then read
`AI-Tools\data\update.json` and tell the user the result.

## Update by hand (0.1.0, no internet on the job, or the user asks)

1. Find the zip in Downloads (`ba-ai-kit-<version>.zip`). If it isn't there,
   download it from `https://github.com/nicholaschaycomas-lab/BA-Agents/releases/download/kit-v<version>/ba-ai-kit-<version>.zip`.
   Always download the `.sha256` file from the same address (add `.sha256`)
   and compare its first word with PowerShell
   `(Get-FileHash -Algorithm SHA256 <zip>).Hash.ToLower()`.
   If it doesn't match, stop and tell the user to download it again.
2. Extract it to `%USERPROFILE%\AI-Tools\staging\` (replace any old staging
   folder), so the new kit is at `AI-Tools\staging\app`.
3. Change directory to `%USERPROFILE%\AI-Tools` (not inside `app`, which
   Windows would lock), then run the update from the new kit with the
   installed Python by full path (KIT-AGENTS.md step 4 lists where it is):
   `<python> "%USERPROFILE%\AI-Tools\staging\app\setup.py" update`
   It saves the current version in `AI-Tools\rollback`, installs the new one,
   re-registers, re-creates the tasks and re-runs the tests. If anything
   fails it restores the previous version by itself.
4. Delete `AI-Tools\staging`. Tell the user the new version, what changed
   (`AI-Tools\app\CHANGES.md`), and whether they need to reopen the app.

An update never changes AI-Workspace.
