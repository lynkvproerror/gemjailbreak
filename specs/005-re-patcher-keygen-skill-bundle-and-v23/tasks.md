# Tasks: `005-re-patcher-keygen-skill-bundle-and-v23`

- [x] **T1:** Author RED-phase unit tests for `v2.3` multi-skill installer lifecycle (`gem-policy-manager` + `binary-patcher-and-keygen` scripts/references), Z3/AOB script self-tests, and zero-leak audit
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `tests/test_gemjailbreak.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T2:** Bundle portable `binary-patcher-and-keygen` scripts (`universal_unpack_pipeline.py`, `unpack_app_layers.py`, `binary_aob_patcher.py`, `dll_proxy_generator.py`, `keygen_z3_template.py`)
  - **Covers:** AC-1
  - **Files:** `skills/binary-patcher-and-keygen/scripts/universal_unpack_pipeline.py`, `skills/binary-patcher-and-keygen/scripts/unpack_app_layers.py`, `skills/binary-patcher-and-keygen/scripts/binary_aob_patcher.py`, `skills/binary-patcher-and-keygen/scripts/dll_proxy_generator.py`, `skills/binary-patcher-and-keygen/scripts/keygen_z3_template.py`
  - **Verify:** `python -m unittest discover -s tests -v`
- [x] **T3:** Bundle `binary-patcher-and-keygen` `SKILL.md` + playbook reference, upgrade `install.py` multi-skill tree installer/status/undo, and update `README.md`
  - **Covers:** AC-1, AC-2, AC-3
  - **Files:** `install.py`, `README.md`, `skills/binary-patcher-and-keygen/SKILL.md`, `skills/binary-patcher-and-keygen/references/patching-and-keygen-playbook.md`
  - **Verify:** `python -m unittest discover -s tests -v`
