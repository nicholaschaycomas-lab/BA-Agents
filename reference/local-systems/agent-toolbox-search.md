# Agent-Toolbox and contract search

## Purpose

Agent-Toolbox is a set of local tools that every AI agent on the laptop can
call (Claude, Codex, Antigravity, and scheduled tasks). It does the mechanical
work (reading scans, transcribing recordings, searching, first-pass labelling)
so that the paid agents spend their tokens on judgment.

For a Business Agent this means an agent can find the article on layoff and
recall, or every page that mentions a side letter, without opening every PDF
or reading page images. That keeps grievance research and bargaining prep
fast and cheap, and leaves the agent's limits for drafting and analysis.

## What it offers

**As an MCP server** (`agent-toolbox`, stdio), registered for Claude, Codex
and Antigravity:

| Tool | Use |
|---|---|
| `search(query, project, k)` | Hybrid search (meaning plus keywords) inside one project or all of them |
| `convert_document(path)` | PDF, DOCX, PPTX or a scan to Markdown with tables and `<!-- page N -->` markers (Docling) |
| `transcribe_audio(path)` / `find_audio(root)` | Recordings to timestamped text (faster-whisper, English only); find recordings with no transcript yet |
| `index_project(project)` | Re-index a project after its files change |
| `triage_doctype(path)` / `triage_todo(...)` | First guess at document type, parties, dates and signatures; possible action items with quotes. Output is labelled `lead`. |
| `ask_ollama(...)` / `ollama_models()` | Hand a low-reasoning job to a local model (Ollama, default `qwen3:4b`) |
| `ask_antigravity(prompt)` | Hand a prompt to Antigravity |

**As a command line** (`tb`), for shells and scheduled tasks:
`tb search`, `tb index`, `tb convert`, `tb transcribe`, `tb find-audio`,
`tb triage doctype|todo`, `tb doctor`. Put `--json` before the command for
output an agent can parse.

## Contract search

Contract search is the toolbox's `search` tool pointed at the Teamsters wiki,
tuned so that contract pages are easy to find:

- **Hybrid ranking.** Each chunk is embedded (`BAAI/bge-base-en-v1.5`) and
  keyword-indexed in SQLite. A query matches by meaning and by exact words.
- **Chunks follow the contract.** A chunk never crosses a page marker, and an
  `ARTICLE n` heading starts a new chunk, so a hit points to one article on one
  page.
- **Document names on every chunk.** A project can map files to document names
  (`titles` in `<project>\.toolbox\index.json`, read from the wiki's source
  manifest and article index). The name is added in front of each chunk when
  it is indexed, so "Article 33 Term of Agreement" is found by the employer's
  name even though that page never repeats it.
- **Operative agreements rank first.** `boost` multiplies scores at search
  time. The wiki uses x1.5 for operative agreements and x1.3 for side
  agreements, so a superseded contract does not outrank the current one.
- Each project's index lives inside that project
  (`<project>\.toolbox\index.sqlite`). The toolbox folder holds code and logs,
  never content.

Example settings file:

```json
{"include": ["wiki/**/*.md"], "exclude": ["wiki/leads/**"], "max_file_mb": 2,
 "titles": [{"file": "catalog/manifest.json", "id_field": "id", "title_field": "relative_path",
             "paths": ["raw/text/{id}.md"]}],
 "boost": [{"file": "data/article-index.json", "id_field": "source_id",
            "where": {"standing": "operative"}, "paths": ["raw/text/{id}.md"], "factor": 1.5}]}
```

Without a settings file a project's index covers every `.md` and `.txt` file
up to 2 MB.

A companion read-only server, **wiki-research**, answers narrower contract
questions from files the wiki already keeps: `contract_brief(employer)`,
`find_article(employer, words)`, `source_pages(id, pages)`,
`time_limit(...)` with `count_days(...)` for grievance deadlines, and
`check_citations(path)` to check every quote in a draft against its source
page. It is the original of the kit's `wiki-lookup` MCP. (Whether Chay counts
wiki-research as part of "contract search" is a guess.)

## Setup on Chay's laptop

- Python 3.12 (installed with winget, not the Python bundled with Codex). The
  virtual environment is managed by `uv` from `pyproject.toml`; rebuild with
  `uv sync`.
- PyTorch with CUDA on a 6 GB laptop GPU, for Whisper and embeddings.
- Ollama runs on demand. Models unload after 5 minutes idle, and the toolbox
  starts Ollama when needed.
- Each agent's MCP config points at `<workspace>\Agent-Toolbox\toolbox-mcp.cmd`.
- Code and scheduled tasks call `.venv\Scripts\python.exe -m toolbox.cli`
  directly, not `tb.cmd`, because `cmd.exe` breaks paths containing `&` or `'`
  (common in folder names like "Grievances & Agreements, LOA's").
- Scheduled task **Agent-Toolbox Index Refresh** runs `index-all.ps1` nightly
  at 2:00 AM: every project folder in `<workspace>` is re-indexed one at a
  time (only changed files are re-read), on AC power only, with a 4-hour
  limit, catching up after sleep. It exits 1 if any project fails.
- Overrides: `TOOLBOX_EMBED_MODEL`, `TOOLBOX_WHISPER_MODEL`, `TOOLBOX_LLM`,
  `TOOLBOX_AGENT` (names the caller in `logs\runs.jsonl`, which records sizes
  and times, never content).

## Lessons worth keeping for the kit

- A nightly task once reported success while every index run failed, because
  the executable it called had gone missing. The script now checks for the
  interpreter first and exits non-zero on any failure (see Field Guide on
  silent failures).
- Changing the embedding model or the chunk format means rebuilding indexes
  (`tb index <project> --rebuild`).
