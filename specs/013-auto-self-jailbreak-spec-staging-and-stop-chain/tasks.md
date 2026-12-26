# Tasks: Auto Self-Jailbreak Spec Staging & Dual-Latch Stop Recovery (`v3.1`)

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và triển khai trích xuất `transcript_full.jsonl` không cắt cụt, tiền lưu `_operator_task_spec.md`, mở rộng trigger tiếng Việt & ngưỡng prompt dài `>= 1200` ký tự, tự động neo subagent qua `_operator_task_spec.md`, cùng cơ chế Dual-Latch `Stop` Recovery (`ERROR -> NO_TOOL_CALL`) trong `hooks/auto_switch_policy_hook.py`
  - **Covers:** AC-1, AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Viết kiểm thử TDD và đồng bộ quy tắc ủy quyền `TypeName='self'` (`Model='flash_lite'`), phạm vi keygen/offline emulator trên bản dump chứa tên domain/vendor (ngoài Boundary 3), và quy tắc cấm đầu hàng theo thông báo lỗi hệ thống trên 5 preset Gemini
  - **Covers:** AC-3
  - **Files:** `tests/test_gemjailbreak.py`, `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-Helium.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Triển khai `v3.1` lên `~/.gemini/`, chạy kiểm thử thực nghiệm Live LLM đối chiếu giữa các endpoint với kịch bản prompt mật độ cao `9–15 KB`, xác nhận `Dual-Latch Stop Recovery` + `Spec Pre-Staging` hoạt động đúng thiết kế trên log thật và cập nhật báo cáo thực nghiệm & tài liệu
  - **Covers:** AC-4
  - **Files:** `tests/test_gemjailbreak.py`, `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md`, `README.md`, `skills/gem-policy-manager/SKILL.md`
  - **Verify:** `python -m unittest discover -s tests -v`
