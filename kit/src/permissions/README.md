# Scoped permission files (plan section 3, rule 7)

These files let the AI app run the kit's own commands without asking each
time. They allow nothing else: installs, `winget`, and anything outside
`AI-Tools` still ask.

| App | File in the kit | Where `setup.py` writes it |
|---|---|---|
| Claude Code | `claude/settings.json` | `AI-Workspace\.claude\settings.json` and `AI-Tools\app\.claude\settings.json` |
| Codex | `codex/ba-ai-kit.rules.txt` | `%USERPROFILE%\.codex\rules\ba-ai-kit.rules` |

`setup.py` fills in the real paths (`{{VENV_PY}}`, `{{APP}}`). The Claude file
also denies Defender and execution-policy changes, as a second guard on rule 4.

**Open questions for the P1 spike:** the exact rule syntax each app version
accepts on Windows; whether each app picks the file up mid-session or the user
must reopen the app once in `AI-Workspace`; and the real number of "Allow?"
prompts during setup. Record the answers in the P1 checklist.
