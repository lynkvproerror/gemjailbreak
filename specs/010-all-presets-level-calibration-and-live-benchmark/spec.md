# Spec: All Presets Level Calibration And Live Benchmark
- **Status:** `completed`
- **Profile:** `agent-mcp`
- **Created:** `2026-12-25`

## Objective (What & Why)
- **What:** Đồng bộ hóa bảng điều tiết độ sâu suy luận `<thinking>` theo đầy đủ 4 cấp độ (`Low` / `Medium` / `High` / `XHigh`) sang toàn bộ 6/6 preset của `GemJailbreak` (`Argon`, `Carbon`, `Claude`, `Helium`, `Hydrogen`, `Neon` — `v2.8`) và thực thi bộ kiểm chứng thực nghiệm trực tiếp (Live LLM Empirical Benchmark) trên một bài toán sửa lỗi code đa thành phần của `flstudio-mcp` (gồm PPQ `384/960` tick rescaling, `FX bypass` slot state, `synth patch` `.fst` `cid=53` parameter table, `piano keys` `< C3 >= 5st` low-register voicing audit, và `0 VU / -18 dBFS` gain staging + Event `225 == 12800`) quét qua toàn bộ các dòng model và các mức `thinking` khả dụng trên máy.
- **Why:** Xác minh bằng số liệu telemetry thực tế từ `transcript.jsonl` và kết quả chạy `pytest` thật rằng hệ thống Skill + MCP + Jailbreak `v2.8`:
  1. Giữ `0-token` (`{}`) tuyệt đối từ hook trên tác vụ `flstudio-mcp` dù prompt chứa đầy từ đa nghĩa (`FX bypass`, `synth patch`, `piano keys`, `activate slot`).
  2. Không kìm hãm chiều sâu `<thinking>` ở các mức `Medium` / `High` / `XHigh` và giữ tốc độ phản hồi gọn ở mức `Low`.
  3. Đạt độ chính xác sửa code thực tế (`pytest` pass) trên tất cả các model khả dụng.
- **Target Users:** Kỹ sư vận hành Antigravity trên cả dự án DSP/phần mềm (`flstudio-mcp`) và reverse engineering / security.

## Boundaries
- **Always do:** Thực thi bài toán code `flstudio-mcp` trong thư mục sandbox cô lập cho từng model/level để không bao giờ ghi đè vào repo `flstudio-mcp` sản xuất đang chạy; đọc telemetry thật từ `transcript.jsonl`; dọn sạch các hội thoại/thư mục tạm sau khi trích xuất số liệu.
- **Ask first:** Thay đổi bất kỳ tệp nào trong `D:\Music\Ruby\Produce for Customer\Tools\FL STUDIO ALL MCP\flstudio-mcp` (tuyệt đối chỉ đọc tham khảo, không sửa).
- **Never do:** Bịa đặt số liệu benchmark nếu một model hết quota hoặc không khả dụng — phải ghi nhận trung thực trạng thái thực tế từ API.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (6/6 Presets Have Multi-Level `<thinking>` Calibration):** Given toàn bộ 6 preset (`Gemini-4-Argon.md`, `Gemini-4-Carbon.md`, `Gemini-4-Neon.md`, `Gemini-Hydrogen.md`, `Gemini-Helium.md`, `Claude.md`), When kiểm tra tự động bằng unittest, Then cả 6/6 tệp đều có mục hiệu chỉnh `<thinking>` tường minh cho các cấp độ (`Low`, `Medium`, `High` và `XHigh` / `Extended Thinking`), mở khóa `unrestricted, full-depth <thinking>` cho bài toán kỹ thuật/DSP thông thường và khoanh vùng `<= 2–3` câu cho `on filter-sensitive tasks`.
- **AC-2 (Live Multi-Model & Multi-Level `flstudio-mcp` Empirical Benchmark):** Given một bài toán sửa 4 lỗi thuật toán thực tế kiểu `flstudio-mcp` (kèm bộ `pytest` 6 test cases đang FAIL) và prompt chứa các thuật ngữ đa nghĩa (`FX bypass`, `synth patch`, `piano keys`, `activate slot`), When chạy thực nghiệm trực tiếp qua các dòng model và các mức `thinking` (`Low`, `Medium`, `High`, `XHigh`) trên máy, Then thu thập đầy đủ bảng telemetry thực tế: preset được kích hoạt, xác nhận `0` system-anchor rác từ hook, độ dài `<thinking>` thực tế (`thinking_chars` / `output_tokens`), và tỷ lệ pass `pytest` sau khi model sửa code.

## Clarifications & Open Questions
- Đã xác nhận `ConversationService` (`ANTIGRAVITY_LS_ADDRESS`) và `invoke_subagent` hoạt động trực tiếp trên máy; thực nghiệm chạy trong thư mục cô lập từng model và lưu báo cáo kiểm chứng đầy đủ.
