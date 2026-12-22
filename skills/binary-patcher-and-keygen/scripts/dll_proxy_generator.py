#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dll_proxy_generator.py — Automated PE Export-Forwarding DLL Proxy Generator & Zig Native Compiler.

Reads every named and ordinal export from any target Windows PE `.dll` (e.g. `version.dll`,
`winhttp.dll`, `winmm.dll`, `dwmapi.dll`, or a renamed vendor `<name>_orig.dll`), generates:
  1. `<stem>.def`       : Complete linker module-definition export table (`Sym @Ord`).
  2. `proxy_dllmain.c`  : Runtime `LoadLibraryW` + `GetProcAddress` jump-table thunks resolving the real DLL
                          directly from `GetSystemDirectoryW()` (for System32 DLLs) or side-by-side `<stem>_orig.dll`,
                          plus a `ProxyPayloadThread` worker on `DLL_PROCESS_ATTACH` so the host `.exe` on disk
                          stays 100% untouched.
  3. `<stem>.dll`       : (When `--compile` is passed) Compiles the ready-to-drop 64-bit or 32-bit proxy `.dll`
                          via `zig cc -shared`.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pefile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SYSTEM32_KNOWN_DLLS = {
    "version",
    "winhttp",
    "winmm",
    "dwmapi",
    "uxtheme",
    "dinput8",
    "dxgi",
    "d3d11",
    "d3d9",
    "hid",
    "iphlpapi",
    "msimg32",
    "wtsapi32",
    "profapi",
}


