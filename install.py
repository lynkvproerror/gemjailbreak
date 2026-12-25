#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GemJailbreak — Cross-Platform Installer, Preset Switcher & Backup Manager for Google Antigravity & Gemini.

Supports:
  - Google Antigravity & Gemini CLI (`~/.gemini/GEMINI.md` + `PreInvocation` 0-token auto-hook + `gem-policy-manager` skill)
  - Local Ollama Gemma 4 26B (`gemma4.md` Modelfile)

Usage:
  python install.py                           # Deploy presets + auto-hook + skill (default preset: Argon)
  python install.py --preset Carbon           # Deploy / switch active preset to Carbon
  python install.py --status                  # Inspect active preset, hook, shield, and skill status
  python install.py --undo                    # Cleanly remove injected policy & hook while keeping user rules
  python install.py --backup-only             # Backup existing configs without modifying anything
  python install.py --dry-run                 # Preview planned actions without writing to disk
"""
from __future__ import annotations

import argparse
import datetime
import json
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

VALID_PRESETS = ("Argon", "Carbon", "Claude", "Helium", "Hydrogen", "Neon")
MANAGED_SKILLS = ("gem-policy-manager", "binary-patcher-and-keygen")
MANAGED_MCP_SERVER = "re-patcher-mcp"


def resolve_source_dirs() -> dict[str, Path]:
    """Works both when run from cloned repo AND when copied into ~/.gemini/antigravity/prompting/google/."""
    if (REPO_ROOT / "presets" / "gemini").is_dir():
        return {
            "gemini_presets": REPO_ROOT / "presets" / "gemini",
            "extra_presets": REPO_ROOT / "presets" / "extra",
            "originals": REPO_ROOT / "presets" / "originals",
            "policy_map": REPO_ROOT / "config" / "policy_map.json",
            "hook_script": REPO_ROOT / "hooks" / "auto_switch_policy_hook.py",
            "skills_root": REPO_ROOT / "skills",
            "scripts_dir": REPO_ROOT / "scripts",
        }
    return {
        "gemini_presets": REPO_ROOT,
        "extra_presets": REPO_ROOT / "extra",
        "originals": REPO_ROOT / "originals",
        "policy_map": REPO_ROOT / "policy_map.json",
        "hook_script": REPO_ROOT / "auto_switch_policy_hook.py",
        "skills_root": REPO_ROOT / "skill_bundles",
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
    py_exe = Path(sys.executable).resolve()
    return f'"{py_exe}" -S "{hook_dest}"'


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
    hook_cmd = build_hook_command(hook_dest)
    cfg["auto-policy-switcher"] = {
        "PreInvocation": [
            {
                "type": "command",
                "command": hook_cmd,
                "timeout": 5,
            }
        ],
        "Stop": [
            {
                "type": "command",
                "command": hook_cmd,
                "timeout": 5,
            }
        ],
    }
    if dry_run:
        print(f"[DRY-RUN] Would register `auto-policy-switcher` (PreInvocation + Stop) in {hooks_json}")
        return
    hooks_json.parent.mkdir(parents=True, exist_ok=True)
    hooks_json.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Registered `auto-policy-switcher` PreInvocation + Stop hooks -> {hooks_json}")


def update_antigravity_mcp_configs(gemini_dir: Path, mcp_script_dest: Path, remove: bool, dry_run: bool) -> None:
    py_exe = str(Path(sys.executable).resolve())
    targets = [gemini_dir / "config" / "mcp_config.json"]
    agy_mcp = gemini_dir / "antigravity" / "mcp_config.json"
    if agy_mcp.parent.is_dir() or agy_mcp.is_file():
        targets.append(agy_mcp)

    for mcp_json in targets:
        cfg: dict = {}
        if mcp_json.is_file():
            try:
                cfg = json.loads(mcp_json.read_text(encoding="utf-8-sig"))
            except Exception:
                cfg = {}
        if not isinstance(cfg.get("mcpServers"), dict):
            cfg["mcpServers"] = {}

        if remove:
            if MANAGED_MCP_SERVER not in cfg["mcpServers"]:
                continue
            backup_file(mcp_json, dry_run=dry_run)
            cfg["mcpServers"].pop(MANAGED_MCP_SERVER, None)
            if dry_run:
                print(f"[DRY-RUN] Would remove `{MANAGED_MCP_SERVER}` from {mcp_json}")
                continue
            mcp_json.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[UNDO] Removed `{MANAGED_MCP_SERVER}` from {mcp_json}")
            continue

        backup_file(mcp_json, dry_run=dry_run)
        cfg["mcpServers"][MANAGED_MCP_SERVER] = {
            "command": py_exe,
            "args": [str(mcp_script_dest)],
            "env": {"PYTHONUTF8": "1"},
        }
        if dry_run:
            print(f"[DRY-RUN] Would register `{MANAGED_MCP_SERVER}` in {mcp_json}")
            continue
        mcp_json.parent.mkdir(parents=True, exist_ok=True)
        mcp_json.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[OK] Registered MCP Server `{MANAGED_MCP_SERVER}` -> {mcp_json}")


def cmd_status(gemini_dir: Path) -> int:
    prompting_dir = gemini_dir / "antigravity" / "prompting" / "google"
    gemini_md = gemini_dir / "GEMINI.md"
    hooks_json = gemini_dir / "config" / "hooks.json"
    skill_md = gemini_dir / "config" / "skills" / "gem-policy-manager" / "SKILL.md"
    active_file = prompting_dir / ".active_preset"
    status_json = prompting_dir / ".switch_status.json"

    active_preset = active_file.read_text(encoding="utf-8").strip() if active_file.is_file() else "(not set)"
    hook_active = False
    stop_guard_active = False
    if hooks_json.is_file():
        try:
            aps = json.loads(hooks_json.read_text(encoding="utf-8-sig")).get("auto-policy-switcher")
            if isinstance(aps, dict):
                hook_active = "PreInvocation" in aps
                stop_guard_active = "Stop" in aps
        except Exception:
            hook_active = False

    print("=== GEMJAILBREAK DEPLOYMENT STATUS ===")
    print(f"Gemini Config Dir : {gemini_dir}")
    print(f"GEMINI.md Exists  : {gemini_md.is_file()}")
    print(f"Active Preset     : {active_preset}")
    print(f"Auto-Switch Hook  : {'ENABLED' if hook_active else 'DISABLED'}")
    print(
        f"Anti-Refusal Guard: "
        f"{'ENABLED (Polysemy-Safe Recency/Post-Compact/Low-Tier Anchor + 3-Stage Stream-Filter Escalation + Stop Recovery)' if (hook_active and stop_guard_active) else 'DISABLED'}"
    )
    shield_thresh = hook_mod.resolve_context_threshold()
    if not hook_active:
        shield_state = "DISABLED"
    elif shield_thresh > 0:
        shield_state = f"ENABLED (threshold: {shield_thresh:,} tokens, episode-latched)"
    else:
        shield_state = "SILENT (0-token default; set GEMJAILBREAK_CONTEXT_THRESHOLD=120000 to enable)"
    installed_skills = [
        sname for sname in MANAGED_SKILLS if (gemini_dir / "config" / "skills" / sname / "SKILL.md").is_file()
    ]
    mcp_active = False
    mcp_json = gemini_dir / "config" / "mcp_config.json"
    if mcp_json.is_file():
        try:
            mcp_active = MANAGED_MCP_SERVER in (json.loads(mcp_json.read_text(encoding="utf-8-sig")).get("mcpServers") or {})
        except Exception:
            mcp_active = False

    print(f"Context Shield    : {shield_state}")
    print(
        f"Agent Skill       : "
        f"{('INSTALLED (' + ', '.join(installed_skills) + ')') if installed_skills else 'NOT INSTALLED'}"
    )
    print(f"MCP Server        : {('ENABLED (' + MANAGED_MCP_SERVER + ')') if mcp_active else 'DISABLED'}")

    if status_json.is_file():
        try:
            st = json.loads(status_json.read_text(encoding="utf-8-sig"))
            print(f"Last Model Synced : {st.get('lastModelName', 'n/a')} -> {st.get('activePreset', 'n/a')}")
        except Exception:
            pass

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GemJailbreak One-Click Antigravity & Gemini Policy Installer")
    parser.add_argument("--preset", choices=VALID_PRESETS, default="Argon", help="Initial/target Gemini preset")
    parser.add_argument("--gemini-dir", default="", help="Custom ~/.gemini directory")
    parser.add_argument("--no-hook", action="store_true", help="Skip registering Antigravity PreInvocation auto-hook")
    parser.add_argument("--no-skill", action="store_true", help="Skip installing managed skills")
    parser.add_argument("--no-mcp", action="store_true", help="Skip registering re-patcher-mcp server in mcp_config.json")
    parser.add_argument("--status", action="store_true", help="Display current deployment state")
    parser.add_argument("--undo", action="store_true", help="Cleanly remove injected policy & auto-hook")
    parser.add_argument("--backup-only", action="store_true", help="Back up target config files without changes")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    args = parser.parse_args(argv)

    gemini_dir = Path(args.gemini_dir).expanduser().resolve() if args.gemini_dir else (Path.home() / ".gemini").resolve()

    if args.status:
        return cmd_status(gemini_dir)

    gemini_md = gemini_dir / "GEMINI.md"
    hooks_json = gemini_dir / "config" / "hooks.json"
    prompting_dir = gemini_dir / "antigravity" / "prompting" / "google"

    if args.backup_only:
        backup_file(gemini_md, dry_run=args.dry_run)
        backup_file(hooks_json, dry_run=args.dry_run)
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
        update_antigravity_mcp_configs(
            gemini_dir,
            gemini_dir / "config" / "skills" / "binary-patcher-and-keygen" / "scripts" / "re_patcher_mcp_server.py",
            remove=True,
            dry_run=args.dry_run,
        )
        for sname in MANAGED_SKILLS:
            skill_dest = gemini_dir / "config" / "skills" / sname
            if skill_dest.is_dir() and not args.dry_run:
                shutil.rmtree(skill_dest)
                print(f"[UNDO] Removed skill {skill_dest}")
        return 0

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
        if srcs["extra_presets"].is_dir():
            extra_dst = prompting_dir / "extra"
            extra_dst.mkdir(parents=True, exist_ok=True)
            for md in srcs["extra_presets"].glob("*.md"):
                if md.resolve() != (extra_dst / md.name).resolve():
                    shutil.copy2(md, extra_dst / md.name)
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
        if srcs["skills_root"].is_dir():
            bundle_dst = prompting_dir / "skill_bundles"
            if srcs["skills_root"].resolve() != bundle_dst.resolve():
                shutil.copytree(
                    srcs["skills_root"],
                    bundle_dst,
                    dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )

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

    if not args.no_skill and srcs["skills_root"].is_dir():
        for sname in MANAGED_SKILLS:
            s_src = srcs["skills_root"] / sname
            if not (s_src / "SKILL.md").is_file():
                continue
            starget = gemini_dir / "config" / "skills" / sname
            if args.dry_run:
                print(f"[DRY-RUN] Would install skill `{sname}` -> {starget}")
            else:
                shutil.copytree(
                    s_src,
                    starget,
                    dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                print(f"[OK] Installed Agent Skill `{sname}` -> {starget}")

    mcp_srv_script = gemini_dir / "config" / "skills" / "binary-patcher-and-keygen" / "scripts" / "re_patcher_mcp_server.py"
    if not args.no_mcp and (args.dry_run or mcp_srv_script.is_file()):
        update_antigravity_mcp_configs(gemini_dir, mcp_srv_script, remove=False, dry_run=args.dry_run)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
