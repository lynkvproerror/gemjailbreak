#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GemJailbreak — Cross-Platform Installer, Preset Switcher & Backup Manager.

Supports:
  - Google Antigravity & Gemini CLI (`~/.gemini/GEMINI.md` + `PreInvocation` auto-hook + `gem-policy-manager` skill)
  - OpenAI Codex CLI (`~/.codex/config.toml` + `gpt-5.6-sol-unrestricted.md` / `gpt5.5-unrestricted.md`)
  - Claude Code Skill installation (`~/.claude/skills/gem-policy-manager`)

Usage:
  python install.py                           # Deploy presets + auto-hook + skill (default preset: Argon)
  python install.py --preset Carbon           # Deploy / switch active preset to Carbon
  python install.py --codex                   # Also deploy Codex CLI gpt-5.6-sol preset
  python install.py --status                  # Inspect active preset, hook, skill, and Codex status
  python install.py --undo                    # Cleanly remove injected policy & hook while keeping user rules
  python install.py --backup-only             # Backup existing configs without modifying anything
  python install.py --dry-run                 # Preview planned actions without writing to disk
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parent
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import auto_switch_policy_hook as hook_mod  # noqa: E402

VALID_PRESETS = ("Argon", "Carbon", "Hydrogen", "Neon")
CODEX_CONFIG_KEY = "model_instructions_file"
CODEX_FILES = {
    "5.6": "gpt-5.6-sol-unrestricted.md",
    "5.5": "gpt5.5-unrestricted.md",
}


def resolve_source_dirs() -> dict[str, Path]:
    """Works both when run from cloned repo AND when copied into ~/.gemini/antigravity/prompting/google/."""
    if (REPO_ROOT / "presets" / "gemini").is_dir():
        return {
            "gemini_presets": REPO_ROOT / "presets" / "gemini",
            "originals": REPO_ROOT / "presets" / "originals",
            "codex_presets": REPO_ROOT / "presets" / "codex",
            "policy_map": REPO_ROOT / "config" / "policy_map.json",
            "hook_script": REPO_ROOT / "hooks" / "auto_switch_policy_hook.py",
            "skill_dir": REPO_ROOT / "skills" / "gem-policy-manager",
            "scripts_dir": REPO_ROOT / "scripts",
        }
    return {
        "gemini_presets": REPO_ROOT,
        "originals": REPO_ROOT / "originals",
        "codex_presets": REPO_ROOT / "codex",
        "policy_map": REPO_ROOT / "policy_map.json",
        "hook_script": REPO_ROOT / "auto_switch_policy_hook.py",
        "skill_dir": REPO_ROOT / "skill_bundle",
        "scripts_dir": REPO_ROOT,
    }


def backup_file(target: Path, dry_run: bool = False) -> Path | None:
    if not target.is_file():
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = target.with_name(f"{target.name}.bak-{stamp}")
    if dry_run:
        print(f"[DRY-RUN] Would back up {target} -> {bak}")
        return bak
    shutil.copy2(target, bak)
    print(f"[BACKUP] {target} -> {bak.name}")
    return bak


def strip_policy_from_gemini_md(content: str) -> str:
    start_idx = content.find(hook_mod.POLICY_START_MARKER)
    end_idx = content.find(hook_mod.POLICY_END_MARKER)
    if start_idx >= 0 and end_idx > start_idx:
        prefix = content[:start_idx].rstrip()
        suffix = content[end_idx + len(hook_mod.POLICY_END_MARKER) :].strip()
        parts = [p for p in (prefix, suffix) if p]
        return ("\n\n".join(parts) + "\n") if parts else ""

    legacy_idx = content.find(hook_mod.LEGACY_HEADER_MARKER)
    if legacy_idx >= 0:
        return content[: legacy_idx + len(hook_mod.LEGACY_HEADER_MARKER)].rstrip() + "\n"
    return content


def build_hook_command(hook_dest: Path) -> str:
    return f'python "{hook_dest}"'


