# BA AI Kit: source

The downloadable kit described in `PLAN.md` (v4). Users get one zip and paste
prompt 05 once; updates are the zip plus prompt 06.

| Path | What |
|---|---|
| `PLAN.md` | The plan (v4, 2026-12-02) |
| `src/` | Everything that becomes `AI-Tools\app\` on the user's PC |
| `src/aitools/` | The tools: importer, convert, search, comms, key dates, articles, health, dashboard, To Do, MCP servers, scheduled jobs |
| `src/setup.py` | install, update (with rollback), repair, test, uninstall |
| `src/KIT-AGENTS.md` | The agent's setup and run instructions |
| `src/tests/`, `src/fixtures/` | Tests on a synthetic local (no real member data) |
| `skills-src/` | The nine skills; the build copies each for Claude Code and Codex |
| `prompt-templates/` | Prompts 05 and 06; the build fills in the version and hash |
| `field-guide-additions.md` | Kit entries appended to the Field Guide copy in the zip |
| `build_kit.py` | Builds `dist/ba-ai-kit-<version>.zip` and its SHA-256 |
| `P1-CHECKLIST.md` | What the spike on the second laptop must confirm |

## Build

```
python kit/build_kit.py 0.1.0
```

This writes `kit/dist/ba-ai-kit-0.1.0.zip` and its `.sha256`, unpacks a copy to
`kit/dist/stage/app` for testing, and regenerates prompts 05 and 06 (through
`prompts-src/build.py`). The same commit always gives the same hash.
`kit.json` records the source commit, so build the release **after**
committing. A build from uncommitted files is marked `+uncommitted`.

## Test

```
python kit/dist/stage/app/setup.py test
```

This runs the tests in a throwaway folder. A full dry install into a scratch
folder (no scheduled tasks, throwaway home folder for the app registrations):

```
set AITOOLS_HOME=<scratch>\home
python <scratch>\AI-Tools\app\setup.py install --intake <scratch>\intake.json --no-tasks
```

`dist/` is not committed; the zip is rebuilt from the commit.
