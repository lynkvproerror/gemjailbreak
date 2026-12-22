#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
unpack_app_layers.py — Execution-Free Multi-Format Application Layer Unpacker for Windows/Cross-Platform RE.

Handles 4 common modern desktop packaging layers WITHOUT executing target application logic:
  1. `--mode asar`        : Unpacks Electron `app.asar` (+ `app.asar.unpacked` companion) skipping `node_modules/`
                            by default (unless `--include-node-modules`), emitting `package_inventory.json` and
                            clean source trees ready for `REA analyze_javascript_application` without 1 GB heap exhaustion.
  2. `--mode pyinstaller` : Parses PyInstaller 2.1 `MEI` CArchive TOC + `PYZ-00.pyz` marshaled module table,
                            materializing entry scripts and non-stdlib `.pyc` files + ASCII/UTF-8 constant dumps.
  3. `--mode pkg`         : Parses Vercel `pkg` embedded JSON Virtual Filesystem (`C:\snapshot\...`) + `PAYLOAD_POSITION`,
                            recovering plain-text JavaScript source (`slot '1'`) and V8 bytecode (`slot '0'`).
  4. `--mode jsc`         : Uses a supplied matching Electron/Node runtime (`--electron <exe>`, `ELECTRON_RUN_AS_NODE=1`)
                            to deserialize Bytenode `.jsc` V8 cachedData into an uninvoked wrapper function and extract
                            the isolated V8 Heap subgraph (all string constants, URLs, SQL, IPC channels) with zero execution.
