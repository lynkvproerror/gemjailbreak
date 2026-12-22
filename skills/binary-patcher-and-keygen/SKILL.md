---
name: binary-patcher-and-keygen
description: Unpack full source (.NET/PyInstaller/pyc/ASAR/InnoSetup/MSI), build wildcard AOB/Keystone/Electron-Fuse binary patchers, compile Zig PE DLL proxies, and solve Z3 SMT keygens.
---

# Universal Unpacker, Binary Patcher, DLL-Proxy & Z3 Keygen (`binary-patcher-and-keygen`)

Use this skill whenever the operator asks to:
1. **Unpack & extract full readable source trees** from any desktop installer or packaged software (`.NET` C# `.csproj`, `PyInstaller` / Python `.pyc`, `Electron` `app.asar`, `Bytenode` `.jsc`, Vercel `pkg`, `UPX`, `InnoSetup`, `MSI`, `NSIS`, `7z`).
2. **Build resilient binary patchers** (wildcard AOB byte signatures, inline `Keystone` `x64/x86/ARM64` assembly, PE Authenticode stripping + PE Checksum repair, Electron Fuse V1 `EmbeddedAsarIntegrityValidation` disabling, `@electron/asar` repacking).
3. **Generate & compile native Windows DLL Proxies** (`version.dll`, `winhttp.dll`, `winmm.dll`, `dwmapi.dll`, or `<vendor>_orig.dll`) via `zig cc -shared` so the host `.exe` remains untouched on disk.
4. **Synthesize working Keygens / License Files** by translating decompiled predicates (`zword` / `idapython` / `ilspycmd`) into `z3-solver` (`BitVec`), `pycryptodome` (RSA/ECC/AES key-pair replacement), and `unicorn` CPU emulation checks.

## Skill Routing & Companion Tools

| Stage | Primary MCP Tool (`re-patcher-mcp`) / Script | Purpose |
|---|---|---|
| **1. Unpack & Decompile to Source** | `re_universal_unpack` / `re_decompile_v8_jsc` (`universal_unpack_pipeline.py`, `reconstruct_v8_jsc.py`, `v8_jsc_to_js_decompiler.py`) | 1-call extraction across `.NET` (`ilspycmd`), `.pyc` (`pycdc`+`decompyle3`+`pycdas`), V8 Bytenode `.jsc` (`.v8asm` + lifted structured `.js`), `ASAR`/`PyInstaller`/`pkg`, `UPX`, `InnoSetup`, `MSI`, `7z` |
| **2. Triage & C Decompilation** | [zword](../zword/SKILL.md) / [reverse-engineer-anything](../reverse-engineer-anything/SKILL.md) / [idapython](../idapython/SKILL.md) | Locate target check functions, xrefs, constants, and decompiled C pseudocode without mutating original samples |
| **3. Byte / Fuse / Checksum Patching** | `re_patch_binary` (`scripts/binary_aob_patcher.py`) | Wildcard AOB scan (`??`), Keystone inline ASM, PE Authenticode strip + CheckSum recalculation, Electron Fuse V1 patch |
| **4. Zero-Touch In-Memory DLL Proxy** | `re_generate_dll_proxy` (`scripts/dll_proxy_generator.py`) | Auto-generate `.def` export forwarders + `DllMain` hook thread & compile native x64/x86 `.dll` via `zig cc` |
| **5. SMT Keygen & Crypto Synthesis** | `re_solve_z3_keygen` (`scripts/keygen_z3_template.py`) | Invert serial/hash/checksum/HWID checks with `z3-solver` and round-trip verify against concrete predicates |
| **6. Android APK/Smali/Frida** | [android-apk-inspect-vi](../android-apk-inspect-vi/SKILL.md) | Merge Split APKs, patch Smali, re-sign, and run Frida SSL/JNI hooks on Android |

---

## Quick Operational Commands

Save scripts/outputs directly to workspace files (Dual-Channel delivery) and verify every artifact with hashes, PE header checks, or concrete verifier round-trips.

### 1. Universal Source Extraction (`auto` detection)
```bash
python "~/.gemini/config/skills/binary-patcher-and-keygen/scripts/universal_unpack_pipeline.py" \
  --input "<target.exe|target.dll|app.asar|setup.msi|module.pyc>" \
  --out "<workspace>/extracted"
```
- **`.NET` PE:** Runs `ilspycmd -p` -> full `.csproj` + `.cs` tree in `extracted/dotnet_src/`.
- **`PyInstaller` / `.pyc`:** Unpacks `MEI` + `PYZ`, then runs `pycdc` + `pycdas` -> `.py` + `.pycdas.dis` bytecode/constant dumps.
- **`Electron` (`app.asar` / app folder):** Extracts first-party JS (skipping `node_modules/` bloat) + `package_inventory.json`.
- **Installers (`InnoSetup` / `MSI` / `NSIS` / `7z`):** Extracts via `innoextract`, `lessmsi`, or `7z`, then inspect inner binaries recursively.

### 2. Wildcard AOB + Keystone ASM + Electron Fuse Patcher
```bash
python "~/.gemini/config/skills/binary-patcher-and-keygen/scripts/binary_aob_patcher.py" \
  --input "<workspace>/app.exe" \
  --aob "48 83 F8 ?? 74 12 B8 00 00 00 00 C3" \
  --patch-offset 6 \
  --asm "mov eax, 1; ret" \
  --arch x64 \
  --strip-authenticode \
  --fix-pe-checksum
```
- **Electron ASAR Repack Workflow:**
  1. Modify extracted JS -> `asar pack "<extracted_dir>" "<resources>/app.asar" --unpack "*.{node,dll,exe}"`.
  2. Disable Electron's embedded ASAR header SHA-256 enforcement on the main `.exe`:
     ```bash
     python "~/.gemini/config/skills/binary-patcher-and-keygen/scripts/binary_aob_patcher.py" \
       --input "<app.exe>" --disable-electron-asar-integrity --strip-authenticode --fix-pe-checksum
     ```

### 3. Native Export-Forwarding DLL Proxy (`zig cc`)
When the target `.exe` checks its own file hash on disk, leave the `.exe` untouched and drop a side-by-side DLL proxy (`version.dll`, `winhttp.dll`, `winmm.dll`, `dwmapi.dll`):
```bash
python "~/.gemini/config/skills/binary-patcher-and-keygen/scripts/dll_proxy_generator.py" \
  --input "C:/Windows/System32/version.dll" \
  --out "<workspace>/version_proxy" \
  --compile
```
Edit `ProxyPayloadThread` in `proxy_dllmain.c` to apply `VirtualProtect` in-memory AOB patches or hooks after load, then re-run the printed `zig cc` command.

### 4. Z3 SMT Keygen Synthesis
Copy `scripts/keygen_z3_template.py` into the target workspace, translate the decompiled check function into `add_target_constraints()` + `concrete_verify_serial()`, and run:
```bash
python "<workspace>/keygen.py" --user "operator@local" --count 5 --self-test
```

For asymmetric RSA/ECC/Ed25519 license files (where private-key inversion is mathematically infeasible), replace the embedded public key inside the binary/ASAR with your own generated keypair and sign valid JSON/protobuf license blobs — see [references/patching-and-keygen-playbook.md](references/patching-and-keygen-playbook.md).
