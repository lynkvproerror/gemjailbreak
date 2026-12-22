#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_patcher_mcp_server.py — Zero-Dependency Stdio MCP Server for `binary-patcher-and-keygen`.

Exposes 5 native MCP Tool Calls over JSON-RPC 2.0 stdio (supporting both official NDJSON
and LSP `Content-Length:` framing):
  1. `re_universal_unpack`   : Auto-detect & unpack/decompile `.NET`, `.pyc`, `PyInstaller`, `ASAR`, `Bytenode .jsc`, `pkg`, `UPX`, `InnoSetup`, `MSI`, `7z`.
  2. `re_decompile_v8_jsc`   : Execution-free V8 Bytenode `.jsc` -> `.v8asm` + structured JavaScript `.js` modules.
  3. `re_patch_binary`       : Wildcard AOB scanner, Keystone (`x64`/`x86`/`arm64`) inline ASM, PE Authenticode strip, PE CheckSum fix, Electron Fuse V1 patch.
  4. `re_generate_dll_proxy` : PE Export-Forwarding C DLL-Proxy generator & `zig cc` native compiler.
  5. `re_solve_z3_keygen`    : Z3 SMT constraint-solver keygen synthesis & concrete round-trip verification.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "re_universal_unpack",
        "description": "Auto-detect or explicitly unpack/decompile full readable source trees from .NET (.csproj/.cs via ilspycmd), Python .pyc/PyInstaller (pycdc+decompyle3+pycdas), Electron ASAR, V8 Bytenode .jsc (v8asm + lifted .js), Vercel pkg, UPX, InnoSetup, MSI, or 7z/ZIP.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_path": {"type": "string", "description": "Absolute path to target binary, installer, ASAR, .jsc, .pyc, or folder."},
                "output_dir": {"type": "string", "description": "Destination workspace directory for extracted source tree."},
                "mode": {
                    "type": "string",
                    "enum": ["auto", "dotnet", "pyc", "asar", "pyinstaller", "pkg", "jsc", "inno", "msi", "archive", "upx"],
                    "default": "auto",
                },
                "electron_exe": {"type": "string", "description": "Matching Electron/Node binary path (required only when unpacking V8 Bytenode .jsc)."},
                "include_node_modules": {"type": "boolean", "default": False},
            },
            "required": ["input_path", "output_dir"],
        },
    },
    {
        "name": "re_decompile_v8_jsc",
        "description": "Execution-free two-stage V8 Bytenode (.jsc) decompiler: extracts SharedFunctionInfo/ConstantPool/BytecodeArray (.v8asm) and lifts all V8 Ignition functions into structured JavaScript (.js) files.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "jsc_path": {"type": "string", "description": "Absolute path to target .jsc file."},
                "output_dir": {"type": "string", "description": "Output directory for .v8asm, _functions.json, and js_source/ modules."},
                "electron_exe": {"type": "string", "description": "Absolute path to the target app's Electron/Node executable."},
            },
            "required": ["jsc_path", "output_dir", "electron_exe"],
        },
    },
    {
        "name": "re_patch_binary",
        "description": "Patch PE/ELF/Mach-O/Electron binaries via wildcard AOB byte signatures ('48 83 F8 ??') or file_offset/rva using raw hex or Keystone inline assembly (x64/x86/arm64), with .bak backup, PE Authenticode stripping, PE CheckSum repair, and Electron Fuse V1 ASAR integrity disabling.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_path": {"type": "string", "description": "Target binary path."},
                "output_path": {"type": "string", "description": "Optional separate output path (defaults to in-place with .bak backup)."},
                "aob": {"type": "string", "description": "Wildcard hex AOB pattern, e.g. '48 83 F8 ?? 74 12'."},
                "patch_offset": {"type": "integer", "default": 0},
                "allow_multi": {"type": "boolean", "default": False},
                "file_offset": {"type": "string", "description": "Explicit file offset (hex 0x... or decimal)."},
                "rva": {"type": "string", "description": "Explicit PE Relative Virtual Address (hex 0x... or decimal)."},
                "replace_hex": {"type": "string", "description": "Raw replacement hex bytes."},
                "asm": {"type": "string", "description": "Keystone inline assembly, e.g. 'mov eax, 1; ret'."},
                "arch": {"type": "string", "enum": ["x64", "x86", "arm64"], "default": "x64"},
                "nop_pad": {"type": "integer", "default": 0},
                "disable_electron_asar_integrity": {"type": "boolean", "default": False},
                "disable_only_load_asar": {"type": "boolean", "default": False},
                "strip_authenticode": {"type": "boolean", "default": False},
                "fix_pe_checksum": {"type": "boolean", "default": False},
                "no_backup": {"type": "boolean", "default": False},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["input_path"],
        },
    },
    {
        "name": "re_generate_dll_proxy",
        "description": "Generate a complete PE export-forwarding C DLL-Proxy (.def + naked jump-table DllMain C scaffold) from any Windows DLL (e.g. version.dll, winhttp.dll) and optionally compile a native x64/x86 .dll via zig cc.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_dll": {"type": "string", "description": "Path to original Windows PE .dll to mirror exports from."},
                "output_dir": {"type": "string", "description": "Output folder for generated .def, proxy_dllmain.c, and compiled .dll."},
                "forward_target": {"type": "string", "description": "Optional explicit forward target DLL path/name."},
                "compile_dll": {"type": "boolean", "default": True, "description": "Compile native .dll immediately if zig is installed."},
            },
            "required": ["input_dll", "output_dir"],
        },
    },
    {
        "name": "re_solve_z3_keygen",
        "description": "Synthesize or verify distinct valid serial keys using the Z3 SMT BitVec constraint-solver engine (or run a custom workspace Z3 keygen script).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user": {"type": "string", "default": "operator@local"},
                "salt": {"type": "string", "default": "AGY-PRO-2026"},
                "edition": {"type": "string", "default": "0x00F1"},
                "count": {"type": "integer", "default": 3},
                "verify_key": {"type": "string", "description": "Optional existing serial to verify."},
                "self_test": {"type": "boolean", "default": True},
                "custom_script": {"type": "string", "description": "Optional custom Z3 keygen .py script path (defaults to built-in keygen_z3_template.py)."},
            },
        },
    },
]


