# Plan: GemJailbreak — Multi-Model Policy Archive, Auto-Switcher Hook, Agent Skill & One-Click Installer

- **Profile:** `cli`

## Existing Assets to Reuse (Verified via Local Survey)
- **Active Gemini / Antigravity / Gemma Presets:** `presets/gemini/{Gemini-4-Argon.md, Gemini-4-Carbon.md, Gemini-4-Neon.md, Gemini-Hydrogen.md, gemma4.md}` + `presets/originals/*`.
- **Codex Presets:** `presets/codex/{gpt-5.6-sol-unrestricted.md, gpt5.5-unrestricted.md}`.
- **Proven Deploy Ergonomics:** Tham chiếu kiến trúc CLI không phụ thuộc thư viện ngoài (`stdlib only`) từ `codex-instruct.py` và cơ chế `PreInvocation` byte-sync từ `auto_switch_policy_hook.py`.

## CLI Architecture & Target Surface
```
gemjailbreak/
├── install.py                              # Cross-platform Python 3.8+ installer/switcher/uninstaller (Gemini + Antigravity + Codex + Skill)
├── install.ps1                             # Windows PowerShell one-click bootstrapper
├── install.sh                              # macOS / Linux Bash one-click bootstrapper
├── config/
│   └── policy_map.json                     # Portable regex -> preset routing table
├── hooks/
│   └── auto_switch_policy_hook.py          # Portable PreInvocation hook (Path.home() + env/CLI override)
├── scripts/
│   ├── switch_policy.ps1                   # Standalone PowerShell manual preset switcher
│   └── switch_policy.sh                    # Standalone POSIX sh/bash manual preset switcher
├── skills/
│   └── gem-policy-manager/
│       └── SKILL.md                        # Installable Agent Skill for Antigravity / Claude / Codex
├── presets/
│   ├── gemini/                             # Argon, Carbon, Neon, Hydrogen, gemma4 (Ollama Modelfile)
│   ├── originals/                          # Original baseline presets for diff/reference
│   └── codex/                              # gpt-5.6-sol-unrestricted.md, gpt5.5-unrestricted.md
├── tests/
│   └── test_gemjailbreak.py                # Automated TDD + PII/Secret leak scanner
├── specs/001-gemjailbreak-suite/           # SDD v2.1 SSOT docs
├── .gitignore
├── LICENSE                                 # MIT
└── README.md                               # Bilingual (VI/EN) comprehensive documentation
```

## CLI Interface & Exit Code Contracts
- `python install.py [--preset Argon|Carbon|Hydrogen|Neon] [--gemini-dir DIR] [--codex] [--codex-dir DIR] [--no-hook] [--no-skill] [--status] [--undo] [--backup-only] [--dry-run]`
  - Anchor markers supported seamlessly: `<!-- GRAPH_FRESHNESS_SYNC_END -->` (existing setups) OR `<!-- GEM_POLICY_START -->` ... `<!-- GEM_POLICY_END -->` (fresh setups) so existing user rules above the policy block are 100% preserved!
  - Exit codes: `0` on success, `1` on invalid input or missing files.

## Commands & Verification Strategy
- **Test:** `python -m unittest discover -s tests -p "test_*.py" -v`
- **SDD Audit:** `sdd_helper.py audit --dir . --run-verify`

## Risks & Mitigations
- **Rủi ro lộ đường dẫn cá nhân:** Đổi toàn bộ script sang `Path.home()` / `$HOME` / `$env:USERPROFILE` và chặn cứng bằng bài kiểm thử quét toàn bộ kho mã nguồn trong `test_gemjailbreak.py`.
- **Rủi ro ghi đè `hooks.json` hoặc `GEMINI.md` có sẵn:** Trình cài tự động tạo bản backup `.bak-<timestamp>` trước mọi thay đổi và chỉ merge key `"auto-policy-switcher"` trong `hooks.json`.
