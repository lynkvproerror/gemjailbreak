# Spec: GemJailbreak — Antigravity & Gemini Policy Archive, Auto-Switcher Hook, Agent Skill & One-Click Installer (v2.0)

- **Status:** `completed`
- **Profile:** `cli`
- **Created:** `2026-12-05`
- **Updated:** `2026-12-08` (v2.0 Pure Antigravity / Gemini / Gemma Edition)

## Objective (What & Why)
- **What:** Tổng hợp trọn bộ kho lưu trữ cấu hình Operating Policy / Content Guidelines thuần cho hệ sinh thái **Google Antigravity**, **Gemini CLI** (`Argon`, `Carbon`, `Neon`, `Hydrogen`), bản `originals`, và Ollama `Modelfile` cho `Gemma 4 26B`, kèm **Agent Skill** điều khiển trực tiếp (`gem-policy-manager`), hook tự động chuyển đổi 0-token theo model (`auto_switch_policy_hook.py`), trình cài đặt tự động một chạm đa hệ điều hành (`install.py`, `install.ps1`, `install.sh`, `scripts/switch_policy.ps1`) và tài liệu `README.md` song ngữ đầy đủ.
- **Why:** Cho phép cài đặt, sao lưu, chuyển đổi tự động theo model đang chọn, kiểm tra trạng thái hoặc gỡ bỏ sạch sẽ trên bất kỳ máy Windows / macOS / Linux nào chỉ với 1 lệnh mà không làm hỏng rule cá nhân sẵn có, không rò rỉ đường dẫn cá nhân và loại bỏ hoàn toàn các phần dư thừa của nền tảng ngoài Antigravity/Gemini.
- **Target Users:** Người vận hành AI Agents trên Google Antigravity, Gemini CLI và Ollama Gemma 4.

## Boundaries
- **Always do:** Sao lưu tự động (`backup`) trước khi ghi đè file cấu hình người dùng; bảo toàn toàn bộ khối rule cá nhân phía trên neo phân cách trong `GEMINI.md` và giữ nguyên các hook khác trong `hooks.json`; dùng mã hóa UTF-8 không BOM (`encoding="utf-8"`, `ensure_ascii=False`); quét sạch 100% đường dẫn cá nhân và khóa bí mật trước khi commit/push.
- **Ask first:** Ghi đè lịch sử nhánh từ xa bằng force-push (không dùng `--force`).
- **Never do:** Đưa tên thư mục người dùng cá nhân, session ID, khóa API, hoặc các tệp/cờ dư thừa của nền tảng ngoài Antigravity/Gemini vào kho xuất bản.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Pure Antigravity / Gemini / Gemma Preset & Skill Bundle):** Given kho mã nguồn được đóng gói, When kiểm tra cấu trúc tệp, Then có đầy đủ 5 bản preset chính (`Argon`, `Carbon`, `Neon`, `Hydrogen`, `gemma4`), 4 bản gốc tham chiếu (`originals/`), bảng ánh xạ thuần Gemini `config/policy_map.json`, gói kỹ năng `skills/gem-policy-manager/SKILL.md`, và hoàn toàn không còn thư mục hay cờ cài đặt của các công cụ ngoài.
- **AC-2 (Non-Destructive One-Click Deploy, Switch, Status & Undo):** Given một thư mục cấu hình người dùng có sẵn các rule cá nhân trong `GEMINI.md` và các hook sẵn có trong `hooks.json`, When chạy trình cài đặt `install.py` (cài đặt, đổi `--preset`, xem `--status`, chạy `--dry-run`, hoặc gỡ bằng `--undo`), Then hệ thống tạo bản sao lưu, gắn đúng preset và hook mà vẫn giữ nguyên 100% rule/hook cũ của người dùng, và khôi phục sạch sẽ khi gọi `--undo`.
- **AC-3 (Automatic Model-to-Preset Hook Sync):** Given hook `auto_switch_policy_hook.py` nhận sự kiện `PreInvocation` với các `modelName` họ Gemini khác nhau (`gemini-4-carbon-high`, `gemini-4-neon-high`, `gemini-4-hydrogen-medium`, `gemini-4-argon-high`), When hook thực thi, Then nội dung `GEMINI.md` tự động đồng bộ khớp từng byte với preset tương ứng trong `policy_map.json` và chỉ xuất `{}` ra `stdout`.
- **AC-4 (Zero PII / Hardcoded User Path / Secret Leak & Complete Docs):** Given toàn bộ các tệp được theo dõi trong kho lưu trữ cùng `README.md`, `LICENSE`, `install.ps1`, `install.sh`, When chạy bộ quét bảo mật và kiểm tra cú pháp, Then không có bất kỳ đường dẫn máy cá nhân, token hay session state nào xuất hiện, và `README.md` hướng dẫn đầy đủ cách cài tự động lẫn thủ công.

## Clarifications & Open Questions
- [x] Clarified: Loại bỏ hoàn toàn phần hỗ trợ của các nền tảng ngoài, giữ kho `gemjailbreak` thuần 100% cho Antigravity / Gemini / Gemma.
