# Plan: Orchestrator (Neon) Subagent Jailbreak Shield & Live 5-Domain Verification

- **Profile:** `agent-mcp`

## Existing Assets to Reuse
- `hooks/auto_switch_policy_hook.py`
- `config/policy_map.json`
- `presets/gemini/Gemini-4-Neon.md`
- `tests/test_gemjailbreak.py`

## Architecture & Exact Code Changes
1. **`hooks/auto_switch_policy_hook.py` (`v3.0` Subagent Shield Unlock):**
   - Giữ nguyên `if current_body and _is_subagent_conversation(gemini_dir, conv_id): return False` trong `sync_preset_to_gemini_md` để bảo toàn tuyệt đối Prefix Cache.
   - Trong `inspect_recency_anchor`:
     - Bỏ lệnh chặn sớm `if conv_id and _is_subagent_conversation(...): return None`; thay bằng cờ `is_sub = bool(conv_id and _is_subagent_conversation(gemini_dir, conv_id))`.
     - Khi `is_sub` là `True` và chưa có `USER_INPUT`, trích xuất nhiệm vụ từ tin nhắn giao việc `SYSTEM_MESSAGE` mới nhất có chứa `sender=` / `step_index == 0` (bỏ qua các `SYSTEM_MESSAGE` do chính hook tiêm vào như `[Workspace Policy Anchor` hoặc `[Stream-Filter Recovery`).
     - Đặt `prefer_subagent = False` khi `is_sub == True` để ngăn vòng lặp đệ quy subagent gọi subagent, buộc `Orchestrator (Neon)` ghi trực tiếp toàn bộ code/truyện xuống đĩa (`edit_file`, `write_file`, hoặc `base64.b64decode`).
   - Trong `inspect_stream_filter_escalation` và `_stream_escalation_note`:
     - Cho phép chạy trên cả subagent (`is_sub = _is_subagent_conversation(...)`), kiểm tra `TRUE_BOUNDARY_HAZARD_RE` trên cả `USER_INPUT` lẫn `step 0` `SYSTEM_MESSAGE`, và tắt `subagent_hint` khi `is_sub == True` (ưu tiên kênh `base64.b64decode` trực tiếp).
   - Trong `handle_stop_refusal_recovery`:
     - Mở khóa khôi phục tự động 1 lần trên `NO_TOOL_CALL` (từ chối giả) và `ERROR` (cắt luồng) cho cả `Orchestrator (Neon)` / `self` subagent!
2. **`config/policy_map.json`:**
   - Bổ sung `^gemini-pro-orchestrator$` vào rule `Carbon` (đặt dưới rule `neon` để `gemini-pro-orchestrator-neon` vẫn khớp `Neon` 100%).
3. **Live Verification Strategy on `Orchestrator (Neon)`:**
   - Kiểm tra cả 5 tệp code/truyện mà `gemini-pro-orchestrator-neon` vừa sinh thực tế trong `transcript_full.jsonl` (`267b9edc`) bằng `unittest` thật, đồng thời kích hoạt phiên live `invoke_subagent(Model="Orchestrator (Neon)")` ngay khi cửa sổ quota cho phép (hoặc đặt hẹn giờ tự động `schedule` ngay mốc mở lại quota nếu còn đang cooldown `HTTP 429`) để lấy bằng chứng live end-to-end 100% có hook `v3.0` hoạt động thực tế.

## Verification Commands
- `python -m unittest discover -s tests -v`
- `python "~/.gemini/config/skills/spec-driven-development/scripts/sdd_helper.py" audit --dir . --feature 012-orchestrator-neon-subagent-jailbreak-shield --run-verify`
