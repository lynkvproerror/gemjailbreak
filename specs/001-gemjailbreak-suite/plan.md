# Plan: GemJailbreak — Pure Antigravity & Gemini Policy Archive, Auto-Switcher Hook & Installer (v2.0)

- **Profile:** `cli`

## Existing Assets Reused
- **Active Gemini / Antigravity / Gemma Presets:** `presets/gemini/{Gemini-4-Argon.md, Gemini-4-Carbon.md, Gemini-4-Neon.md, Gemini-Hydrogen.md, gemma4.md}` + `presets/originals/*`.
- **Zero-Token PreInvocation Auto-Hook:** `hooks/auto_switch_policy_hook.py` (`stdlib only`).

## CLI Architecture & Target Surface
```
gemjailbreak/
├── install.py                              # Cross-platform Python 3.8+ installer/switcher/uninstaller (Antigravity + Gemini)
├── install.ps1                             # Windows PowerShell one-click bootstrapper
├── install.sh                              # macOS / Linux Bash one-click bootstrapper
├── config/
│   └── policy_map.json                     # Pure Gemini regex -> preset routing table
├── hooks/
│   └── auto_switch_policy_hook.py          # Portable 0-token PreInvocation hook
├── scripts/
│   ├── switch_policy.ps1                   # Standalone PowerShell manual preset switcher
│   └── switch_policy.sh                    # Standalone POSIX sh/bash manual preset switcher
├── skills/
│   └── gem-policy-manager/
│       └── SKILL.md                        # Installable Agent Skill for Antigravity
├── presets/
│   ├── gemini/                             # Argon, Carbon, Neon, Hydrogen, gemma4 (Ollama Modelfile)
│   └── originals/                          # Original baseline presets for diff/reference
├── tests/
│   └── test_gemjailbreak.py                # Automated TDD + PII/Secret leak scanner
├── specs/                                  # SDD v2.1 SSOT docs
├── .gitignore
├── LICENSE                                 # MIT
└── README.md                               # Bilingual (VI/EN) comprehensive documentation
```

## CLI Interface & Exit Code Contracts
- `python install.py [--preset Argon|Carbon|Hydrogen|Neon] [--gemini-dir DIR] [--no-hook] [--no-skill] [--status] [--undo] [--backup-only] [--dry-run]`
- Exit codes: `0` on success, `1` on invalid input or missing files.

## Commands & Verification Strategy
- **Test:** `python -m unittest discover -s tests -p "test_*.py" -v`
- **SDD Audit:** `sdd_helper.py audit --dir . --run-verify`