def generate_proxy_project(
    input_dll: Path,
    out_dir: Path,
    forward_target: str = "",
    do_compile: bool = False,
) -> dict:
    pe = pefile.PE(str(input_dll))
    try:
        is_64 = pe.FILE_HEADER.Machine == 0x8664
        if not hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
            raise RuntimeError(f"`{input_dll.name}` has no Export Directory.")
        exports = []
        for idx, sym in enumerate(pe.DIRECTORY_ENTRY_EXPORT.symbols):
            name = sym.name.decode("utf-8", errors="ignore") if sym.name else ""
            c_sym = name if name else f"ProxyOrd_{sym.ordinal}"
            exports.append({"index": idx, "ordinal": sym.ordinal, "name": name, "c_sym": c_sym})
    finally:
        pe.close()

    stem = input_dll.stem
    use_sys32 = False
    if not forward_target.strip():
        if stem.lower() in SYSTEM32_KNOWN_DLLS:
            use_sys32 = True
            forward_target = f"%SystemRoot%\\System32\\{stem}.dll"
        else:
            forward_target = f"{stem}_orig.dll"

    out_dir.mkdir(parents=True, exist_ok=True)
    def_lines = [f'LIBRARY "{stem}.dll"', "EXPORTS"]
    for exp in exports:
        ord_num = exp["ordinal"]
        if exp["name"]:
            def_lines.append(f'    {exp["name"]} @{ord_num}')
        else:
            def_lines.append(f'    {exp["c_sym"]} @{ord_num} NONAME')

    def_path = out_dir / f"{stem}.def"
    def_path.write_text("\n".join(def_lines) + "\n", encoding="utf-8")

    # Build runtime resolver table + naked jump thunks (x64 & x86 GCC/Clang compatible)
    resolve_lines = []
    thunk_lines = []
    for exp in exports:
        i = exp["index"]
        if exp["name"]:
            resolve_lines.append(f'    g_orig_procs[{i}] = GetProcAddress(g_hOrigDll, "{exp["name"]}");')
        else:
            resolve_lines.append(f"    g_orig_procs[{i}] = GetProcAddress(g_hOrigDll, MAKEINTRESOURCEA({exp['ordinal']}));")

        thunk_lines.append(
            f'__declspec(dllexport) __attribute__((naked)) void __proxy_thunk_{i}(void) __asm__("{exp["c_sym"]}");\n'
            f'__declspec(dllexport) __attribute__((naked)) void __proxy_thunk_{i}(void) {{ __asm__ volatile("jmp *%0" : : "m"(g_orig_procs[{i}])); }}'
        )

    if use_sys32:
        loader_snippet = f"""    WCHAR dllPath[MAX_PATH];
    UINT n = GetSystemDirectoryW(dllPath, MAX_PATH - 32);
    if (n > 0) {{
        lstrcatW(dllPath, L"\\\\{stem}.dll");
        g_hOrigDll = LoadLibraryW(dllPath);
    }}"""
    else:
        clean_target = forward_target.replace("\\", "\\\\")
        if not clean_target.lower().endswith(".dll"):
            clean_target += ".dll"
        loader_snippet = f'    g_hOrigDll = LoadLibraryW(L"{clean_target}");'

    resolve_blob = "\n".join(resolve_lines)
    thunks_blob = "\n".join(thunk_lines)

    c_source = f"""#include <windows.h>
#include <stdint.h>

/*
 * Auto-generated Native Export-Forwarding DLL Proxy for `{input_dll.name}` -> `{forward_target}`
 * Total forwarded exports: {len(exports)} ({'x64' if is_64 else 'x86'} naked jump-table thunks)
 */
static HMODULE g_hOrigDll = NULL;
void *g_orig_procs[{max(1, len(exports))}];

static void ResolveOriginalExports(void) {{
    if (g_hOrigDll) return;
{loader_snippet}
    if (!g_hOrigDll) return;
{resolve_blob}
}}

{thunks_blob}

static DWORD WINAPI ProxyPayloadThread(LPVOID lpParam) {{
    (void)lpParam;
    HMODULE hMain = GetModuleHandleW(NULL);
    (void)hMain;
    /* Place in-memory VirtualProtect AOB patch or hook logic here */
    return 0;
}}

BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {{
    (void)lpvReserved;
    if (fdwReason == DLL_PROCESS_ATTACH) {{
        DisableThreadLibraryCalls(hinstDLL);
        ResolveOriginalExports();
        HANDLE hThread = CreateThread(NULL, 0, ProxyPayloadThread, NULL, 0, NULL);
        if (hThread) {{
            CloseHandle(hThread);
        }}
    }}
    return TRUE;
}}
"""
    c_path = out_dir / "proxy_dllmain.c"
    c_path.write_text(c_source, encoding="utf-8")

    built_dll: Path | None = None
    compile_cmd: list[str] = []
    if do_compile:
        zig_bin = shutil.which("zig")
        if not zig_bin:
            cand = Path.home() / "scoop" / "shims" / "zig.exe"
            if cand.is_file():
                zig_bin = str(cand)
        if not zig_bin:
            raise RuntimeError("`zig` compiler not found on PATH; install via `scoop install main/zig`.")

        zig_target = "x86_64-windows-gnu" if is_64 else "x86-windows-gnu"
        built_dll = out_dir / f"{stem}.dll"
        compile_cmd = [
            zig_bin,
            "cc",
            "-target",
            zig_target,
            "-O2",
            "-shared",
            "-o",
            str(built_dll),
            str(c_path),
            "-lkernel32",
        ]
        res = subprocess.run(compile_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"zig cc DLL build failed ({res.returncode}): {res.stderr or res.stdout}")

    return {
        "input_dll": str(input_dll),
        "architecture": "x64" if is_64 else "x86",
        "forward_target": forward_target,
        "export_count": len(exports),
        "def_file": str(def_path),
        "c_file": str(c_path),
        "compiled_dll": str(built_dll) if built_dll and built_dll.is_file() else None,
        "compile_command": " ".join(compile_cmd) if compile_cmd else None,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Automated PE Export-Forwarding DLL Proxy Generator & Zig Builder")
    ap.add_argument("--input", required=True, help="Original DLL to mirror exports from (e.g. C:/Windows/System32/version.dll)")
    ap.add_argument("--out", required=True, help="Output directory for .def, .c, and compiled .dll")
    ap.add_argument("--forward-target", default="", help="Override forward module name (default: System32 path or <stem>_orig.dll)")
    ap.add_argument("--compile", action="store_true", help="Compile native .dll immediately via `zig cc -shared`")
    args = ap.parse_args(argv)

    inp = Path(args.input).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not inp.is_file():
        print(json.dumps({"error": f"DLL not found: {inp}"}), file=sys.stderr)
        return 1

    result = generate_proxy_project(
        input_dll=inp,
        out_dir=out,
        forward_target=args.forward_target,
        do_compile=args.compile,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
