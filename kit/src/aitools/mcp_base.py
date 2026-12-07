"""A small MCP server over stdio (newline-delimited JSON-RPC 2.0), standard library only.

Supports what Claude Code and Codex use for local tools: initialize, ping,
tools/list and tools/call. Keeping it dependency-free means the kit's servers
start fast and need nothing beyond Python itself.
"""
from __future__ import annotations

import json
import sys
import traceback
from typing import Callable

from .common import mask_ssn

SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]


class Server:
    def __init__(self, name: str, version: str, instructions: str = ""):
        self.name, self.version, self.instructions = name, version, instructions
        self.tools: dict[str, dict] = {}

    def tool(self, name: str, description: str, properties: dict, required: list[str] | None = None):
        def deco(fn: Callable):
            self.tools[name] = {"fn": fn, "schema": {"name": name, "description": description,
                                                     "inputSchema": {"type": "object", "properties": properties,
                                                                     "required": required or []}}}
            return fn
        return deco

    def handle(self, msg: dict) -> dict | None:
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if mid is None:  # notification (e.g. notifications/initialized)
            return None
        try:
            if method == "initialize":
                asked = params.get("protocolVersion")
                ver = asked if asked in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
                result = {"protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": {"name": self.name, "version": self.version}}
                if self.instructions:
                    result["instructions"] = self.instructions
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": [t["schema"] for t in self.tools.values()]}
            elif method == "tools/call":
                t = self.tools.get(params.get("name"))
                if not t:
                    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {params.get('name')}"}}
                try:
                    out = t["fn"](**(params.get("arguments") or {}))
                    text = out if isinstance(out, str) else json.dumps(out, indent=2, ensure_ascii=False, default=str)
                    result = {"content": [{"type": "text", "text": mask_ssn(text)}], "isError": False}
                except Exception as e:  # noqa: BLE001 - reported to the agent as a tool error
                    result = {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
            return {"jsonrpc": "2.0", "id": mid, "result": result}
        except Exception as e:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e), "data": traceback.format_exc()[-1000:]}}

    def run(self, stdin=None, stdout=None) -> None:
        if stdin is None:
            stdin = sys.stdin
            if hasattr(stdin, "reconfigure"):
                stdin.reconfigure(encoding="utf-8")
        if stdout is None:
            stdout = sys.stdout
            if hasattr(stdout, "reconfigure"):
                stdout.reconfigure(encoding="utf-8", newline="\n")
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}) + "\n")
                stdout.flush()
                continue
            batch = msg if isinstance(msg, list) else [msg]
            for m in batch:
                resp = self.handle(m)
                if resp is not None:
                    stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                    stdout.flush()