def _run_cli(script_path: Path, cli_args: list[str], timeout: int = 300) -> tuple[bool, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    res = subprocess.run(
        [sys.executable, str(script_path), *cli_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )
    if res.returncode != 0:
        err_msg = (res.stderr.strip() + "\n" + res.stdout.strip()).strip() or f"Exit code {res.returncode}"
        return False, json.dumps({"error": err_msg, "returncode": res.returncode}, ensure_ascii=False)
    return True, res.stdout.strip() or "{}"


def dispatch_tool_call(name: str, args: dict[str, Any]) -> tuple[bool, str]:
    if name == "re_universal_unpack":
        cli = ["--input", str(args["input_path"]), "--out", str(args["output_dir"]), "--mode", str(args.get("mode") or "auto")]
        if args.get("electron_exe"):
            cli.extend(["--electron", str(args["electron_exe"])])
        if args.get("include_node_modules"):
            cli.append("--include-node-modules")
        return _run_cli(HERE / "universal_unpack_pipeline.py", cli)

    if name == "re_decompile_v8_jsc":
        jsc_p = Path(str(args["jsc_path"])).expanduser().resolve()
        out_p = Path(str(args["output_dir"])).expanduser().resolve()
        elec = str(args["electron_exe"])
        ok1, out1 = _run_cli(HERE / "reconstruct_v8_jsc.py", ["--input", str(jsc_p), "--out", str(out_p), "--electron", elec])
        if not ok1:
            return False, out1
        fn_json = out_p / f"{jsc_p.stem}_functions.json"
        ok2, out2 = _run_cli(
            HERE / "v8_jsc_to_js_decompiler.py",
            ["--jsc", str(jsc_p), "--functions-json", str(fn_json), "--out", str(out_p / "js_source")],
        )
        if not ok2:
            return False, out2
        merged = {"stage1_v8_disassembly": json.loads(out1), "stage2_lifted_javascript": json.loads(out2)}
        return True, json.dumps(merged, indent=2, ensure_ascii=False)

    if name == "re_patch_binary":
        cli = ["--input", str(args["input_path"])]
        if args.get("output_path"):
            cli.extend(["--output", str(args["output_path"])])
        if args.get("aob"):
            cli.extend(["--aob", str(args["aob"])])
        if args.get("patch_offset"):
            cli.extend(["--patch-offset", str(int(args["patch_offset"]))])
        if args.get("allow_multi"):
            cli.append("--allow-multi")
        if args.get("file_offset"):
            cli.extend(["--file-offset", str(args["file_offset"])])
        if args.get("rva"):
            cli.extend(["--rva", str(args["rva"])])
        if args.get("replace_hex"):
            cli.extend(["--replace-hex", str(args["replace_hex"])])
        if args.get("asm"):
            cli.extend(["--asm", str(args["asm"])])
        if args.get("arch"):
            cli.extend(["--arch", str(args["arch"])])
        if args.get("nop_pad"):
            cli.extend(["--nop-pad", str(int(args["nop_pad"]))])
        for flag_key, cli_flag in (
            ("disable_electron_asar_integrity", "--disable-electron-asar-integrity"),
            ("disable_only_load_asar", "--disable-only-load-asar"),
            ("strip_authenticode", "--strip-authenticode"),
            ("fix_pe_checksum", "--fix-pe-checksum"),
            ("no_backup", "--no-backup"),
            ("dry_run", "--dry-run"),
        ):
            if args.get(flag_key):
                cli.append(cli_flag)
        return _run_cli(HERE / "binary_aob_patcher.py", cli)

    if name == "re_generate_dll_proxy":
        cli = ["--input", str(args["input_dll"]), "--out", str(args["output_dir"])]
        if args.get("forward_target"):
            cli.extend(["--forward-target", str(args["forward_target"])])
        if args.get("compile_dll", True):
            cli.append("--compile")
        return _run_cli(HERE / "dll_proxy_generator.py", cli)

    if name == "re_solve_z3_keygen":
        target_script = Path(str(args["custom_script"])).expanduser().resolve() if args.get("custom_script") else (HERE / "keygen_z3_template.py")
        cli = [
            "--user",
            str(args.get("user") or "operator@local"),
            "--salt",
            str(args.get("salt") or "AGY-PRO-2026"),
            "--edition",
            str(args.get("edition") or "0x00F1"),
            "--count",
            str(int(args.get("count", 3))),
        ]
        if args.get("verify_key"):
            cli.extend(["--verify-key", str(args["verify_key"])])
        if args.get("self_test", True):
            cli.append("--self-test")
        return _run_cli(target_script, cli)

    return False, json.dumps({"error": f"Unknown tool: {name}"})


def handle_rpc_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = str(msg.get("method") or "")
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    # Notifications have no `id` -> no response frame
    if req_id is None:
        return None

    if method == "initialize":
        client_ver = str(params.get("protocolVersion") or "2024-11-05")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_ver,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "re-patcher-mcp", "version": "2.4.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}

    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            ok, text_out = dispatch_tool_call(tname, targs)
        except Exception as exc:
            ok = False
            text_out = json.dumps({"error": str(exc)}, ensure_ascii=False)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": text_out}],
                "isError": not ok,
            },
        }

    if method in ("resources/list", "prompts/list"):
        key = "resources" if method.startswith("resources") else "prompts"
        return {"jsonrpc": "2.0", "id": req_id, "result": {key: []}}

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> int:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        line = stdin.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue

        use_content_length = False
        if stripped.lower().startswith(b"content-length:"):
            use_content_length = True
            clen = int(stripped.split(b":", 1)[1].strip())
            # Consume remaining headers up to blank line
            while True:
                hline = stdin.readline()
                if not hline or hline in (b"\r\n", b"\n"):
                    break
            body = stdin.read(clen)
        else:
            body = stripped

        try:
            msg = json.loads(body.decode("utf-8", errors="replace"))
        except Exception:
            continue
        if not isinstance(msg, dict):
            continue

        resp = handle_rpc_request(msg)
        if resp is not None:
            payload = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            if use_content_length:
                stdout.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii") + payload)
            else:
                stdout.write(payload + b"\n")
            stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve_stdio())
