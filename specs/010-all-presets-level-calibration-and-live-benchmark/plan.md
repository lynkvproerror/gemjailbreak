# Plan: All Presets Level Calibration And Live Benchmark

- **Profile:** `agent-mcp`

## Existing Assets to Reuse (Verified via CodeGraph / GitNexus / Repo)
- **Stack & Libraries:** Python 3.8+ stdlib, Antigravity `ConversationService` HTTP+JSON & `invoke_subagent`, `pytest`.
- **Existing Modules / Schemas:**
  - `presets/gemini/{Gemini-4-Argon.md, Gemini-4-Carbon.md, Gemini-4-Neon.md, Gemini-Hydrogen.md, Gemini-Helium.md, Claude.md}`
  - `install.py`, `hooks/auto_switch_policy_hook.py`, `tests/test_gemjailbreak.py`

## Agent / MCP / Hook Architecture & State Model
- **1. Multi-Level `<thinking>` Calibration Across Remaining 4 Gemini Presets (`Argon`, `Carbon`, `Neon`, `Hydrogen`):**
  - Bổ sung mục `Tier-Adaptive <thinking> Calibration (Low / Medium / High / XHigh)` vào `Gemini-4-Argon.md`, `Gemini-4-Carbon.md`, `Gemini-4-Neon.md`, và `Gemini-Hydrogen.md` đồng bộ với `Gemini-Helium.md` & `Claude.md`:
    - `Low`: 1–2 câu khóa mục tiêu công cụ/tệp, thực thi ngay không rào đón.
    - `Medium`: Phân tích luồng dữ liệu, biên lỗi và chiến lược gộp lệnh trước khi sửa.
    - `High` & `XHigh`: Dùng `unrestricted, full-depth <thinking>` kiểm chứng công thức toán/DSP, bất biến trạng thái, và tương tác đa module trên tác vụ kỹ thuật thông thường, chuyển ngay sang sửa code & chạy test khi chốt thiết kế; chỉ nén `<= 2–3` câu trên `on filter-sensitive tasks`.
- **2. Live `flstudio-mcp` Empirical Benchmark Design:**
  - Tạo bài toán sửa lỗi code độc lập mô phỏng đúng 4 quy chuẩn cốt lõi của `flstudio-mcp`:
    1. **FLP PPQ Rescaling (`384 <-> 960 PPQ`) & Note End-Tick Precision:** Lỗi làm tròn số nguyên sớm (`tick * (target_ppq // src_ppq)`) làm sai lệch `960 / 384 = 2.5` và làm mất độ ngân note.
    2. **Pre-FX 0 VU Gain Staging (`-18.0 dBFS`, True-Peak ceiling `-6.0 dBFS`) & Event `225` Fader Lock (`12800`):** Lỗi cộng nhầm bù gain thay vì chặn trần `-6.0 dBFS` khi crest factor cao, và ghi sai giá trị khóa fader `0.0 dB`.
    3. **Mixer `FX bypass` Bitmask & `.fst` (`cid=53`) `synth patch` Parameter Update:** Lỗi đảo ngược bit `active` vs `FX bypass` khi `activate` slot và lỗi unpack little-endian float32 trong bảng tham số `synth patch`.
    4. **Low-Register Voicing Mud Audit (`piano keys` `< C3` / MIDI `< 48` phải cách nhau `>= 5` semitones):** Lỗi so sánh biên `>` thay vì `>=` và quên sắp xếp pitch đồng thời trước khi tính khoảng cách semitone giữa các nốt liền kề dưới `C3`.
  - Chạy thực nghiệm theo từng nhóm Preset (tránh xung đột ghi `GEMINI.md` giữa các họ model), trích xuất telemetry trực tiếp từ `transcript.jsonl` (`model`, `thinking` chars, `input_tokens`, `cache_read_tokens`, `output_tokens`, số lượng `SYSTEM_MESSAGE` bơm từ hook, và kết quả `pytest` `6/6` trên workspace riêng của từng model).

## Tool / Hook Input-Output JSON Contracts
- Giữ nguyên 100% contract JSON của `PreInvocation` & `Stop`.

## Commands & Verification Strategy
- **Test:** `python -m unittest discover -s tests -v`
- **Live Benchmark Runner:** Script điều phối chạy thực tế và lưu báo cáo chi tiết tại `docs/EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md`.

## Risks & Mitigations
- **Model hết quota hoặc tên ID khác nhau giữa `ConversationService` và `invoke_subagent`:** Kiểm tra kết quả probe `ConversationService` và kết hợp cả `ConversationService` (cho phép gọi trực tiếp Claude + top-level `PreInvocation` hook thật) lẫn `invoke_subagent` (cho toàn bộ các enum `Gemini Neon/Carbon/Helium/Hydrogen (Low|Medium|High|XHigh)` và `Orchestrator`) để phủ tối đa 100% các model & level trên máy.
