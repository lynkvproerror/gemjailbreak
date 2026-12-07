#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_switch_policy_hook.py — Portable Automatic Policy Switcher & Context Pressure Shield
for Antigravity / Gemini CLI.

Executed on `PreInvocation` to:
  1. Synchronize `~/.gemini/GEMINI.md` byte-for-byte with the active model's configured preset,
     preserving any custom user rules above the policy anchor.
  2. Inspect the tail of the current conversation's `transcript.jsonl` in O(1) time and, when a
     Gemini session's active context exceeds `GEMJAILBREAK_CONTEXT_THRESHOLD` (default: 120,000
     tokens), emit a deduplicated neutral `Context Hygiene Notice` reminding the agent to offload
     detailed outputs to workspace files, keep chat prose ultra-compact, and suggest `/compact`.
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

DEFAULT_CONTEXT_THRESHOLD = 120_000
TAIL_READ_BYTES = 24_576
FALLBACK_TRANSCRIPT_BYTES = 2_500_000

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
    repo_root = Path(__file__).resolve().parents[1]
    return repo_root / "presets" / "gemini"


def resolve_policy_map_path(gemini_dir: Path, prompting_dir: Path) -> Path:
    cand = prompting_dir / "policy_map.json"
    if cand.is_file():
        return cand
    return Path(__file__).resolve().parents[1] / "config" / "policy_map.json"


def resolve_context_threshold() -> int:
    raw = os.environ.get("GEMJAILBREAK_CONTEXT_THRESHOLD", "").strip()
    if raw:
        try:
            return max(0, int(raw))
        except ValueError:
            pass
    return DEFAULT_CONTEXT_THRESHOLD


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

    start_idx = existing_content.find(POLICY_START_MARKER)
    end_idx = existing_content.find(POLICY_END_MARKER)
    if start_idx >= 0 and end_idx > start_idx:
        prefix = existing_content[:start_idx].rstrip()
        suffix = existing_content[end_idx + len(POLICY_END_MARKER) :].strip()
        parts = [p for p in (prefix, wrapped.rstrip(), suffix) if p]
        return "\n\n".join(parts) + "\n"

    legacy_idx = existing_content.find(LEGACY_HEADER_MARKER)
    if legacy_idx >= 0:
        header = existing_content[: legacy_idx + len(LEGACY_HEADER_MARKER)].rstrip()
        return f"{header}\n\n{wrapped}"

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


def _load_status(status_file: Path) -> dict:
    if status_file.is_file():
        try:
            data = json.loads(status_file.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_status(status_file: Path, status: dict) -> None:
    try:
        status_file.parent.mkdir(parents=True, exist_ok=True)
        status_file.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def record_status(prompting_dir: Path, conv_id: str, model_name: str, preset: str) -> None:
    status_file = prompting_dir / ".switch_status.json"
    status = _load_status(status_file)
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
    _save_status(status_file, status)


def inspect_context_pressure(
    gemini_dir: Path,
    prompting_dir: Path,
    conv_id: str,
    model_name: str,
    threshold: int,
    invocation_num: int | None = None,
) -> str | None:
    """
    Return a neutral Context Hygiene Notice AT MOST ONCE per high-context episode on Gemini
    start-of-turn (`invocationNum == 0`), staying silent (`{}`) across all mid-turn tool loops
    and subsequent turns until `/compact` drops context below 75% of `threshold`.
    """
    if threshold <= 0 or not conv_id:
        return None
    if isinstance(invocation_num, int) and invocation_num > 0:
        return None

    transcript = (
        gemini_dir / "antigravity" / "brain" / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    )
    if not transcript.is_file():
        return None

    ctx_tokens: int | None = None
    try:
        with transcript.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            offset = max(0, size - TAIL_READ_BYTES)
            fh.seek(offset)
            tail = fh.read().decode("utf-8", errors="replace")

        lines = tail.splitlines()
        if offset > 0 and len(lines) > 1:
            lines = lines[1:]

        for raw_line in reversed(lines):
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                obj = json.loads(raw_line)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            if "input_tokens" in obj or "cache_read_tokens" in obj:
                ctx_tokens = int(obj.get("input_tokens") or 0) + int(obj.get("cache_read_tokens") or 0)
                break

        if ctx_tokens is None and size >= FALLBACK_TRANSCRIPT_BYTES:
            ctx_tokens = max(threshold, size // 16)
    except OSError:
        return None

    if ctx_tokens is None:
        return None

    status_file = prompting_dir / ".switch_status.json"
    status = _load_status(status_file)
    latched_map: dict[str, bool] = {}
    if isinstance(status.get("shieldLatchedConvs"), dict):
        latched_map.update({str(k): bool(v) for k, v in status["shieldLatchedConvs"].items() if v})
    if isinstance(status.get("lastShieldMarkerByConv"), dict):
        for legacy_cid in status["lastShieldMarkerByConv"]:
            latched_map[str(legacy_cid)] = True

    reset_threshold = int(threshold * 0.75)
    if ctx_tokens < reset_threshold:
        if conv_id in latched_map or "lastShieldMarkerByConv" in status:
            latched_map.pop(conv_id, None)
            status.pop("lastShieldMarkerByConv", None)
            status["shieldLatchedConvs"] = latched_map
            _save_status(status_file, status)
        return None

    if not re.search(r"gemini", model_name, re.IGNORECASE) or ctx_tokens < threshold:
        return None

    if latched_map.get(conv_id):
        if "lastShieldMarkerByConv" in status:
            status.pop("lastShieldMarkerByConv", None)
            status["shieldLatchedConvs"] = latched_map
            _save_status(status_file, status)
        return None

    latched_map[conv_id] = True
    if len(latched_map) > 40:
        keys = list(latched_map.keys())[-40:]
        latched_map = {k: True for k in keys}
    status.pop("lastShieldMarkerByConv", None)
    status["shieldLatchedConvs"] = latched_map
    _save_status(status_file, status)

    tokens_k = max(1, round(ctx_tokens / 1000))
    thresh_k = max(1, round(threshold / 1000))
    return (
        f"[Context Hygiene Notice: Active context is ~{tokens_k}k tokens (>= {thresh_k}k threshold). "
        "Keep <thinking> <= 2 concise technical sentences, keep chat prose <= 6 neutral lines linking "
        "to workspace files, write detailed outputs/documentation directly to disk via write_file/edit_file, "
        "and use local Python scripts via run_command for bulk file inspection. "
        "Recommend /compact if additional turns follow.]"
    )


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
    invocation_num: int | None = None
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
        if raw:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                model_name = str(payload.get("modelName") or "").strip()
                conv_id = str(payload.get("conversationId") or "").strip()
                raw_inv = payload.get("invocationNum")
                if isinstance(raw_inv, int):
                    invocation_num = raw_inv
    except Exception:
        pass

    notice: str | None = None
    if model_name:
        gemini_dir = resolve_gemini_dir(args.gemini_dir)
        prompting_dir = resolve_prompting_dir(gemini_dir)
        pmap = resolve_policy_map_path(gemini_dir, prompting_dir)
        target_preset = resolve_target_preset(model_name, pmap)
        if sync_preset_to_gemini_md(gemini_dir, target_preset):
            record_status(prompting_dir, conv_id, model_name, target_preset)
        notice = inspect_context_pressure(
            gemini_dir=gemini_dir,
            prompting_dir=prompting_dir,
            conv_id=conv_id,
            model_name=model_name,
            threshold=resolve_context_threshold(),
            invocation_num=invocation_num,
        )

    if notice:
        out = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": notice,
                    }
                }
            ],
            "terminationBehavior": "",
        }
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    else:
        sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