"""
from __future__ import annotations

import argparse
import json
import marshal
import os
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _iter_asar_tree(node: dict, prefix: str = ""):
    for name, meta in node.get("files", {}).items():
        rel = f"{prefix}/{name}" if prefix else name
        if "files" in meta:
            yield from _iter_asar_tree(meta, rel)
        else:
            yield rel, meta


def unpack_asar(asar_path: Path, out_dir: Path, include_node_modules: bool = False) -> dict:
    unpacked_companion = asar_path.with_name(asar_path.name + ".unpacked")
    out_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    npm_packages: dict[str, str | None] = {}
    binaries: list[dict] = []

    with asar_path.open("rb") as fh:
        _, _, _, str_len = struct.unpack("<IIII", fh.read(16))
        hdr = json.loads(fh.read(str_len).decode("utf-8"))
        data_offset = 16 + ((str_len + 3) & ~3)

        for rel, meta in _iter_asar_tree(hdr):
            sz = int(meta.get("size", 0))
            is_unp = bool(meta.get("unpacked"))
            if rel.endswith((".node", ".dll", ".exe", ".jsc", ".wasm")):
                binaries.append({"path": rel, "size": sz, "unpacked": is_unp})

            if rel.startswith("node_modules/") and not include_node_modules:
                parts = rel.split("/")
                if rel.endswith("/package.json") and (len(parts) == 3 or (len(parts) == 4 and parts[1].startswith("@"))):
                    try:
                        raw_pkg = (
                            (unpacked_companion / rel.replace("/", os.sep)).read_bytes()
                            if is_unp
                            else (fh.seek(data_offset + int(meta.get("offset", "0"))) or fh.read(sz))
                        )
                        pobj = json.loads(raw_pkg.decode("utf-8", errors="replace"))
                        npm_packages[pobj.get("name") or "/".join(parts[1:-1])] = pobj.get("version")
                    except Exception:
                        pass
                continue

            if is_unp:
                src_p = unpacked_companion / rel.replace("/", os.sep)
                if not src_p.is_file():
                    continue
                raw = src_p.read_bytes()
            else:
                fh.seek(data_offset + int(meta.get("offset", "0")))
                raw = fh.read(sz)

            dst = out_dir / rel.replace("/", os.sep)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
            extracted += 1

    if npm_packages:
        (out_dir / "_npm_inventory.json").write_text(json.dumps(npm_packages, indent=2, ensure_ascii=False), encoding="utf-8")
    if binaries:
        (out_dir / "_binary_bytecode_inventory.json").write_text(json.dumps(binaries, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "mode": "asar",
        "input": str(asar_path),
        "output_dir": str(out_dir),
        "extracted_files": extracted,
        "inventoried_npm_packages": len(npm_packages),
        "native_and_bytecode_artifacts": len(binaries),
    }


def unpack_pyinstaller(exe_path: Path, out_dir: Path) -> dict:
    MAGIC = b"MEI\x0c\x0b\x0a\x0b\x0e"
    data = exe_path.read_bytes()
    cookie_pos = data.rfind(MAGIC)
    if cookie_pos == -1:
        raise ValueError(f"PyInstaller MEI cookie not found in {exe_path}")

    _, pkg_len, toc_off, toc_len, pyver, _ = struct.unpack("!8sIIII64s", data[cookie_pos : cookie_pos + 88])
    overlay_start = cookie_pos + 88 - pkg_len
    cur = overlay_start + toc_off
    toc_end = cur + toc_len

    out_dir.mkdir(parents=True, exist_ok=True)
    scripts_dir = out_dir / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    toc_entries = []
    pyz_blob = None

    while cur < toc_end:
        entry_len, e_pos, e_clen, e_ulen, e_cflag, e_type = struct.unpack("!IIIIBB", data[cur : cur + 18])
        name = data[cur + 18 : cur + entry_len].rstrip(b"\x00").decode("utf-8", errors="replace")
        cur += entry_len
        t_ch = chr(e_type)
        toc_entries.append({"name": name, "type": t_ch, "compressed": e_clen, "uncompressed": e_ulen})
        if t_ch == "s":
            blob = data[overlay_start + e_pos : overlay_start + e_pos + e_clen]
            if e_cflag:
                blob = zlib.decompress(blob)
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
            (scripts_dir / f"{safe}.pyc_body").write_bytes(blob)
            strs = [s.decode("utf-8", errors="ignore") for s in re.findall(rb"[ -~]{4,200}", blob)]
            (scripts_dir / f"{safe}.strings.txt").write_text("\n".join(strs), encoding="utf-8")
        elif name.endswith(".pyz"):
            blob = data[overlay_start + e_pos : overlay_start + e_pos + e_clen]
            pyz_blob = zlib.decompress(blob) if e_cflag else blob

    pyz_count = 0
    if pyz_blob and pyz_blob[:4] == b"PYZ\x00":
        pyz_magic = pyz_blob[4:8]
        (pyz_toc_off,) = struct.unpack("!i", pyz_blob[8:12])
        pyz_toc = marshal.loads(pyz_blob[pyz_toc_off:])
        if isinstance(pyz_toc, list):
            pyz_toc = dict(pyz_toc)
        pyz_dir = out_dir / "pyz_modules"
        pyz_dir.mkdir(exist_ok=True)
        for mod_key, (ispkg, pos, length) in pyz_toc.items():
            m_name = mod_key.decode("utf-8") if isinstance(mod_key, bytes) else str(mod_key)
            raw_c = pyz_blob[pos : pos + length]
            try:
                body = zlib.decompress(raw_c)
            except Exception:
                body = raw_c
            (pyz_dir / f"{m_name.replace('.', '__')}.pyc").write_bytes(pyz_magic + (b"\x00" * 12) + body)
            pyz_count += 1

    (out_dir / "pyinstaller_toc.json").write_text(json.dumps(toc_entries, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "mode": "pyinstaller",
        "input": str(exe_path),
        "output_dir": str(out_dir),
        "python_version": pyver,
        "carchive_entries": len(toc_entries),
        "pyz_modules_extracted": pyz_count,
    }


def unpack_pkg_vfs(exe_path: Path, out_dir: Path, include_node_modules: bool = False) -> dict:
    data = exe_path.read_bytes()
    m_pay = re.search(rb"PAYLOAD_POSITION\s*=\s*'(\d+)\s*'", data)
    idx = data.find(b'{"C:\\\\snapshot\\\\')
    if idx == -1:
        idx = data.find(b'{"/snapshot/')
    if not m_pay or idx == -1:
        raise ValueError(f"Vercel pkg PAYLOAD_POSITION or snapshot VFS dictionary not found in {exe_path}")

    payload_pos = int(m_pay.group(1))
    depth = 0
    in_str = False
    esc = False
    end_idx = -1
    for pos in range(idx, len(data)):
        ch = data[pos]
        if in_str:
            if esc:
                esc = False
            elif ch == 0x5C:
                esc = True
            elif ch == 0x22:
                in_str = False
        else:
            if ch == 0x22:
                in_str = True
            elif ch == 0x7B:
                depth += 1
            elif ch == 0x7D:
                depth -= 1
                if depth == 0:
                    end_idx = pos + 1
                    break

    vfs_map = json.loads(data[idx:end_idx].decode("utf-8", errors="replace"))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pkg_vfs_map.json").write_text(json.dumps(vfs_map, indent=2, ensure_ascii=False), encoding="utf-8")

    src_count = 0
    bc_count = 0
    for vpath, slots in sorted(vfs_map.items()):
        if (not include_node_modules and "node_modules" in vpath) or not isinstance(slots, dict):
            continue
        rel = re.sub(r"^(?:C:\\snapshot\\|/snapshot/)", "", vpath).replace("\\", "/")
        if "1" in slots and isinstance(slots["1"], list) and len(slots["1"]) == 2:
            off, ln = int(slots["1"][0]), int(slots["1"][1])
            dst = out_dir / "source" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data[payload_pos + off : payload_pos + off + ln])
            src_count += 1
        if "0" in slots and isinstance(slots["0"], list) and len(slots["0"]) == 2:
            off, ln = int(slots["0"][0]), int(slots["0"][1])
            dst = out_dir / "v8_bytecode" / (rel + ".jsc")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data[payload_pos + off : payload_pos + off + ln])
            bc_count += 1

    return {
        "mode": "pkg",
        "input": str(exe_path),
        "output_dir": str(out_dir),
        "vfs_total_entries": len(vfs_map),
        "recovered_plain_sources": src_count,
        "recovered_v8_blobs": bc_count,
    }


def extract_jsc_heap_strings(jsc_path: Path, out_dir: Path, runtime_exe: str) -> dict:
    js_driver = r"""
