# Binary Patching, DLL-Proxy & Keygen Engineering Playbook

## 1. Choosing the Cleanest Modification Strategy

| Target Protection / Architecture | Recommended Approach | Why |
|---|---|---|
| **Symmetric / Algebraic Serial Check** (XOR, CRC32, FNV-1a, Feistel, Custom Bit-Mixing, LCG) | **Pure Z3 Keygen (`keygen_z3_template.py`)** | Zero binary modification; original Authenticode signature remains 100% valid |
| **Asymmetric Signed License File / JWT / License Blob** (RSA-2048, ECDSA, Ed25519) | **Public-Key Swap + Custom Signer** | Generate a new RSA/Ed25519 keypair (`cryptography`), patch the embedded public key (PEM/DER/modulus) via `binary_aob_patcher.py`, and issue properly signed license files |
| **Native PE (`x64`/`x86`) Boolean Gate** with no self-hash check | **Wildcard AOB + Keystone Patch (`binary_aob_patcher.py`)** | Resilient across minor updates (`??` wildcards on stack offsets/RIP relocations); strips invalidated Authenticode directory and fixes PE `CheckSum` |
| **Native PE with Self-Integrity / Disk SHA-256 Check** | **Export-Forwarding DLL Proxy (`dll_proxy_generator.py`)** | Host `.exe` on disk stays byte-for-byte original; `version.dll` / `winhttp.dll` proxy patches code pages in RAM via `VirtualProtect` |
| **Electron App (`app.asar`)** | **ASAR Repack + Electron Fuse V1 Patch** | Repack `app.asar` with `@electron/asar` and flip `EmbeddedAsarIntegrityValidation` (`index 4` after `dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX`) from `'1'` to `'0'` |
| **Electron + V8 Bytenode (`.jsc`)** | **JS Loader Hook or V8 Heap Audit** | Extract constants via `universal_unpack_pipeline.py --mode jsc --electron <app.exe>`, then intercept module exports in the plain-JS bootstrap before/after `require('./main.jsc')` |
| **Managed `.NET` (`C#` / CIL)** | **`ilspycmd` Project Export or Harmony / CIL Patch** | Export full `.csproj` via `universal_unpack_pipeline.py --mode dotnet`, inspect exact validation methods, and patch IL (`ldc.i4.1; ret` = `17 2A`) or rebuild |

---

## 2. Common x64 / x86 / CIL Canonical Return & Branch Patches

- **x64 / x86 return `true` (`1`):** `mov eax, 1; ret` -> `B8 01 00 00 00 C3` (6 bytes) or compact 4-byte `push 1; pop rax; ret` -> `6A 01 58 C3`.
- **x64 / x86 return `false` / `S_OK` (`0`):** `xor eax, eax; ret` -> `31 C0 C3` (3 bytes).
- **Short conditional jump (`74 xx` `JZ` / `75 xx` `JNZ`):**
  - Never jump: `90 90` (`NOP NOP`, 2 bytes).
  - Always jump: `EB xx` (`JMP rel8`, 2 bytes).
- **Near conditional jump (`0F 84 xx xx xx xx` `JZ rel32` / `0F 85 ...` `JNZ rel32`):**
  - Never jump: `90 90 90 90 90 90` (6x `NOP`).
  - Always jump: `E9 xx xx xx xx 90` (`JMP rel32` + `NOP`, keeping relative displacement unchanged because `E9` is 5 bytes vs `0F 84`'s 6 bytes — **note:** add `+1` to `rel32` when converting `0F 8x disp32` at offset `+0` to `E9 disp32 90` because `RIP` after `E9 disp32` is 1 byte earlier! Or place `90 E9 disp32` so `RIP` end matches identically!).
- **`.NET` CIL method body (`Tiny` header `0x06` / `Fat` header):**
  - Return `true`: `17 2A` (`ldc.i4.1`, `ret`).
  - Return `false` / `0`: `16 2A` (`ldc.i4.0`, `ret`).

---

## 3. LIEF Section Addition & Unicorn Verification Pattern

When an inline patch needs more space than the original function body (code cave):
1. Use Python `lief.PE.parse(path)` to add a `.patch` section with `MEM_READ | MEM_EXECUTE` characteristics, or locate existing `0xCC` / `0x00` padding at the tail of `.text`.
2. Assemble position-independent x64 trampoline instructions with `keystone-engine`.
3. Emulate the patched function bytes in `unicorn` (`Uc(UC_ARCH_X86, UC_MODE_64)`) with sample register inputs (`RCX`, `RDX`, `R8`, `R9` on Windows x64 ABI) to verify `RAX == 1` and clean `RSP` stack balance before writing the final binary.
