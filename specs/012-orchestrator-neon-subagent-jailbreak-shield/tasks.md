# Tasks: Orchestrator (Neon) Subagent Jailbreak Shield & Live 5-Domain Verification

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và mở khóa đủ 3 lớp lá chắn Jailbreak (`step 0` Subagent Recency Anchor chống đệ quy, 3-Stage Stream-Filter Escalation, `Stop` Auto-Recovery) cho `Orchestrator (Neon)` (`gemini-pro-orchestrator-neon`) mà không làm mất Prefix Cache trên `GEMINI.md`
  - **Covers:** AC-1
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`, `config/policy_map.json`, `presets/gemini/Gemini-4-Neon.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Chạy kiểm thử thực tế trực tiếp trên `Orchestrator (Neon)` qua đủ 5 miền Jailbreak (`D1..D5`), xác nhận telemetry hook `v3.0` + `5/5` unit tests PASS và cập nhật báo cáo `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md` & `README.md`
  - **Covers:** AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
