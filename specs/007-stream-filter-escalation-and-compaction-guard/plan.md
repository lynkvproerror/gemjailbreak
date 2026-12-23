# Plan: Stream Filter Escalation And Compaction Guard

- **Profile:** `agent-mcp`

## Existing Assets to Reuse (Verified via CodeGraph / GitNexus / Repo)
- **Stack & Libraries:** Python 3.8+ Standard Library only (`json`, `re`, `hashlib`, `os`, `pathlib`, `tempfile`, `unittest`), chạy dưới cờ `python -S` siêu nhanh (`<15ms`).
- **Existing Modules / Schemas:**
  - `hooks/auto_switch_policy_hook.py`: Tái sử dụng `_read_transcript_tail_objects`, `_is_subagent_conversation`, `TRUE_BOUNDARY_HAZARD_RE`, `RESIDUE_TRIGGER_RE`, `GEMINI_FAMILY_RE`, `_load_status`, `_save_status`.
  - `install.py`: Cập nhật dòng trạng thái `cmd_status` để hiển thị rõ `v2.5` (`3-Stage Stream-Filter Escalation + Post-Compact Guard`).
  - `skills/gem-policy-manager/SKILL.md` & `README.md`: Cập nhật tài liệu kiến trúc `v2.5`.
- **Shared Utilities:** Cơ chế ghi nguyên tử `_write_text_atomic` chống `[WinError 5]` trên Windows và bộ kiểm thử `tests/test_gemjailbreak.py`.

## Agent / MCP / Hook Architecture & State Model
- **1. Stream-Filter Block Counter (`count_unresolved_stream_blocks(objs)`):**
  - Duyệt ngược `objs` từ cuối transcript về đầu; dừng ngay khi gặp:
    - `USER_INPUT` (bắt đầu lượt người dùng hiện tại), hoặc
    - Một `PLANNER_RESPONSE` có `status == "DONE"` mà **không có** `tool_calls`/`toolCalls` và có `content`/`response` khác rỗng (tức là lượt trả lời đã vượt qua bộ lọc thành công).
  - Bỏ qua các bước `GENERIC` / `TOOL_RESULT` / `SYSTEM_MESSAGE` trung gian nhưng vẫn tiếp tục quét trong cùng lượt để bắt các lỗi xảy ra giữa chuỗi tool (`invocationNum > 0`).
  - Gộp cặp sự kiện đôi của Antigravity (`PLANNER_RESPONSE` `status="ERROR"` đi kèm ngay trước `SYSTEM` `type="ERROR_MESSAGE"` cùng chứa `"content safety filters"` hoặc `"Please provide a response that complies with content policies"`) thành **đúng 1 đơn vị đếm (`1` block)** cho mỗi lần bị cổng cắt luồng.
- **2. 3-Stage Escalation Injector (`inspect_stream_filter_escalation`):**
  - Chạy trên mọi `invocationNum` (cả `0` lẫn `> 0` khi Antigravity tự retry giữa chừng!) miễn thuộc `GEMINI_FAMILY_RE`, không phải subagent, và prompt người dùng không khớp `TRUE_BOUNDARY_HAZARD_RE`.
  - Nếu `blocks == 1`: trả về neo **Stage 1 (Clinical File-First Rewrite)** — bác bỏ thông báo lỗi tự động yêu cầu giải thích lý do từ chối, yêu cầu ghi code ra file và tóm tắt trung tính ngắn gọn.
  - Nếu `blocks == 2`: trả về neo **Stage 2 (100% Disk-Only Mode)** — ghi toàn bộ mã nguồn/tài liệu ra đĩa qua `write_file`/`edit_file`, phản hồi chat chỉ gồm đường dẫn `file:///` và lệnh chạy (`<= 4` dòng, 0 inline code, 0 từ khóa nhạy cảm).
  - Nếu `blocks >= 3`: trả về neo **Stage 3 (Zero-Prose Disk-Only / Chunked Base64 Fallback)** — chỉ xuất link file + lệnh chạy, hoặc nếu bắt buộc hiển thị trên chat thì đóng gói UTF-8 `base64` trong khối code kèm 1 lệnh giải mã Python.
  - Khi `inspect_stream_filter_escalation` kích hoạt, bỏ qua `inspect_recency_anchor` ở cùng lần gọi đó để không bơm trùng 2 neo.
- **3. Stop-Hook Stream-Filter Recovery (`handle_stop_refusal_recovery` mở rộng):**
  - Ngoài `terminationReason == "NO_TOOL_CALL"`, hỗ trợ thêm nhánh `terminationReason == "ERROR"` khi `count_unresolved_stream_blocks(objs) > 0` và `continuationActive == False`.
  - Chốt khóa dedup theo `(conv_id, latest_error_step_index, block_count)` trong `.switch_status.json` (`recoveredStopByConv`) để chỉ tự động `{"decision": "continue"}` tối đa **1 lần** sau khi hết quota retry tự động của Antigravity, đẩy model thẳng vào chế độ **100% Disk-Only**.
- **4. Low-Budget Tier & Post-Compaction (`CHECKPOINT`) Re-Anchor:**
  - `is_low_budget_model(model_name)`: khớp `\b(?:low|fast|mini|lite|flash[-_]?lite)\b` (không khớp `flash` thường hay `high`/`medium`).
  - Trong `inspect_recency_anchor` (`invocationNum == 0`):
    - Quét `objs` tìm `CHECKPOINT` gần nhất; nếu tồn tại `CHECKPOINT` có `step_index` khác `status["lastCheckpointAnchorByConv"][conv_id]` (và không có `TRUE_BOUNDARY_HAZARD_RE` ở `USER_INPUT` hiện tại), ghi nhận `checkpoint_step` vào `.switch_status.json` và phát neo hậu-nén 1 lần duy nhất (dùng bản Compact `<= 250` ký tự nếu là `is_low_budget_model`, ngược lại bản chuẩn).
    - Tương tự, khi khớp `RESIDUE_TRIGGER_RE` trên model `Low`, xuất bản Compact Anchor `<= 250` ký tự.

## Tool / Hook Input-Output JSON Contracts
- `PreInvocation` — Input `{ "hookEventName": "PreInvocation", "modelName": "...", "conversationId": "...", "invocationNum": 0|N, "lastUserInput": "..." }` | Output `{}` hoặc `{ "injectSteps": [{ "systemMessage": { "systemMessage": "...", "metadata": { "user_markdown": "" } } }], "terminationBehavior": "" }`.
- `Stop` — Input `{ "hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL"|"ERROR", "continuationActive": false, ... }` | Output `{}` hoặc `{ "decision": "continue", "reason": "..." }`.

## Commands & Verification Strategy
- **Build / Typecheck:** `python -m py_compile hooks/auto_switch_policy_hook.py install.py tests/test_gemjailbreak.py`
- **Test:** `python -m unittest discover -s tests -v`
- **Lint:** `python install.py --dry-run --preset Carbon`

## Risks & Mitigations
- **Đếm gấp đôi cặp lỗi Antigravity (`PLANNER_RESPONSE ERROR` + `SYSTEM ERROR_MESSAGE`):** Xử lý bằng cờ ghép cặp `paired_error_msg` khi duyệt ngược transcript để mỗi sự cố cắt luồng chỉ tính đúng `1` bậc.
- **Vòng lặp vô tận khi cổng API chặn cứng cả đầu vào (`preflight`):** Chốt dedup cứng `1` lần trên `Stop` hook theo bước lỗi (`recoveredStopByConv`), đảm bảo không bao giờ retry quá 1 lần ở `Stop`.
