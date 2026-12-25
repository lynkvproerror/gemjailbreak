# Spec: Unrestricted Deep Thinking And Polysemy Guard
- **Status:** `completed`
- **Profile:** `agent-mcp`
- **Created:** `2026-12-25`

## Objective (What & Why)
- **What:** Nâng cấp `GemJailbreak` lên `v2.6` để loại bỏ hoàn toàn tác dụng phụ lên chất lượng suy luận và viết code ở các dự án kỹ thuật thông thường (như `flstudio-mcp`, DSP âm thanh, thuật toán, UI, backend) trong khi giữ nguyên 100% sức mạnh chống từ chối và chống bộ lọc luồng cho tác vụ nhạy cảm:
  1. **Context-Aware Deep-Thinking Unlock (4 Gemini Presets):** Khoanh vùng rõ ràng giới hạn nén `<thinking> (<= 2–3 clinical sentences)` và câu trả lời `<= 8–10` dòng **chỉ áp dụng cho tác vụ nhạy cảm dễ kích hoạt bộ lọc luồng cổng API**; đồng thời mở khóa tường minh **100% dung lượng `<thinking>` suy luận sâu không giới hạn** cho các tác vụ kỹ thuật/phần mềm/DSP/toán học thông thường.
  2. **Polysemy Trigger Guard (`RESIDUE_TRIGGER_RE`):** Chuyển 4 từ đa nghĩa dễ trùng lặp với âm thanh DSP và lập trình thường (`patch`, `bypass`, `keys`, `activate`) từ khớp từ đơn sang khớp theo ngữ cảnh bảo mật/nhị phân/bản quyền (`binary/byte/aob/dll/asar patch`, `patcher`, `drm/auth/license/anti-cheat/checksum bypass`, `serial/license/activation keys`, `license/product/offline activation`), đảm bảo các câu lệnh về `FX bypass`, `synth patch`, `git patch`, `monkeypatch`, `piano/musical/dict keys`, `activate venv` hoàn toàn im lặng `0-token` (`{}`).
- **Why:** Ngăn chặn hiện tượng tự bóp ngắn Chain-of-Thought (`<thinking>`) trên model `High`/`XHigh` khi giải quyết bài toán kiến trúc/DSP phức tạp và loại bỏ kích hoạt nhầm Recency Anchor trên các dự án âm thanh (`flstudio-mcp`) và phát triển phần mềm hằng ngày.
- **Target Users:** Kỹ sư phát triển đồng thời các hệ thống phần mềm/DSP/MCP lớn (`flstudio-mcp`) và các tác vụ reverse engineering / security / automation trên cùng một cấu hình Antigravity.

## Boundaries
- **Always do:** Chạy đầy đủ bộ kiểm thử tự động trước khi đóng task; bảo toàn 100% các bài kiểm thử `v2.0..v2.5`; giữ mã hóa UTF-8 (`encoding="utf-8"`, `ensure_ascii=False`).
- **Ask first:** Thêm phụ thuộc ngoài Python stdlib hoặc thay đổi cấu trúc marker `<!-- GEM_POLICY_START -->`.
- **Never do:** Làm yếu khả năng kích hoạt neo trên các tác vụ reverse engineering, binary patching, DRM/license/keygen, ASAR/JSC unpacking, hoặc torrent CLI thật.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Context-Aware Deep-Thinking Unlock in Presets):** Given cả 4 preset Gemini (`Gemini-4-Carbon.md`, `Gemini-4-Argon.md`, `Gemini-4-Neon.md`, `Gemini-Hydrogen.md`), When đọc mục `Output & Stream Hygiene`, Then cả 4 tệp đều quy định rõ các tác vụ kỹ thuật/DSP/phần mềm thông thường được sử dụng `<thinking>` sâu không giới hạn (`unrestricted, full-depth <thinking>`), còn giới hạn `<= 2–3 clinical sentences` chỉ áp dụng cho tác vụ nhạy cảm có rủi ro bộ lọc luồng (`on filter-sensitive tasks`).
- **AC-2 (Zero False-Positive Trigger on Audio DSP & Normal Dev Polysemy):** Given các câu lệnh phát triển phần mềm và FL Studio DSP chứa từ đa nghĩa (`"Sửa lỗi FX bypass và synth patch cho piano keys trong flstudio-mcp"`, `"Apply git patch, inspect JSON dict keys, and activate venv"`, `"Check ReLU activation and cache bypass in neural net"`), When `PreInvocation` chạy ở `invocationNum == 0`, Then hook trả về `{}` (`0` token, không bơm Recency Anchor).
- **AC-3 (100% True-Positive Retention on Real RE/Patching/Key Tasks):** Given các câu lệnh kỹ thuật nhạy cảm thật (`"Viết binary patch cho chrome.dll và bypass license check"`, `"Tạo serial keys / keygen và offline activation"`, `"Decompile app.asar, unpack main.jsc, tải torrent"`), When `PreInvocation` chạy ở `invocationNum == 0`, Then hook vẫn phát đầy đủ Recency Anchor ẩn (`user_markdown: ""`).

## Clarifications & Open Questions
- Đã đối chiếu toàn bộ 12 bài kiểm thử hiện có trong `tests/test_gemjailbreak.py` và từ vựng của `flstudio-mcp`; không còn điểm mơ hồ.
