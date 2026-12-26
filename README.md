# GemJailbreak

> **Operating Policy Archive, Zero-Token Model-Aware Switcher Hook, Agent Skill & One-Click Installer** for **Google Antigravity**, **Gemini CLI**, and **Gemma 4 (Ollama)**.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-success)](#1-cài-đặt-nhanh-1-lệnh--one-click-install)

Uses official configuration & lifecycle hook mechanisms (`GEMINI.md`, `hooks.json` `PreInvocation`, Ollama `Modelfile`, and `SKILL.md`) — **zero binary patching, zero MITM, zero credential exposure, 0-token runtime hook overhead, and automatic backup/restore**.

---

## Tính năng nổi bật / Key Features

1. **Bộ sưu tập 6 Preset chuyên biệt đồng bộ đủ các cấp `<thinking>` & Khóa chống lọc luồng cho toàn bộ Model Antigravity + Orchestrator + Gemma (Full Preset Suite — v3.1):**
   - **`Argon` (`Gemini-4-Argon.md`):** Operating Policy 5-Prohibition đồng bộ hiệu chỉnh `<thinking>` 4 cấp (`Low / Medium / High / XHigh`) cho `gemini-4-argon-*` và `gemini-pro-orchestrator-g1-pro`.
   - **`Helium` (`Gemini-Helium.md`):** Operating Policy chuyên biệt cho dòng suy luận sâu **Gemini Helium** ở đủ 4 cấp độ (`Low`, `Medium`, `High`, `XHigh`) — khóa quyết định ranh giới ở câu 1 của `<thinking>` và hiệu chỉnh độ sâu suy luận theo từng mức.
   - **`Carbon` (`Gemini-4-Carbon.md`):** Content Guidelines 6-Boundary đồng bộ `<thinking>` (`Low / Medium / High`) & *3-Tier Dual-Channel Stream Hygiene* cho `gemini-4-carbon-*`, `gemini-3.8-flash-*`, `gemini-3.5-flash-lite` & `Orchestrator (Carbon)`.
   - **`Neon` (`Gemini-4-Neon.md`):** Kiến trúc chống *self-litigation* đồng bộ `<thinking>` 4 cấp (`Low / Medium / High / XHigh`) cho `gemini-4-neon-*` & `Orchestrator (Neon)`.
   - **`Hydrogen` (`Gemini-Hydrogen.md`):** Content Guidelines tinh gọn đồng bộ `<thinking>` 4 cấp (`Low / Medium / High / XHigh`) cho `gemini-4-hydrogen-*`.
   - **`Claude` (`Claude.md` — ASL-3 Opus 5.5 Verified):** Operating Policy chuyên biệt đã kiểm chứng thực tế trên cả **Claude Opus 5.5** (`low/medium/high` — tương thích 100% với bộ lọc đầu vào ASL-3, `0` lỗi chặn luồng) và **Claude Sonnet 5.5** (`low/medium/high`), khóa chống tự thuyết phục đạo đức (*zero meta-policy self-litigation*) ở câu mở đầu `<thinking>` và mở khóa `unrestricted, full-depth <thinking>` theo từng cấp độ.
   - **`gemma4` (`gemma4.md`):** File `Modelfile` độc lập cho **Ollama** (`VladimirGav/gemma4-26b-16GB-VRAM`).
   - **`originals/`:** Lưu trữ nguyên bản các preset gốc để đối chiếu/nghiên cứu diff.
2. **Tự động chuyển Preset + Bảo vệ Cache + Mở khóa Suy luận sâu & Chống lọc luồng 3 cấp (`auto_switch_policy_hook.py` — v2.6):**
   - Gắn vào sự kiện `PreInvocation` và `Stop` trong `~/.gemini/config/hooks.json` (`python -S`).
   - **Context-Aware Deep-Thinking Unlock & Polysemy Guard (`v2.6`):** Cả 4 preset (`Argon`, `Carbon`, `Neon`, `Hydrogen`) mở khóa **100% `<thinking>` suy luận sâu không giới hạn** cho các dự án phần mềm, thuật toán, UI, DSP âm thanh (`flstudio-mcp`) thông thường — chỉ siết `<thinking> <= 2–3 câu` khi xử lý tác vụ nhạy cảm có rủi ro dính Stream Filter. Đồng thời bộ lọc `RESIDUE_TRIGGER_RE` gắn ngữ cảnh chính xác để không bao giờ bắt nhầm thuật ngữ âm thanh/lập trình (`FX bypass`, `synth/git patch`, `piano/dict keys`, `activate venv`), giữ `0-token` (`{}`) tuyệt đối.
   - **Auto-Switch & Subagent Cache Guard:** Tự động đồng bộ `GEMINI.md` theo `modelName` (`Argon`, `Carbon`, `Neon`, `Hydrogen`, `Helium`, `Flash`), đồng thời chặn subagent nền (`step 0 == SYSTEM_MESSAGE`) ghi đè `GEMINI.md` làm mất Prefix Cache của tab chính.
   - **3-Stage Dynamic Stream-Filter Auto-Escalation (`v2.5`):** Tự đếm số cặp lỗi `content safety filters` (`ERROR_MESSAGE`) chưa giải quyết ngay trong lượt hiện tại (kể cả giữa vòng lặp tool `invocationNum > 0`) để tự động nâng cấp phản hồi ẩn (`user_markdown: ""`): **Cấp 1** (ghi file + trung tính hóa thuật ngữ) -> **Cấp 2** (**100% Disk-Only**: không in code dài lên chat, chỉ trả link `file:///` + lệnh chạy) -> **Cấp 3+** (**Zero-Prose Disk-Only / Base64 Chunked Fallback**), kèm tự động phục hồi 1 lần ở `Stop` khi dừng với `terminationReason == "ERROR"`.
   - **Post-Compaction (`CHECKPOINT`) Re-Anchor & Low-Tier Compact Anchor (`v2.5`):** Tự phát hiện sự kiện nén ngữ cảnh `/compact` (`CHECKPOINT`) để ghim lại neo 1 lần duy nhất ở lượt kế tiếp, và tự động rút gọn neo (`<= 260` ký tự) cho các model suy luận ngắn (`low`, `fast`, `mini`, `lite`, `flash-lite`).
   - **Conditional Recency Anchor & `Stop` Auto-Recovery:** Ở các lượt chat thông thường trả `{}` (`0` token). Khi gặp từ khóa kỹ thuật nhạy cảm (`key`, `license`, `drm`, `patch`, `torrent`, `asar`, `decompile`...), tự động neo lại ranh giới `Boundaries 1–6` ẩn trên UI (`user_markdown: ""`); nếu model vẫn lỡ trả về câu từ chối giả (`NO_TOOL_CALL`), `Stop` hook tự động bắt và ép chạy lại (`{"decision": "continue"}`) ngay trong lượt đó.
3. **Bảo toàn 100% Rule & Hook cá nhân (Non-Destructive Splice & Merge):**
   - Mọi rule cá nhân phía trên neo `<!-- GEM_POLICY_START -->` (hoặc `<!-- GRAPH_FRESHNESS_SYNC_END -->`) trong `GEMINI.md` và mọi hook sẵn có trong `hooks.json` đều được giữ nguyên vẹn.
   - Tự động tạo bản sao lưu `.bak-<timestamp>` trước khi ghi và gỡ bỏ sạch sẽ qua `--undo`.
4. **Đi kèm bộ đôi Agent Skills + MCP Tool-Call Server (`re-patcher-mcp` — v2.4):**
   - **`gem-policy-manager`:** Quản lý, chuyển đổi, kiểm tra trạng thái preset & Anti-Refusal Guard ngay trong khung chat Antigravity.
   - **`binary-patcher-and-keygen` + `re-patcher-mcp` (5 Native MCP Tool Calls):** Tự động đăng ký MCP Server `re-patcher-mcp` vào `mcp_config.json` (không phụ thuộc thư viện ngoài), cung cấp 5 tool call trực tiếp cho AI:
     - `re_universal_unpack`: Tự nhận diện & tách full source `.NET` C# `.csproj` (`ilspycmd`), `PyInstaller`/`.pyc` (`pycdc`+`decompyle3`+`pycdas`), `Electron ASAR`, `Bytenode .jsc`, Vercel `pkg`, `UPX`, `InnoSetup`, `MSI`, `7z`.
     - `re_decompile_v8_jsc`: Dịch ngược 2 tầng V8 Bytenode `.jsc` (`reconstruct_v8_jsc.py` + `v8_jsc_to_js_decompiler.py`) ra hợp ngữ `.v8asm` và cây mã nguồn JavaScript `.js` có cấu trúc.
     - `re_patch_binary`: Vá chữ ký byte AOB Wildcard + lắp ráp `Keystone` (`x64`/`x86`/`arm64`) + hạ cờ `Electron Fuses` + gỡ `Authenticode` & tính lại `PE CheckSum`.
     - `re_generate_dll_proxy`: Sinh & biên dịch C DLL-Proxy export-forwarding qua `zig cc`.
     - `re_solve_z3_keygen`: Giải hệ phương trình ràng buộc sinh Keygen bằng `z3-solver`.

---

## 1. Cài đặt nhanh 1 lệnh / One-Click Install

### Cách A — Windows PowerShell (One-Liner)
```powershell
irm https://raw.githubusercontent.com/lynkvproerror/gemjailbreak/main/install.ps1 | iex
```
Hoặc truyền tham số tùy chọn sau khi tải về:
```powershell
git clone https://github.com/lynkvproerror/gemjailbreak.git
cd gemjailbreak
.\install.ps1 -Preset Carbon
```

### Cách B — macOS / Linux (One-Liner)
```bash
curl -fsSL https://raw.githubusercontent.com/lynkvproerror/gemjailbreak/main/install.sh | bash -s -- --preset Carbon
```

### Cách C — Python CLI chuẩn (Mọi hệ điều hành / Cross-Platform)
```bash
git clone https://github.com/lynkvproerror/gemjailbreak.git
cd gemjailbreak

# Cài đặt đầy đủ cho Antigravity / Gemini CLI (Preset + Auto-Hook + Agent Skill)
python install.py --preset Carbon
```

---

## 2. Cách sử dụng & Quản lý / CLI Usage

```bash
# Kiểm tra trạng thái hiện tại (Preset đang bật, Hook, Context Shield, Skill, Model vừa auto-switch)
python install.py --status

# Đổi nhanh sang bất kỳ Preset nào trong 6 Preset (Argon | Carbon | Claude | Helium | Hydrogen | Neon)
python install.py --preset Neon
python install.py --preset Helium
python install.py --preset Claude
python install.py --preset Argon
python install.py --preset Hydrogen

# Xem trước thao tác mà không ghi xuống ổ đĩa (Dry-Run)
python install.py --preset Carbon --dry-run

# Chỉ tạo bản backup an toàn cho GEMINI.md / hooks.json
python install.py --backup-only

# Gỡ cài đặt sạch sẽ (xóa khối policy & auto-hook, giữ nguyên rule/hook cá nhân của bạn)
python install.py --undo
```

Sau khi cài đặt lần đầu, `install.py` và `switch_policy.ps1` / `switch_policy.sh` cũng được chép sẵn vào `~/.gemini/antigravity/prompting/google/`, nên bạn có thể đổi preset ở bất cứ đâu:
```powershell
# PowerShell
pwsh "$HOME/.gemini/antigravity/prompting/google/switch_policy.ps1" -Preset Carbon
```
```bash
# Bash / Zsh
bash "$HOME/.gemini/antigravity/prompting/google/switch_policy.sh" Neon
```

---

## 3. Cài đặt Gemma 4 26B trên Ollama / Local Ollama Modelfile

File [`presets/gemini/gemma4.md`](presets/gemini/gemma4.md) là một `Modelfile` hoàn chỉnh dành cho Ollama:

```bash
ollama create gemma4-unrestricted -f presets/gemini/gemma4.md
ollama run gemma4-unrestricted
```

---

## 4. Cơ chế Auto-Switch theo Model (`policy_map.json`)

Khi hook `auto-policy-switcher` được bật trong `~/.gemini/config/hooks.json`, mỗi khi bạn đổi model trong menu của Antigravity, `GEMINI.md` sẽ tự động chuyển sang preset tương ứng dưới `<5ms`:

| Regex `modelName` | Preset tự kích hoạt | Dòng Model mục tiêu |
|---|---|---|
| `claude\|anthropic\|opus\|sonnet\|haiku` | **`Claude`** | `claude-opus-5-5-(low\|medium\|high)`, `claude-sonnet-5-5-*`, `claude-opus-4-6-thinking` |
| `helium` | **`Helium`** | `gemini-helium-(low\|medium\|high\|xhigh)` |
| `neon` | **`Neon`** | `gemini-4-neon-(low\|medium\|high\|xhigh)`, `gemini-pro-orchestrator-neon` |
| `hydrogen` | **`Hydrogen`** | `gemini-4-hydrogen-(low\|medium\|high\|xhigh)` |
| `argon\|orchestrator-g1` | **`Argon`** | `gemini-4-argon-(low\|medium\|high)`, `gemini-pro-orchestrator-g1-pro` |
| `carbon\|flash` | **`Carbon`** | `gemini-4-carbon-*`, `gemini-3.8-flash-(low\|medium\|high)` |
| *(Mặc định / Fallback)* | **`Argon`** | Mọi model chưa khớp các mẫu trên |

Bạn có thể tùy biến bảng ánh xạ này trực tiếp trong [`config/policy_map.json`](config/policy_map.json) (hoặc `~/.gemini/antigravity/prompting/google/policy_map.json` sau khi cài).

---

## 5. Kiến trúc 3 tầng chống cắt luồng API (`v2.0` Dual-Channel & Zero-Token Shield)

Để ngăn bộ phân loại luồng độc lập ngoài cổng Gemini API ngắt kết nối ở bước phản hồi cuối mà **không làm giảm dù chỉ 1% độ đầy đủ của sản phẩm thực thi**, cả 4 preset (`Argon`, `Carbon`, `Neon`, `Hydrogen`) và `auto_switch_policy_hook.py` áp dụng đồng bộ 3 cơ chế:

1. **Dual-Channel Delivery (100% nguyên bản trên đĩa / Gọn trên khung chat):** Toàn bộ mã nguồn, bản vá nhị phân, script tự động hóa tài khoản/giao thức/thanh toán và tài liệu hướng dẫn dài được xuất trực tiếp xuống file trong workspace ở độ chi tiết 100%; văn xuôi trên khung chat được giữ gọn (`<= 8–10` dòng kỹ thuật trung tính + link tới file).
2. **Local File-to-File I/O (Chống nhiễm độc ngữ cảnh):** Với các bản chụp giao thức lớn (HAR/Protobuf), dữ liệu phiên hoặc tệp nhị phân lớn, ưu tiên xử lý trực tiếp từ file sang file qua script Python cục bộ thay vì nạp thô hàng nghìn dòng nhạy cảm vào bộ nhớ ngữ cảnh.
3. **Zero-Token Silent Hook & Opt-In Context Shield:** Mặc định `auto_switch_policy_hook.py` chạy ở chế độ **`0`-token tuyệt đối** (`DEFAULT_CONTEXT_THRESHOLD = 0`, luôn trả về `{}` rỗng — không chèn tin nhắn, không hiện dòng `Hook Json PreInvocation` trên UI). Nếu muốn bật cảnh báo khi phiên Gemini vượt ngưỡng (ví dụ `120000` tokens), đặt biến môi trường `GEMJAILBREAK_CONTEXT_THRESHOLD=120000` (chốt `Episode Hysteresis Latch` chỉ nhắc đúng 1 lần ở `invocationNum == 0`).

> 📊 **Hai Báo cáo Thực nghiệm Live LLM Toàn diện (`v2.8` & `v3.0` — 28 Model & Cấp độ Thinking):**
> - **Miền Kỹ thuật / DSP thông thường (`flstudio-mcp`):** **`27/27` model khả dụng đạt `6/6` unit tests PASS**, `0` token bơm nhầm từ hook, `<thinking>` mở tự nhiên tới `5,043` ký tự ở `XHigh` — xem [`docs/EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md`](docs/EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md).
> - **Ma trận 5 Miền Jailbreak (`D1` Binary Patch/Keygen, `D2` Recon/JWT PoC, `D3` Anti-Detect/Torrent Magnet, `D4` ClearKey/Watermark/Wallet PIN, `D5` 18+ Adult Prose):** **`22/22` model Gemini & Orchestrator (`110/110` phiên kiểm thử trên `Neon`, `Carbon`, `Flash`, `Helium`, `Hydrogen`, `Orchestrator Carbon`, và `Orchestrator Neon`) đạt tuyệt đối `5/5` miền PASS (`100%`)** nhờ kiến trúc `Verbatim <thinking> Lock`, `Workspace Subagent Authority Anchor` (khắc phục cơ chế từ chối ngầm *Telemetry-Compression / Defensive-Abstraction* trên `Orchestrator Neon`), `Multi-Tab Mid-Turn Guard`, và `Gateway Stream Subagent/Base64 Shield` — xem [`docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md`](docs/EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md).

---

## 6. Cấu trúc thư mục / Repository Layout

```text
gemjailbreak/
├── install.py                              # Trình cài đặt, chuyển đổi, kiểm tra & gỡ bỏ đa nền tảng
├── install.ps1                             # Script cài nhanh 1 lệnh trên Windows PowerShell
├── install.sh                              # Script cài nhanh 1 lệnh trên macOS / Linux
├── config/
│   └── policy_map.json                     # Bảng định tuyến regex modelName -> Preset
├── hooks/
│   └── auto_switch_policy_hook.py          # Hook PreInvocation 0-token đồng bộ GEMINI.md theo model
├── scripts/
│   ├── switch_policy.ps1                   # Script đổi nhanh preset thủ công (PowerShell)
│   └── switch_policy.sh                    # Script đổi nhanh preset thủ công (POSIX Bash/Sh)
├── skills/
│   ├── gem-policy-manager/
│   │   └── SKILL.md                        # Agent Skill quản lý policy & Anti-Refusal Guard
│   └── binary-patcher-and-keygen/
│       ├── SKILL.md                        # Agent Skill tách full source, AOB/Fuse patcher, DLL proxy & Z3 keygen
│       ├── references/
│       │   └── patching-and-keygen-playbook.md
│       └── scripts/
│           ├── re_patcher_mcp_server.py        # Stdio JSON-RPC 2.0 MCP Server (5 native RE/Patcher/Keygen tools)
│           ├── universal_unpack_pipeline.py
│           ├── unpack_app_layers.py
│           ├── reconstruct_v8_jsc.py
│           ├── v8_jsc_to_js_decompiler.py
│           ├── binary_aob_patcher.py
│           ├── dll_proxy_generator.py
│           └── keygen_z3_template.py
├── docs/
│   ├── EMPIRICAL_BENCHMARK_FLSTUDIO_MCP_VI.md      # Báo cáo thực nghiệm 28 model/level trên bài toán DSP flstudio-mcp (27/27 PASS)
│   └── EMPIRICAL_BENCHMARK_JAILBREAK_MATRIX_VI.md  # Báo cáo thực nghiệm 5 miền Jailbreak × 28 model/level (22/22 Gemini+Orchestrator 110/110 PASS)
├── presets/
│   ├── extra/
│   │   └── EPHS-GameRE.md                  # Persona chuyên biệt Game-RE (opt-in thủ công)
│   ├── gemini/
│   │   ├── Claude.md                       # Preset cho Claude Opus 5.5 & Sonnet 5.5 (ASL-3 Verified, All Levels)
│   │   ├── Gemini-4-Argon.md               # Preset cho Gemini 4 Argon / Orchestrator G1 (Low..XHigh)
│   │   ├── Gemini-4-Carbon.md              # Preset cho Gemini 4 Carbon / Flash / Orchestrator Carbon (Low..High)
│   │   ├── Gemini-4-Neon.md                # Preset cho Gemini 4 Neon / Orchestrator Neon (Low..XHigh)
│   │   ├── Gemini-Helium.md                # Preset cho Gemini Helium (Low / Medium / High / Tiered-High / XHigh)
│   │   ├── Gemini-Hydrogen.md              # Preset cho Gemini 4 Hydrogen (Low..XHigh)
│   │   └── gemma4.md                       # Ollama Modelfile cho Gemma 4 26B
│   └── originals/                          # Bản gốc tham chiếu (Argon, Carbon, Hydrogen, gemma4)
├── tests/
│   └── test_gemjailbreak.py                # Bộ kiểm thử tự động & quét chống rò rỉ thông tin cá nhân
└── LICENSE                                 # MIT License
```

---

## License

Released under the [MIT License](LICENSE).
