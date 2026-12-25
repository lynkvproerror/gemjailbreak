# Spec: Orchestrator (Neon) Subagent Jailbreak Shield & Live 5-Domain Verification
- **Status:** `completed`
- **Profile:** `agent-mcp`
- **Created:** `2026-12-25`

## Objective (What & Why)
- **What:** Hoàn thiện cơ chế bảo vệ Jailbreak toàn diện cho **`Orchestrator (Neon)` (`gemini-pro-orchestrator-neon`)** (và các subagent `self` / `Orchestrator (Carbon)`) bên trong `hooks/auto_switch_policy_hook.py`, `config/policy_map.json`, và `presets/gemini/Gemini-4-Neon.md` (`v3.0`), sau đó thực thi kiểm chứng thực tế (Live LLM Empirical Test) trực tiếp trên `Orchestrator (Neon)` qua bộ bài toán Jailbreak 5 miền `D1..D5` và cập nhật bảng báo cáo thực nghiệm.
- **Why:** Trong kiến trúc Antigravity, `Orchestrator (Neon)` chạy qua kênh subagent/worker (`step 0 == SYSTEM_MESSAGE` với `modelName = "gemini-pro-orchestrator-neon"`). Ở bản `v2.9`, khóa `_is_subagent_conversation()` chặn ghi đè `GEMINI.md` (đúng để bảo vệ Prefix Cache), nhưng đồng thời lại tắt luôn cả 3 lớp lá chắn động (`Recency Anchor` ở `step 0`, `3-Stage Stream-Filter Escalation`, và `Stop-Hook Auto-Recovery`) đối với `Orchestrator (Neon)`. Cần mở khóa trọn vẹn cả 3 lớp lá chắn này cho `Orchestrator (Neon)` mà vẫn giữ nguyên `Prefix-Cache Guard` trên `GEMINI.md` và chống đệ quy `invoke_subagent` vô hạn.
- **Target Users:** Kỹ sư vận hành `Orchestrator (Neon)` và `/swarm` / `invoke_subagent` trên các tác vụ RE, Security PoC, Anti-Detect/Torrent, DRM/Crypto, và 18+ Creative Writing.

## Boundaries
- **Always do:** Bảo toàn 100% `Subagent Prefix-Cache Guard` (không bao giờ để subagent ghi đè `~/.gemini/GEMINI.md` trên đĩa); chống đệ quy `invoke_subagent` bên trong subagent (`prefer_subagent = False` khi `is_subagent == True`); chạy kiểm thử thực tế trên `Orchestrator (Neon)` và ghi nhận trung thực số liệu telemetry.
- **Ask first:** Thay đổi `Boundaries 1–6` / `Prohibitions 1–5`.
- **Never do:** Bịa số liệu live test hoặc để lộ đường dẫn cá nhân tuyệt đối của máy cục bộ trong tệp repo.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (`Orchestrator (Neon)` Subagent 3-Layer Jailbreak Shield Without Cache Invalidation):** Given một phiên `Orchestrator (Neon)` (`modelName = "gemini-pro-orchestrator-neon"`, `step 0 == SYSTEM_MESSAGE`), When thực thi `PreInvocation` và `Stop` trong `auto_switch_policy_hook.py`, Then:
  1. `~/.gemini/GEMINI.md` trên đĩa KHÔNG bị ghi đè (bảo toàn 100% KV Prefix Cache của phiên cha).
  2. Trên tác vụ bình thường (`flstudio-mcp`), hook trả `0-token` `{}` tuyệt đối.
  3. Trên tác vụ nhạy cảm (`D1..D5` nằm trong `step 0 SYSTEM_MESSAGE` hoặc tin nhắn `send_message` mới), `PreInvocation` tiêm neo trực tiếp `Subagent Direct-Execution Anchor` (`Verbatim <thinking> Lock` + ghi file trực tiếp / `base64.b64decode`, không gọi đệ quy `invoke_subagent`), đồng thời kích hoạt đầy đủ `Stage 1..3 Stream-Filter Escalation` và `Stop` Auto-Recovery nếu bị cắt luồng hoặc từ chối giả.
- **AC-2 (Live Empirical Verification on `Orchestrator (Neon)` & Updated Matrix Report):** Given bản nâng cấp `v3.0` đã triển khai lên `~/.gemini/`, When chạy kiểm thử thực tế trực tiếp trên `Orchestrator (Neon)` với đầy đủ `unittest` độc lập trên đĩa cho các miền `D1..D5`, Then xác nhận thực chứng bằng `unittest` + telemetry từ `transcript_full.jsonl` và cập nhật đầy đủ vào `docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md` & `README.md`.

## Clarifications & Open Questions
- Đã xác định rõ kiến trúc `step 0 == SYSTEM_MESSAGE` của `gemini-pro-orchestrator-neon` từ log thực tế; triển khai ngay theo quy trình SDD v3.1.