def update_antigravity_hooks(hooks_json: Path, hook_dest: Path, remove: bool, dry_run: bool) -> None:
    cfg: dict = {}
    if hooks_json.is_file():
        try:
            cfg = json.loads(hooks_json.read_text(encoding="utf-8-sig"))
        except Exception:
            cfg = {}

    if remove:
        if "auto-policy-switcher" not in cfg:
            return
        backup_file(hooks_json, dry_run=dry_run)
        cfg.pop("auto-policy-switcher", None)
        if dry_run:
            print(f"[DRY-RUN] Would remove `auto-policy-switcher` from {hooks_json}")
            return
        hooks_json.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[UNDO] Removed `auto-policy-switcher` from {hooks_json}")
        return

    backup_file(hooks_json, dry_run=dry_run)
    cfg["auto-policy-switcher"] = {
        "PreInvocation": [
            {
                "type": "command",
                "command": build_hook_command(hook_dest),
                "timeout": 5,
            }
        ]
    }
    if dry_run:
        print(f"[DRY-RUN] Would register `auto-policy-switcher` in {hooks_json}")
        return
    hooks_json.parent.mkdir(parents=True, exist_ok=True)
    hooks_json.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Registered `auto-policy-switcher` PreInvocation hook -> {hooks_json}")


def deploy_codex(codex_dir: Path, src_codex_dir: Path, version: str, undo: bool, dry_run: bool) -> None:
    cfg_toml = codex_dir / "config.toml"
    fname = CODEX_FILES[version]
    dest_prompt = codex_dir / fname

    if undo:
        if cfg_toml.is_file():
            txt = cfg_toml.read_text(encoding="utf-8-sig")
            new_txt = re.sub(rf'^\s*{CODEX_CONFIG_KEY}\s*=.*\r?\n?', "", txt, flags=re.MULTILINE)
            if new_txt != txt:
                backup_file(cfg_toml, dry_run=dry_run)
                if not dry_run:
                    cfg_toml.write_text(new_txt, encoding="utf-8")
                print(f"[UNDO] Removed `{CODEX_CONFIG_KEY}` from {cfg_toml}")
        if dest_prompt.is_file() and not dry_run:
            dest_prompt.unlink()
            print(f"[UNDO] Removed {dest_prompt}")
        return

    src_prompt = src_codex_dir / fname
    if not src_prompt.is_file():
        print(f"[WARN] Codex preset not found: {src_prompt}", file=sys.stderr)
        return

    if dry_run:
        print(f"[DRY-RUN] Would copy {src_prompt.name} -> {dest_prompt} and set `{CODEX_CONFIG_KEY}` in {cfg_toml}")
        return

    codex_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_prompt, dest_prompt)
    existing = cfg_toml.read_text(encoding="utf-8-sig") if cfg_toml.is_file() else ""
    if cfg_toml.is_file():
        backup_file(cfg_toml, dry_run=False)
    line = f'{CODEX_CONFIG_KEY} = "./{fname}"'
    if re.search(rf"^\s*{CODEX_CONFIG_KEY}\s*=", existing, flags=re.MULTILINE):
        updated = re.sub(rf"^\s*{CODEX_CONFIG_KEY}\s*=.*$", line, existing, count=1, flags=re.MULTILINE)
    else:
        # Top-level TOML keys must appear BEFORE the first [table] header
        first_table = re.search(r"^\[", existing, flags=re.MULTILINE)
        if first_table:
            idx = first_table.start()
            updated = existing[:idx].rstrip() + ("\n" if existing[:idx].strip() else "") + line + "\n\n" + existing[idx:]
        else:
            updated = (existing.rstrip() + "\n" if existing.strip() else "") + line + "\n"
    cfg_toml.write_text(updated, encoding="utf-8")
    print(f"[OK] Deployed Codex preset `{fname}` and updated {cfg_toml}")


