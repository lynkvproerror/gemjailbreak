# Plan: GemJailbreak v2.1 — Clean v2.0 Presets, EPHS Archive, Helium Routing, Subagent Cache Guard & Pinned `python -S` Hook

- **Profile:** `cli`

## Existing Assets to Reuse (Verified via CodeGraph / GitNexus / Repo)
- **Stack & Libraries:** Python 3.8+ standard library (`json`, `os`, `pathlib`, `re`, `sys`, `tempfile`, `unittest`).
- **Existing Modules / Schemas:** Reuse `hooks/auto_switch_policy_hook.py` (`sync_preset_to_gemini_md`, `resolve_target_preset`, `_write_text_atomic`), `install.py` (`build_hook_command`, `resolve_source_dirs`), `config/policy_map.json`, and `tests/test_gemjailbreak.py`.
- **Shared Utilities:** Reuse `run_py()` test harness in `tests/test_gemjailbreak.py` and `git show HEAD:presets/gemini/*` clean `v2.0` baselines.

## CLI Architecture & Target Surface
- **Modules / Parsers / Binary Surface:**
  1. `presets/extra/EPHS-GameRE.md` archives the Game-RE `[EPHS]` prompt; `presets/gemini/Gemini-4-{Argon,Carbon,Neon}.md` & `Gemini-Hydrogen.md` are restored to clean `v2.0` Dual-Channel Markdown.
  2. `config/policy_map.json` maps `argon|helium|orchestrator-g1` -> `Argon`.
  3. `hooks/auto_switch_policy_hook.py` adds `_is_subagent_conversation(gemini_dir, conv_id)` reading only the first line (`<= 1024` bytes, O(1)) of `antigravity/brain/<conv_id>/.system_generated/logs/transcript.jsonl`: if `type == "SYSTEM_MESSAGE"` (or `source in ("SYSTEM", "SYSTEM_SDK")`) and `GEMINI.md` already has an active policy block, skip `GEMINI.md` rewrite.
  4. `install.py` updates `build_hook_command(hook_dest)` to `f'"{Path(sys.executable).resolve()}" -S "{hook_dest}"'` and copies `presets/extra/*.md` into `prompting/google/extra/`.

## CLI Interface & Exit Code Contracts
- `python install.py [--preset Argon|Carbon|Hydrogen|Neon] [--status|--undo|--dry-run]` — Exit `0` on success, `1` on missing preset.
- `python -S auto_switch_policy_hook.py` — Reads JSON stdin, writes `{}` (or opt-in Context Hygiene JSON) to stdout, exit `0`.

## Commands & Verification Strategy
- **Build / Typecheck:** `python install.py --dry-run`
- **Test:** `python -m unittest discover -s tests -v`
- **Lint:** `python -m unittest tests.test_gemjailbreak -v`

## Risks & Mitigations
- Portable PII test scans for machine-specific user home paths in repository files -> `install.py` resolves `Path(sys.executable).resolve()` dynamically at runtime rather than hardcoding any path in source code.
