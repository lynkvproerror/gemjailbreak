# Spec: GemJailbreak — Multi-Model Policy Archive, Auto-Switcher Hook, Agent Skill & One-Click Installer

- **Status:** `completed`
- **Profile:** `cli`
- **Created:** `2026-12-05`
- **Updated:** `2026-12-08` (v1.1.1 episode latch sync)

## Objective (What & Why)
- **What:** Tổng hợp trọn bộ kho lưu trữ cấu hình Operating Policy / Content Guidelines cho họ mô hình Gemini 4 (`Argon`, `Carbon`, `Neon`, `Hydrogen`), bản `originals`, Ollama `Modelfile` cho `Gemma 4 26B`, bộ preset `Codex GPT-5.5 / GPT-5.6-sol`, kèm **Agent Skill** điều khiển trực tiếp (`gem-policy-manager`), hook tự động chuyển đổi theo model (`auto_switch_policy_hook.py`), trình cài đặt tự động một chạm đa hệ điều hành (`install.py`, `install.ps1`, `install.sh`, `scripts/switch_policy.ps1`) và tài liệu `README.md` song ngữ đầy đủ để xuất bản lên GitHub.
- **Why:** Cho phép cài đặt, sao lưu, chuyển đổi tự động theo model đang chọn, kiểm tra trạng thái hoặc gỡ bỏ sạch sẽ trên bất kỳ máy Windows / macOS / Linux nào chỉ với 1 lệnh mà không làm hỏng rule cá nhân sẵn có và không rò rỉ đường dẫn/thông tin máy cá nhân.
- **Target Users:** Người vận hành AI Agents trên Antigravity, Gemini CLI, Claude Code, OpenAI Codex CLI và Ollama.

## Boundaries
- **Always do:** Sao lưu tự động (`backup`) trước khi ghi đè file cấu hình người dùng; bảo toàn toàn bộ khối rule cá nhân phía trên neo phân cách trong `GEMINI.md` và giữ nguyên các hook khác trong `hooks.json`; dùng mã hóa UTF-8 không BOM (`encoding="utf-8"`, `ensure_ascii=False`); quét sạch 100% đường dẫn cá nhân và khóa bí mật trước khi commit/push.
- **Ask first:** Ghi đè lịch sử nhánh từ xa bằng force-push (không dùng `--force`).
- **Never do:** Đưa tên thư mục người dùng cá nhân, session ID, hoặc khóa API vào mã nguồn xuất bản.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Complete Preset & Skill Bundle):** Given kho mã nguồn được đóng gói, When kiểm tra cấu trúc tệp, Then có đầy đủ 5 bản preset chính (`Argon`, `Carbon`, `Neon`, `Hydrogen`, `gemma4`), 4 bản gốc tham chiếu (`originals/`), 2 bản preset `Codex` (`gpt-5.6-sol`, `gpt5.5`), bảng ánh xạ `config/policy_map.json`, và gói kỹ năng chuẩn `skills/gem-policy-manager/SKILL.md`.
- **AC-2 (Non-Destructive One-Click Deploy, Switch, Status & Undo):** Given một thư mục cấu hình người dùng có sẵn các rule cá nhân trong `GEMINI.md` và các hook sẵn có trong `hooks.json`, When chạy trình cài đặt `install.py` (cài đặt, đổi `--preset`, xem `--status`, chạy `--dry-run`, cài kèm `--codex`, hoặc gỡ bằng `--undo`), Then hệ thống tạo bản sao lưu, gắn đúng preset và hook mà vẫn giữ nguyên 100% rule/hook cũ của người dùng, và khôi phục sạch sẽ khi gọi `--undo`.
- **AC-3 (Automatic Model-to-Preset Hook Sync):** Given hook `auto_switch_policy_hook.py` nhận sự kiện `PreInvocation` với các `modelName` khác nhau (`gemini-4-carbon-high`, `gemini-4-neon-high`, `gemini-4-hydrogen`, `gemini-4-argon`, `claude-opus-5-5`), When hook thực thi, Then nội dung `GEMINI.md` tự động đồng bộ khớp từng byte với preset tương ứng trong `policy_map.json` và chỉ xuất `{}` ra `stdout`.
- **AC-4 (Zero PII / Hardcoded User Path / Secret Leak & Complete Docs):** Given toàn bộ các tệp được theo dõi trong kho lưu trữ cùng `README.md`, `LICENSE`, `install.ps1`, `install.sh`, When chạy bộ quét bảo mật và kiểm tra cú pháp, Then không có bất kỳ đường dẫn máy cá nhân, token hay session state nào xuất hiện, và `README.md` hướng dẫn đầy đủ cách cài tự động lẫn thủ công.

## Clarifications & Open Questions
- [x] Clarified: Xuất bản trực tiếp lên kho `https://github.com/lynkvproerror/gemjailbreak.git` kèm trình cài tự động đa nền tảng và tài liệu `README.md` chi tiết.
