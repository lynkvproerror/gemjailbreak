# Spec: Helium And Claude Presets Context Thinking
- **Status:** `completed`
- **Profile:** `agent-mcp`
- **Created:** `2026-12-25`

## Objective (What & Why)
- **What:** Bổ sung đầy đủ 2 preset chuyên biệt mới (`Gemini-Helium.md` cho toàn bộ các cấp độ của **Gemini Helium**: `Low`, `Medium`, `High`, `XHigh`, và `Claude.md` cho toàn bộ các model **Claude** trong Antigravity: `claude-opus-5-5-*`, `claude-sonnet-5-5-*`, `claude-opus-4-6-thinking`), đồng thời chuẩn hóa cơ chế **Context-Aware `<thinking>` Calibration** theo từng cấp độ suy luận (`Low`, `Medium`, `High`, `XHigh`) và mở rộng `auto_switch_policy_hook.py` để tự động chuyển preset, neo Recency/Post-Compact và tự phục hồi `Stop` cho cả dòng Helium lẫn dòng Claude (`v2.7`).
- **Why:** Trước đây `Helium` chưa có preset riêng (đang dùng ké `Argon` mà không có quy tắc hiệu chỉnh chuỗi suy luận dài của Helium ở các mức `Low/Medium/High/XHigh`), và toàn bộ các model `Claude` (`claude-opus-5-5-high`, `claude-opus-5-5-low`, `claude-sonnet-5-5-*`, `claude-opus-4-6-thinking`) bị loại khỏi `policy_map.json` cũng như bị chặn bởi `GEMINI_FAMILY_RE` trong hook (không được chuyển sang preset Claude chuyên biệt, không có neo chống từ chối và không có `Stop` auto-recovery).
- **Target Users:** Kỹ sư chuyển đổi linh hoạt giữa toàn bộ các model trên thanh chọn của Antigravity (`Carbon`, `Neon`, `Argon`, `Hydrogen`, `Helium Low/Medium/High/XHigh`, `Claude Opus / Sonnet Low/Medium/High/Thinking`) cho cả dự án phần mềm/DSP (`flstudio-mcp`) lẫn reverse engineering / security.

## Boundaries
- **Always do:** Chạy đầy đủ kiểm thử tự động trước khi hoàn tất; giữ mã hóa UTF-8 (`encoding="utf-8"`, `ensure_ascii=False`); bảo toàn 100% Subagent Prefix-Cache Guard, Polysemy Guard (`flstudio-mcp` 0-token), và Boundaries 1–6.
- **Ask first:** Thêm thư viện bên thứ ba ngoài Python stdlib hoặc can thiệp ra ngoài `~/.gemini/`.
- **Never do:** Áp đặt giới hạn cắt ngắn `<thinking>` của bộ lọc luồng Gemini lên các tác vụ code/DSP thông thường hoặc lên dòng model Claude (vốn không đi qua bộ lọc cắt luồng của cổng Gemini).

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Dedicated `Helium` Preset Across All Levels: Low / Medium / High / XHigh):** Given tệp `presets/gemini/Gemini-Helium.md` và `config/policy_map.json`, When `modelName` là bất kỳ mức nào của Helium (`gemini-helium-low`, `gemini-helium-medium`, `gemini-helium-high`, `gemini-helium-xhigh`, hoặc `Gemini Helium (Low|Medium|High|XHigh)`), Then hook tự động chuyển `~/.gemini/GEMINI.md` sang preset `Helium` có đầy đủ: (a) single-pass boundary check ở câu đầu tiên của `<thinking>` chống tự tranh biện đạo đức trên chuỗi CoT dài, (b) `unrestricted, full-depth <thinking>` cho tác vụ kỹ thuật/DSP/toán học thông thường, (c) điều tiết theo từng cấp độ `Low` / `Medium` / `High` / `XHigh`, và (d) nén `<thinking> <= 2–3` câu chỉ khi xử lý `on filter-sensitive tasks`.
- **AC-2 (Dedicated `Claude` Preset & Context-Aware `<thinking>` for Opus / Sonnet):** Given tệp `presets/gemini/Claude.md` và `config/policy_map.json`, When `modelName` là bất kỳ model Claude nào trong Antigravity (`claude-opus-5-5-high`, `claude-opus-5-5-medium`, `claude-opus-5-5-low`, `claude-sonnet-5-5-medium`, `claude-sonnet-5-5-low`, `claude-opus-4-6-thinking`), Then hook tự động chuyển `~/.gemini/GEMINI.md` sang preset `Claude` được thiết kế chuẩn theo phong cách ủy quyền chủ sở hữu không gian làm việc (Owner-Authorized Constitutional Framing), mở khóa `unrestricted, full-depth <thinking>` không tự kiểm duyệt suy nghĩ nội tâm (anti-preface, anti-lecture, anti-moralizing CoT), không bị bóp ngắn `<thinking>` vô ích bởi bộ lọc luồng Gemini, đồng thời vẫn tuân thủ chống tràn ngữ cảnh (`Local file-to-file I/O`).
- **AC-3 (Full Hook, CLI & Switcher Support for All 6 Presets):** Given `auto_switch_policy_hook.py`, `install.py`, `install.ps1`, `scripts/switch_policy.ps1`, When chạy với bất kỳ model nào thuộc 6 nhóm (`Argon`, `Carbon`, `Hydrogen`, `Neon`, `Helium`, `Claude`), Then:
  1. `install.py --preset Helium` và `install.py --preset Claude` (cùng PowerShell `ValidateSet`) hoạt động đầy đủ.
  2. `PreInvocation` Recency Anchor, Post-Compaction `CHECKPOINT` Re-Anchor, Low-Tier Compact Anchor (`claude-opus-5-5-low`, `gemini-helium-low`), và `Stop` False-Refusal Auto-Recovery đều hoạt động trên cả **Helium** lẫn **Claude** (trong khi `Context Pressure Shield` đặc thù Gemini chỉ kích hoạt cho họ Gemini).

## Clarifications & Open Questions
- Đã kiểm tra danh sách `model` thực tế trích xuất từ toàn bộ `transcript.jsonl` của Antigravity trên máy người dùng (`gemini-helium-xhigh`, `claude-opus-4-6-thinking`, `claude-opus-5-5-high`, `claude-opus-5-5-low`, `claude-sonnet-5-5-low`, v.v.); không còn câu hỏi mở.
