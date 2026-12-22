#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reconstruct_v8_jsc.py — Execution-Free V8 Bytenode (.jsc) Function-Graph, ScopeInfo,
ConstantPool, Raw BytecodeArray Extractor & V8 Ignition Disassembler.

Works on Electron / Node Bytenode `.jsc` binaries WITHOUT executing target application logic:
  1. Deserializes the `.jsc` `vm.Script` cachedData into its uninvoked outer CommonJS wrapper
     (`ELECTRON_RUN_AS_NODE=1` + `--heap-profiler-show-hidden-objects`) and parses `v8.writeHeapSnapshot()`
     to recover every `SharedFunctionInfo`, `ScopeInfo` variable list, `ObjectBoilerplateDescription`,
     exact ordered `ConstantPool[0..K-1]`, and the full nested Closure / Module / Class tree.
  2. Extracts raw `BytecodeArray` (`frame_size`, `parameter_size`, raw Ignition opcodes) directly from
     the V8 `0xC0DE` serialized stream (`kFixedRawData` `0x60..0x7F` & `kVariableRawData` `0x10` `GetInt()`),
     calibrates exact V8 Ignition opcode mnemonics from the target runtime's `--print-bytecode`, and emits:
       - `<stem>_summary.json`
       - `<stem>_functions.json`
       - `<stem>_disassembly.v8asm`
       - `modules/<NNN>_<ModuleOrClassName>.reconstructed.js`
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