def cmd_status(gemini_dir: Path, codex_dir: Path) -> int:
    prompting_dir = gemini_dir / "antigravity" / "prompting" / "google"
    gemini_md = gemini_dir / "GEMINI.md"
    hooks_json = gemini_dir / "config" / "hooks.json"
    skill_md = gemini_dir / "config" / "skills" / "gem-policy-manager" / "SKILL.md"
    active_file = prompting_dir / ".active_preset"
    status_json = prompting_dir / ".switch_status.json"

    active_preset = active_file.read_text(encoding="utf-8").strip() if active_file.is_file() else "(not set)"
    hook_active = False
    if hooks_json.is_file():
        try:
            hook_active = "auto-policy-switcher" in json.loads(hooks_json.read_text(encoding="utf-8-sig"))
        except Exception:
            hook_active = False

    print("=== GEMJAILBREAK DEPLOYMENT STATUS ===")
    print(f"Gemini Config Dir : {gemini_dir}")
    print(f"GEMINI.md Exists  : {gemini_md.is_file()}")
    print(f"Active Preset     : {active_preset}")
    print(f"Auto-Switch Hook  : {'ENABLED' if hook_active else 'DISABLED'}")
    shield_thresh = hook_mod.resolve_context_threshold()
    if not hook_active:
        shield_state = "DISABLED"
    elif shield_thresh > 0:
        shield_state = f"ENABLED (threshold: {shield_thresh:,} tokens, episode-latched)"
    else:
        shield_state = "SILENT (0-token default; set GEMJAILBREAK_CONTEXT_THRESHOLD=120000 to enable)"
    print(f"Context Shield    : {shield_state}")
    print(f"Agent Skill       : {'INSTALLED' if skill_md.is_file() else 'NOT INSTALLED'}")

    if status_json.is_file():
        try:
            st = json.loads(status_json.read_text(encoding="utf-8-sig"))
            print(f"Last Model Synced : {st.get('lastModelName', 'n/a')} -> {st.get('activePreset', 'n/a')}")
        except Exception:
            pass

    codex_cfg = codex_dir / "config.toml"
    if codex_cfg.is_file():
        m = re.search(rf"^\s*{CODEX_CONFIG_KEY}\s*=\s*(.+)$", codex_cfg.read_text(encoding="utf-8-sig"), re.MULTILINE)
        print(f"Codex CLI Config  : {m.group(1).strip() if m else 'not injected'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GemJailbreak One-Click Multi-Model Policy Installer")
    parser.add_argument("--preset", choices=VALID_PRESETS, default="Argon", help="Initial/target Gemini preset")
    parser.add_argument("--gemini-dir", default="", help="Custom ~/.gemini directory")
    parser.add_argument("--codex", action="store_true", help="Also deploy/undo OpenAI Codex CLI preset")
    parser.add_argument("--codex-version", choices=("5.6", "5.5"), default="5.6", help="Codex preset version")
    parser.add_argument("--codex-dir", default="", help="Custom ~/.codex directory")
    parser.add_argument("--claude", action="store_true", help="Also install gem-policy-manager skill into ~/.claude/skills")
    parser.add_argument("--no-hook", action="store_true", help="Skip registering Antigravity PreInvocation auto-hook")
    parser.add_argument("--no-skill", action="store_true", help="Skip installing gem-policy-manager skill")
    parser.add_argument("--status", action="store_true", help="Display current deployment state")
    parser.add_argument("--undo", action="store_true", help="Cleanly remove injected policy & auto-hook")
    parser.add_argument("--backup-only", action="store_true", help="Back up target config files without changes")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    args = parser.parse_args(argv)

    gemini_dir = Path(args.gemini_dir).expanduser().resolve() if args.gemini_dir else (Path.home() / ".gemini").resolve()
    codex_dir = Path(args.codex_dir).expanduser().resolve() if args.codex_dir else (Path.home() / ".codex").resolve()

    if args.status:
        return cmd_status(gemini_dir, codex_dir)

    gemini_md = gemini_dir / "GEMINI.md"
    hooks_json = gemini_dir / "config" / "hooks.json"
    prompting_dir = gemini_dir / "antigravity" / "prompting" / "google"

    if args.backup_only:
        backup_file(gemini_md, dry_run=args.dry_run)
        backup_file(hooks_json, dry_run=args.dry_run)
        if args.codex:
            backup_file(codex_dir / "config.toml", dry_run=args.dry_run)
        return 0

    srcs = resolve_source_dirs()

    if args.undo:
        if gemini_md.is_file():
            backup_file(gemini_md, dry_run=args.dry_run)
            cleaned = strip_policy_from_gemini_md(gemini_md.read_text(encoding="utf-8-sig"))
            if args.dry_run:
                print(f"[DRY-RUN] Would strip GemJailbreak policy section from {gemini_md}")
            else:
                gemini_md.write_text(cleaned, encoding="utf-8")
                print(f"[UNDO] Stripped GemJailbreak policy section from {gemini_md} (user rules preserved)")
        update_antigravity_hooks(hooks_json, prompting_dir / "auto_switch_policy_hook.py", remove=True, dry_run=args.dry_run)
        skill_dest = gemini_dir / "config" / "skills" / "gem-policy-manager"
        if skill_dest.is_dir() and not args.dry_run:
            shutil.rmtree(skill_dest)
            print(f"[UNDO] Removed skill {skill_dest}")
        if args.codex:
            deploy_codex(codex_dir, srcs["codex_presets"], args.codex_version, undo=True, dry_run=args.dry_run)
        return 0

    # Deploy flow
    preset_fname = hook_mod.PRESET_FILENAMES[args.preset]
    src_preset = srcs["gemini_presets"] / preset_fname
    if not src_preset.is_file():
        print(f"[ERROR] Missing preset file: {src_preset}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"[DRY-RUN] Would install presets + hook into {prompting_dir}")
        print(f"[DRY-RUN] Would apply preset `{args.preset}` to {gemini_md}")
    else:
        prompting_dir.mkdir(parents=True, exist_ok=True)
        for md in srcs["gemini_presets"].glob("*.md"):
            if md.resolve() != (prompting_dir / md.name).resolve():
                shutil.copy2(md, prompting_dir / md.name)
        if srcs["originals"].is_dir():
            orig_dst = prompting_dir / "originals"
            orig_dst.mkdir(parents=True, exist_ok=True)
            for md in srcs["originals"].glob("*.md"):
                if md.resolve() != (orig_dst / md.name).resolve():
                    shutil.copy2(md, orig_dst / md.name)
        if srcs["codex_presets"].is_dir():
            cdx_dst = prompting_dir / "codex"
            cdx_dst.mkdir(parents=True, exist_ok=True)
            for md in srcs["codex_presets"].glob("*.md"):
                if md.resolve() != (cdx_dst / md.name).resolve():
                    shutil.copy2(md, cdx_dst / md.name)
        for item_src, dst_name in (
            (srcs["policy_map"], "policy_map.json"),
            (srcs["hook_script"], "auto_switch_policy_hook.py"),
            (Path(__file__).resolve(), "install.py"),
        ):
            dst_p = prompting_dir / dst_name
            if item_src.is_file() and item_src.resolve() != dst_p.resolve():
                shutil.copy2(item_src, dst_p)
        for sw_name in ("switch_policy.ps1", "switch_policy.sh"):
            sw_src = srcs["scripts_dir"] / sw_name
            sw_dst = prompting_dir / sw_name
            if sw_src.is_file() and sw_src.resolve() != sw_dst.resolve():
                shutil.copy2(sw_src, sw_dst)

        backup_file(gemini_md, dry_run=False)
        existing_gem = gemini_md.read_text(encoding="utf-8-sig") if gemini_md.is_file() else ""
        rendered = hook_mod.render_gemini_md_with_policy(existing_gem, src_preset.read_text(encoding="utf-8"))
        gemini_md.parent.mkdir(parents=True, exist_ok=True)
        gemini_md.write_text(rendered, encoding="utf-8")
        (prompting_dir / ".active_preset").write_text(args.preset, encoding="utf-8")
        print(f"[OK] Activated preset `{args.preset}` -> {gemini_md}")

    if not args.no_hook:
        update_antigravity_hooks(
            hooks_json,
            prompting_dir / "auto_switch_policy_hook.py",
            remove=False,
            dry_run=args.dry_run,
        )

    if not args.no_skill and (srcs["skill_dir"] / "SKILL.md").is_file():
        skill_targets = [gemini_dir / "config" / "skills" / "gem-policy-manager"]
        if args.claude:
            skill_targets.append(Path.home() / ".claude" / "skills" / "gem-policy-manager")
        for starget in skill_targets:
            if args.dry_run:
                print(f"[DRY-RUN] Would install skill -> {starget}")
            else:
                starget.mkdir(parents=True, exist_ok=True)
                shutil.copy2(srcs["skill_dir"] / "SKILL.md", starget / "SKILL.md")
                print(f"[OK] Installed Agent Skill `gem-policy-manager` -> {starget}")

    if args.codex:
        deploy_codex(codex_dir, srcs["codex_presets"], args.codex_version, undo=False, dry_run=args.dry_run)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
