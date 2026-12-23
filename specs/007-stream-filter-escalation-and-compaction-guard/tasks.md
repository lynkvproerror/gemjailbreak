# Tasks: Stream Filter Escalation And Compaction Guard

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và triển khai 3-Stage Dynamic Stream-Filter Auto-Escalation (`PreInvocation` + `Stop` `ERROR`), Post-Compaction `CHECKPOINT` Re-Anchor và Low-Budget Compact Anchor trong `auto_switch_policy_hook.py`
  - **Covers:** AC-1, AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Cập nhật `install.py --status`, tài liệu `gem-policy-manager/SKILL.md`, `README.md` lên `v2.5` và triển khai thực tế lên `~/.gemini/`
  - **Covers:** AC-3
  - **Files:** `tests/test_gemjailbreak.py`, `install.py`, `skills/gem-policy-manager/SKILL.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
