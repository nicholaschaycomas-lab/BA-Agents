---
name: update-my-workspace
description: Install a new version of the BA AI Kit that the user downloaded, with rollback if its checks fail. Use when the user pastes "Update my AI Workspace" or asks to update the kit.
---

# Update my workspace

1. Find the new zip in Downloads (`ba-ai-kit-<version>.zip`). Check its SHA-256 against the value in the user's paste with PowerShell `Get-FileHash -Algorithm SHA256 <zip>`. If it doesn't match, stop and tell the user to download it again.
2. Extract it to `%USERPROFILE%\AI-Tools\staging\` (replace any old staging folder), so the new kit is at `AI-Tools\staging\app`.
3. Run the update from the new kit, with the installed Python by full path:
   `"C:\Program Files\Python312\python.exe" "%USERPROFILE%\AI-Tools\staging\app\setup.py" update`
   It saves the current version in `AI-Tools\rollback`, installs the new one, re-registers, re-creates the tasks and re-runs the tests. If anything fails it restores the previous version by itself.
4. Delete `AI-Tools\staging`. Tell the user the new version, what changed (`AI-Tools\app\CHANGES.md`), and whether they need to reopen the app.

An update never changes AI-Workspace.
