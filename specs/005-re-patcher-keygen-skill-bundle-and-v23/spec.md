- **Status:** `completed`

---
feature: 005-re-patcher-keygen-skill-bundle-and-v23
status: active
profile: cli
created_at: 2026-12-23
---

# Spec: GemJailbreak v2.3 — Bundled `binary-patcher-and-keygen` Skill, Multi-Skill Installer & Portable Zero-Leak Packaging

## 1. What & Why

Operators installing `gemjailbreak` from GitHub need not only the Gemini 4 / Antigravity policy presets and two-stage Anti-Refusal Guard (`v2.2`), but also the portable `binary-patcher-and-keygen` Agent Skill (`universal_unpack_pipeline.py`, `binary_aob_patcher.py`, `dll_proxy_generator.py`, `keygen_z3_template.py`) deployed automatically alongside `gem-policy-manager` via `python install.py`. All bundled files in the repository must remain 100% free of hardcoded personal user paths or secrets.

## 2. Acceptance Criteria (BDD)

- **AC-1 (Bundled `binary-patcher-and-keygen` Skill in Repo):**
  - *Given* the `gemjailbreak` repository,
  - *When* inspecting `skills/binary-patcher-and-keygen/`,
  - *Then* `SKILL.md`, `references/patching-and-keygen-playbook.md`, and all 4 executable scripts (`universal_unpack_pipeline.py` with self-contained ASAR/PyInstaller/PKG/JSC/NET/PYC/Archive support, `binary_aob_patcher.py`, `dll_proxy_generator.py`, `keygen_z3_template.py`) exist and pass `--help` / `--self-test` cleanly with zero hardcoded machine-specific user paths.

- **AC-2 (Multi-Skill Deployment, Status & Clean Undo in `install.py`):**
  - *Given* `python install.py --gemini-dir <tmp> --preset Carbon`,
  - *When* deployed, queried with `--status`, and reverted with `--undo`,
  - *Then* `install.py` installs **both** `gem-policy-manager` and `binary-patcher-and-keygen` (including `scripts/` and `references/`) into `<gemini_dir>/config/skills/`, reports both installed skills in `--status`, and cleanly removes both managed skill directories on `--undo`.

- **AC-3 (Updated Documentation & Zero Personal Path Leaks):**
  - *Given* the updated `README.md`, `skills/`, `hooks/`, `presets/`, and `specs/`,
  - *When* `python -m unittest discover -s tests -v` runs,
  - *Then* all unit tests (including `test_ac4_zero_personal_paths_or_secrets_in_publishable_files` and `test_v23_bundled_binary_patcher_and_keygen_skill_lifecycle`) pass 100%.
