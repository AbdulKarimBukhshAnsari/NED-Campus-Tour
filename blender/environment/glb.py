"""Writes GLB files with vertex colours and EXT_mesh_gpu_instancing, both read by three.js GLTFLoader.

Blender's own exporter drops the tint per copy, so this small writer takes the faces from a Builder directly.
Campus x, y, z become glTF x, z, -y.
"""
import json
import math
import os
import struct


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def arrays(b, colours, shade=None):
    """(positions, normals, colours, indices) from a Builder. shade(x, y, z, material) darkens or lightens."""
    seen, pos, nor, col, idx = {}, [], [], [], []
    for f, m in zip(b.f, b.m):
        p = [b.v[i] for i in f]
        n = [0, 0, 0]
        for i in range(len(p)):  # Newell's method
            q, r = p[i], p[(i + 1) % len(p)]
            n[0] += (q[1] - r[1]) * (q[2] + r[2])
            n[1] += (q[2] - r[2]) * (q[0] + r[0])
            n[2] += (q[0] - r[0]) * (q[1] + r[1])
        l = math.hypot(*n)
        if l < 1e-9:
            continue
        n = [x / l for x in n]
        mat = b.mats[m]
        ids = []
        for x, y, z in p:
            k = shade(x, y, z, mat) if shade else 1
            c = tuple(min(255, round(v * k * 255)) for v in colours[mat])
            key = (round(x, 3), round(z, 3), round(-y, 3), round(n[0], 2), round(n[2], 2), round(-n[1], 2), c)
            if key not in seen:
                seen[key] = len(pos)
                pos.append(key[:3])
                nor.append((n[0], n[2], -n[1]))
                col.append((*c, 255))
            ids.append(seen[key])
        for i in range(1, len(ids) - 1):
            idx += [ids[0], ids[i], ids[i + 1]]
    return pos, nor, col, idx


def spin(q):
    """glTF quaternion of a copy: turn round the vertical, then lean towards a direction."""
    s, c = math.sin(q[3] / 2), math.cos(q[3] / 2)
    lean, way = q[6] if len(q) > 6 else (0, 0)
    k, w = math.sin(lean / 2), math.cos(lean / 2)
    x, z = -math.sin(way) * k, -math.cos(way) * k  # axis is horizontal, square to the direction
    return (x * c - z * s, w * s, z * c + x * s, w * c)


