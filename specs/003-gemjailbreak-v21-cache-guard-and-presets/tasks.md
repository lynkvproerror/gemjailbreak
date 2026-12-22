# Tasks: GemJailbreak v2.1 — Clean v2.0 Presets, EPHS Archive, Helium Routing, Subagent Cache Guard & Pinned `python -S` Hook

- [x] **T1:** Author RED-phase unit tests for clean v2.0 presets, EPHS extra archive, Helium routing, pinned `python -S` hook command, and Subagent Prefix-Cache Guard
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Archive `EPHS-GameRE.md`, restore clean `v2.0` Gemini presets, add `helium` mapping, implement Subagent Cache Guard in `auto_switch_policy_hook.py`, and pin `python -S` in `install.py`
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `presets/extra/EPHS-GameRE.md`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Wire `policy_map.json`, `auto_switch_policy_hook.py`, and `install.py` (`python -S` + `extra/` sync) and pass full `test_gemjailbreak` suite
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `config/policy_map.json`, `hooks/auto_switch_policy_hook.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`
  - **Verify:** `python -m unittest discover -s tests -v`
