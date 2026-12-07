# codex-prompts MCP server

## Purpose

`codex-prompts` lets Claude Code hand a question to Codex (OpenAI's coding
agent) without Chay copying text between apps. Claude can get a second
opinion on a contract reading, a draft or a plan, or leave a message for Codex
in an ongoing Codex chat. It is part of Chay's multi-agent setup, which the
kit plan leaves out of v1.

## Tools

| Tool | What Claude gets back |
|---|---|
| `ask_codex(prompt)` | Codex's answer, inline. Each call is a fresh, ephemeral `codex exec` run in `<workspace>` with the **read-only sandbox**, so Codex can read files but not change them. Times out after five minutes. Include every bit of context Codex needs in the prompt. |
| `send_to_codex_chat(prompt)` | A receipt only. The prompt is queued into one designated existing Codex chat, labelled `[Message from another agent via codex-prompts]`, and Codex is asked to resume that chat. The reply is read in the Codex app. |

Use `ask_codex` when Claude needs the answer in the same step. Use
`send_to_codex_chat` only to post into the designated chat on purpose. If
the receipt says the chat could not be resumed, the prompt is still queued;
resuming the chat processes it.

## Setup on Chay's laptop

- The server is a Python module in Agent-Toolbox (`toolbox.codex_mcp`),
  started by `codex-prompts-mcp.cmd`, which runs the toolbox's
  `.venv\Scripts\python.exe -m toolbox.codex_mcp`.
- It is registered as a **user-level stdio server in Claude Code**. A new
  Claude Code session is needed after a change.
- It uses the standalone Codex CLI (`npm install -g @openai/codex`, since
  2026-12-03) and starts the CLI's native `codex.exe` directly, so prompts
  never pass through `cmd.exe` quoting. It shares the Codex desktop app's
  sign-in (`codex login status`). Update with
  `npm install -g @openai/codex@latest`, then reconnect.
- The destination chat comes from `CODEX_PROMPT_THREAD` (a chat UUID) in the
  MCP client's environment for this server. Change it and reconnect to
  redirect messages.
- Limits: prompts must be non-empty; a queued message must fit the Windows
  command-line limit (about 32,000 characters), otherwise use `ask_codex`.

## Fit with a Business Agent's work

Useful when one agent's reading of a clause or a draft letter should be
checked by another before Chay relies on it. Codex's answer is still a lead,
and it counts against Chay's Codex usage limits. (How often Chay uses it day
to day is not recorded; that is a guess to confirm.)

Example Claude Code MCP entry (illustrative; Chay's real entry was not read):

```json
{"mcpServers": {"codex-prompts": {"type": "stdio",
  "command": "<workspace>\\Agent-Toolbox\\codex-prompts-mcp.cmd",
  "env": {"CODEX_PROMPT_THREAD": "<chat-uuid>"}}}}
```
