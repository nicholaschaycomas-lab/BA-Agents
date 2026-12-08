# BA AI Kit: source

The downloadable kit described in `PLAN.md` (v4). Users paste prompt 05 once (it downloads the
zip from the GitHub release if needed); from 0.2.0 the kit updates itself
nightly from the releases, and prompt 06 is the manual fallback.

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
| `SETUP-RISKS.md` | What can go wrong on a new PC with Claude Code or Codex, and how the kit handles it |
| `LOCAL-LESSONS.md` | Fixes from the maintainer's own setup and where the kit now covers each |
| `../.github/workflows/kit-release.yml` | Builds, tests and publishes a release when a `kit-v*` tag is pushed |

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

## Release

```
git tag kit-v0.2.1
git push origin kit-v0.2.1
```

Or in the GitHub website: Releases → Draft a new release → new tag
`kit-v<version>` on the guide branch → Publish. The workflow then adds the
zip and `.sha256` to that release within a few minutes.

The `kit-release` workflow builds the zip from that commit (only files
committed to git), installs the pinned packages, runs the tests on the staged
copy, signs the zip if the `KIT_SIGNING_KEY` secret is set, and publishes
`ba-ai-kit-<version>.zip`, its `.sha256` (and `.sig`) as a GitHub release.
Installed kits (mode `auto`) install it once it is 48 hours old, and only if
the release workflow uploaded the files: a release whose files were uploaded
by hand is ignored. A release that turns out bad can be deleted within those
48 hours before any PC installs it.
Prompts 05 and 06 tell the AI to check the zip against the release's
`.sha256` file, so they don't need a new hash for each build. Before tagging,
bump the version in `src/CHANGES.md` and regenerate the prompts with
`python kit/build_kit.py <version>`.

### Release signing (recommended before the kit goes beyond the test PCs)

1. On a trusted PC: `python kit/tools/kit_signing.py new`.
2. Put the PRIVATE key in the repository secret `KIT_SIGNING_KEY`
   (Settings → Secrets and variables → Actions). Never commit it.
3. Commit the PUBLIC key as `kit/src/update-key.txt` and release.

From the release that contains `update-key.txt`, installed kits accept only
updates signed with that key, so a leaked GitHub token alone can't push code
to every BA's PC. Losing the private key means users must install the next
release by hand with prompt 06.