# Canonical V8 11.x (Electron 25 / Node 18) fallback opcode table; dynamically refined via `--print-bytecode`
BASE_V8_11_OPCODES: dict[int, tuple[str, list[str]]] = {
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
    0x2D: ("GetNamedProperty", ["reg", "idx", "uimm"]),
    0x2E: ("GetNamedPropertyFromSuper", ["reg", "idx", "uimm"]),
    0x2F: ("GetKeyedProperty", ["reg", "uimm"]),
    0x32: ("SetNamedProperty", ["reg", "idx", "uimm"]),
    0x33: ("DefineNamedOwnProperty", ["reg", "idx", "uimm"]),
    0x34: ("SetKeyedProperty", ["reg", "reg", "uimm"]),
    0x35: ("DefineKeyedOwnProperty", ["reg", "reg", "flag", "uimm"]),
    0x36: ("StaInArrayLiteral", ["reg", "reg", "uimm"]),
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
    0x50: ("Inc", ["uimm"]),
    0x51: ("Dec", ["uimm"]),
    0x52: ("ToBooleanLogicalNot", []),
    0x53: ("LogicalNot", []),
    0x54: ("TypeOf", []),
    0x58: ("CallAnyReceiver", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x59: ("CallProperty", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x5A: ("CallProperty0", ["reg", "reg", "uimm"]),
    0x5B: ("CallProperty1", ["reg", "reg", "reg", "uimm"]),
    0x5C: ("CallProperty2", ["reg", "reg", "reg", "reg", "uimm"]),
    0x5D: ("CallUndefinedReceiver", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x5E: ("CallUndefinedReceiver0", ["reg", "uimm"]),
    0x5F: ("CallUndefinedReceiver1", ["reg", "reg", "uimm"]),
    0x60: ("CallUndefinedReceiver2", ["reg", "reg", "reg", "uimm"]),
    0x61: ("CallRuntime", ["runtime_id", "reg_list", "reg_cnt"]),
    0x69: ("Construct", ["reg", "reg_list", "reg_cnt", "uimm"]),
    0x6A: ("TestEqual", ["reg", "uimm"]),
    0x6B: ("TestEqualStrict", ["reg", "uimm"]),
    0x6C: ("TestLessThan", ["reg", "uimm"]),
    0x6D: ("TestGreaterThan", ["reg", "uimm"]),
    0x6E: ("TestLessThanOrEqual", ["reg", "uimm"]),
    0x6F: ("TestGreaterThanOrEqual", ["reg", "uimm"]),
    0x70: ("TestInstanceOf", ["reg", "uimm"]),
    0x71: ("TestIn", ["reg", "uimm"]),
    0x7B: ("CreateArrayLiteral", ["idx", "uimm", "flag"]),
    0x7D: ("CreateObjectLiteral", ["idx", "uimm", "flag"]),
    0x7E: ("CreateEmptyObjectLiteral", []),
    0x7F: ("CloneObject", ["reg", "flag", "uimm"]),
    0x81: ("CreateClosure", ["idx", "uimm", "flag"]),
    0x82: ("CreateBlockContext", ["idx"]),
    0x83: ("CreateCatchContext", ["reg", "idx"]),
    0x84: ("CreateFunctionContext", ["idx", "uimm"]),
    0x8A: ("JumpLoop", ["uimm", "imm", "uimm"]),
    0x8B: ("Jump", ["uimm"]),
    0x8C: ("JumpConstant", ["idx"]),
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
    0xA8: ("Throw", []),
    0xA9: ("ReThrow", []),
    0xAA: ("Return", []),
    0xAB: ("ThrowReferenceErrorIfHole", ["idx"]),
    0xB2: ("GetIterator", ["reg", "uimm", "uimm"]),
}
for _i in range(16):
    BASE_V8_11_OPCODES[0xC5 - _i] = (f"Star{_i}", [])


def calibrate_v8_opcodes_from_runtime(runtime_exe: str) -> dict[int, tuple[str, int]]:
    """
    Runs `<runtime_exe> --print-bytecode` on a comprehensive JS probe and learns the exact
    `(opcode_byte -> (mnemonic, single_scale_byte_len))` mapping directly from V8's own disassembler!
    """
    table: dict[int, tuple[str, int]] = {}
    for op, (mn, ops) in BASE_V8_11_OPCODES.items():
        sz = 1 + sum(2 if o == "runtime_id" else 1 for o in ops)
        table[op] = (mn, sz)

    probe_js = r"""
    function __probe_all__(a, b, c) {
      let x = a + b - c * 2 / 3 % 5 ** 2;
      x = (x | 1) ^ (x & 3) << 1 >> 2 >>> 1;
      const obj = { k1: a, k2: [1, 2, ...b], [c]: true };
      class Sub extends Array { constructor(v) { super(v); this.v = super.length; } }
      for (const k in obj) { if (k in obj && obj instanceof Object) delete obj[k]; }
      for (const item of [a, b]) { if (item === null || item == undefined || typeof item === 'string') continue; }
      switch (a) { case 1: x++; break; case 2: x--; break; default: x = !x; }
      try { if (a < b && a <= c || a > b && a >= c) throw new Sub(1); } catch (e) { x = e.v ?? 0; }
      async function af(p) { return await p; }
      function* gf(g) { yield g; }
      return { x, af, gf };
    }
    __probe_all__(1, [2], 'k');
    """
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    try:
        res = subprocess.run(
            [runtime_exe, "--print-bytecode", "-e", probe_js],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        line_re = re.compile(r"@\s*\d+\s*:\s*([0-9a-fA-F]{2}(?:\s+[0-9a-fA-F]{2})*)\s+([A-Za-z0-9_.]+)")
        for m in line_re.finditer(res.stdout):
            hex_bytes = m.group(1).strip().split()
            mnem = m.group(2).split(".")[0]
            op0 = int(hex_bytes[0], 16)
            if op0 in (0x00, 0x01):  # Wide / ExtraWide prefix
                continue
            table[op0] = (mnem, len(hex_bytes))
    except Exception:
        pass
    return table


def extract_v8_heap_function_graph(jsc_path: Path, runtime_exe: str, out_raw_json: Path) -> dict:
    js_extractor = r"""
const fs = require('fs'), vm = require('vm'), v8 = require('v8'), zlib = require('zlib');
v8.setFlagsFromString('--no-lazy --no-flush-bytecode --heap-profiler-show-hidden-objects --heap-snapshot-string-limit=65536');
const [jscPath, outJson] = process.argv.slice(1);
let buf = fs.readFileSync(jscPath);
if (!buf.subarray(2, 4).equals(Buffer.from([0xde, 0xc0]))) buf = zlib.brotliDecompressSync(buf);
const dummy = new vm.Script('"use strict"', { produceCachedData: true }).createCachedData();
dummy.subarray(12, 16).copy(buf, 12);
const srcLen = buf.subarray(8, 12).reduce((s, n, p) => s + n * Math.pow(256, p), 0);
const pad = srcLen > 1 ? ('"' + '\u200b'.repeat(srcLen - 2) + '"') : '';
global.__JSC_ROOT__ = new vm.Script(pad, { cachedData: buf }).runInThisContext();

const sf = v8.writeHeapSnapshot();
const snap = JSON.parse(fs.readFileSync(sf, 'utf8'));
fs.unlinkSync(sf);

const meta = snap.snapshot.meta;
const NF = meta.node_fields.length, EF = meta.edge_fields.length;
const nT = meta.node_fields.indexOf('type'), nN = meta.node_fields.indexOf('name');
const nId = meta.node_fields.indexOf('id'), nS = meta.node_fields.indexOf('self_size'), nE = meta.node_fields.indexOf('edge_count');
const eT = meta.edge_fields.indexOf('type'), eN = meta.edge_fields.indexOf('name_or_index'), eTo = meta.edge_fields.indexOf('to_node');
const nTypes = meta.node_types[0], eTypes = meta.edge_types[0], strs = snap.strings, nodes = snap.nodes, edges = snap.edges;
const nCnt = nodes.length / NF, eOff = new Int32Array(nCnt);
for (let i = 0, c = 0; i < nCnt; i++) { eOff[i] = c; c += nodes[i * NF + nE] * EF; }

function edgeName(et, rn) {
  return (et === 'element' || et === 'hidden') ? String(rn) : (strs[rn] || String(rn));
}

let wNode = -1;
for (let i = 0; i < nCnt && wNode === -1; i++) {
  for (let e = 0, eo = eOff[i], ec = nodes[i * NF + nE]; e < ec; e++) {
    if (eTypes[edges[eo + e * EF + eT]] === 'property' && strs[edges[eo + e * EF + eN]] === '__JSC_ROOT__') {
      wNode = edges[eo + e * EF + eTo] / NF;
      break;
    }
  }
}

let rootSfi = -1, targetScript = -1;
for (let e = 0, eo = eOff[wNode]; e < nodes[wNode * NF + nE]; e++) {
  if (strs[edges[eo + e * EF + eN]] === 'shared') rootSfi = edges[eo + e * EF + eTo] / NF;
}
for (let e = 0, eo = eOff[rootSfi]; e < nodes[rootSfi * NF + nE]; e++) {
  if (strs[edges[eo + e * EF + eN]] === 'script_or_debug_info') targetScript = edges[eo + e * EF + eTo] / NF;
}

function readFixedArrayItems(arrNode, maxItems = 256) {
  const items = [];
  for (let e = 0, eo = eOff[arrNode], ec = nodes[arrNode * NF + nE]; e < ec; e++) {
    const et = eTypes[edges[eo + e * EF + eT]], rn = edges[eo + e * EF + eN];
    const k = edgeName(et, rn);
    if (!/^\d+$/.test(k)) continue;
    const idx = parseInt(k, 10);
    if (idx >= maxItems) continue;
    const v = edges[eo + e * EF + eTo] / NF;
    const vt = nTypes[nodes[v * NF + nT]], vn = strs[nodes[v * NF + nN]] || '';
    if (vt.includes('string') && !vn.startsWith('\u200b')) {
      items.push({ idx, kind: 'string', value: vn });
    } else if (vt === 'number') {
      items.push({ idx, kind: 'number', value: vn });
    } else {
      items.push({ idx, kind: vt, value: vn, refNode: v });
    }
  }
  items.sort((a, b) => a.idx - b.idx);
  return items;
}

const sfiMap = new Map();
for (let i = 0; i < nCnt; i++) {
  if (nTypes[nodes[i * NF + nT]] !== 'code') continue;
  let scr = -1, ba = -1, sc = -1;
  for (let e = 0, eo = eOff[i], ec = nodes[i * NF + nE]; e < ec; e++) {
    const et = eTypes[edges[eo + e * EF + eT]], en = edgeName(et, edges[eo + e * EF + eN]);
    const v = edges[eo + e * EF + eTo] / NF;
    if (en === 'script_or_debug_info') scr = v;
    else if (en === 'function_data') ba = v;
    else if (en === 'name_or_scope_info') sc = v;
  }
  if (scr !== targetScript || ba < 0) continue;

  const scopeVars = [];
  if (sc >= 0) {
    for (let e = 0, eo = eOff[sc], ec = nodes[sc * NF + nE]; e < ec; e++) {
      const sv = edges[eo + e * EF + eTo] / NF;
      const svt = nTypes[nodes[sv * NF + nT]], svn = strs[nodes[sv * NF + nN]] || '';
      if (svt.includes('string') && svn && !svn.startsWith('\u200b') && !scopeVars.includes(svn)) {
        scopeVars.push(svn);
      }
    }
  }

  let cpItems = [];
  for (let e = 0, eo = eOff[ba], ec = nodes[ba * NF + nE]; e < ec; e++) {
    const v = edges[eo + e * EF + eTo] / NF;
    if ((strs[nodes[v * NF + nN]] || '') === '(constant pool)') {
      cpItems = readFixedArrayItems(v, 4096);
      break;
    }
  }

  sfiMap.set(i, {
    sfiNode: i,
    heapId: nodes[i * NF + nId],
    name: strs[nodes[i * NF + nN]] || '',
    baNode: ba,
    baSelfSize: nodes[ba * NF + nS],
    scopeVars,
    rawCp: cpItems
  });
}

// Resolve constant pool references (child SFIs, ObjectBoilerplateDescription, ScopeInfo)
const functions = [];
for (const [sfiNode, info] of sfiMap.entries()) {
  const cp = [];
  const childSfis = [];
  for (const item of info.rawCp) {
    if (item.refNode !== undefined && sfiMap.has(item.refNode)) {
      const child = sfiMap.get(item.refNode);
      childSfis.push(item.refNode);
      cp.push({ idx: item.idx, kind: 'closure_sfi', sfiNode: item.refNode, name: child.name || `anon_${item.refNode}` });
    } else if (item.refNode !== undefined && item.value.includes('ObjectBoilerplateDescription')) {
      const props = readFixedArrayItems(item.refNode, 128)
        .filter(x => x.kind === 'string')
        .map(x => x.value);
      cp.push({ idx: item.idx, kind: 'object_template', keys: props });
    } else if (item.refNode !== undefined && item.value.includes('ScopeInfo')) {
      const sv = [];
      for (let e = 0, eo = eOff[item.refNode], ec = nodes[item.refNode * NF + nE]; e < ec; e++) {
        const v = edges[eo + e * EF + eTo] / NF;
        if (nTypes[nodes[v * NF + nT]].includes('string')) {
          const s = strs[nodes[v * NF + nN]] || '';
          if (s && !sv.includes(s)) sv.push(s);
        }
      }
      cp.push({ idx: item.idx, kind: 'scope_info', vars: sv });
    } else {
      cp.push({ idx: item.idx, kind: item.kind, value: item.value });
    }
  }
  functions.push({
    sfiNode,
    isRoot: sfiNode === rootSfi,
    name: info.name,
    baSelfSize: info.baSelfSize,
    scopeVars: info.scopeVars,
    childSfis,
    constantPool: cp
  });
}

const out = {
  scriptName: strs[nodes[targetScript * NF + nN]] || '',
  originalSourceLength: srcLen,
  rootSfiNode: rootSfi,
  totalFunctions: functions.length,
  functions
};
fs.writeFileSync(outJson, JSON.stringify(out, null, 2));
"""
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    subprocess.run(
        [runtime_exe, "--max-old-space-size=4096", "-e", js_extractor, str(jsc_path), str(out_raw_json)],
        check=True,
        env=env,
        capture_output=True,
        text=True,
        timeout=240,
    )
    return json.loads(out_raw_json.read_text(encoding="utf-8"))


def extract_raw_bytecode_arrays_from_jsc(jsc_path: Path) -> list[dict]:
    """
    Scans the V8 `0xC0DE` serialized snapshot stream for `BytecodeArray` raw payload blocks:
      - `0x60..0x7F` (`kFixedRawData`): `words = byte - 0x5F`
      - `0x10` (`kVariableRawData`): V8 `GetInt()` where `len_bytes = (b0 & 3) + 1`, `words = val >> 2`
    Followed immediately by `[uint32 frame_size][uint32 param_size][int32 incoming_reg][uint16 age][bytecode...]`.
    """
    raw = jsc_path.read_bytes()
    if raw[2:4] != b"\xde\xc0":
        try:
            import brotli  # type: ignore

            raw = brotli.decompress(raw)
        except Exception:
            pass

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
            tag = raw[i + 1]
            vlen = (tag & 0x03) + 1
            if i + 1 + vlen + 14 <= n:
                val = int.from_bytes(raw[i + 1 : i + 1 + vlen], "little")
                words = val >> 2
                hdr_pos = i + 1 + vlen

        if hdr_pos > 0 and 4 <= words <= 65536:
            raw_bytes_len = words * 4
            end_pos = hdr_pos + raw_bytes_len
            if end_pos <= n:
                fsz, psz, inc, age = struct.unpack_from("<IIiH", raw, hdr_pos)
                if (
                    0 <= fsz <= 16384
                    and fsz % 8 == 0
                    and 8 <= psz <= 1024
                    and psz % 8 == 0
                    and -512 <= inc <= 512
                    and age == 0
                ):
                    bc = raw[hdr_pos + 14 : end_pos]
                    # Strip trailing 0x00 alignment padding after terminal Return/Throw/JumpLoop (max 3 pad bytes)
                    results.append(
                        {
                            "stream_offset": hdr_pos,
                            "baSelfSize": 20 + raw_bytes_len,
                            "frame_registers": fsz // 8,
                            "param_count": max(0, (psz // 8) - 1),
                            "bytecode_bytes": bc,
                        }
                    )
                    i = end_pos
                    continue
        i += 1
    return results


def _format_reg(reg_byte: int, param_count: int) -> str:
    signed = reg_byte - 256 if reg_byte >= 128 else reg_byte
    if signed < 0:
        r_idx = (-signed) - 1
        return f"r{r_idx}"
    if signed >= 2:
        a_idx = signed - 3
        if a_idx == -1:
            return "<this>"
        return f"a{a_idx}"
    return f"reg({signed})"


def disassemble_ignition_bytecode(
    bc: bytes,
    cp_lookup: dict[int, str],
    opcode_table: dict[int, tuple[str, int]],
    param_count: int = 0,
    max_insns: int = 400,
) -> list[str]:
    lines: list[str] = []
    pos = 0
    n = len(bc)
    count = 0
    # Trim up to 3 trailing 0x00 alignment bytes after Return (0xAA) or Throw (0xA8) or ReThrow (0xA9)
    while n > 1 and bc[n - 1] == 0x00 and bc[n - 2] in (0xAA, 0xA8, 0xA9, 0x00):
        if bc[n - 2] in (0xAA, 0xA8, 0xA9):
            n -= 1
            break
        n -= 1

    while pos < n and count < max_insns:
        op = bc[pos]
        scale = 1
        cur = pos + 1
        if op == 0x00 and cur < n:  # Wide
            scale = 2
            op = bc[cur]
            cur += 1
        elif op == 0x01 and cur < n:  # ExtraWide
            scale = 4
            op = bc[cur]
            cur += 1

        mnem, base_len = opcode_table.get(op, (f"Op_{op:02x}", 1))
        n_operands_bytes = max(0, (base_len - 1) * scale)
        operands_raw = bc[cur : min(n, cur + n_operands_bytes)]
        insn_end = min(n, cur + n_operands_bytes)

        # Decode operands with ConstantPool resolution for known index-bearing mnemonics
        annot = ""
        op_spec = BASE_V8_11_OPCODES.get(op, (mnem, []))[1]
        if op_spec and len(operands_raw) == sum((2 if t == "runtime_id" else 1) * scale for t in op_spec):
            parts = []
            off = 0
            for otype in op_spec:
                width = (2 if otype == "runtime_id" else 1) * scale
                chunk = operands_raw[off : off + width]
                off += width
                uval = int.from_bytes(chunk, "little", signed=False)
                sval = int.from_bytes(chunk, "little", signed=True)
                if otype in ("reg", "reg_list") and scale == 1:
                    parts.append(_format_reg(uval, param_count))
                elif otype == "idx":
                    parts.append(f"[{uval}]")
                    if uval in cp_lookup:
                        annot = f"  // {cp_lookup[uval]}"
                elif otype == "imm":
                    parts.append(str(sval))
                else:
                    parts.append(str(uval))
            op_str = ", ".join(parts)
        else:
            op_str = " ".join(f"{b:02x}" for b in operands_raw)

        hex_col = " ".join(f"{b:02x}" for b in bc[pos:insn_end])
        prefix = "Wide." if scale == 2 else ("ExtraWide." if scale == 4 else "")
        lines.append(f"  {pos:4d} : {hex_col:<18} {prefix}{mnem} {op_str}{annot}".rstrip())
        pos = insn_end
        count += 1

    if pos < n:
        lines.append(f"  ... ({n - pos} more bytecode bytes truncated)")
    return lines


def infer_module_label(fn_obj: dict, sfi_by_id: dict[int, dict], idx: int) -> str:
    if fn_obj.get("name"):
        clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", fn_obj["name"]).strip("_")
        if len(clean) >= 3:
            return clean[:48]

    # Inspect strings & child function names in subtree
    candidates: list[str] = []
    queue = [fn_obj["sfiNode"]]
    seen = set(queue)
    while queue and len(seen) < 40:
        curr = sfi_by_id.get(queue.pop(0))
        if not curr:
            continue
        if curr.get("name") and len(curr["name"]) >= 4:
            candidates.append(curr["name"])
        for c in curr.get("constantPool", []):
            if c["kind"] == "string":
                val = str(c.get("value") or "")
                if any(val.endswith(suf) for suf in ("Controller", "Service", "Repository", "Manager", "Helper", "Guard", "Worker")):
                    return re.sub(r"[^A-Za-z0-9_.-]+", "_", val)[:48]
                if re.match(r"^(?:COMMON|PROFILE|SETTINGS|TASKING|automation|syncActions)\.[A-Za-z0-9_.-]+$", val):
                    candidates.append(val.split(".")[0] + "_" + val.split(".")[1])
            elif c["kind"] == "closure_sfi" and c["sfiNode"] not in seen:
                seen.add(c["sfiNode"])
                queue.append(c["sfiNode"])

    for cand in candidates:
        clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", cand).strip("_")
        if len(clean) >= 4:
            return clean[:48]
    return f"module_{idx:03d}"


def reconstruct_jsc(jsc_path: Path, out_dir: Path, runtime_exe: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    opcode_table = calibrate_v8_opcodes_from_runtime(runtime_exe)
    raw_graph_json = out_dir / f"{jsc_path.stem}_functions.json"
    graph = extract_v8_heap_function_graph(jsc_path, runtime_exe, raw_graph_json)
    raw_bas = extract_raw_bytecode_arrays_from_jsc(jsc_path)

    # Bucket raw BytecodeArrays by `baSelfSize` in stream order so each SFI matches deterministically
    by_size: dict[int, list[dict]] = {}
    for ba in raw_bas:
        by_size.setdefault(ba["baSelfSize"], []).append(ba)

    sfi_by_id: dict[int, dict] = {}
    matched_bc_count = 0
    for fn in graph["functions"]:
        sfi_by_id[fn["sfiNode"]] = fn
        bucket = by_size.get(fn["baSelfSize"])
        if bucket:
            ba_match = bucket.pop(0)
            fn["raw_ba"] = ba_match
            matched_bc_count += 1

    # Build ConstantPool text lookup & disassemble every function
    disasm_blocks: list[str] = []
    for fn in graph["functions"]:
        cp_lookup: dict[int, str] = {}
        strings_list: list[str] = []
        for item in fn["constantPool"]:
            k = item["idx"]
            if item["kind"] == "string":
                val = item["value"]
                strings_list.append(val)
                cp_lookup[k] = json.dumps(val, ensure_ascii=False)
            elif item["kind"] == "closure_sfi":
                cp_lookup[k] = f"<Closure SFI#{item['sfiNode']} {item['name']}>"
            elif item["kind"] == "object_template":
                cp_lookup[k] = f"<ObjectTemplate keys={item['keys'][:10]}>"
            elif item["kind"] == "scope_info":
                cp_lookup[k] = f"<Scope vars={item['vars'][:12]}>"
            else:
                cp_lookup[k] = f"<{item['kind']} {item.get('value', '')}>"

        fn["strings"] = strings_list
        hdr = (
            f"=== Function SFI#{fn['sfiNode']} name={fn['name'] or '<anonymous>'} "
            f"baSelfSize={fn['baSelfSize']} scopeVars={fn['scopeVars'][:16]} ==="
        )
        if "raw_ba" in fn:
            ba = fn["raw_ba"]
            insns = disassemble_ignition_bytecode(
                ba["bytecode_bytes"],
                cp_lookup=cp_lookup,
                opcode_table=opcode_table,
                param_count=ba["param_count"],
                max_insns=500,
            )
            fn["disassembly_preview"] = insns[:120]
            block = "\n".join(
                [
                    hdr,
                    f"  params={ba['param_count']} frame_regs={ba['frame_registers']} const_pool={len(fn['constantPool'])}",
                    *insns,
                    "",
                ]
            )
        else:
            block = "\n".join([hdr, f"  const_pool={len(fn['constantPool'])} literals={strings_list[:30]}", ""])
        disasm_blocks.append(block)

    v8asm_path = out_dir / f"{jsc_path.stem}_disassembly.v8asm"
    v8asm_path.write_text("\n".join(disasm_blocks), encoding="utf-8")

    # Partition top-level module closures (children of outer CommonJS wrapper or bundle entry SFI)
    root_sfi = sfi_by_id.get(graph["rootSfiNode"])
    entry_sfi = root_sfi
    if root_sfi and len(root_sfi["childSfis"]) == 1:
        entry_sfi = sfi_by_id.get(root_sfi["childSfis"][0], root_sfi)

    top_children = entry_sfi["childSfis"] if entry_sfi and entry_sfi["childSfis"] else list(sfi_by_id.keys())
    modules_dir = out_dir / "modules"
    modules_dir.mkdir(exist_ok=True)
    emitted_modules = []
    visited_global: set[int] = {graph["rootSfiNode"]}
    if entry_sfi:
        visited_global.add(entry_sfi["sfiNode"])

    # Also write entry bootstrap module
    if entry_sfi:
        top_list = [entry_sfi["sfiNode"], *top_children]
    else:
        top_list = top_children

    for m_idx, top_id in enumerate(top_list):
        if m_idx > 0 and top_id in visited_global:
            continue
        fn_root = sfi_by_id.get(top_id)
        if not fn_root:
            continue
        label = "entry_bundle" if m_idx == 0 else infer_module_label(fn_root, sfi_by_id, m_idx)

        # Collect subtree functions (for entry_bundle, only render itself so children get their own files)
        subtree_ids = [top_id]
        if m_idx > 0:
            q = [top_id]
            visited_global.add(top_id)
            while q:
                u = q.pop(0)
                u_obj = sfi_by_id.get(u)
                if not u_obj:
                    continue
                for ch in u_obj["childSfis"]:
                    if ch not in visited_global:
                        visited_global.add(ch)
                        subtree_ids.append(ch)
                        q.append(ch)

        mod_lines = [
            f"/**",
            f" * Reconstructed V8 Bytenode Module #{m_idx:03d}: `{label}`",
            f" * Source JSC: `{jsc_path.name}` (V8 11.4 Ignition, 0-execution static reconstruction)",
            f" * Functions in subtree: {len(subtree_ids)}",
            f" */",
            "",
        ]
        all_mod_strings: list[str] = []
        for sid in subtree_ids:
            fobj = sfi_by_id[sid]
            fname = fobj["name"] or f"fn_sfi_{sid}"
            svars = ", ".join(fobj["scopeVars"][:20])
            strs = [s for s in fobj.get("strings", []) if s]
            all_mod_strings.extend(strs)
            obj_tmpls = [c["keys"] for c in fobj["constantPool"] if c["kind"] == "object_template" and c["keys"]]

            mod_lines.append(f"// --- Function `{fname}` (SFI #{sid}, BytecodeSize={fobj['baSelfSize']}) ---")
            mod_lines.append(f"// Scope Vars: [{svars}]")
            if obj_tmpls:
                mod_lines.append(f"// Object Shapes: {json.dumps(obj_tmpls[:8], ensure_ascii=False)}")
            if strs:
                mod_lines.append(f"// String Constants ({len(strs)}): {json.dumps(strs[:45], ensure_ascii=False)}")
            mod_lines.append(f"function {re.sub(r'[^A-Za-z0-9_$]', '_', fname)}({', '.join(fobj['scopeVars'][:6])}) {{")
            for dline in fobj.get("disassembly_preview", [])[:90]:
                mod_lines.append("  " + dline)
            mod_lines.append("}")
            mod_lines.append("")

        mod_file = modules_dir / f"{m_idx:03d}_{label}.reconstructed.js"
        mod_file.write_text("\n".join(mod_lines), encoding="utf-8")
        emitted_modules.append(
            {
                "index": m_idx,
                "label": label,
                "file": mod_file.name,
                "function_count": len(subtree_ids),
                "unique_strings": len(set(all_mod_strings)),
            }
        )

    # Strip raw bytes before saving clean JSON summary
    for fn in graph["functions"]:
        fn.pop("raw_ba", None)
        fn.pop("disassembly_preview", None)
    raw_graph_json.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")

    summary = {
        "input_jsc": str(jsc_path),
        "script_name": graph["scriptName"],
        "original_source_chars": graph["originalSourceLength"],
        "total_sfi_functions": graph["totalFunctions"],
        "raw_bytecode_arrays_found": len(raw_bas),
        "bytecode_arrays_matched": matched_bc_count,
        "reconstructed_modules": len(emitted_modules),
        "disassembly_file": str(v8asm_path),
        "modules_sample": emitted_modules[:40],
    }
    (out_dir / f"{jsc_path.stem}_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Execution-Free V8 Bytenode (.jsc) Function-Graph & Ignition Disassembler")
    ap.add_argument("--input", required=True, help="Path to .jsc file")
    ap.add_argument("--out", required=True, help="Destination directory for reconstructed modules & .v8asm")
    ap.add_argument("--electron", required=True, help="Matching Electron/Node executable")
    args = ap.parse_args(argv)

    summary = reconstruct_jsc(
        jsc_path=Path(args.input).expanduser().resolve(),
        out_dir=Path(args.out).expanduser().resolve(),
        runtime_exe=str(Path(args.electron).expanduser().resolve()),
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