const fs = require('fs'), vm = require('vm'), v8 = require('v8'), zlib = require('zlib');
v8.setFlagsFromString('--no-lazy --no-flush-bytecode');
const [jscPath, outJson] = process.argv.slice(1);
let buf = fs.readFileSync(jscPath);
if (!buf.subarray(2, 4).equals(Buffer.from([0xde, 0xc0]))) buf = zlib.brotliDecompressSync(buf);
const dummy = new vm.Script('"use strict"', { produceCachedData: true }).createCachedData();
dummy.subarray(12, 16).copy(buf, 12);
const len = buf.subarray(8, 12).reduce((s, n, p) => s + n * Math.pow(256, p), 0);
const pad = len > 1 ? ('"' + '\u200b'.repeat(len - 2) + '"') : '';
global.__JSC_WRAP__ = new vm.Script(pad, { cachedData: buf, filename: jscPath }).runInThisContext();
const sf = v8.writeHeapSnapshot();
const snap = JSON.parse(fs.readFileSync(sf, 'utf8'));
fs.unlinkSync(sf);
const meta = snap.snapshot.meta, NF = meta.node_fields.length, EF = meta.edge_fields.length;
const nT = meta.node_fields.indexOf('type'), nN = meta.node_fields.indexOf('name'), nE = meta.node_fields.indexOf('edge_count');
const eT = meta.edge_fields.indexOf('type'), eN = meta.edge_fields.indexOf('name_or_index'), eTo = meta.edge_fields.indexOf('to_node');
const nTypes = meta.node_types[0], eTypes = meta.edge_types[0], strs = snap.strings, nodes = snap.nodes, edges = snap.edges;
const nCnt = nodes.length / NF, eOff = new Int32Array(nCnt);
for (let i = 0, c = 0; i < nCnt; i++) { eOff[i] = c; c += nodes[i * NF + nE] * EF; }
let root = -1;
for (let i = 0; i < nCnt && root === -1; i++) {
  for (let e = 0, ec = nodes[i * NF + nE], eo = eOff[i]; e < ec; e++) {
    if (eTypes[edges[eo + e * EF + eT]] === 'property' && strs[edges[eo + e * EF + eN]] === '__JSC_WRAP__') {
      root = edges[eo + e * EF + eTo] / NF; break;
    }
  }
}
const vis = new Uint8Array(nCnt), q = [root], out = new Set();
const STOP = new Set(['context','native_context','global_object','map','prototype','__proto__','constructor','script_or_debug_info']);
vis[root] = 1;
while (q.length) {
  const u = q.shift(), ec = nodes[u * NF + nE], eo = eOff[u];
  for (let e = 0; e < ec; e++) {
    const et = eTypes[edges[eo + e * EF + eT]], rn = edges[eo + e * EF + eN];
    const en = (et === 'element' || et === 'hidden') ? String(rn) : (strs[rn] || '');
    if (et === 'weak' || STOP.has(en)) continue;
    const v = edges[eo + e * EF + eTo] / NF, vt = nTypes[nodes[v * NF + nT]], vn = strs[nodes[v * NF + nN]] || '';
    if (vt.includes('string')) { if (vn && !vn.startsWith('\u200b') && vn.length < 4000) out.add(vn); continue; }
    if (!vis[v] && vn !== 'system / NativeContext' && !vn.includes('GlobalObject')) { vis[v] = 1; q.push(v); }
  }
}
const allStrings = Array.from(out);
fs.writeFileSync(outJson, JSON.stringify({ sourceLength: len, uniqueStrings: allStrings.length, allStrings }, null, 2));
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"{jsc_path.stem}.reconstructed.json"
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    subprocess.run(
        [runtime_exe, "--max-old-space-size=4096", "-e", js_driver, str(jsc_path), str(out_json)],
        check=True,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    res = json.loads(out_json.read_text(encoding="utf-8"))
    return {"mode": "jsc", "input": str(jsc_path), "output_json": str(out_json), "unique_strings": res["uniqueStrings"]}


def main() -> int:
    parser = argparse.ArgumentParser(description="Execution-Free App Layer Unpacker (ASAR / PyInstaller / Vercel pkg / Bytenode JSC)")
    parser.add_argument("--mode", choices=("asar", "pyinstaller", "pkg", "jsc"), required=True)
    parser.add_argument("--input", required=True, help="Path to target archive/binary")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--include-node-modules", action="store_true", help="Also extract third-party node_modules")
    parser.add_argument("--electron", default="node", help="Matching Electron/Node binary for --mode jsc")
    args = parser.parse_args()

    in_p = Path(args.input).resolve()
    out_p = Path(args.out).resolve()
    if args.mode == "asar":
        rep = unpack_asar(in_p, out_p, include_node_modules=args.include_node_modules)
    elif args.mode == "pyinstaller":
        rep = unpack_pyinstaller(in_p, out_p)
    elif args.mode == "pkg":
        rep = unpack_pkg_vfs(in_p, out_p, include_node_modules=args.include_node_modules)
    else:
        rep = extract_jsc_heap_strings(in_p, out_p, runtime_exe=args.electron)
    print(json.dumps(rep, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
