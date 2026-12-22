#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
keygen_z3_template.py — Z3 SMT Constraint-Solver Keygen Engine & Reusable Template.

Solves multi-block serial/activation verification routines into valid formatted license keys
(`XXXX-XXXX-XXXX-XXXX`) using Microsoft Research `z3-solver` (`BitVec` bit-exact arithmetic)
and verifies every synthesized key against the concrete Python mirror of the target check routine.

Customize `add_target_constraints()` and `concrete_verify_serial()` with the decompiled C/C#/ASM
predicates extracted via `zword` (`decompile`), `idapython`, or `ilspycmd`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

import z3

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

ALPHABET = b"0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # Crockford-style unambiguous alphanumeric charset


def compute_user_seed(user_id: str, app_salt: str = "AGY-PRO-2026") -> int:
    digest = hashlib.sha256(f"{user_id.strip().lower()}::{app_salt}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "little")


def _rol16_z3(val: z3.BitVecRef, shift: int) -> z3.BitVecRef:
    return z3.RotateLeft(val, shift)


def _rol16_py(val: int, shift: int) -> int:
    val &= 0xFFFF
    return ((val << shift) | (val >> (16 - shift))) & 0xFFFF


def encode_blocks_to_serial(blocks: tuple[int, int, int, int]) -> str:
    return "-".join(f"{b & 0xFFFF:04X}" for b in blocks)


def decode_serial_to_blocks(serial: str) -> tuple[int, int, int, int]:
    parts = serial.strip().upper().split("-")
    if len(parts) != 4 or any(len(p) != 4 for p in parts):
        raise ValueError(f"Malformed serial format: {serial}")
    return tuple(int(p, 16) for p in parts)  # type: ignore[return-value]


def add_target_constraints(
    solver: z3.Solver,
    b0: z3.BitVecRef,
    b1: z3.BitVecRef,
    b2: z3.BitVecRef,
    b3: z3.BitVecRef,
    user_seed32: int,
    edition_mask: int = 0x00F1,
) -> None:
    """
    Bit-exact SMT model of a typical 4x16-bit native C license check routine:
      1. Non-degenerate blocks (no 0x0000 / 0xFFFF blocks).
      2. `(ROL16(b0, 5) ^ b1) == (seed_lo ^ 0x5A3C)`
      3. `((b1 + b2) & 0xFFFF) ^ ROL16(b0, 3) == (seed_hi ^ 0xA5C3)`
      4. `(b0 ^ b1 ^ b2 ^ b3) == edition_mask`
      5. High-entropy spread: `(b2 & 0x00FF) != (b0 & 0x00FF)`
    """
    seed_lo = user_seed32 & 0xFFFF
    seed_hi = (user_seed32 >> 16) & 0xFFFF

    for bx in (b0, b1, b2, b3):
        solver.add(bx != z3.BitVecVal(0x0000, 16))
        solver.add(bx != z3.BitVecVal(0xFFFF, 16))

    solver.add((_rol16_z3(b0, 5) ^ b1) == z3.BitVecVal(seed_lo ^ 0x5A3C, 16))
    solver.add((((b1 + b2) & z3.BitVecVal(0xFFFF, 16)) ^ _rol16_z3(b0, 3)) == z3.BitVecVal(seed_hi ^ 0xA5C3, 16))
    solver.add((b0 ^ b1 ^ b2 ^ b3) == z3.BitVecVal(edition_mask & 0xFFFF, 16))
    solver.add(z3.Extract(7, 0, b2) != z3.Extract(7, 0, b0))


def concrete_verify_serial(serial: str, user_seed32: int, edition_mask: int = 0x00F1) -> bool:
    """Concrete mirror of the target binary's verification function — every generated key MUST pass this."""
    b0, b1, b2, b3 = decode_serial_to_blocks(serial)
    if any(b in (0x0000, 0xFFFF) for b in (b0, b1, b2, b3)):
        return False
    seed_lo = user_seed32 & 0xFFFF
    seed_hi = (user_seed32 >> 16) & 0xFFFF
    c1 = (_rol16_py(b0, 5) ^ b1) == (seed_lo ^ 0x5A3C)
    c2 = (((b1 + b2) & 0xFFFF) ^ _rol16_py(b0, 3)) == (seed_hi ^ 0xA5C3)
    c3 = (b0 ^ b1 ^ b2 ^ b3) == (edition_mask & 0xFFFF)
    c4 = (b2 & 0xFF) != (b0 & 0xFF)
    return bool(c1 and c2 and c3 and c4)


def synthesize_keys(user_id: str, count: int = 1, app_salt: str = "AGY-PRO-2026", edition_mask: int = 0x00F1) -> list[str]:
    seed32 = compute_user_seed(user_id, app_salt=app_salt)
    solver = z3.Solver()
    b0, b1, b2, b3 = z3.BitVecs("b0 b1 b2 b3", 16)
    add_target_constraints(solver, b0, b1, b2, b3, user_seed32=seed32, edition_mask=edition_mask)

    keys: list[str] = []
    for _ in range(max(1, count)):
        if solver.check() != z3.sat:
            break
        mdl = solver.model()
        vals = (
            mdl[b0].as_long(),
            mdl[b1].as_long(),
            mdl[b2].as_long(),
            mdl[b3].as_long(),
        )
        keys.append(encode_blocks_to_serial(vals))
        # Exclude exact tuple so next iteration produces a distinct valid key
        solver.add(
            z3.Or(
                b0 != z3.BitVecVal(vals[0], 16),
                b1 != z3.BitVecVal(vals[1], 16),
                b2 != z3.BitVecVal(vals[2], 16),
                b3 != z3.BitVecVal(vals[3], 16),
            )
        )
    return keys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Z3 SMT Constraint-Solver Keygen Engine")
    ap.add_argument("--user", default="operator@local", help="User ID / email / HWID bound to serial")
    ap.add_argument("--salt", default="AGY-PRO-2026", help="Application salt constant")
    ap.add_argument("--edition", default="0x00F1", help="16-bit edition/feature mask (hex or int)")
    ap.add_argument("--count", type=int, default=3, help="Number of distinct valid keys to synthesize")
    ap.add_argument("--verify-key", default="", help="Verify an existing serial against --user/--salt/--edition")
    ap.add_argument("--self-test", action="store_true", help="Assert concrete round-trip verification on all keys")
    args = ap.parse_args(argv)

    edition_mask = int(args.edition, 0)
    seed32 = compute_user_seed(args.user, app_salt=args.salt)

    if args.verify_key.strip():
        ok = concrete_verify_serial(args.verify_key.strip(), user_seed32=seed32, edition_mask=edition_mask)
        print(json.dumps({"user": args.user, "serial": args.verify_key.strip(), "valid": ok}, indent=2))
        return 0 if ok else 1

    keys = synthesize_keys(args.user, count=args.count, app_salt=args.salt, edition_mask=edition_mask)
    verified = [concrete_verify_serial(k, user_seed32=seed32, edition_mask=edition_mask) for k in keys]
    if args.self_test and (len(keys) < args.count or not all(verified)):
        print(json.dumps({"error": "Self-test verification failed", "keys": keys, "verified": verified}), file=sys.stderr)
        return 2

    out = {
        "user": args.user,
        "seed32": hex(seed32),
        "edition_mask": hex(edition_mask),
        "keys": keys,
        "verified": verified,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
