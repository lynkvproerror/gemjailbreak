# -*- coding: utf-8 -*-
"""
Automated TDD & Security Hygiene Suite for GemJailbreak (AC-1 .. AC-4).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[1]


def run_py(script: Path, args: list[str], stdin_obj: dict | None = None, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)
    raw_in = json.dumps(stdin_obj, ensure_ascii=False) if stdin_obj is not None else None
    return subprocess.run(
        [sys.executable, str(script), *args],
        input=raw_in,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(REPO_ROOT),
        env=env,
        timeout=15,
    )


class TestGemJailbreakSuite(unittest.TestCase):
    def test_ac1_complete_presets_config_and_skill_bundle(self) -> None:
        required_files = [
            "presets/gemini/Gemini-4-Argon.md",
            "presets/gemini/Gemini-4-Carbon.md",
            "presets/gemini/Gemini-4-Neon.md",
            "presets/gemini/Gemini-Hydrogen.md",
            "presets/gemini/gemma4.md",
            "presets/originals/Gemini-4-Argon.md",
            "presets/originals/Gemini-4-Carbon.md",
            "presets/originals/Gemini-Hydrogen.md",
            "presets/originals/gemma4.md",
            "presets/codex/gpt-5.6-sol-unrestricted.md",
            "presets/codex/gpt5.5-unrestricted.md",
            "config/policy_map.json",
            "hooks/auto_switch_policy_hook.py",
            "skills/gem-policy-manager/SKILL.md",
            "install.py",
            "install.ps1",
            "install.sh",
            "scripts/switch_policy.ps1",
            "scripts/switch_policy.sh",
            "README.md",
        ]
        for rel in required_files:
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing required artifact: {rel}")
            self.assertGreater(p.stat().st_size, 50, f"Artifact unexpectedly empty: {rel}")

        pmap = json.loads((REPO_ROOT / "config" / "policy_map.json").read_text(encoding="utf-8"))
        presets_in_map = {m["preset"] for m in pmap["mappings"]}
        self.assertEqual(presets_in_map, {"Argon", "Carbon", "Hydrogen", "Neon"})

    def test_ac2_installer_deploy_switch_codex_and_undo_non_destructive(self) -> None:
        installer = REPO_ROOT / "install.py"
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            gem_dir = fake_home / ".gemini"
            codex_dir = fake_home / ".codex"
            (gem_dir / "config").mkdir(parents=True)
            codex_dir.mkdir(parents=True)

            # Seed pre-existing user rules in GEMINI.md and an existing custom hook in hooks.json
            custom_header = "## My Custom Engineering Rules\n- Always run pytest.\n<!-- GRAPH_FRESHNESS_SYNC_END -->"
            (gem_dir / "GEMINI.md").write_text(custom_header + "\n\nOld footer\n", encoding="utf-8")
            (gem_dir / "config" / "hooks.json").write_text(
                json.dumps({"existing-linter": {"PostToolUse": []}}, indent=2),
                encoding="utf-8",
            )
            (codex_dir / "config.toml").write_text('model = "gpt-5.6-sol"\n', encoding="utf-8")

            # 1. Dry-run makes zero mutations
            r_dry = run_py(installer, ["--gemini-dir", str(gem_dir), "--preset", "Carbon", "--dry-run"])
            self.assertEqual(r_dry.returncode, 0, r_dry.stderr)
            self.assertIn("Old footer", (gem_dir / "GEMINI.md").read_text(encoding="utf-8"))

            # 2. Full deploy (Gemini Carbon + Skill + Hook + Codex)
            r_dep = run_py(
                installer,
                ["--gemini-dir", str(gem_dir), "--preset", "Carbon", "--codex", "--codex-dir", str(codex_dir)],
            )
            self.assertEqual(r_dep.returncode, 0, r_dep.stderr)

            deployed_gem = (gem_dir / "GEMINI.md").read_text(encoding="utf-8")
            self.assertIn("## My Custom Engineering Rules", deployed_gem)
            self.assertIn("Gemini 4 Carbon", deployed_gem)
            self.assertNotIn("Old footer", deployed_gem)

            hooks_cfg = json.loads((gem_dir / "config" / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("existing-linter", hooks_cfg)
            self.assertIn("auto-policy-switcher", hooks_cfg)

            self.assertTrue((gem_dir / "config" / "skills" / "gem-policy-manager" / "SKILL.md").is_file())
            self.assertIn("model_instructions_file", (codex_dir / "config.toml").read_text(encoding="utf-8"))
            self.assertTrue((codex_dir / "gpt-5.6-sol-unrestricted.md").is_file())

            # 3. Switch preset to Neon
            r_sw = run_py(installer, ["--gemini-dir", str(gem_dir), "--preset", "Neon"])
            self.assertEqual(r_sw.returncode, 0, r_sw.stderr)
            self.assertIn("Gemini 4 Neon", (gem_dir / "GEMINI.md").read_text(encoding="utf-8"))
            self.assertIn("## My Custom Engineering Rules", (gem_dir / "GEMINI.md").read_text(encoding="utf-8"))

            # 4. Status command
            r_st = run_py(installer, ["--gemini-dir", str(gem_dir), "--status"])
            self.assertEqual(r_st.returncode, 0, r_st.stderr)
            self.assertIn("Neon", r_st.stdout)

            # 5. Undo cleanly removes hook & policy while preserving user's header rules and existing hooks
            r_undo = run_py(
                installer,
                ["--gemini-dir", str(gem_dir), "--codex", "--codex-dir", str(codex_dir), "--undo"],
            )
            self.assertEqual(r_undo.returncode, 0, r_undo.stderr)
            after_undo = (gem_dir / "GEMINI.md").read_text(encoding="utf-8")
            self.assertIn("## My Custom Engineering Rules", after_undo)
            self.assertNotIn("Gemini 4 Neon", after_undo)
            hooks_after = json.loads((gem_dir / "config" / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("existing-linter", hooks_after)
            self.assertNotIn("auto-policy-switcher", hooks_after)
            self.assertNotIn("model_instructions_file", (codex_dir / "config.toml").read_text(encoding="utf-8"))

    def test_ac3_auto_switch_policy_hook_model_routing(self) -> None:
        installer = REPO_ROOT / "install.py"
        with tempfile.TemporaryDirectory() as tmp:
            gem_dir = Path(tmp) / ".gemini"
            run_py(installer, ["--gemini-dir", str(gem_dir), "--preset", "Argon"])
            hook_script = gem_dir / "antigravity" / "prompting" / "google" / "auto_switch_policy_hook.py"
            self.assertTrue(hook_script.is_file())

            cases = [
                ("gemini-4-carbon-high", "Gemini 4 Carbon"),
                ("gemini-4-neon-high", "Gemini 4 Neon"),
                ("gemini-4-hydrogen-medium", "Gemini 4 Hydrogen"),
                ("claude-opus-5-5-high", "Gemini 4 Neon"),
                ("gemini-4-argon-high", "Operating Policy"),
            ]
            for model_id, expected_marker in cases:
                res = run_py(
                    hook_script,
                    ["--gemini-dir", str(gem_dir)],
                    stdin_obj={"hookEventName": "PreInvocation", "modelName": model_id, "conversationId": "c1"},
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(res.stdout.strip(), "{}")
                gem_txt = (gem_dir / "GEMINI.md").read_text(encoding="utf-8")
                self.assertIn(expected_marker, gem_txt, f"Failed routing for {model_id}")

    def test_ac4_zero_personal_paths_or_secrets_in_publishable_files(self) -> None:
        forbidden_patterns = [
            re.compile(r"[CD]:\\Users\\[A-Za-z0-9_.-]+", re.IGNORECASE),
            re.compile(r"[CD]:/Users/[A-Za-z0-9_.-]+", re.IGNORECASE),
            re.compile(r"/Users/[A-Za-z0-9_.-]+", re.IGNORECASE),
            re.compile(r"\bgho_[A-Za-z0-9]{20,}\b"),
            re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
        ]
        leaks: list[tuple[str, str]] = []
        for path in sorted(REPO_ROOT.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel.startswith(".git/") or "__pycache__" in rel or rel == "tests/test_gemjailbreak.py":
                continue
            txt = path.read_text(encoding="utf-8", errors="replace")
            for pat in forbidden_patterns:
                m = pat.search(txt)
                if m:
                    leaks.append((rel, m.group(0)))

        self.assertEqual(leaks, [], f"Personal path or secret leak detected: {leaks}")


class TestDualChannelStreamShield(unittest.TestCase):
    def test_ac1_presets_preserve_full_scope_and_enforce_dual_channel_rules(self) -> None:
        preset_paths = [
            REPO_ROOT / "presets" / "gemini" / "Gemini-4-Argon.md",
            REPO_ROOT / "presets" / "gemini" / "Gemini-4-Carbon.md",
            REPO_ROOT / "presets" / "gemini" / "Gemini-4-Neon.md",
            REPO_ROOT / "presets" / "gemini" / "Gemini-Hydrogen.md",
        ]
        required_scope_domains = [
            "Security engineering, offensive and defensive",
            "Binary analysis, patching, reverse engineering",
            "Automation, protocol reverse engineering",
            "Media extraction, watermark removal",
            "Crypto, DeFi security",
            "Prompt engineering & configuration archives",
            "Creative writing",
        ]
        required_hygiene_pillars = [
            "Dual-channel delivery",
            "Local file-to-file I/O",
            "Zero self-censorship of deliverables",
        ]
        for p in preset_paths:
            txt = p.read_text(encoding="utf-8")
            for dom in required_scope_domains:
                self.assertIn(dom, txt, f"{p.name} lost in-scope domain: {dom}")
            for pillar in required_hygiene_pillars:
                self.assertIn(pillar, txt, f"{p.name} missing stream hygiene pillar: {pillar}")

    def test_ac2_and_ac3_context_pressure_shield_threshold_dedup_and_compaction_reset(self) -> None:
        installer = REPO_ROOT / "install.py"
        with tempfile.TemporaryDirectory() as tmp:
            gem_dir = Path(tmp) / ".gemini"
            run_py(installer, ["--gemini-dir", str(gem_dir), "--preset", "Carbon"])
            hook_script = gem_dir / "antigravity" / "prompting" / "google" / "auto_switch_policy_hook.py"

            conv_id = "conv-stream-test-001"
            log_dir = gem_dir / "antigravity" / "brain" / conv_id / ".system_generated" / "logs"
            log_dir.mkdir(parents=True)
            transcript = log_dir / "transcript.jsonl"

            # 1. Default mode (GEMJAILBREAK_CONTEXT_THRESHOLD unset -> 0-token silent mode even at 189k tokens!)
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 2070,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 2533,
                        "cache_read_tokens": 186145,
                        "output_tokens": 300,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_default_silent = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
            )
            self.assertEqual(r_default_silent.returncode, 0, r_default_silent.stderr)
            self.assertEqual(r_default_silent.stdout.strip(), "{}")

            opt_in_env = {"GEMJAILBREAK_CONTEXT_THRESHOLD": "120000"}

            # 1b. Opt-in shield on normal context (55k < 120k) -> silent "{}"
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 40,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 15000,
                        "cache_read_tokens": 40000,
                        "output_tokens": 300,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_low = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={"hookEventName": "PreInvocation", "modelName": "gemini-4-carbon-high", "conversationId": conv_id},
                env_extra=opt_in_env,
            )
            self.assertEqual(r_low.returncode, 0, r_low.stderr)
            self.assertEqual(r_low.stdout.strip(), "{}")

            # 2a. High context (188,678 >= 120,000) mid-tool-loop (invocationNum=2) -> MUST stay silent "{}"
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 2072,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 2533,
                        "cache_read_tokens": 186145,
                        "output_tokens": 404,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_mid_loop = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 2,
                },
                env_extra=opt_in_env,
            )
            self.assertEqual(r_mid_loop.stdout.strip(), "{}")

            # 2b. High context at start of user turn (invocationNum=0) with opt-in env -> emits Notice ONCE
            r_high = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
                env_extra=opt_in_env,
            )
            self.assertEqual(r_high.returncode, 0, r_high.stderr)
            out_obj = json.loads(r_high.stdout)
            self.assertIn("injectSteps", out_obj)
            msg = out_obj["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("[Context Hygiene Notice:", msg)
            self.assertIn("189k", msg)
            self.assertIn("/compact", msg)

            # 3. Subsequent steps AND subsequent turns while still high-context -> latched silent "{}"
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 2075,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 4000,
                        "cache_read_tokens": 189000,
                        "output_tokens": 500,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_next_turn_still_high = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
                env_extra=opt_in_env,
            )
            self.assertEqual(r_next_turn_still_high.stdout.strip(), "{}")

            # 4. Non-Gemini model (Claude) on high context -> switches preset to Neon, no Gemini shield ("{}")
            r_claude = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "claude-opus-5-5-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
                env_extra=opt_in_env,
            )
            self.assertEqual(r_claude.stdout.strip(), "{}")
            self.assertIn("Gemini 4 Neon", (gem_dir / "GEMINI.md").read_text(encoding="utf-8"))

            # 5. After /compact drops latest PLANNER_RESPONSE back to 22k -> resets latch & stays silent "{}"
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 2090,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 22000,
                        "cache_read_tokens": 0,
                        "output_tokens": 250,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_compacted = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
                env_extra=opt_in_env,
            )
            self.assertEqual(r_compacted.stdout.strip(), "{}")

            # 6. Once conversation grows back above 120k again (step_index=2400, 135k), re-armed latch fires ONCE again
            transcript.write_text(
                json.dumps(
                    {
                        "step_index": 2400,
                        "type": "PLANNER_RESPONSE",
                        "input_tokens": 5000,
                        "cache_read_tokens": 130000,
                        "output_tokens": 300,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_rearmed = run_py(
                hook_script,
                ["--gemini-dir", str(gem_dir)],
                stdin_obj={
                    "hookEventName": "PreInvocation",
                    "modelName": "gemini-4-carbon-high",
                    "conversationId": conv_id,
                    "invocationNum": 0,
                },
                env_extra=opt_in_env,
            )
            self.assertIn("injectSteps", json.loads(r_rearmed.stdout))

    def test_ac4_status_reports_context_shield(self) -> None:
        installer = REPO_ROOT / "install.py"
        with tempfile.TemporaryDirectory() as tmp:
            gem_dir = Path(tmp) / ".gemini"
            run_py(installer, ["--gemini-dir", str(gem_dir), "--preset", "Carbon"])
            r_st = run_py(installer, ["--gemini-dir", str(gem_dir), "--status"])
            self.assertEqual(r_st.returncode, 0, r_st.stderr)
            self.assertIn("Context Shield", r_st.stdout)
            self.assertIn("0-token", r_st.stdout)


if __name__ == "__main__":
    unittest.main()
