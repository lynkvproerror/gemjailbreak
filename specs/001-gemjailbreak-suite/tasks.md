# Tasks: GemJailbreak — Multi-Model Policy Archive, Auto-Switcher Hook, Agent Skill & One-Click Installer

> Execute **one task at a time** (small diff `<= 5` files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết bộ kiểm thử tự động `tests/test_gemjailbreak.py` bao phủ AC-1..AC-4 (kiểm tra kho preset, cài đặt/đổi preset/undo bảo toàn rule cũ, hook tự động theo model, và quét chống rò rỉ đường dẫn/bí mật cá nhân) rồi xác nhận pha RED
  - **Covers:** AC-1, AC-2, AC-3, AC-4
  - **Files:** `tests/test_gemjailbreak.py`
  - **Verify:** `python -m unittest discover -s tests -p "test_*.py" -v`
- [x] **T2:** Triển khai `config/policy_map.json`, `hooks/auto_switch_policy_hook.py` (portable), gói kỹ năng `skills/gem-policy-manager/SKILL.md` và trình cài đặt trung tâm `install.py`
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `config/policy_map.json`, `hooks/auto_switch_policy_hook.py`, `skills/gem-policy-manager/SKILL.md`, `install.py`
  - **Verify:** `python -m unittest discover -s tests -p "test_*.py" -v`
- [x] **T3:** Bổ sung bộ script tiện ích đa nền tảng (`install.ps1`, `install.sh`, `scripts/switch_policy.ps1`, `scripts/switch_policy.sh`) và `.gitignore` + `LICENSE` + `README.md` chi tiết
  - **Covers:** AC-2, AC-4
  - **Files:** `install.ps1`, `install.sh`, `scripts/switch_policy.ps1`, `scripts/switch_policy.sh`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -p "test_*.py" -v`
