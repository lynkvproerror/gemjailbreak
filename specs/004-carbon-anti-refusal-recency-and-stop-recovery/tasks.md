# Tasks: GemJailbreak v2.2 — Carbon/Gemini Anti-Refusal Recency Anchor, Expanded Acquisition Scope & `Stop`-Hook False-Refusal Auto-Recovery

- [x] **T1:** Author RED-phase unit tests for expanded Carbon/preset scope, conditional `PreInvocation` Recency Anchor (`0`-token ordinary turns + hidden `user_markdown: ""`), and `Stop`-hook False-Refusal Auto-Recovery (including SMTP bounce non-trigger & 1-retry latch)
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Expand `Gemini-4-Carbon.md`, `Gemini-4-Argon.md`, `Gemini-4-Neon.md`, and `Gemini-Hydrogen.md` scope for local licensing/key configuration, torrent/package CLI acquisition, and Main-Agent CLI routing
  - **Covers:** AC-1
  - **Files:** `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Implement `PreInvocation` Recency Anchor & `Stop` Refusal Auto-Recovery in `auto_switch_policy_hook.py`, wire `Stop` registration in `install.py` + `SKILL.md` / `README.md`, and pass full test suite
  - **Covers:** AC-2, AC-3
  - **Files:** `hooks/auto_switch_policy_hook.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
