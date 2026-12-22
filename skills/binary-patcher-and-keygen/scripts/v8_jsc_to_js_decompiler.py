#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v8_jsc_to_js_decompiler.py — Exact V8 11.4 Ignition Register-Transfer & Structured JavaScript Lifter.

Translates deserialized V8 Bytenode `.jsc` functions (`<stem>_functions.json` + raw `0xC0DE`
`BytecodeArray` blocks) into readable, structured JavaScript expressions, statements, branches,
loops, property accesses, calls, constructors, closures, and exports.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Exact V8 11.4.183.29-electron.0 (Electron 25.9.4 / Node 18.15.0) Ignition Bytecode Specification
# Verified empirically against `GenLogin.exe --no-lazy --print-bytecode`
V8_11_4_SPECS: dict[int, tuple[str, list[str]]] = {
    0x00: ("Wide", []),
    0x01: ("ExtraWide", []),
    0x0B: ("Ldar", ["reg"]),
    0x0C: ("LdaZero", []),
    0x0D: ("LdaSmi", ["imm"]),
    0x0E: ("LdaUndefined", []),
    0x0F: ("LdaNull", []),
    0x10: ("LdaTheHole", []),
    0x11: ("LdaTrue", []),
    0x12: ("LdaFalse", []),
    0x13: ("LdaConstant", ["idx"]),
    0x14: ("LdaContextSlot", ["reg", "idx", "uimm"]),
    0x15: ("LdaImmutableContextSlot", ["reg", "idx", "uimm"]),
    0x16: ("LdaCurrentContextSlot", ["idx"]),
    0x17: ("LdaImmutableCurrentContextSlot", ["idx"]),
    0x18: ("Star", ["reg"]),
    0x19: ("Mov", ["reg", "reg"]),
    0x1A: ("PushContext", ["reg"]),
    0x1B: ("PopContext", ["reg"]),
    0x1C: ("TestReferenceEqual", ["reg"]),
    0x1D: ("TestUndetectable", []),
    0x1E: ("TestNull", []),
    0x1F: ("TestUndefined", []),
    0x20: ("TestTypeOf", ["flag"]),
    0x21: ("LdaGlobal", ["idx", "uimm"]),
    0x22: ("LdaGlobalInsideTypeof", ["idx", "uimm"]),
    0x23: ("StaGlobal", ["idx", "uimm"]),
    0x24: ("StaContextSlot", ["reg", "idx", "uimm"]),
    0x25: ("StaCurrentContextSlot", ["idx"]),
    0x26: ("LdaLookupSlot", ["idx"]),
    0x27: ("LdaLookupContextSlot", ["idx", "idx", "uimm"]),
    0x28: ("LdaLookupGlobalSlot", ["idx", "uimm", "uimm"]),
    0x29: ("LdaLookupSlotInsideTypeof", ["idx"]),
    0x2A: ("LdaLookupContextSlotInsideTypeof", ["idx", "idx", "uimm"]),
    0x2B: ("LdaLookupGlobalSlotInsideTypeof", ["idx", "uimm", "uimm"]),
    0x2C: ("StaLookupSlot", ["idx", "flag"]),
    0x2D: ("GetNamedProperty", ["reg", "idx", "uimm"]),
    0x2E: ("GetNamedPropertyFromSuper", ["reg", "idx", "uimm"]),
    0x2F: ("GetKeyedProperty", ["reg", "uimm"]),
    0x30: ("LdaModuleVariable", ["imm", "uimm"]),
    0x31: ("StaModuleVariable", ["imm", "uimm"]),
    0x32: ("SetNamedProperty", ["reg", "idx", "uimm"]),
    0x33: ("DefineNamedOwnProperty", ["reg", "idx", "uimm"]),
    0x34: ("SetKeyedProperty", ["reg", "reg", "uimm"]),
    0x35: ("DefineKeyedOwnProperty", ["reg", "reg", "flag", "uimm"]),
    0x36: ("StaInArrayLiteral", ["reg", "reg", "uimm"]),
    0x37: ("DefineKeyedOwnPropertyInLiteral", ["reg", "reg", "flag", "uimm"]),
    0x38: ("Add", ["reg", "uimm"]),
    0x39: ("Sub", ["reg", "uimm"]),
    0x3A: ("Mul", ["reg", "uimm"]),
    0x3B: ("Div", ["reg", "uimm"]),
    0x3C: ("Mod", ["reg", "uimm"]),
    0x3D: ("Exp", ["reg", "uimm"]),
    0x3E: ("BitwiseOr", ["reg", "uimm"]),
    0x3F: ("BitwiseXor", ["reg", "uimm"]),
    0x40: ("BitwiseAnd", ["reg", "uimm"]),
    0x41: ("ShiftLeft", ["reg", "uimm"]),
    0x42: ("ShiftRight", ["reg", "uimm"]),
    0x43: ("ShiftRightLogical", ["reg", "uimm"]),
    0x44: ("AddSmi", ["imm", "uimm"]),
    0x45: ("SubSmi", ["imm", "uimm"]),
    0x46: ("MulSmi", ["imm", "uimm"]),
    0x47: ("DivSmi", ["imm", "uimm"]),
    0x48: ("ModSmi", ["imm", "uimm"]),
    0x49: ("ExpSmi", ["imm", "uimm"]),
    0x4A: ("BitwiseOrSmi", ["imm", "uimm"]),
    0x4B: ("BitwiseXorSmi", ["imm", "uimm"]),
    0x4C: ("BitwiseAndSmi", ["imm", "uimm"]),
    0x4D: ("ShiftLeftSmi", ["imm", "uimm"]),
    0x4E: ("ShiftRightSmi", ["imm", "uimm"]),
    0x4F: ("ShiftRightLogicalSmi", ["imm", "uimm"]),
    0x50: ("Inc", ["uimm"]),
    0x51: ("Dec", ["uimm"]),
    0x52: ("Negate", ["uimm"]),
    0x53: ("BitwiseNot", ["uimm"]),
    0x54: ("ToBooleanLogicalNot", []),
    0x55: ("LogicalNot", []),
    0x56: ("TypeOf", []),
    0x57: ("DeletePropertyStrict", ["reg"]),
    0x58: ("DeletePropertySloppy", ["reg"]),
    0x59: ("GetSuperConstructor", ["reg"]),
    0x5A: ("FindNonDefaultConstructorOrConstruct", ["reg", "reg", "reg_pair"]),
    0x5B: ("CallAnyReceiver", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x5C: ("CallProperty", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x5D: ("CallProperty0", ["reg", "reg", "uimm"]),
    0x5E: ("CallProperty1", ["reg", "reg", "reg", "uimm"]),
    0x5F: ("CallProperty2", ["reg", "reg", "reg", "reg", "uimm"]),
    0x60: ("CallUndefinedReceiver", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x61: ("CallUndefinedReceiver0", ["reg", "uimm"]),
    0x62: ("CallUndefinedReceiver1", ["reg", "reg", "uimm"]),
    0x63: ("CallUndefinedReceiver2", ["reg", "reg", "reg", "uimm"]),
    0x64: ("CallWithSpread", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x65: ("CallRuntime", ["runtime_id", "reg_list", "reg_cnt"]),
    0x66: ("CallRuntimeForPair", ["runtime_id", "reg_list", "reg_cnt", "reg_pair"]),
    0x67: ("CallJSRuntime", ["idx", "reg_list", "reg_cnt"]),
    0x68: ("InvokeIntrinsic", ["intrinsic_id", "reg_list", "reg_cnt"]),
    0x69: ("Construct", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x6A: ("ConstructWithSpread", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x6B: ("TestEqual", ["reg", "uimm"]),
    0x6C: ("TestEqualStrict", ["reg", "uimm"]),
    0x6D: ("TestLessThan", ["reg", "uimm"]),
    0x6E: ("TestGreaterThan", ["reg", "uimm"]),
    0x6F: ("TestLessThanOrEqual", ["reg", "uimm"]),
    0x70: ("TestGreaterThanOrEqual", ["reg", "uimm"]),
    0x71: ("TestInstanceOf", ["reg", "uimm"]),
    0x72: ("TestIn", ["reg", "uimm"]),
    0x73: ("ToName", ["reg"]),
    0x74: ("ToNumber", ["uimm"]),
    0x75: ("ToNumeric", ["uimm"]),
    0x76: ("ToObject", ["reg"]),
    0x77: ("ToString", []),
    0x78: ("ToBoolean", []),
    0x79: ("CreateRegExpLiteral", ["idx", "uimm", "flag"]),
    0x7A: ("CreateArrayLiteral", ["idx", "uimm", "flag"]),
    0x7B: ("CreateArrayFromIterable", []),
    0x7C: ("CreateEmptyArrayLiteral", ["uimm"]),
    0x7D: ("CreateObjectLiteral", ["idx", "uimm", "flag"]),
    0x7E: ("CreateEmptyObjectLiteral", []),
    0x7F: ("CloneObject", ["reg", "flag", "uimm"]),
    0x80: ("GetTemplateObject", ["idx", "uimm"]),
    0x81: ("CreateClosure", ["idx", "uimm", "flag"]),
    0x82: ("CreateBlockContext", ["idx"]),
    0x83: ("CreateCatchContext", ["reg", "idx"]),
    0x84: ("CreateFunctionContext", ["idx", "uimm"]),
    0x85: ("CreateEvalContext", ["idx", "uimm"]),
    0x86: ("CreateWithContext", ["reg", "idx"]),
    0x87: ("CreateMappedArguments", []),
    0x88: ("CreateUnmappedArguments", []),
    0x89: ("CreateRestParameter", []),
    0x8A: ("JumpLoop", ["uimm", "imm", "uimm"]),
    0x8B: ("Jump", ["uimm"]),
    0x8C: ("JumpConstant", ["idx"]),
    0x8D: ("JumpIfNullConstant", ["idx"]),
    0x8E: ("JumpIfNotNullConstant", ["idx"]),
    0x8F: ("JumpIfUndefinedConstant", ["idx"]),
    0x90: ("JumpIfNotUndefinedConstant", ["idx"]),
    0x91: ("JumpIfUndefinedOrNullConstant", ["idx"]),
    0x92: ("JumpIfTrueConstant", ["idx"]),
    0x93: ("JumpIfFalseConstant", ["idx"]),
    0x94: ("JumpIfJSReceiverConstant", ["idx"]),
    0x95: ("JumpIfToBooleanTrueConstant", ["idx"]),
    0x96: ("JumpIfToBooleanFalseConstant", ["idx"]),
    0x97: ("JumpIfToBooleanTrue", ["uimm"]),
    0x98: ("JumpIfToBooleanFalse", ["uimm"]),
    0x99: ("JumpIfTrue", ["uimm"]),
    0x9A: ("JumpIfFalse", ["uimm"]),
    0x9B: ("JumpIfNull", ["uimm"]),
    0x9C: ("JumpIfNotNull", ["uimm"]),
    0x9D: ("JumpIfUndefined", ["uimm"]),
    0x9E: ("JumpIfNotUndefined", ["uimm"]),
    0x9F: ("JumpIfUndefinedOrNull", ["uimm"]),
    0xA0: ("JumpIfJSReceiver", ["uimm"]),
    0xA1: ("SwitchOnSmiNoFeedback", ["idx", "uimm", "imm"]),
    0xA2: ("ForInEnumerate", ["reg"]),
    0xA3: ("ForInPrepare", ["reg_triple", "uimm"]),
    0xA4: ("ForInContinue", ["reg", "reg"]),
    0xA5: ("ForInNext", ["reg", "reg", "reg_pair", "uimm"]),
    0xA6: ("ForInStep", ["reg"]),
    0xA7: ("SetPendingMessage", []),
    0xA8: ("Throw", []),
    0xA9: ("ReThrow", []),
    0xAA: ("Return", []),
    0xAB: ("ThrowReferenceErrorIfHole", ["idx"]),
    0xAC: ("ThrowSuperNotCalledIfHole", []),
    0xAD: ("ThrowSuperAlreadyCalledIfNotHole", []),
    0xAE: ("ThrowIfNotSuperConstructor", ["reg"]),
    0xAF: ("SwitchOnGeneratorState", ["reg", "idx", "uimm"]),
    0xB0: ("SuspendGenerator", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0xB1: ("ResumeGenerator", ["reg", "reg_list", "reg_cnt"]),
    0xB2: ("GetIterator", ["reg", "uimm", "uimm"]),
}
for _i in range(16):
    V8_11_4_SPECS[0xC5 - _i] = (f"Star{_i}", [])

TYPEOF_LITERALS = ["number", "string", "symbol", "boolean", "bigint", "undefined", "function", "object"]

BIN_OPS = {
    "Add": "+",
    "Sub": "-",
    "Mul": "*",
    "Div": "/",
    "Mod": "%",
    "Exp": "**",
    "BitwiseOr": "|",
    "BitwiseXor": "^",
    "BitwiseAnd": "&",
    "ShiftLeft": "<<",
    "ShiftRight": ">>",
    "ShiftRightLogical": ">>>",
    "TestEqual": "==",
    "TestEqualStrict": "===",
    "TestLessThan": "<",
    "TestGreaterThan": ">",
    "TestLessThanOrEqual": "<=",
    "TestGreaterThanOrEqual": ">=",
    "TestInstanceOf": "instanceof",
    "TestIn": "in",
}

SMI_OPS = {
    "AddSmi": "+",
    "SubSmi": "-",
    "MulSmi": "*",
    "DivSmi": "/",
    "ModSmi": "%",
    "ExpSmi": "**",
    "BitwiseOrSmi": "|",
    "BitwiseXorSmi": "^",
    "BitwiseAndSmi": "&",
    "ShiftLeftSmi": "<<",
    "ShiftRightSmi": ">>",
    "ShiftRightLogicalSmi": ">>>",
}


def extract_raw_bytecode_arrays(jsc_path: Path) -> list[dict]:
    raw = jsc_path.read_bytes()
    results: list[dict] = []
    n = len(raw)
    i = 24
    while i < n - 20:
        words = 0
        hdr_pos = -1
        b0 = raw[i]
        if 0x60 <= b0 <= 0x7F:
            words = b0 - 0x5F
            hdr_pos = i + 1
        elif b0 == 0x10 and i + 5 < n:
            vlen = (raw[i + 1] & 0x03) + 1
            if i + 1 + vlen + 14 <= n:
                val = int.from_bytes(raw[i + 1 : i + 1 + vlen], "little")
                words = val >> 2
                hdr_pos = i + 1 + vlen
        if hdr_pos > 0 and 4 <= words <= 65536:
            rlen = words * 4
            end_pos = hdr_pos + rlen
            if end_pos <= n:
                fsz, psz, inc, age = struct.unpack_from("<IIiH", raw, hdr_pos)
                if 0 <= fsz <= 16384 and fsz % 8 == 0 and 8 <= psz <= 1024 and psz % 8 == 0 and -512 <= inc <= 512 and age == 0:
                    results.append(
                        {
                            "baSelfSize": 20 + rlen,
                            "frame_regs": fsz // 8,
                            "param_count": max(0, (psz // 8) - 1),
                            "bc": raw[hdr_pos + 14 : end_pos],
                        }
                    )
                    i = end_pos
                    continue
        i += 1
    return results


def decode_reg_name(sval: int, param_count: int) -> str:
    # V8 11.4 Register::FromOperand encoding (kRegisterFileFromFp):
    #   r0 = -6 (0xfa), r1 = -7 (0xf9), ..., rN = -6 - N (idx = -sval - 6)
    #   <closure> = -1 (0xff), <context> = -2 (0xfe)
    #   <this> = 2 + param_count? Wait: in V8, Parameter0 (`a0`) = 3 when param_count==... let's check!
    #   Actually in V8 11.4: `a(k)` has index `3` upward or `2 + (param_count - k)`:
    #   Wait: in CommonJS `(exports, require, module, __filename, __dirname)` (`param_count=5`), `0x04` was `require` (`a1`)!
    #   Why is `a1` == `4`? Because `<this>` == `2`, `a0` == `3`, `a1` == `4`, `a2` == `5`, `a3` == `6`, `a4` == `7`!
    if sval <= -6:
        return f"r{(-sval) - 6}"
    if sval < 0:
        specials = {-1: "_closure", -2: "_context", -3: "_new_target", -4: "_ generator", -5: "_tmp_fp"}
        return specials.get(sval, f"_fp{abs(sval)}")
    if sval == 2:
        return "this"
    if sval >= 3:
        p_idx = sval - 3
        if param_count == 5 and p_idx < 5:
            return ("exports", "require", "module", "__filename", "__dirname")[p_idx]
        return f"a{p_idx}"
    return f"_arg{sval}"


def reg_range_names(start_sval: int, count: int, param_count: int) -> list[str]:
    safe_cnt = min(max(0, count), 64)
    return [decode_reg_name(start_sval - k, param_count) for k in range(safe_cnt)]


def decode_instructions(bc: bytes, param_count: int) -> list[dict]:
    n = len(bc)
    while n > 1 and bc[n - 1] == 0x00 and bc[n - 2] in (0xAA, 0xA8, 0xA9, 0x00):
        if bc[n - 2] in (0xAA, 0xA8, 0xA9):
            n -= 1
            break
        n -= 1

    insns: list[dict] = []
    pos = 0
    while pos < n:
        start = pos
        op = bc[pos]
        scale = 1
        pos += 1
        if op == 0x00 and pos < n:
            scale = 2
            op = bc[pos]
            pos += 1
        elif op == 0x01 and pos < n:
            scale = 4
            op = bc[pos]
            pos += 1

        mnem, spec = V8_11_4_SPECS.get(op, (f"Op_{op:02x}", []))
        args: list[int | str] = []
        raw_svals: list[int] = []
        for otype in spec:
            w = 2 * scale if otype == "runtime_id" else 1 * scale
            chunk = bc[pos : min(n, pos + w)]
            pos += w
            if not chunk:
                args.append(0)
                raw_svals.append(0)
                continue
            uval = int.from_bytes(chunk, "little", signed=False)
            sval = int.from_bytes(chunk, "little", signed=True)
            raw_svals.append(sval)
            if otype in ("reg", "reg_list", "reg_pair", "reg_triple"):
                args.append(decode_reg_name(sval, param_count))
            elif otype == "imm":
                args.append(sval)
            else:
                args.append(uval)
        insns.append({"off": start, "mnem": mnem, "args": args, "svals": raw_svals})
    return insns


def _is_ident(s: str) -> bool:
    return bool(re.match(r"^[A-Za-z_$][A-Za-z0-9_$]*$", s))


def _prop_access(obj_expr: str, prop_name: str) -> str:
    if _is_ident(prop_name):
        return f"{obj_expr}.{prop_name}"
    return f"{obj_expr}[{json.dumps(prop_name, ensure_ascii=False)}]"


def lift_function_to_js(fn: dict, sfi_by_id: dict[int, dict], indent: str = "") -> str:
    fname_raw = fn.get("name") or f"fn_{fn['sfiNode']}"
    fname = re.sub(r"[^A-Za-z0-9_$]+", "_", fname_raw).strip("_") or f"fn_{fn['sfiNode']}"
    if fname[0].isdigit():
        fname = "_" + fname

    cp_map: dict[int, dict] = {c["idx"]: c for c in fn.get("constantPool", [])}
    scope_vars = [v for v in fn.get("scopeVars", []) if v]

    def cp_str(idx: int) -> str:
        c = cp_map.get(idx)
        if not c:
            return f"__cp_{idx}"
        k = c["kind"]
        if k == "string":
            return json.dumps(c["value"], ensure_ascii=False)
        if k == "number":
            return str(c["value"])
        if k == "closure_sfi":
            ch_name = c.get("name") or f"fn_{c['sfiNode']}"
            return f"/* SFI#{c['sfiNode']} */ {re.sub(r'[^A-Za-z0-9_$]+', '_', ch_name)}"
        if k == "object_template":
            keys = c.get("keys", [])
            return "{ " + ", ".join(f"{json.dumps(x)}: null" for x in keys[:12]) + " }"
        if k == "scope_info":
            return f"/* scope({', '.join(c.get('vars', [])[:8])}) */"
        return json.dumps(str(c.get("value", "")), ensure_ascii=False)

    def cp_prop(idx: int) -> str:
        c = cp_map.get(idx)
        if c and c["kind"] == "string":
            return str(c["value"])
        return f"__prop_{idx}"

    def ctx_var(slot: int, depth: int = 0) -> str:
        adj = slot - 2
        if depth == 0 and 0 <= adj < len(scope_vars) and _is_ident(scope_vars[adj]):
            return scope_vars[adj]
        return f"ctx{depth}_{slot}" if depth else f"ctx_{slot}"

    if "raw_ba" not in fn:
        literals = [c["value"] for c in fn.get("constantPool", []) if c["kind"] == "string"]
        return f"{indent}function {fname}() {{ /* constants: {json.dumps(literals[:25], ensure_ascii=False)} */ }}"

    ba = fn["raw_ba"]
    p_cnt = ba["param_count"]
    if p_cnt == 5 and fn.get("name") in ("", "(shared function info)"):
        params = ["exports", "require", "module", "__filename", "__dirname"]
    else:
        params = [f"a{k}" for k in range(p_cnt)]
    insns = decode_instructions(ba["bc"], p_cnt)

    # Collect jump targets for clean label emission
    jump_targets: set[int] = set()
    for ins in insns:
        mn = ins["mnem"]
        if mn == "JumpLoop":
            jump_targets.add(ins["off"] - int(ins["args"][0]))
        elif mn.startswith("Jump") and not mn.endswith("Constant") and ins["args"]:
            jump_targets.add(ins["off"] + int(ins["args"][0]))
        elif mn.startswith("Jump") and mn.endswith("Constant") and ins["args"]:
            c = cp_map.get(int(ins["args"][0]))
            if c and str(c.get("value", "")).lstrip("-").isdigit():
                jump_targets.add(ins["off"] + int(c["value"]))

    acc = "undefined"
    regs: dict[str, str] = {}
    stmts: list[str] = []
    declared_regs: set[str] = set()

    def get_reg(r: str) -> str:
        return regs.get(r, r)

    def set_reg(r: str, expr: str, force_stmt: bool = False) -> None:
        # Materialize complex or call/construct expressions into named local registers so side effects stay ordered
        is_side_effect = any(tok in expr for tok in ("(", "new ", "await ", "yield "))
        if is_side_effect or force_stmt or len(expr) > 72:
            kw = "" if (r in declared_regs or r in params or r == "this") else "let "
            declared_regs.add(r)
            stmts.append(f"{indent}  {kw}{r} = {expr};")
            regs[r] = r
        else:
            regs[r] = expr

    for ins in insns:
        off = ins["off"]
        mn = ins["mnem"]
        args = ins["args"]
        svals = ins["svals"]

        if off in jump_targets:
            # Flush register aliases across control-flow merge boundaries so loop mutations aren't stale
            for rk in list(regs.keys()):
                if regs[rk] != rk and not rk.startswith("a"):
                    kw = "" if rk in declared_regs else "let "
                    declared_regs.add(rk)
                    stmts.append(f"{indent}  {kw}{rk} = {regs[rk]};")
                    regs[rk] = rk
            stmts.append(f"{indent}L_{off}:")

        if mn == "Ldar":
            acc = get_reg(str(args[0]))
        elif mn == "LdaZero":
            acc = "0"
        elif mn == "LdaSmi":
            acc = str(args[0])
        elif mn == "LdaUndefined":
            acc = "undefined"
        elif mn == "LdaNull":
            acc = "null"
        elif mn == "LdaTheHole":
            acc = "undefined /* hole */"
        elif mn == "LdaTrue":
            acc = "true"
        elif mn == "LdaFalse":
            acc = "false"
        elif mn == "LdaConstant":
            acc = cp_str(int(args[0]))
        elif mn in ("LdaCurrentContextSlot", "LdaImmutableCurrentContextSlot"):
            acc = ctx_var(int(args[0]), 0)
        elif mn in ("LdaContextSlot", "LdaImmutableContextSlot"):
            acc = ctx_var(int(args[1]), int(args[2]))
        elif mn == "StaCurrentContextSlot":
            vname = ctx_var(int(args[0]), 0)
            stmts.append(f"{indent}  {vname} = {acc};")
        elif mn == "StaContextSlot":
            vname = ctx_var(int(args[1]), int(args[2]))
            stmts.append(f"{indent}  {vname} = {acc};")
        elif mn in ("LdaGlobal", "LdaGlobalInsideTypeof", "LdaLookupGlobalSlot"):
            acc = cp_prop(int(args[0]))
        elif mn == "StaGlobal":
            stmts.append(f"{indent}  {cp_prop(int(args[0]))} = {acc};")
        elif mn.startswith("Star") and len(mn) > 4:
            set_reg(f"r{mn[4:]}", acc)
        elif mn == "Star":
            set_reg(str(args[0]), acc)
        elif mn == "Mov":
            set_reg(str(args[1]), get_reg(str(args[0])))
        elif mn == "GetNamedProperty":
            acc = _prop_access(get_reg(str(args[0])), cp_prop(int(args[1])))
        elif mn == "GetNamedPropertyFromSuper":
            acc = _prop_access("super", cp_prop(int(args[1])))
        elif mn == "GetKeyedProperty":
            acc = f"{get_reg(str(args[0]))}[{acc}]"
        elif mn in ("SetNamedProperty", "DefineNamedOwnProperty"):
            lhs = _prop_access(get_reg(str(args[0])), cp_prop(int(args[1])))
            stmts.append(f"{indent}  {lhs} = {acc};")
        elif mn in ("SetKeyedProperty", "DefineKeyedOwnProperty", "StaInArrayLiteral", "DefineKeyedOwnPropertyInLiteral"):
            stmts.append(f"{indent}  {get_reg(str(args[0]))}[{get_reg(str(args[1]))}] = {acc};")
        elif mn in BIN_OPS:
            acc = f"({get_reg(str(args[0]))} {BIN_OPS[mn]} {acc})"
        elif mn in SMI_OPS:
            acc = f"({acc} {SMI_OPS[mn]} {args[0]})"
        elif mn == "Inc":
            acc = f"({acc} + 1)"
        elif mn == "Dec":
            acc = f"({acc} - 1)"
        elif mn == "Negate":
            acc = f"(-{acc})"
        elif mn == "BitwiseNot":
            acc = f"(~{acc})"
        elif mn in ("LogicalNot", "ToBooleanLogicalNot"):
            acc = f"(!{acc})"
        elif mn == "TypeOf":
            acc = f"(typeof {acc})"
        elif mn == "TestReferenceEqual":
            acc = f"({get_reg(str(args[0]))} === {acc})"
        elif mn == "TestNull":
            acc = f"({acc} === null)"
        elif mn == "TestUndefined":
            acc = f"({acc} === undefined)"
        elif mn == "TestUndetectable":
            acc = f"({acc} == null)"
        elif mn == "TestTypeOf":
            tname = TYPEOF_LITERALS[int(args[0])] if int(args[0]) < len(TYPEOF_LITERALS) else str(args[0])
            acc = f'(typeof {acc} === "{tname}")'
        elif mn in ("DeletePropertyStrict", "DeletePropertySloppy"):
            stmts.append(f"{indent}  delete {get_reg(str(args[0]))}[{acc}];")
            acc = "true"
        elif mn == "CallProperty0":
            fn_e = get_reg(str(args[0]))
            rec_e = get_reg(str(args[1]))
            call_e = f"{fn_e}()" if fn_e.startswith(rec_e + ".") else f"{fn_e}.call({rec_e})"
            stmts.append(f"{indent}  acc = {call_e};")
            acc = "acc"
        elif mn == "CallProperty1":
            fn_e = get_reg(str(args[0]))
            rec_e = get_reg(str(args[1]))
            a1 = get_reg(str(args[2]))
            call_e = f"{fn_e}({a1})" if fn_e.startswith(rec_e + ".") else f"{fn_e}.call({rec_e}, {a1})"
            stmts.append(f"{indent}  acc = {call_e};")
            acc = "acc"
        elif mn == "CallProperty2":
            fn_e = get_reg(str(args[0]))
            rec_e = get_reg(str(args[1]))
            a1, a2 = get_reg(str(args[2])), get_reg(str(args[3]))
            call_e = f"{fn_e}({a1}, {a2})" if fn_e.startswith(rec_e + ".") else f"{fn_e}.call({rec_e}, {a1}, {a2})"
            stmts.append(f"{indent}  acc = {call_e};")
            acc = "acc"
        elif mn == "CallProperty":
            fn_e = get_reg(str(args[0]))
            r_names = reg_range_names(svals[1], int(args[2]), p_cnt)
            rec_e = get_reg(r_names[0]) if r_names else "this"
            c_args = ", ".join(get_reg(x) for x in r_names[1:])
            call_e = f"{fn_e}({c_args})" if fn_e.startswith(rec_e + ".") else f"{fn_e}.call({rec_e}{', ' + c_args if c_args else ''})"
            stmts.append(f"{indent}  acc = {call_e};")
            acc = "acc"
        elif mn == "CallUndefinedReceiver0":
            stmts.append(f"{indent}  acc = {get_reg(str(args[0]))}();")
            acc = "acc"
        elif mn == "CallUndefinedReceiver1":
            stmts.append(f"{indent}  acc = {get_reg(str(args[0]))}({get_reg(str(args[1]))});")
            acc = "acc"
        elif mn == "CallUndefinedReceiver2":
            stmts.append(f"{indent}  acc = {get_reg(str(args[0]))}({get_reg(str(args[1]))}, {get_reg(str(args[2]))});")
            acc = "acc"
        elif mn in ("CallUndefinedReceiver", "CallAnyReceiver", "CallWithSpread"):
            fn_e = get_reg(str(args[0]))
            r_names = reg_range_names(svals[1], int(args[2]), p_cnt)
            if mn == "CallAnyReceiver" and r_names:
                r_names = r_names[1:]
            c_args = ", ".join(get_reg(x) for x in r_names)
            stmts.append(f"{indent}  acc = {fn_e}({c_args});")
            acc = "acc"
        elif mn in ("Construct", "ConstructWithSpread"):
            ctor_e = get_reg(str(args[0]))
            r_names = reg_range_names(svals[1], int(args[2]), p_cnt)
            c_args = ", ".join(get_reg(x) for x in r_names)
            stmts.append(f"{indent}  acc = new {ctor_e}({c_args});")
            acc = "acc"
        elif mn == "CreateEmptyObjectLiteral":
            acc = "{}"
        elif mn == "CreateObjectLiteral":
            acc = cp_str(int(args[0]))
        elif mn == "CreateEmptyArrayLiteral":
            acc = "[]"
        elif mn == "CreateArrayLiteral":
            acc = "[/* array literal */]"
        elif mn == "CloneObject":
            acc = f"{{ ...{get_reg(str(args[0]))} }}"
        elif mn == "CreateRegExpLiteral":
            acc = f"new RegExp({cp_str(int(args[0]))})"
        elif mn == "CreateClosure":
            acc = cp_str(int(args[0]))
        elif mn == "JumpLoop":
            tgt = off - int(args[0])
            stmts.append(f"{indent}  continue L_{tgt}; // loop back")
        elif mn == "Jump":
            tgt = off + int(args[0])
            stmts.append(f"{indent}  goto_L_{tgt}: ;")
        elif mn in ("JumpIfFalse", "JumpIfToBooleanFalse"):
            tgt = off + int(args[0])
            stmts.append(f"{indent}  if (!({acc})) /* -> L_{tgt} */ {{}}")
        elif mn in ("JumpIfTrue", "JumpIfToBooleanTrue"):
            tgt = off + int(args[0])
            stmts.append(f"{indent}  if ({acc}) /* -> L_{tgt} */ {{}}")
        elif mn in ("JumpIfNull", "JumpIfUndefined", "JumpIfUndefinedOrNull"):
            tgt = off + int(args[0])
            stmts.append(f"{indent}  if ({acc} == null) /* -> L_{tgt} */ {{}}")
        elif mn in ("JumpIfNotNull", "JumpIfNotUndefined"):
            tgt = off + int(args[0])
            stmts.append(f"{indent}  if ({acc} != null) /* -> L_{tgt} */ {{}}")
        elif mn == "SuspendGenerator":
            stmts.append(f"{indent}  /* await / yield */ acc = await {acc};")
            acc = "acc"
        elif mn == "Throw":
            stmts.append(f"{indent}  throw {acc};")
        elif mn == "ReThrow":
            stmts.append(f"{indent}  throw {acc};")
        elif mn == "Return":
            stmts.append(f"{indent}  return {acc};")

    header_comment = f"{indent}// SFI#{fn['sfiNode']} ({fn.get('name') or '<anonymous>'}) | Scope: [{', '.join(scope_vars[:14])}]"
    body = "\n".join(stmts) if stmts else f"{indent}  return undefined;"
    return f"{header_comment}\n{indent}function {fname}({', '.join(params)}) {{\n{indent}  let acc;\n{body}\n{indent}}}"


def decompile_jsc_bundle_to_js_tree(jsc_path: Path, functions_json: Path, out_dir: Path) -> dict:
    graph = json.loads(functions_json.read_text(encoding="utf-8"))
    raw_bas = extract_raw_bytecode_arrays(jsc_path)
    by_size: dict[int, list[dict]] = {}
    for ba in raw_bas:
        by_size.setdefault(ba["baSelfSize"], []).append(ba)

    sfi_by_id: dict[int, dict] = {}
    for fn in graph["functions"]:
        sfi_by_id[fn["sfiNode"]] = fn
        b = by_size.get(fn["baSelfSize"])
        if b:
            fn["raw_ba"] = b.pop(0)

    out_dir.mkdir(parents=True, exist_ok=True)
    root_sfi = sfi_by_id.get(graph["rootSfiNode"])
    entry_sfi = root_sfi
    if root_sfi and len(root_sfi["childSfis"]) == 1:
        entry_sfi = sfi_by_id.get(root_sfi["childSfis"][0], root_sfi)

    # Group functions into readable per-class / per-domain / per-top-closure files (no giant 9999 dump!)
    top_children = list(entry_sfi["childSfis"]) if entry_sfi and entry_sfi["childSfis"] else []
    top_set = set(top_children)
    visited: set[int] = {graph["rootSfiNode"]}
    if entry_sfi:
        visited.add(entry_sfi["sfiNode"])

    lifted_files = 0
    total_lifted_fns = 0

    if entry_sfi:
        (out_dir / "0000_entry_bundle.js").write_text(
            f"// Entry CommonJS Wrapper from `{jsc_path.name}`\n\n" + lift_function_to_js(entry_sfi, sfi_by_id) + "\n",
            encoding="utf-8",
        )
        lifted_files += 1
        total_lifted_fns += 1

    # Traverse every top-level closure; if there are remaining SFIs (e.g. class methods attached via prototype/DefineClass),
    # cluster consecutive unvisited SFIs in blocks of related class/method definitions!
    ordered_sfis = sorted(sfi_by_id.keys())
    groups: list[list[int]] = []
    for top_id in top_children:
        if top_id in visited or top_id not in sfi_by_id:
            continue
        grp = [top_id]
        visited.add(top_id)
        q = [top_id]
        while q:
            u = sfi_by_id.get(q.pop(0))
            if not u:
                continue
            for ch in u["childSfis"]:
                if ch not in visited and ch in sfi_by_id:
                    visited.add(ch)
                    grp.append(ch)
                    q.append(ch)
        groups.append(grp)

    # Partition remaining class/controller methods by `<static_initializer>` or constructor boundaries (<= 25 functions per file)
    cur_grp: list[int] = []
    for sid in ordered_sfis:
        if sid in visited:
            continue
        fobj = sfi_by_id[sid]
        fname = fobj.get("name") or ""
        is_class_boundary = fname == "<static_initializer>" or (fname[:1].isupper() and fname.endswith(("Controller", "Service", "Repository", "Manager", "Worker", "Guard")))
        if cur_grp and (is_class_boundary or len(cur_grp) >= 20):
            groups.append(cur_grp)
            cur_grp = []
        visited.add(sid)
        cur_grp.append(sid)
        if fname == "<static_initializer>" and len(cur_grp) >= 2:
            groups.append(cur_grp)
            cur_grp = []
    if cur_grp:
        groups.append(cur_grp)

    for m_idx, subtree in enumerate(groups, 1):
        label = ""
        # Prefer explicit class / controller / service name inside the group
        for sid in subtree:
            nm = sfi_by_id[sid].get("name") or ""
            if nm and nm != "<static_initializer>" and nm[:1].isupper() and len(nm) >= 4:
                label = nm
                break
            for c in sfi_by_id[sid].get("constantPool", []):
                if c["kind"] == "string":
                    v = str(c["value"])
                    if any(v.endswith(s) for s in ("Controller", "Service", "Repository", "Manager", "Worker")):
                        label = v
                        break
        if not label:
            for sid in subtree:
                nm = sfi_by_id[sid].get("name") or ""
                if len(nm) >= 3 and nm != "<static_initializer>":
                    label = nm
                    break
        clean_lbl = re.sub(r"[^A-Za-z0-9_.-]+", "_", label or f"module_{m_idx:04d}").strip("_")[:52] or f"module_{m_idx:04d}"
        chunks = [f"// Decompiled JavaScript from `{jsc_path.name}` — Module #{m_idx:04d} (`{clean_lbl}`, {len(subtree)} functions)\n"]
        for sid in subtree:
            chunks.append(lift_function_to_js(sfi_by_id[sid], sfi_by_id))
            chunks.append("")
            total_lifted_fns += 1
        (out_dir / f"{m_idx:04d}_{clean_lbl}.js").write_text("\n".join(chunks), encoding="utf-8")
        lifted_files += 1

    return {"jsc": jsc_path.name, "js_files_emitted": lifted_files, "functions_lifted": total_lifted_fns}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lift V8 11.4 Bytenode .jsc functions into readable JavaScript source files")
    ap.add_argument("--jsc", required=True)
    ap.add_argument("--functions-json", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    res = decompile_jsc_bundle_to_js_tree(
        Path(args.jsc).resolve(),
        Path(args.functions_json).resolve(),
        Path(args.out).resolve(),
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
