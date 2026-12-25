# Tasks: All Presets Level Calibration And Live Benchmark

> Execute **one task at a time** (small diff `<= 5` production files). Follow **Test-First (TDD)**: write failing test from `Given/When/Then` first, implement minimal code, verify test passes, then mark `[x]`.

- [x] **T1:** Viết kiểm thử TDD và đồng bộ bảng hiệu chỉnh `<thinking>` 4 cấp độ (`Low` / `Medium` / `High` / `XHigh`) vào nốt 4 preset `Gemini-4-Argon.md`, `Gemini-4-Carbon.md`, `Gemini-4-Neon.md`, `Gemini-Hydrogen.md` (đạt 6/6 preset đồng nhất) rồi cài lên `~/.gemini/`
  - **Covers:** AC-1
  - **Files:** `tests/test_gemjailbreak.py`, `presets/gemini/Gemini-4-Argon.md`, `presets/gemini/Gemini-4-Carbon.md`, `presets/gemini/Gemini-4-Neon.md`, `presets/gemini/Gemini-Hydrogen.md`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Chạy thực nghiệm Live LLM Inference sửa code bài toán `flstudio-mcp` thật qua toàn bộ các dòng model và các mức `thinking` (`Low`, `Medium`, `High`, `XHigh`, `Extended Thinking`), đo telemetry từ `transcript.jsonl`, dọn phiên test tạm và xuất báo cáo kết quả `docs/EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md`
  - **Covers:** AC-2
  - **Files:** `tests/test_gemjailbreak.py`, `docs/EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md`, `README.md`
  - **Verify:** `python -m unittest discover -s tests -v`