def write(path, name, nodes):
    """nodes: dicts with name, mesh (from arrays), and optionally at=(x, y, z), double=True (seen from both sides),
    glow=True (material lamp-glow) and copies=[(x, y, z, turn, (sx, sy, sz), (r, g, b), (lean, direction))].
    The lean is optional. Nodes with the same mesh object share its data. The file appears only when it is complete."""
    out, views, accs, meshes, made, tree = bytearray(), [], [], [], {}, []

    def add(fmt, rows, kind, comp, target=None, bounds=False, **more):
        data = b"".join(struct.pack(fmt, *r) for r in rows)
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data)} | ({"target": target} if target else {}) | ({"byteStride": 4} if "x" in fmt else {}))
        out.extend(data + bytes(-len(data) % 4))
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": len(rows), "type": kind, **more}
        if bounds:
            rows = [struct.unpack(fmt, struct.pack(fmt, *r)) for r in rows]
            a |= {"min": [min(r[k] for r in rows) for k in range(3)], "max": [max(r[k] for r in rows) for k in range(3)]}
        accs.append(a)
        return len(accs) - 1

    for n in nodes:
        cards = len(n["mesh"]) > 4  # has leaf cards, so it carries texture coordinates
        kind = 3 if cards else 2 if n.get("glow") else int(n.get("double", False))
        key = (id(n["mesh"]), kind)
        if key not in made:
            pos, nor, col, idx = n["mesh"][:4]
            small = len(pos) < 65535
            made[key] = len(meshes)
            meshes.append({"name": n.get("kind", n["name"]), "primitives": [{"attributes": {
                "POSITION": add("<3f", pos, "VEC3", 5126, 34962, True), "NORMAL": add("<3f", nor, "VEC3", 5126, 34962),
                "COLOR_0": add("<4B", col, "VEC4", 5121, 34962, normalized=True)} | ({
                "TEXCOORD_0": add("<2B2x", [(round(u * 255), round(v * 255)) for u, v, _, _ in n["mesh"][4]], "VEC2", 5121, 34962, normalized=True),
                "TEXCOORD_1": add("<2B2x", [(k * 32 + 16, round(q * 255)) for _, _, k, q in n["mesh"][4]], "VEC2", 5121, 34962, normalized=True)} if cards else {}),
                "indices": add("<H" if small else "<I", [(i,) for i in idx], "SCALAR", 5123 if small else 5125, 34963),
                "material": kind}]})
        node = {"name": n["name"], "mesh": made[key]}
        if n.get("at"):
            x, y, z = n["at"]
            node["translation"] = [x, z, -y]
        if n.get("copies"):
            c = n["copies"]
            node["extensions"] = {"EXT_mesh_gpu_instancing": {"attributes": {
                "TRANSLATION": add("<3f", [(q[0], q[2], -q[1]) for q in c], "VEC3", 5126),
                "ROTATION": add("<4f", [spin(q) for q in c], "VEC4", 5126),
                "SCALE": add("<3f", [(q[4][0], q[4][2], q[4][1]) for q in c], "VEC3", 5126),
                "_COLOR_0": add("<3f", [q[5] for q in c], "VEC3", 5126)}}}
        tree.append(node)
    flat = {"baseColorFactor": [1, 1, 1, 1], "roughnessFactor": 1, "metallicFactor": 0}
    g = {"asset": {"version": "2.0", "generator": "NED Campus Tour"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": [{"name": name, "children": list(range(1, len(tree) + 1))}, *tree], "meshes": meshes,
         "materials": [{"name": "painted", "pbrMetallicRoughness": flat},
                       {"name": "painted-leaf", "pbrMetallicRoughness": flat, "doubleSided": True},
                       {"name": "lamp-glow", "pbrMetallicRoughness": flat},
                       {"name": "leaf-card", "pbrMetallicRoughness": flat, "doubleSided": True}],
         "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(out)}]}
    if any(n.get("copies") for n in nodes):
        g["extensionsUsed"] = g["extensionsRequired"] = ["EXT_mesh_gpu_instancing"]
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path + ".part", "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(out), b"BIN\0") + out)
    os.replace(path + ".part", path)
    drawn = sum(len(n["mesh"][3]) // 3 * len(n.get("copies") or [1]) for n in nodes)
    print(f"DONE {name}: {28 + len(js) + len(out)} bytes, {drawn} triangles drawn, {len(nodes)} draw calls, "
          f"{sum(len(n.get('copies') or [1]) for n in nodes)} objects", flush=True)


def read(path):
    """Every drawn copy as (node name, triangles' corner points in campus x, y, z)."""
    with open(path, "rb") as f:
        f.read(12)
        n, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(n))
        f.read(8)
        raw = f.read()

    def rows(i):
        a = g["accessors"][i]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        v = struct.unpack_from(f"<{a['count'] * width}{ {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]}",
                               raw, g["bufferViews"][a["bufferView"]]["byteOffset"])
        return [v[k:k + width] for k in range(0, len(v), width)]

    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        p = g["meshes"][node["mesh"]]["primitives"][0]
        pos, idx = rows(p["attributes"]["POSITION"]), [i[0] for i in rows(p["indices"])]
        t = node.get("translation", (0, 0, 0))
        ext = node.get("extensions", {}).get("EXT_mesh_gpu_instancing")
        copies = list(zip(*(rows(ext["attributes"][k]) for k in ("TRANSLATION", "ROTATION", "SCALE")))) if ext else [(t, (0, 0, 0, 1), (1, 1, 1))]
        for m, (i, j, k, w), s in copies:
            r = ((1 - 2 * (j * j + k * k), 2 * (i * j - k * w), 2 * (i * k + j * w)),
                 (2 * (i * j + k * w), 1 - 2 * (i * i + k * k), 2 * (j * k - i * w)),
                 (2 * (i * k - j * w), 2 * (j * k + i * w), 1 - 2 * (i * i + j * j)))
            v = []
            for x, y, z in pos:
                x, y, z = x * s[0], y * s[1], z * s[2]
                q = [n[0] * x + n[1] * y + n[2] * z for n in r]
                v.append((m[0] + q[0], -m[2] - q[2], m[1] + q[1]))
            yield node["name"], [(v[idx[i]], v[idx[i + 1]], v[idx[i + 2]]) for i in range(0, len(idx), 3)]
