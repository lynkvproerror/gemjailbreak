#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
universal_unpack_pipeline.py — Universal Multi-Format Application & Installer Unpacker / Decompiler.

Auto-detects (`--mode auto`) or explicitly extracts full readable source trees from:
  - `dotnet`      : Managed .NET PE (`.dll`/`.exe`) -> full buildable `.csproj` + `.cs` source tree via `ilspycmd`.
  - `pyc`         : Python `.pyc` file or directory -> decompiled `.py` (`pycdc` / `decompyle3`) + full `pycdas` bytecode disassembly.
  - `asar`        : Electron `app.asar` (+ `.unpacked` companion) -> first-party JS source tree + `package_inventory.json`.
  - `pyinstaller` : PyInstaller `.exe` (`MEI` CArchive + `PYZ`) -> entry scripts + extracted `.pyc` -> auto-decompiled `.py` / `.dis`.
  - `pkg`         : Vercel `pkg` snapshot binary -> embedded JS sources & snapshot layout.
  - `jsc`         : V8 Bytenode `.jsc` -> execution-free V8 heap string/constant graph (`--electron <runtime.exe>`).
  - `upx`         : UPX-packed native binary -> unpacked clean binary (`upx -d`).
  - `inno`        : InnoSetup installer `.exe` -> extracted application directory (`innoextract` / `innounp`).
  - `msi`         : Windows Installer `.msi` -> extracted files (`lessmsi x` / `7z`).
  - `archive`     : NSIS / 7z / ZIP / SFX / APK / JAR -> extracted directory (`7z x` or Python `zipfile`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pefile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def _find_tool(name: str, extra_candidates: list[Path] | None = None) -> str | None:
    hit = shutil.which(name)
    if hit:
        return hit
    home = Path.home()
    candidates = list(extra_candidates or []) + [
        home / ".dotnet" / "tools" / f"{name}.exe",
        home / ".dotnet" / "tools" / name,
        home / "AppData" / "Roaming" / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "Scripts" / f"{name}.exe",
        home / "scoop" / "shims" / f"{name}.exe",
        home / "scoop" / "shims" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return None


def _load_app_layers_module():
    here = Path(__file__).resolve().parent
    candidates = [
        here / "unpack_app_layers.py",
        here.parents[1] / "reverse-engineer-anything" / "scripts" / "unpack_app_layers.py",
    ]
    for cand in candidates:
        if cand.is_file():
            import importlib.util

            spec = importlib.util.spec_from_file_location("unpack_app_layers", cand)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    return None


def detect_target_format(target: Path) -> str:
    if target.is_dir():
        if any(target.rglob("*.pyc")):
            return "pyc"
        if (target / "resources" / "app.asar").is_file():
            return "electron_dir"
        return "dir"

    suffix = target.suffix.lower()
    if suffix == ".asar":
        return "asar"
    if suffix == ".pyc":
        return "pyc"
    if suffix == ".jsc":
        return "jsc"
    if suffix == ".msi":
        return "msi"
    if suffix in (".zip", ".7z", ".rar", ".nupkg", ".jar", ".apk", ".xapk"):
        return "archive"

    head = b""
    size = target.stat().st_size
    with target.open("rb") as fh:
        head = fh.read(min(65536, size))
        tail = b""
        if size > 65536:
            fh.seek(max(0, size - 131072))
            tail = fh.read()
        else:
            tail = head

    if head.startswith(b"MZ"):
        # Check PyInstaller MEI magic in tail/overlay
        if b"MEI\x0c\x0b\x0a\x0b\x0e" in tail or b"PYZ\x00" in tail:
            return "pyinstaller"
        if b"Inno Setup Setup Data" in head or b"Inno Setup" in tail:
            return "inno"
        if b"Nullsoft.NSIS" in head or b"NullsoftInst" in head or b"7z\xbc\xaf\x27\x1c" in tail:
            return "archive"
        if b"UPX0" in head or b"UPX1" in head:
            return "upx"
        if b"PAYLOAD_POSITION" in tail or b"prelude.js" in tail:
            return "pkg"
        try:
            pe = pefile.PE(str(target), fast_load=True)
            clr_dir = pe.OPTIONAL_HEADER.DATA_DIRECTORY[14]  # IMAGE_DIRECTORY_ENTRY_COM_DESCRIPTOR
            is_dotnet = bool(clr_dir and clr_dir.VirtualAddress and clr_dir.Size)
            pe.close()
            if is_dotnet:
                return "dotnet"
        except Exception:
            pass
        return "pe_native"

    if head.startswith((b"PK\x03\x04", b"7z\xbc\xaf\x27\x1c")):
        return "archive"
    return "unknown"


def _decompile_single_pyc(pyc_path: Path, dst_base: Path, pycdc_bin: str | None, pycdas_bin: str | None) -> dict:
    dst_base.parent.mkdir(parents=True, exist_ok=True)
    py_out = dst_base.with_suffix(".py")
    dis_out = dst_base.with_suffix(".pycdas.dis")
    decompiled_ok = False

    if pycdc_bin:
        res = subprocess.run([pycdc_bin, str(pyc_path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.stdout.strip():
            py_out.write_text(res.stdout, encoding="utf-8")
            decompiled_ok = "Decompyle incomplete" not in res.stdout and res.returncode == 0

    if not decompiled_ok:
        decompyle3_bin = _find_tool("decompyle3")
        if decompyle3_bin:
            res3 = subprocess.run([decompyle3_bin, str(pyc_path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res3.returncode == 0 and res3.stdout.strip():
                txt = res3.stdout
                marker = "# Embedded file name:"
                if marker in txt:
                    txt = txt[txt.find(marker) :]
                cleaned_lines = [
                    ln
                    for ln in txt.splitlines()
                    if not ln.startswith("Reduce ") and " ::= " not in ln and not ln.strip().startswith("START ::=")
                ]
                py_out.write_text("\n".join(cleaned_lines) + "\n", encoding="utf-8")
                decompiled_ok = True

    if pycdas_bin:
        res_dis = subprocess.run([pycdas_bin, str(pyc_path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res_dis.stdout.strip():
            dis_out.write_text(res_dis.stdout, encoding="utf-8")

    return {
        "pyc": str(pyc_path),
        "py": str(py_out) if py_out.is_file() else None,
        "dis": str(dis_out) if dis_out.is_file() else None,
        "clean_ast": decompiled_ok,
    }


def unpack_pyc_targets(target: Path, out_dir: Path) -> dict:
    pycdc_bin = _find_tool("pycdc")
    pycdas_bin = _find_tool("pycdas")
    out_dir.mkdir(parents=True, exist_ok=True)
    pyc_files = [target] if target.is_file() else sorted(target.rglob("*.pyc"))
    results = []
    for p in pyc_files:
        rel = p.name if target.is_file() else p.relative_to(target)
        dst_base = out_dir / rel
        results.append(_decompile_single_pyc(p, dst_base, pycdc_bin, pycdas_bin))
    return {
        "pyc_total": len(results),
        "clean_ast_count": sum(1 for r in results if r["clean_ast"]),
        "disassembled_count": sum(1 for r in results if r["dis"]),
        "pycdc_used": pycdc_bin,
        "pycdas_used": pycdas_bin,
    }


def unpack_dotnet_project(target: Path, out_dir: Path) -> dict:
    ilspy = _find_tool("ilspycmd")
    if not ilspy:
        raise RuntimeError("`ilspycmd` not found. Install via `dotnet tool install -g ilspycmd --version 8.2.0.7535`.")
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [ilspy, "-p", "-o", str(out_dir), str(target)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(f"ilspycmd failed ({res.returncode}): {res.stderr or res.stdout}")
    cs_files = list(out_dir.rglob("*.cs"))
    csproj_files = list(out_dir.rglob("*.csproj"))
    return {
        "tool": ilspy,
        "cs_files_extracted": len(cs_files),
        "csproj_files": [str(p.relative_to(out_dir)) for p in csproj_files],
    }


def unpack_installer_or_archive(target: Path, out_dir: Path, fmt: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    if fmt == "inno":
        inno = _find_tool("innoextract")
        if inno:
            res = subprocess.run([inno, "-e", "-d", str(out_dir), str(target)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode == 0:
                return {"tool": inno, "files_extracted": sum(1 for p in out_dir.rglob("*") if p.is_file())}
    if fmt == "msi":
        lessmsi = _find_tool("lessmsi")
        if lessmsi:
            res = subprocess.run([lessmsi, "x", str(target), str(out_dir) + os.sep], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode == 0:
                return {"tool": lessmsi, "files_extracted": sum(1 for p in out_dir.rglob("*") if p.is_file())}

    seven_z = _find_tool("7z")
    if seven_z:
        res = subprocess.run([seven_z, "x", "-y", f"-o{out_dir}", str(target)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode == 0:
            return {"tool": seven_z, "files_extracted": sum(1 for p in out_dir.rglob("*") if p.is_file())}

    if zipfile.is_zipfile(target):
        with zipfile.ZipFile(target, "r") as zf:
            zf.extractall(out_dir)
        return {"tool": "python-zipfile", "files_extracted": sum(1 for p in out_dir.rglob("*") if p.is_file())}

    raise RuntimeError(f"Could not unpack archive/installer `{target.name}` using innoextract/lessmsi/7z/zipfile.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Universal Multi-Format Source Unpacker & Decompiler Pipeline")
    ap.add_argument("--input", required=True, help="Target binary, installer, ASAR, .NET assembly, .pyc, or folder")
    ap.add_argument("--out", required=True, help="Destination workspace directory")
    ap.add_argument(
        "--mode",
        choices=("auto", "dotnet", "pyc", "asar", "pyinstaller", "pkg", "jsc", "inno", "msi", "archive", "upx"),
        default="auto",
    )
    ap.add_argument("--electron", default="", help="Matching Electron/Node binary when unpacking Bytenode .jsc")
    ap.add_argument("--include-node-modules", action="store_true", help="Include node_modules when unpacking ASAR")
    args = ap.parse_args(argv)

    inp = Path(args.input).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not inp.exists():
        print(json.dumps({"error": f"Input not found: {inp}"}), file=sys.stderr)
        return 1

    fmt = detect_target_format(inp) if args.mode == "auto" else args.mode
    out.mkdir(parents=True, exist_ok=True)
    layers_mod = _load_app_layers_module()

    details: dict = {}
    if fmt == "dotnet":
        details = unpack_dotnet_project(inp, out / "dotnet_src")
    elif fmt == "pyc":
        details = unpack_pyc_targets(inp, out / "python_src")
    elif fmt == "electron_dir":
        asar_file = inp / "resources" / "app.asar"
        if not layers_mod:
            raise RuntimeError("Missing unpack_app_layers.py companion module.")
        details = layers_mod.unpack_asar(asar_file, out / "asar_src", include_node_modules=args.include_node_modules)
    elif fmt == "asar":
        if not layers_mod:
            raise RuntimeError("Missing unpack_app_layers.py companion module.")
        details = layers_mod.unpack_asar(inp, out / "asar_src", include_node_modules=args.include_node_modules)
    elif fmt == "pyinstaller":
        if not layers_mod:
            raise RuntimeError("Missing unpack_app_layers.py companion module.")
        pyi_dir = out / "pyinstaller_raw"
        details = layers_mod.unpack_pyinstaller(inp, pyi_dir)
        # Prepend PYZ magic header to raw entry scripts (`*.pyc_body`) so pycdc/decompyle3 decompile them cleanly
        sample_pyz = next((pyi_dir / "pyz_modules").glob("*.pyc"), None)
        pyc_hdr = sample_pyz.read_bytes()[:16] if sample_pyz else (bytes.fromhex("550d0d0a") + (b"\x00" * 12))
        for raw_s in (pyi_dir / "scripts").glob("*.pyc_body"):
            (pyi_dir / "scripts" / f"{raw_s.stem}.pyc").write_bytes(pyc_hdr + raw_s.read_bytes())
        details["decompiled"] = unpack_pyc_targets(pyi_dir, out / "python_decompiled")
    elif fmt == "pkg":
        if not layers_mod:
            raise RuntimeError("Missing unpack_app_layers.py companion module.")
        details = layers_mod.unpack_pkg_vfs(inp, out / "pkg_src", include_node_modules=args.include_node_modules)
    elif fmt == "jsc":
        if not args.electron:
            raise RuntimeError("--electron <path-to-matching-electron.exe> is required for --mode jsc")
        v8_script = Path(__file__).resolve().parent / "reconstruct_v8_jsc.py"
        v8_lift_script = Path(__file__).resolve().parent / "v8_jsc_to_js_decompiler.py"
        if v8_script.is_file():
            import importlib.util

            v8_spec = importlib.util.spec_from_file_location("reconstruct_v8_jsc", v8_script)
            if v8_spec and v8_spec.loader:
                v8_mod = importlib.util.module_from_spec(v8_spec)
                v8_spec.loader.exec_module(v8_mod)
                v8_dir = out / "v8_decompiled"
                details = v8_mod.reconstruct_jsc(inp, v8_dir, str(Path(args.electron).resolve()))
                if v8_lift_script.is_file():
                    l_spec = importlib.util.spec_from_file_location("v8_jsc_to_js_decompiler", v8_lift_script)
                    if l_spec and l_spec.loader:
                        l_mod = importlib.util.module_from_spec(l_spec)
                        l_spec.loader.exec_module(l_mod)
                        details["lifted_javascript"] = l_mod.decompile_jsc_bundle_to_js_tree(
                            inp,
                            v8_dir / f"{inp.stem}_functions.json",
                            v8_dir / "js_source",
                        )
        elif layers_mod:
            details = layers_mod.extract_jsc_heap_strings(inp, out / "jsc_heap", runtime_exe=str(Path(args.electron).resolve()))
        else:
            raise RuntimeError("Missing reconstruct_v8_jsc.py / unpack_app_layers.py companion module.")
    elif fmt == "upx":
        upx_bin = _find_tool("upx")
        if not upx_bin:
            raise RuntimeError("`upx` CLI not found on PATH.")
        dst_bin = out / inp.name
        shutil.copy2(inp, dst_bin)
        res = subprocess.run([upx_bin, "-d", str(dst_bin)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"UPX unpack failed: {res.stderr or res.stdout}")
        next_fmt = detect_target_format(dst_bin)
        details = {"upx_unpacked": str(dst_bin), "inner_format": next_fmt}
        if next_fmt == "dotnet":
            details["inner_dotnet"] = unpack_dotnet_project(dst_bin, out / "dotnet_src")
    elif fmt in ("inno", "msi", "archive"):
        details = unpack_installer_or_archive(inp, out, fmt)
    else:
        # Native PE/ELF/Mach-O: emit DIE/Zword triage metadata if `diec` is available
        diec = _find_tool("diec")
        triage = {}
        if diec and inp.is_file():
            r_die = subprocess.run([diec, "-j", str(inp)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            triage["diec"] = r_die.stdout.strip()[:2000]
        details = {
            "note": "Native binary detected; decompile C functions via `zword` MCP (`decompile`) or `idapython` / `ghidra`.",
            "triage": triage,
        }

    sha256_in = ""
    if inp.is_file() and inp.stat().st_size <= 250 * 1024 * 1024:
        sha256_in = hashlib.sha256(inp.read_bytes()).hexdigest()

    manifest = {
        "input": str(inp),
        "input_sha256": sha256_in,
        "detected_format": fmt,
        "output_dir": str(out),
        "details": details,
    }
    (out / "unpack_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
