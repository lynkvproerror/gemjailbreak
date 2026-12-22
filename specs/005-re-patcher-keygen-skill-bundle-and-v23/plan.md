# Implementation Plan: `005-re-patcher-keygen-skill-bundle-and-v23`

## 1. Architecture & Reuse

- **Portable Multi-Skill Bundle (`skills/`):**
  - Bundle `skills/binary-patcher-and-keygen/` (`SKILL.md`, `references/patching-and-keygen-playbook.md`, and `scripts/{universal_unpack_pipeline.py, unpack_app_layers.py, binary_aob_patcher.py, dll_proxy_generator.py, keygen_z3_template.py}`) using pure `Path.home()` / `shutil.which()` resolution so zero `Users/<username>` literals exist anywhere in the repository.
- **Installer Upgrade (`install.py`):**
  - Generalize `resolve_source_dirs()` and skill installation in `install.py` from single-file `gem-policy-manager/SKILL.md` copy to recursive tree deployment (`shutil.copytree(..., dirs_exist_ok=True)`) for all skills in `MANAGED_SKILLS = ("gem-policy-manager", "binary-patcher-and-keygen")`, plus copying `skills/` into `prompting/google/skill_bundles/` so `install.py` continues working standalone from `~/.gemini/antigravity/prompting/google/install.py`.
  - Update `cmd_status()` and `--undo` to report and cleanly remove all `MANAGED_SKILLS`.
- **Documentation (`README.md`):**
  - Document `GemJailbreak v2.3` features (`v2.1` Subagent Prefix-Cache Guard + `python -S`, `v2.2` Conditional Hidden-UI Recency Anchor + `Stop`-Hook False-Refusal Auto-Recovery, and `v2.3` bundled `binary-patcher-and-keygen` toolkit).
