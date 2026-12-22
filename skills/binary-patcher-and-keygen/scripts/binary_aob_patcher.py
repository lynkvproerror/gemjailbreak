#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
binary_aob_patcher.py — Wildcard AOB Scanner, Keystone Inline Assembler, PE Authenticode Stripper,
PE Checksum Recalculator & Electron Fuse V1 Integrity Patcher.

Capabilities:
  1. Wildcard AOB byte-pattern matching (`48 83 F8 ?? 74 12` or `4? 8B ??`) resilient across minor builds.
  2. Direct raw hex replacement (`--replace-hex "B8 01 00 00 00 C3"`) OR inline assembly compilation via
     Keystone (`--asm "mov eax, 1; ret" --arch x64|x86|arm64`) with optional `--nop-pad <len>`.
  3. Direct file-offset (`--file-offset 0x1234`) or PE RVA (`--rva 0x1450`) patching.
  4. Automatic `.bak` backup, PE Authenticode `IMAGE_DIRECTORY_ENTRY_SECURITY` stripping (`--strip-authenticode`),
     and PE OptionalHeader `CheckSum` recalculation (`--fix-pe-checksum`).
  5. Electron Fuse V1 binary patching (`--disable-electron-asar-integrity`) flipping
     `EmbeddedAsarIntegrityValidation` (and optionally `OnlyLoadAppFromAsar`) from `'1'` (`0x31`) to `'0'` (`0x30`)
     at sentinel `dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

import keystone
import pefile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

ELECTRON_FUSE_V1_SENTINEL = b"dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX"
# Official Electron `@electron/fuses` V1 indices (0-based):
# 0: RunAsNode, 1: EnableCookieEncryption, 2: EnableNodeOptionsEnvironmentVariable,
# 3: EnableNodeCliInspectArguments, 4: EmbeddedAsarIntegrityValidation, 5: OnlyLoadAppFromAsar
FUSE_IDX_ASAR_INTEGRITY = 4
FUSE_IDX_ONLY_LOAD_ASAR = 5


def parse_aob_pattern(pattern: str) -> list[tuple[int, int]]:
    """Returns a list of `(value, mask)` byte pairs supporting `??`, `?F`, `4?`, and `48` tokens."""
    cleaned = pattern.replace(",", " ").strip()
    tokens = [t for t in cleaned.split() if t]
    compiled: list[tuple[int, int]] = []
    for tok in tokens:
        if len(tok) != 2:
            raise ValueError(f"Invalid AOB byte token `{tok}` (expected 2 hex/wildcard chars).")
        hi, lo = tok[0], tok[1]
        val = 0
        mask = 0
        if hi != "?":
            val |= int(hi, 16) << 4
            mask |= 0xF0
        if lo != "?":
            val |= int(lo, 16)
            mask |= 0x0F
        compiled.append((val, mask))
    return compiled


def scan_aob(buf: bytes | bytearray, compiled: list[tuple[int, int]], max_hits: int = 16) -> list[int]:
    plen = len(compiled)
    if plen == 0 or len(buf) < plen:
        return []

    # Fast anchor on first exact byte (mask == 0xFF) if available
    anchor_idx = next((i for i, (_, m) in enumerate(compiled) if m == 0xFF), -1)
    hits: list[int] = []
    limit = len(buf) - plen

    if anchor_idx >= 0:
        anchor_byte = compiled[anchor_idx][0]
        pos = 0
        mv = bytes(buf)
        while pos <= limit:
            found = mv.find(anchor_byte, pos + anchor_idx)
            if found < 0:
                break
            cand = found - anchor_idx
            if cand > limit:
                break
            ok = True
            for i, (v, m) in enumerate(compiled):
                if (mv[cand + i] & m) != v:
                    ok = False
                    break
            if ok:
                hits.append(cand)
                if len(hits) >= max_hits:
                    break
            pos = cand + 1
    else:
        for cand in range(limit + 1):
            if all((buf[cand + i] & m) == v for i, (v, m) in enumerate(compiled)):
                hits.append(cand)
                if len(hits) >= max_hits:
                    break
    return hits


def assemble_patch_bytes(asm_code: str, arch: str, addr: int = 0) -> bytes:
    arch_norm = arch.lower()
    if arch_norm in ("x64", "amd64", "x86_64"):
        ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_64)
    elif arch_norm in ("x86", "i386", "x32"):
        ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    elif arch_norm in ("arm64", "aarch64"):
        ks = keystone.Ks(keystone.KS_ARCH_ARM64, keystone.KS_MODE_LITTLE_ENDIAN)
    else:
        raise ValueError(f"Unsupported architecture: {arch}")
    encoding, _ = ks.asm(asm_code, addr)
    if not encoding:
        raise RuntimeError(f"Keystone produced 0 bytes for `{asm_code}`")
    return bytes(encoding)


def patch_electron_fuses(buf: bytearray, also_allow_unpacked_app: bool = False) -> list[dict]:
    patched: list[dict] = []
    pos = 0
    while True:
        idx = buf.find(ELECTRON_FUSE_V1_SENTINEL, pos)
        if idx < 0:
            break
        hdr_off = idx + len(ELECTRON_FUSE_V1_SENTINEL)
        if hdr_off + 2 <= len(buf):
            version = buf[hdr_off]
            fuse_len = buf[hdr_off + 1]
            arr_off = hdr_off + 2
            if version == 1 and arr_off + fuse_len <= len(buf) and fuse_len > FUSE_IDX_ASAR_INTEGRITY:
                prev_asar = chr(buf[arr_off + FUSE_IDX_ASAR_INTEGRITY])
                buf[arr_off + FUSE_IDX_ASAR_INTEGRITY] = ord("0")
                entry = {
                    "sentinel_offset": hex(idx),
                    "fuse_version": version,
                    "fuse_count": fuse_len,
                    "EmbeddedAsarIntegrityValidation": f"{prev_asar}->0",
                }
                if also_allow_unpacked_app and fuse_len > FUSE_IDX_ONLY_LOAD_ASAR:
                    prev_only = chr(buf[arr_off + FUSE_IDX_ONLY_LOAD_ASAR])
                    buf[arr_off + FUSE_IDX_ONLY_LOAD_ASAR] = ord("0")
                    entry["OnlyLoadAppFromAsar"] = f"{prev_only}->0"
                patched.append(entry)
        pos = idx + len(ELECTRON_FUSE_V1_SENTINEL)
    return patched


def strip_authenticode_and_fix_checksum(buf: bytearray, strip_sig: bool, fix_checksum: bool) -> dict:
    meta: dict = {"is_pe": False, "authenticode_stripped": False, "new_checksum": None}
    if not buf.startswith(b"MZ"):
        return meta
    pe = pefile.PE(data=bytes(buf), fast_load=True)
    try:
        meta["is_pe"] = True
        sec_dir = pe.OPTIONAL_HEADER.DATA_DIRECTORY[4]  # IMAGE_DIRECTORY_ENTRY_SECURITY
        if strip_sig and sec_dir.VirtualAddress and sec_dir.Size:
            cert_off = sec_dir.VirtualAddress
            cert_sz = sec_dir.Size
            sec_dir.VirtualAddress = 0
            sec_dir.Size = 0
            new_raw = bytearray(pe.write())
            if cert_off + cert_sz == len(new_raw):
                del new_raw[cert_off:]
            buf[:] = new_raw
            meta["authenticode_stripped"] = True
            pe.close()
            pe = pefile.PE(data=bytes(buf), fast_load=True)

        if fix_checksum:
            new_csum = pe.generate_checksum()
            pe.OPTIONAL_HEADER.CheckSum = new_csum
            buf[:] = pe.write()
            meta["new_checksum"] = hex(new_csum)
    finally:
        pe.close()
    return meta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Wildcard AOB + Keystone ASM + Electron Fuse + PE Checksum Patcher")
    ap.add_argument("--input", required=True, help="Target binary to patch")
    ap.add_argument("--output", default="", help="Optional separate output path (defaults to in-place with .bak)")
    ap.add_argument("--no-backup", action="store_true", help="Skip creating <input>.bak when patching in-place")
    ap.add_argument("--aob", default="", help="Wildcard hex AOB pattern, e.g. '48 83 F8 ?? 74 12'")
    ap.add_argument("--patch-offset", type=int, default=0, help="Byte delta added to matched AOB offset")
    ap.add_argument("--allow-multi", action="store_true", help="Patch all AOB matches instead of requiring unique hit")
    ap.add_argument("--file-offset", default="", help="Explicit file offset (hex 0x... or decimal)")
    ap.add_argument("--rva", default="", help="Explicit PE Relative Virtual Address (hex 0x... or decimal)")
    ap.add_argument("--replace-hex", default="", help="Replacement hex bytes, e.g. 'B8 01 00 00 00 C3'")
    ap.add_argument("--asm", default="", help="Keystone assembly string, e.g. 'mov eax, 1; ret'")
    ap.add_argument("--arch", default="x64", choices=("x64", "x86", "arm64"))
    ap.add_argument("--nop-pad", type=int, default=0, help="Pad assembled patch up to N bytes with 0x90 NOPs")
    ap.add_argument("--disable-electron-asar-integrity", action="store_true", help="Disable Electron Fuse V1 ASAR hash check")
    ap.add_argument("--disable-only-load-asar", action="store_true", help="Also flip Electron Fuse OnlyLoadAppFromAsar -> 0")
    ap.add_argument("--strip-authenticode", action="store_true", help="Strip invalidated PE Authenticode certificate table")
    ap.add_argument("--fix-pe-checksum", action="store_true", help="Recalculate PE OptionalHeader CheckSum")
    ap.add_argument("--dry-run", action="store_true", help="Scan & validate offsets without writing output")
    args = ap.parse_args(argv)

    inp = Path(args.input).expanduser().resolve()
    if not inp.is_file():
        print(json.dumps({"error": f"File not found: {inp}"}), file=sys.stderr)
        return 1

    orig_bytes = inp.read_bytes()
    sha_before = hashlib.sha256(orig_bytes).hexdigest()
    buf = bytearray(orig_bytes)

    patch_payload = b""
    if args.replace_hex.strip():
        patch_payload = bytes.fromhex(args.replace_hex.replace(",", " ").strip())
    elif args.asm.strip():
        patch_payload = assemble_patch_bytes(args.asm.strip(), args.arch)

    if args.nop_pad > 0:
        if len(patch_payload) > args.nop_pad:
            raise ValueError(f"Patch payload ({len(patch_payload)}B) exceeds --nop-pad ({args.nop_pad}B)!")
        patch_payload = patch_payload + (b"\x90" * (args.nop_pad - len(patch_payload)))

    target_offsets: list[int] = []
    if args.aob.strip():
        compiled = parse_aob_pattern(args.aob)
        hits = scan_aob(buf, compiled, max_hits=64)
        if not hits:
            print(json.dumps({"error": "AOB pattern matched 0 locations", "aob": args.aob}), file=sys.stderr)
            return 2
        if len(hits) > 1 and not args.allow_multi:
            print(
                json.dumps({"error": "AOB matched multiple locations; refine pattern or pass --allow-multi", "hits": [hex(h) for h in hits]}),
                file=sys.stderr,
            )
            return 3
        target_offsets.extend(h + args.patch_offset for h in hits)

    if args.file_offset.strip():
        target_offsets.append(int(args.file_offset.strip(), 0))

    if args.rva.strip():
        pe = pefile.PE(data=bytes(buf), fast_load=True)
        try:
            rva_val = int(args.rva.strip(), 0)
            target_offsets.append(pe.get_offset_from_rva(rva_val))
        finally:
            pe.close()

    applied_records: list[dict] = []
    for off in target_offsets:
        if not patch_payload:
            applied_records.append({"offset": hex(off), "note": "scan-only (no --replace-hex / --asm supplied)"})
            continue
        if off < 0 or off + len(patch_payload) > len(buf):
            raise ValueError(f"Patch at {hex(off)} ({len(patch_payload)}B) out of bounds for {len(buf)}B file.")
        before_slice = bytes(buf[off : off + len(patch_payload)]).hex()
        buf[off : off + len(patch_payload)] = patch_payload
        applied_records.append(
            {
                "offset": hex(off),
                "size": len(patch_payload),
                "before_hex": before_slice,
                "after_hex": patch_payload.hex(),
            }
        )

    fuse_records: list[dict] = []
    if args.disable_electron_asar_integrity:
        fuse_records = patch_electron_fuses(buf, also_allow_unpacked_app=args.disable_only_load_asar)

    pe_meta = {"is_pe": False, "authenticode_stripped": False, "new_checksum": None}
    if args.strip_authenticode or args.fix_pe_checksum:
        pe_meta = strip_authenticode_and_fix_checksum(
            buf,
            strip_sig=args.strip_authenticode,
            fix_checksum=args.fix_pe_checksum,
        )

    out_path = Path(args.output).expanduser().resolve() if args.output.strip() else inp
    if not args.dry_run:
        if out_path == inp and not args.no_backup:
            bak = inp.with_name(inp.name + ".bak")
            if not bak.exists():
                shutil.copy2(inp, bak)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(bytes(buf))

    sha_after = hashlib.sha256(bytes(buf)).hexdigest()
    receipt = {
        "input": str(inp),
        "output": str(out_path),
        "dry_run": args.dry_run,
        "sha256_before": sha_before,
        "sha256_after": sha_after,
        "patches_applied": len([r for r in applied_records if "after_hex" in r]),
        "records": applied_records,
        "electron_fuses_patched": fuse_records,
        "pe_postprocess": pe_meta,
    }
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
