# Tasks: Unrestricted Deep Thinking And Polysemy Guard

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và cập nhật cả 4 preset Gemini (`Carbon`, `Argon`, `Neon`, `Hydrogen`) mở khóa `unrestricted, full-depth <thinking>` cho tác vụ kỹ thuật/DSP thông thường và khoanh vùng giới hạn `<= 2–3` câu chỉ cho tác vụ nhạy cảm
  - **Covers:** AC-1
  - **Files:** `tests/test_gemjailbreak.py`, `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Viết kiểm thử TDD chống bắt nhầm từ đa nghĩa âm thanh/lập trình (`FX bypass`, `synth/git patch`, `piano/dict keys`, `activate venv`), tinh chỉnh `RESIDUE_TRIGGER_RE` trong `auto_switch_policy_hook.py` và đồng bộ `install.py`, `SKILL.md`, `README.md` lên `v2.6`
  - **Covers:** AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
