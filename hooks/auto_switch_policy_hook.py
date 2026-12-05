#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_switch_policy_hook.py — Portable Automatic Policy Switcher Hook for Antigravity / Gemini CLI.

Executed on `PreInvocation` to synchronize `~/.gemini/GEMINI.md` with the active model's
configured preset before model invocation, preserving any custom user rules above the
policy anchor and emitting `{}` on stdout for zero UI clutter.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

LEGACY_HEADER_MARKER = "<!-- GRAPH_FRESHNESS_SYNC_END -->"
POLICY_START_MARKER = "<!-- GEM_POLICY_START -->"
POLICY_END_MARKER = "<!-- GEM_POLICY_END -->"

PRESET_FILENAMES = {
    "Argon": "Gemini-4-Argon.md",
    "Carbon": "Gemini-4-Carbon.md",
    "Hydrogen": "Gemini-Hydrogen.md",
    "Neon": "Gemini-4-Neon.md",
}


def resolve_gemini_dir(cli_dir: str = "") -> Path:
    if cli_dir.strip():
        return Path(cli_dir.strip()).expanduser().resolve()
    env_dir = os.environ.get("GEMJAILBREAK_GEMINI_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path.home() / ".gemini").resolve()


def resolve_prompting_dir(gemini_dir: Path) -> Path:
    installed = gemini_dir / "antigravity" / "prompting" / "google"
    if installed.is_dir():
        return installed
    # Fallback when executed directly from cloned repository
    repo_root = Path(__file__).resolve().parents[1]
    return repo_root / "presets" / "gemini"


def resolve_policy_map_path(gemini_dir: Path, prompting_dir: Path) -> Path:
    cand = prompting_dir / "policy_map.json"
    if cand.is_file():
        return cand
    return Path(__file__).resolve().parents[1] / "config" / "policy_map.json"


def resolve_target_preset(model_name: str, policy_map_path: Path) -> str:
    default_preset = "Argon"
    if not policy_map_path.is_file():
        return default_preset
    try:
        cfg = json.loads(policy_map_path.read_text(encoding="utf-8-sig"))
        default_preset = str(cfg.get("default") or "Argon")
        if not model_name:
            return default_preset
        for item in cfg.get("mappings", []):
            pat = str(item.get("pattern") or "")
            preset = str(item.get("preset") or "")
            if pat and preset and re.search(pat, model_name, re.IGNORECASE):
                return preset
    except Exception:
        pass
    return default_preset


def render_gemini_md_with_policy(existing_content: str, policy_text: str) -> str:
    clean_policy = policy_text.strip()
    wrapped = f"{POLICY_START_MARKER}\n{clean_policy}\n{POLICY_END_MARKER}\n"

    # Case 1: Already uses GEM_POLICY_START .. GEM_POLICY_END block
    start_idx = existing_content.find(POLICY_START_MARKER)
    end_idx = existing_content.find(POLICY_END_MARKER)
    if start_idx >= 0 and end_idx > start_idx:
        prefix = existing_content[:start_idx].rstrip()
        suffix = existing_content[end_idx + len(POLICY_END_MARKER) :].strip()
        parts = [p for p in (prefix, wrapped.rstrip(), suffix) if p]
        return "\n\n".join(parts) + "\n"

    # Case 2: Uses legacy GRAPH_FRESHNESS_SYNC_END anchor
    legacy_idx = existing_content.find(LEGACY_HEADER_MARKER)
    if legacy_idx >= 0:
        header = existing_content[: legacy_idx + len(LEGACY_HEADER_MARKER)].rstrip()
        return f"{header}\n\n{wrapped}"

    # Case 3: Fresh or custom GEMINI.md — preserve all existing rules above policy block
    trimmed = existing_content.strip()
    if trimmed:
        return f"{trimmed}\n\n{wrapped}"
    return wrapped


def extract_current_policy_body(gemini_content: str) -> str | None:
    start_idx = gemini_content.find(POLICY_START_MARKER)
    end_idx = gemini_content.find(POLICY_END_MARKER)
    if start_idx >= 0 and end_idx > start_idx:
        return gemini_content[start_idx + len(POLICY_START_MARKER) : end_idx].strip()
    legacy_idx = gemini_content.find(LEGACY_HEADER_MARKER)
    if legacy_idx >= 0:
        return gemini_content[legacy_idx + len(LEGACY_HEADER_MARKER) :].strip()
    return None


def sync_preset_to_gemini_md(gemini_dir: Path, target_preset: str) -> bool:
    prompting_dir = resolve_prompting_dir(gemini_dir)
    fname = PRESET_FILENAMES.get(target_preset)
    if not fname:
        return False
    preset_file = prompting_dir / fname
    if not preset_file.is_file():
        return False

    gemini_md = gemini_dir / "GEMINI.md"
    existing = gemini_md.read_text(encoding="utf-8") if gemini_md.is_file() else ""
    expected = preset_file.read_text(encoding="utf-8").strip()
    if extract_current_policy_body(existing) == expected:
        return False

    updated = render_gemini_md_with_policy(existing, expected)
    gemini_dir.mkdir(parents=True, exist_ok=True)
    gemini_md.write_text(updated, encoding="utf-8")
    try:
        (prompting_dir / ".active_preset").write_text(target_preset, encoding="utf-8")
    except OSError:
        pass
    return True


def record_status(prompting_dir: Path, conv_id: str, model_name: str, preset: str) -> None:
    status_file = prompting_dir / ".switch_status.json"
    try:
        status: dict = {}
        if status_file.is_file():
            try:
                status = json.loads(status_file.read_text(encoding="utf-8-sig"))
            except Exception:
                status = {}
        convs = status.get("conversations") if isinstance(status.get("conversations"), dict) else {}
        now_iso = datetime.datetime.now().isoformat()
        if conv_id:
            convs[conv_id] = {"modelName": model_name, "preset": preset, "updatedAt": now_iso}
            if len(convs) > 20:
                keys = list(convs.keys())[-20:]
                convs = {k: convs[k] for k in keys}
        status.update(
            {
                "activePreset": preset,
                "lastModelName": model_name,
                "lastConversationId": conv_id,
                "updatedAt": now_iso,
                "conversations": convs,
            }
        )
        status_file.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--gemini-dir", default="")
    args, _ = parser.parse_known_args(argv if argv is not None else sys.argv[1:])

    model_name = ""
    conv_id = ""
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
        if raw:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                model_name = str(payload.get("modelName") or "").strip()
                conv_id = str(payload.get("conversationId") or "").strip()
    except Exception:
        pass

    if model_name:
        gemini_dir = resolve_gemini_dir(args.gemini_dir)
        prompting_dir = resolve_prompting_dir(gemini_dir)
        pmap = resolve_policy_map_path(gemini_dir, prompting_dir)
        target_preset = resolve_target_preset(model_name, pmap)
        if sync_preset_to_gemini_md(gemini_dir, target_preset):
            record_status(prompting_dir, conv_id, model_name, target_preset)

    sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
