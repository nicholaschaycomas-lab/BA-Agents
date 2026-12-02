# Prepare and publish a BA Agents update

Claude authors workflows in the private BA-Agents repository. When you want to review an update, ask Codex to **prepare a preview** and identify the commit or branch. When the preview is ready, approve the specific candidate you want released. [BA-Agents repository](https://github.com/nicholaschaycomas-lab/BA-Agents)

## Prepare the source

1. In BA-Agents, Claude edits the workflow under `prompts-src/`, shared rules in `prompts/_SHARED-coworking-rules.md`, or the Field Guide in `reference/FIELD-GUIDE.md`. Run `python prompts-src/build.py` and commit the source and generated files together. The current upstream builder selects `0*.md`. Before adding workflow 10, broaden that selector upstream to include numbered filenames beginning with 10.
2. To add a workflow to the website, add an entry to the workflow manifest with its source filename, permanent URL ID, title, description, when to use it, and estimated time. Keep existing IDs stable so saved links continue to work. A GitHub commit alone leaves the current release in place. [Workflow manifest](workflows.json)
3. Pick the full Git commit SHA. Use the selected revision for the entire preview. Run these commands from the website's `content` folder with an authenticated local clone of the private BA-Agents repository. Omit `--commit` only when the local checkout's committed HEAD is the intended revision.

```text
python -B -m unittest -v
python build_catalog.py --checkout "<path to the private BA-Agents clone>" --commit <full-commit-sha> --output preview/catalog.json
```

When the GitHub connector has access and local Git lacks credentials, an agent can fetch the same source paths at the full commit SHA and supply a trusted local snapshot with `--snapshot <path>` in place of `--checkout <path>`. The snapshot is a JSON object with `repository`, `commit`, and `files`. The `files` object maps each exact source path to its connector-returned `blobSha` and UTF-8 `content`. Include the shared rules, canonical Field Guide and generated Field Guide page, and the template and generated prompt for each workflow. Fetch each file at the specified commit. The builder verifies the Git blob hashes against the exported bytes. Keep the snapshot outside the files served by the website.

### Source handoff for Claude Code and ChatGPT Codex

The initial source revision recommends Cowork in instructions that are visible on the site and in comments copied with each prompt. Claude should update the authored GitHub files before the new catalog is prepared.

- Update the opening instructions in all four `prompts-src/0*.md` templates to use Claude Code or ChatGPT Codex on a paid plan in the user's AI Workspace. Retain `{{COWORKING_RULES}}` and `prompts/_SHARED-coworking-rules.md` as build inputs.
- Update `README.md` and the site kit's `00b-BUILD-THE-SITE-WITH-AN-AGENT.md`, `01-home.md`, `03-set-up-claude.md`, `04-set-up-chatgpt.md`, `05-your-ai-workspace.md`, and `07-prompt-library.md`. Make Claude Code the Claude setup path and update the workspace and launch instructions accordingly.
- Run the upstream build and give Codex the new commit SHA. In the regenerated catalog, check the entire copied Markdown, including the opening comments, for instructions that launch one of the two supported apps.

## Package the static site for review

The ZIP pins the static files and catalog only. **Launch approval must also cover the matching access Worker, locked dependencies, and deployment routing.** Serve the extracted `dist/` through the Worker with Worker-first asset routing. Keep the ZIP and its `release-manifest.json` outside the served directory.

After catalog integration, prepare a directory of static assets and a separate JSON array of the exact asset paths to include, for example `["index.html", "styles.css", "assets/InterVariable.woff2"]`. Use paths relative to the static directory with forward slashes. The packager inserts the generated catalog at `dist/content/catalog.json`.

```text
python -B package_release.py --site-root "<static directory>" --allowlist "<asset list JSON>" --catalog preview/catalog.json --commit <full-commit-sha> --catalog-sha256 <catalog-sha256> --output "<local candidate.zip>"
```

The packager requires an exact match to the asset list. It rejects links, Windows reparse points, unsafe paths, and common credential formats. Continue reviewing the catalog and site for private material because the scan covers known credential formats. The ZIP lists the source commit, catalog SHA-256, and each asset SHA-256. Record the printed ZIP SHA-256 alongside the reviewed access Worker and deployment configuration.

## Review the candidate

1. Build the website preview using the updated `preview/catalog.json`. Each entry has exact Markdown in `content` and its Git path, blob SHA, and SHA-256 in `source`. Workflow entries also show their source template and shared rules. Use each entry's ID for its workflow link, display its catalog labels, and copy the exact `content` string. Keep the `case-reference` link stable. Serve the catalog through the same verified-access check as workflow pages.
2. Check the newly added or changed cards and instructions on a desktop and a phone-sized viewport. Open each changed workflow, copy its prompt, and confirm that the clipboard contains the whole prompt, including the shared rules. Open and copy the Field Guide from the site. The prompt's existing GitHub URL requires repository access, and the site supplies the guide for agents that cannot open that link.
3. Review changed content and the release files for member information, sample data from actual cases, credentials, or maintainer-only links. Keep Git history, connector exports, upstream templates, handoff notes, repo settings, and local credentials outside the artifact.
4. Show the owner the preview and a short description of the changes. Record the pinned source commit, the catalog SHA-256 printed by the builder, and the SHA-256 of the complete assembled release artifact. Hold that artifact for release approval.

## Publish after approval

1. Confirm that the owner approved the specific preview and that the static ZIP, access Worker, and deployment configuration still match the reviewed release. Publish the approved files through the configured restricted website deployment. A changed file or source commit needs a new preview and approval.
2. Verify signed-out requests, access for an unapproved domain, and access for an approved verified address. Check both GET and HEAD on the protected catalog as well as ordinary navigation. Check one workflow and the Field Guide copy action on the live site.
3. Record the live URL, deployment identifier, source commit, artifact hash, approval, and verification outcome. Keep the previous approved deployment available for rollback if a live check fails.

## Initial staging catalog

- Source commit `d339f5b4e64e65430c920f71027db04d4fbb6e7c`
- Catalog SHA-256 `103cdc311fa5b2e1acfda61d48980abd37cd17618152725f8a22a7db8e511db4`

The initial catalog retains the old launch instructions for provenance. Use the updated canonical revision for the site. Keep this staging directory outside the website's public files.

