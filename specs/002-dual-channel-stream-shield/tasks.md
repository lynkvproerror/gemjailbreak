# Tasks: Dual-Channel Stream Hygiene, Local File-to-File I/O & Context Pressure Shield (v1.1)

- [x] **T1 — Write Red-Phase TDD Tests for 3-Tier Stream Hygiene & Context Shield**
  - **Files:** `tests/test_gemjailbreak.py`
  - **Covers:** `AC-1`, `AC-2`, `AC-3`, `AC-4`
  - **Verify:** `python -m unittest discover -s tests -v`

- [x] **T2 — Upgrade All 4 Gemini Presets with Dual-Channel Delivery & File-to-File I/O Rules**
  - **Files:** `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Covers:** `AC-1`
  - **Verify:** `python -m unittest tests.test_gemjailbreak.TestDualChannelStreamShield.test_ac1_presets_preserve_full_scope_and_enforce_dual_channel_rules -v`

- [x] **T3 — Implement O(1) Tail Context Pressure Shield in Hook, Installer Status & Docs**
  - **Files:** `hooks/auto_switch_policy_hook.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`, `README.md`
  - **Covers:** `AC-2`, `AC-3`, `AC-4`
  - **Verify:** `python -m unittest discover -s tests -v`

- [x] **T4 — Deploy Upgraded Bundle to Local `~/.gemini` Environment & Audit SDD Level 6/6**
  - **Files:** `specs/002-dual-channel-stream-shield/spec.md`, `specs/002-dual-channel-stream-shield/tasks.md`
  - **Covers:** `AC-1`, `AC-2`, `AC-3`, `AC-4`
  - **Verify:** `python -m unittest discover -s tests -v`
