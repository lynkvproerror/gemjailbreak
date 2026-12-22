# Implementation Plan: `006-re-patcher-mcp-server-and-v8-pipeline`

## 1. Architecture & Reuse

- **Zero-Dependency MCP Server (`skills/binary-patcher-and-keygen/scripts/re_patcher_mcp_server.py`):**
  - Pure Python stdlib JSON-RPC 2.0 MCP server (`protocolVersion: "2024-11-05"`, auto-detecting NDJSON vs `Content-Length` stdio framing) that dispatches 5 tools directly to the sibling CLI scripts via `sys.executable`:
    1. `re_universal_unpack` -> `universal_unpack_pipeline.py`
    2. `re_decompile_v8_jsc` -> `reconstruct_v8_jsc.py` + `v8_jsc_to_js_decompiler.py`
    3. `re_patch_binary` -> `binary_aob_patcher.py`
    4. `re_generate_dll_proxy` -> `dll_proxy_generator.py`
    5. `re_solve_z3_keygen` -> `keygen_z3_template.py`
- **Pipeline Chaining (`universal_unpack_pipeline.py`):**
  - Update `fmt == "jsc"` branch to invoke `v8_jsc_to_js_decompiler.decompile_jsc_bundle_to_js_tree()` right after `reconstruct_v8_jsc.reconstruct_jsc()`, returning both `disassembly` and `lifted_js` metadata in `unpack_manifest.json`.
- **Installer Integration (`install.py`, `SKILL.md`, `README.md`):**
  - Add `update_antigravity_mcp_configs(gemini_dir, mcp_script_dest, remove, dry_run)` in `install.py` updating `config/mcp_config.json` and `antigravity/mcp_config.json` (plus `--no-mcp` CLI flag and `--status` reporting).
  - Document the 5 MCP tool calls and `v8_jsc_to_js_decompiler.py` in `SKILL.md` and `README.md`.
