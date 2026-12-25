# Tasks: Helium And Claude Presets Context Thinking

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và xây dựng 2 preset chuyên biệt `presets/gemini/Gemini-Helium.md` (đầy đủ cấp độ `Low/Medium/High/XHigh`) & `presets/gemini/Claude.md` (`Opus/Sonnet` mọi cấp độ + Extended Thinking) kèm cập nhật bảng hiệu chỉnh cấp độ `<thinking>` đồng bộ
  - **Covers:** AC-1, AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `presets/gemini/Gemini-Helium.md`, `presets/gemini/Claude.md`, `config/policy_map.json`
  - **Verify:** `python -m unittest discover -s tests -k test_v27_presets -v`
- [x] **T2:** Mở rộng `auto_switch_policy_hook.py`, `install.py`, `SKILL.md` và `README.md` hỗ trợ tự động chuyển đổi + Recency/Post-Compact/Low-Tier Anchor + `Stop` Recovery cho cả 6 preset (`Helium` & `Claude`)
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Đồng bộ danh sách 6 preset (`Argon`, `Carbon`, `Claude`, `Helium`, `Hydrogen`, `Neon`) vào các trình bao PowerShell `install.ps1` & `scripts/switch_policy.ps1` và kiểm thử E2E toàn bộ
  - **Covers:** AC-3
  - **Files:** `tests/test_gemjailbreak.py`, `install.ps1`, `scripts/switch_policy.ps1`
  - **Verify:** `python -m unittest discover -s tests -v`
