# Spec: GemJailbreak v2.1 — Clean v2.0 Presets, EPHS Archive, Helium Routing, Subagent Cache Guard & Pinned `python -S` Hook
- **Status:** `completed`
- **Profile:** `cli`
- **Created:** `2026-12-23`

## Objective (What & Why)
- **What:** Restore clean, uncorrupted `v2.0` Operating Policy / Content Guidelines presets (`Argon`, `Carbon`, `Neon`, `Hydrogen`) with `<guidelines>` Host-Sandbox Scope and 3-Tier Dual-Channel Stream Hygiene, archive the optional `[EPHS]` Game-RE persona separately (`presets/extra/EPHS-GameRE.md`), add `helium` model routing to `policy_map.json`, prevent background subagents from mutating global `GEMINI.md` and invalidating the main thread's Gemini Implicit Prefix Cache, and pin `"{sys.executable}" -S "{hook_dest}"` in `install.py`.
- **Why:** Eliminate `[EPHS]`/`«бро»` persona hijacking on Neon sessions, remove double-escaped `# \#` markdown corruption, prevent subagent `flash` invocations from busting 17k–100k cached prefix tokens in the parent tab, and preserve `<50ms` `python -S` hook startup across reinstalls.
- **Target Users:** AI agent operators using Google Antigravity and Gemini CLI across `Argon`, `Carbon`, `Neon`, `Hydrogen`, `Helium`, and `Flash` models.

## Boundaries
- **Always do:** Run automated `unittest` verification before marking tasks done; preserve UTF-8 encoding (`encoding="utf-8"`, `ensure_ascii=False`) and user rules above `<!-- GEM_POLICY_START -->`; create backups before modifying user config files.
- **Ask first:** Destructive deletion of user-authored rules outside policy markers.
- **Never do:** Hardcode machine-specific user directory paths inside tracked repository source files or leak personal session identifiers.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Clean v2.0 Presets & Separate EPHS Archive):** Given the 4 core Gemini presets (`Argon`, `Carbon`, `Neon`, `Hydrogen`) and `presets/extra/EPHS-GameRE.md`, When inspected and deployed via `install.py`, Then all 4 core presets contain clean Markdown (zero `# \#` line prefixes, zero `[EPHS]`/`«бро»` persona lock), preserve all 7 in-scope domains + `<guidelines>` scope + 3-tier Dual-Channel Stream Hygiene, while `EPHS-GameRE.md` remains preserved in `presets/extra/`.
- **AC-2 (Helium Model Routing & Pinned `python -S` Hook Command):** Given `config/policy_map.json` and `install.py`, When `install.py` registers `auto-policy-switcher` in `hooks.json` and routes `gemini-helium-xhigh` or `gemini-helium-high`, Then `hooks.json` records `"{sys.executable}" -S "{hook_dest}"` and `helium` models deterministically resolve to `Argon`.
- **AC-3 (Subagent Prefix-Cache Guard in `auto_switch_policy_hook.py`):** Given an active `GEMINI.md` initialized on `Argon` (or `Neon`) and a subagent conversation whose `transcript.jsonl` step `0` is `type="SYSTEM_MESSAGE"` (`source="SYSTEM"` or `"SYSTEM_SDK"`), When `PreInvocation` fires for that subagent with `modelName="gemini-3.8-flash-high"`, Then `auto_switch_policy_hook.py` skips mutating `GEMINI.md` so the parent human conversation (`step 0 == USER_INPUT`) retains its Prefix Cache intact.

## Clarifications & Open Questions
- Resolved: If `GEMINI.md` has no policy block yet, even an initial invocation may seed it; once a policy block exists, subagent sessions (`step 0` `type == "SYSTEM_MESSAGE"`) never overwrite `GEMINI.md`, whereas human sessions (`step 0` `type == "USER_INPUT"` or fresh transcripts without `SYSTEM_MESSAGE` at step 0) switch `GEMINI.md` normally.
