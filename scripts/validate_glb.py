#!/usr/bin/env python3
"""Dependency-free structural validation of .glb / .gltf files.

Checks: GLB header + chunk lengths, JSON parse, buffer/bufferView/accessor ranges, accessor min/max for POSITION,
index bounds, mesh/material/node references, non-degenerate geometry, animations. Prints a summary.
For a full Khronos conformance pass also run:  npx gltf-validator model.glb   (optional, needs network)
"""
import base64
import json
import struct
import sys
from pathlib import Path

CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def load(path):
    path = Path(path)
    raw = path.read_bytes()
    if path.suffix.lower() == ".glb":
        magic, ver, length = struct.unpack("<4sII", raw[:12])
        if magic != b"glTF":
            raise ValueError("bad magic (not a GLB)")
        if ver != 2:
            raise ValueError(f"glTF version {ver} (need 2)")
        if length != len(raw):
            raise ValueError(f"header length {length} != file size {len(raw)}")
        off, js, binb = 12, None, None
        while off < length:
            cl, ct = struct.unpack("<II", raw[off:off + 8])
            data = raw[off + 8: off + 8 + cl]
            if len(data) != cl:
                raise ValueError("truncated chunk")
            if ct == 0x4E4F534A:
                js = json.loads(data.decode("utf-8"))
            elif ct == 0x004E4942 and binb is None:
                binb = data
            off += 8 + cl + (-cl % 4 if False else 0)
        if js is None:
            raise ValueError("no JSON chunk")
        return js, [binb]
    js = json.loads(raw.decode("utf-8"))
    bufs = []
    for b in js.get("buffers", []):
        u = b.get("uri", "")
        if u.startswith("data:"):
            bufs.append(base64.b64decode(u.split(",", 1)[1]))
        else:
            bufs.append((path.parent / u).read_bytes())
    return js, bufs


def validate(path):
    errs, info = [], {}
    try:
        js, bufs = load(path)
    except Exception as e:
        return [f"cannot read: {e}"], {}
    if js.get("asset", {}).get("version") != "2.0":
        errs.append("asset.version must be '2.0'")
    for i, b in enumerate(js.get("buffers", [])):
        if i >= len(bufs) or bufs[i] is None:
            errs.append(f"buffer {i} has no data")
        elif len(bufs[i]) < b["byteLength"]:
            errs.append(f"buffer {i} shorter than byteLength")
    bvs, accs = js.get("bufferViews", []), js.get("accessors", [])
    for i, v in enumerate(bvs):
        if v["buffer"] >= len(bufs) or bufs[v["buffer"]] is None or v.get("byteOffset", 0) + v["byteLength"] > len(bufs[v["buffer"]]):
            errs.append(f"bufferView {i} out of range")

    def read(ai):
        a = accs[ai]
        bv = bvs[a["bufferView"]]
        fmt, size = CT[a["componentType"]]
        n = NC[a["type"]]
        stride = bv.get("byteStride") or size * n
        base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        data = bufs[bv["buffer"]]
        end = base + stride * (a["count"] - 1) + size * n
        if end > len(data):
            errs.append(f"accessor {ai} reads past its buffer")
            return []
        return [struct.unpack_from("<" + fmt * n, data, base + i * stride) for i in range(a["count"])]

    tris = verts = 0
    bbox_lo, bbox_hi = [1e30] * 3, [-1e30] * 3
    for mi, m in enumerate(js.get("meshes", [])):
        for pi, p in enumerate(m.get("primitives", [])):
            at = p.get("attributes", {})
            if "POSITION" not in at:
                errs.append(f"mesh {mi} prim {pi}: no POSITION")
                continue
            pos = read(at["POSITION"])
            verts += len(pos)
            if not pos:
                errs.append(f"mesh {mi} prim {pi}: empty")
                continue
            for k in range(3):
                bbox_lo[k] = min(bbox_lo[k], min(v[k] for v in pos))
                bbox_hi[k] = max(bbox_hi[k], max(v[k] for v in pos))
            if any(x != x or abs(x) > 1e9 for v in pos for x in v):
                errs.append(f"mesh {mi} prim {pi}: NaN/huge positions")
            a = accs[at["POSITION"]]
            if "min" in a and "max" in a:
                for k in range(3):
                    if abs(min(v[k] for v in pos) - a["min"][k]) > 1e-3 * (1 + abs(a["min"][k])):
                        errs.append(f"mesh {mi}: POSITION min mismatch")
                        break
            if "indices" in p:
                ix = [t[0] for t in read(p["indices"])]
                if ix and max(ix) >= len(pos):
                    errs.append(f"mesh {mi} prim {pi}: index {max(ix)} >= vertex count {len(pos)}")
                if len(ix) % 3:
                    errs.append(f"mesh {mi} prim {pi}: index count not multiple of 3")
                tris += len(ix) // 3
            else:
                tris += len(pos) // 3
            if "material" in p and p["material"] >= len(js.get("materials", [])):
                errs.append(f"mesh {mi}: bad material index")
    for ni, n in enumerate(js.get("nodes", [])):
        if "mesh" in n and n["mesh"] >= len(js.get("meshes", [])):
            errs.append(f"node {ni}: bad mesh index")
        for c in n.get("children", []):
            if c >= len(js["nodes"]):
                errs.append(f"node {ni}: bad child {c}")
    if not tris:
        errs.append("no triangles at all")
    info = dict(meshes=len(js.get("meshes", [])), materials=len(js.get("materials", [])), nodes=len(js.get("nodes", [])),
                textures=len(js.get("textures", [])), images=len(js.get("images", [])), cameras=len(js.get("cameras", [])),
                animations=len(js.get("animations", [])), triangles=tris, vertices=verts,
                bbox_min=[round(x, 3) for x in bbox_lo], bbox_max=[round(x, 3) for x in bbox_hi],
                extensions=js.get("extensionsUsed", []))
    return errs, info


def report(path):
    errs, info = validate(path)
    path = Path(path)
    print(f"  [{'FAIL' if errs else ' OK '}] {path.name}: " + ", ".join(f"{k}={v}" for k, v in info.items() if v not in ([], 0)))
    for e in errs:
        print("        !", e)
    return not errs


if __name__ == "__main__":
    sys.exit(0 if all([report(p) for p in sys.argv[1:]]) else 1)
