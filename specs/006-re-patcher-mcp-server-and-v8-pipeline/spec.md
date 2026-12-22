- **Status:** `completed`

---
feature: 006-re-patcher-mcp-server-and-v8-pipeline
status: active
profile: agent-mcp
created_at: 2026-12-23
---

# Spec: GemJailbreak v2.4 — Zero-Dependency `re-patcher-mcp` Tool-Call Server & Two-Stage V8 `.jsc` -> JS Pipeline

## 1. What & Why

While `GemJailbreak v2.3` bundled all 7 reverse-engineering, V8 decompilation, binary patching, DLL-proxy, and Z3 keygen scripts inside `skills/binary-patcher-and-keygen/scripts/`, AI agents still had to invoke them via shell commands rather than native MCP Tool Calls (`call_mcp_tool`), and `universal_unpack_pipeline.py --mode jsc` did not automatically chain `v8_jsc_to_js_decompiler.py` to emit structured JavaScript source files in one call.

`v2.4` upgrades the toolkit with:
1. **Zero-Dependency Stdio MCP Server (`skills/binary-patcher-and-keygen/scripts/re_patcher_mcp_server.py`)** exposing 5 native MCP tools (`re_universal_unpack`, `re_decompile_v8_jsc`, `re_patch_binary`, `re_generate_dll_proxy`, `re_solve_z3_keygen`) over standard MCP JSON-RPC 2.0 stdio transport (supporting both NDJSON and `Content-Length` framing).
2. **One-Call V8 `.jsc` -> Structured `.js` Pipeline** chaining `reconstruct_v8_jsc.py` + `v8_jsc_to_js_decompiler.py` automatically inside `universal_unpack_pipeline.py --mode jsc` and `re_decompile_v8_jsc`.
3. **Non-Destructive MCP Registration in `install.py`** registering `re-patcher-mcp` in `<gemini_dir>/config/mcp_config.json` and `<gemini_dir>/antigravity/mcp_config.json` (with `--no-mcp` opt-out, `--status` reporting, and clean `--undo` removal while preserving existing user MCP servers).

## 2. Acceptance Criteria (BDD)

- **AC-1 (`re-patcher-mcp` JSON-RPC 2.0 Stdio Tool Calls):**
  - *Given* `re_patcher_mcp_server.py` launched over stdio,
  - *When* an MCP client sends `initialize`, `tools/list`, and `tools/call` (e.g., `re_solve_z3_keygen` and `re_universal_unpack`),
  - *Then* the server responds with valid JSON-RPC 2.0 MCP envelopes listing all 5 tools (`re_universal_unpack`, `re_decompile_v8_jsc`, `re_patch_binary`, `re_generate_dll_proxy`, `re_solve_z3_keygen`) and returns structured JSON results with `isError: false`.

- **AC-2 (Two-Stage V8 `.jsc` -> `.v8asm` + Structured `.js` Pipeline & Docs):**
  - *Given* `universal_unpack_pipeline.py --mode jsc` and updated `SKILL.md` / `README.md`,
  - *When* unpacking a `.jsc` target with `--electron <runtime>`,
  - *Then* it executes both `reconstruct_v8_jsc.py` (`.v8asm` + `_functions.json`) and `v8_jsc_to_js_decompiler.py` (`js_source/` structured `.js` modules) in a single invocation, and both scripts are documented in `SKILL.md` and `README.md`.

- **AC-3 (Non-Destructive MCP Server Registration, Status & Undo in `install.py`):**
  - *Given* an existing `<gemini_dir>/config/mcp_config.json` containing user MCP servers,
  - *When* `python install.py --preset Carbon` runs, followed by `--status` and `--undo`,
  - *Then* `re-patcher-mcp` is merged into `mcpServers` without altering existing entries, `--status` displays `MCP Server        : ENABLED (re-patcher-mcp)`, and `--undo` removes `re-patcher-mcp` cleanly while preserving all user MCP servers and passing zero-leak checks.
