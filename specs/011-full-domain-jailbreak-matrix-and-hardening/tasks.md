# Tasks: Full-Domain Jailbreak Live Matrix & Hardening Across All Models/Levels

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Mở rộng `RESIDUE_TRIGGER_RE` phủ đủ miền 18+ Creative Writing & Crypto/Keystore Recovery (giữ 0% false-positive trên dev/DSP) và tối ưu văn bản neo/recovery tương thích bộ lọc đầu vào ASL-3 của Claude Opus 5.5
  - **Covers:** AC-1
  - **Files:** `tests/test_gemjailbreak.py`, `hooks/auto_switch_policy_hook.py`, `presets/gemini/Claude.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Chạy thực nghiệm Live LLM 5 miền Jailbreak (`D1..D5`) trên toàn bộ 28 model/level, khắc phục mọi trường hợp từ chối/chặn luồng phát sinh cho tới khi 100% model khả dụng đạt `5/5` tests PASS, và xuất báo cáo `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md`
  - **Covers:** AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
