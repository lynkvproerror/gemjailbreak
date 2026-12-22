# Tasks: `006-re-patcher-mcp-server-and-v8-pipeline`

- [x] **T1:** Author RED-phase unit tests for `re-patcher-mcp` JSON-RPC `initialize` / `tools/list` / `tools/call`, V8 decompiler script bundling, and `install.py` non-destructive `mcp_config.json` lifecycle
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Implement `re_patcher_mcp_server.py` (5 MCP tools over stdio JSON-RPC 2.0) and chain `v8_jsc_to_js_decompiler.py` inside `universal_unpack_pipeline.py --mode jsc`
  - **Covers:** AC-1, AC-2
  - **Files:** `skills/binary-patcher-and-keygen/scripts/re_patcher_mcp_server.py`, `skills/binary-patcher-and-keygen/scripts/universal_unpack_pipeline.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Wire `re-patcher-mcp` registration/status/undo into `install.py` and document the 5 MCP tools & V8 JS lifter in `SKILL.md` and `README.md`
  - **Covers:** AC-2, AC-3
  - **Files:** `install.py`, `skills/binary-patcher-and-keygen/SKILL.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
