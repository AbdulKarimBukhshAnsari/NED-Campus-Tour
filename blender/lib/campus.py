"""Reads data/layout.json, checks clearances, resets the scene and exports GLB files."""
import json
import math
import os
import struct

import bpy

import geom

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, "web", "public", "models")
LANDMARKS = {"admin-block", "library", "library-circulation", "auditorium", "mosque"}


def load():
    with open(os.path.join(ROOT, "data", "layout.json"), encoding="utf-8") as f:
        return json.load(f)


def reset():
    """Empty scene in metres."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


class Surroundings:
    """Tells a building how much free space it has in front of a wall."""

    def __init__(self, layout, own_id):
        self.others = [geom.clean(b["footprint"]) for b in layout["buildings"] if b["id"] != own_id]
        self.roads = [r for r in layout["roads"] if r["kind"] == "road"]

    def near(self, poly, reach=8):
        x0, x1 = min(p[0] for p in poly) - reach, max(p[0] for p in poly) + reach
        y0, y1 = min(p[1] for p in poly) - reach, max(p[1] for p in poly) + reach
        self.others = [o for o in self.others if max(p[0] for p in o) > x0 and min(p[0] for p in o) < x1
                       and max(p[1] for p in o) > y0 and min(p[1] for p in o) < y1]
        return self

    def clear(self, w, s, out=1.5):
        """True if no other building stands within out metres in front of the wall at s."""
        return not any(geom.inside(o, w.xy(s, d)) for o in self.others for d in (.1, out / 2, out))

    def road_gap(self, q):
        """Distance from q to the edge of the nearest road."""
        return min((geom.seg_dist(q, a, b)[0] - r["width"] / 2 for r in self.roads
                    for a, b in zip(r["points"], r["points"][1:])), default=99)


def export(ob, name=None):
    """Write web/public/models/<name>.glb and return its size in bytes. Positions stay exact floats
    (Blender's meshopt option rounds them, which opens cracks in walls); see compact()."""
    os.makedirs(MODELS, exist_ok=True)
    final = os.path.join(MODELS, f"{name or ob.name}.glb")
    path = os.path.join(ROOT, ".tmp", f"export-{os.getpid()}-{name or ob.name}.glb")  # moved when complete
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for c in ob.children_recursive:
        c.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_texcoords=False, export_animations=False,
                              export_attributes=False)
    compact(path)
    os.replace(path, final)
    return os.path.getsize(final)


def compact(path):
    """Shrink a plain GLB: merge equal vertices, store normals as 8-bit and positions as 16-bit numbers
    (KHR_mesh_quantization, which three.js reads without a decoder). All parts share one grid of about 2 mm,
    so touching faces stay closed. Other files are left alone."""
    with open(path, "rb") as f:
        f.read(12)
        n, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(n))
        f.read(8)
        raw = f.read()
    prims = [p for m in g["meshes"] for p in m["primitives"]]
    if g.get("images") or g.get("skins") or g.get("animations") or \
            any(set(p["attributes"]) != {"POSITION", "NORMAL"} or "indices" not in p for p in prims):
        return

    def read(i, code, width):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return struct.unpack_from(f"<{a['count'] * width}{code}", raw, o)

    out, views, accs = bytearray(), [], []

    def add(data, target, stride=None, **acc):
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data), "target": target}
                     | ({"byteStride": stride} if stride else {}))
        out.extend(data + bytes(-len(data) % 4))
        accs.append({"bufferView": len(views) - 1, **acc})
        return len(accs) - 1

    parts = [(p, read(p["attributes"]["POSITION"], "f", 3), read(p["attributes"]["NORMAL"], "f", 3)) for p in prims]
    lo = [min(min(q[k::3]) for _, q, _ in parts) for k in range(3)]
    hi = [max(max(q[k::3]) for _, q, _ in parts) for k in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    step = max(max(b - a for a, b in zip(lo, hi)) / 65000, .0005)
    meshes = [n for n in g["nodes"] if "mesh" in n]
    small = len(g["nodes"]) == len(meshes) == 1 and not any(k in meshes[0] for k in ("translation", "rotation", "scale", "matrix"))
    if small:
        meshes[0].update(translation=mid, scale=[step] * 3)
    for p, pos, nor in parts:
        idx = read(p["indices"], {5121: "B", 5123: "H", 5125: "I"}[g["accessors"][p["indices"]]["componentType"]], 1)
        seen, new = {}, []
        for i in idx:
            x = pos[3 * i:3 * i + 3]
            v = tuple(round((x[k] - mid[k]) / step) for k in range(3)) if small else tuple(round(q, 4) for q in x)
            v += tuple(round(q * 127) for q in nor[3 * i:3 * i + 3])
            new.append(seen.setdefault(v, len(seen)))
        new = [i for t in zip(*[iter(new)] * 3) if len(set(t)) == 3 for i in t]
        vs = list(seen)
        short = len(vs) < 65535
        packed = [v[:3] if small else struct.unpack("<3f", struct.pack("<3f", *v[:3])) for v in vs]
        data = b"".join(struct.pack("<3hxx" if small else "<3f", *v) for v in packed)
        p["attributes"] = {
            "POSITION": add(data, 34962, 8 if small else None, componentType=5122 if small else 5126,
                            count=len(vs), type="VEC3", min=[min(v[k] for v in packed) for k in range(3)],
                            max=[max(v[k] for v in packed) for k in range(3)]),
            "NORMAL": add(b"".join(struct.pack("<3bx", *v[3:]) for v in vs), 34962, 4, componentType=5120,
                          normalized=True, count=len(vs), type="VEC3")}
        p["indices"] = add(struct.pack(f"<{len(new)}{'H' if short else 'I'}", *new), 34963,
                           componentType=5123 if short else 5125, count=len(new), type="SCALAR")
    g["bufferViews"], g["accessors"], g["buffers"] = views, accs, [{"byteLength": len(out)}]
    for k in ("extensionsUsed", "extensionsRequired"):
        g[k] = sorted({*g.get(k, []), "KHR_mesh_quantization"})
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(out), b"BIN\0") + out)


def glb_stats(path):
    """Read a GLB: top node names, triangles, draw calls, bytes, and bounds in campus x, y, z."""
    with open(path, "rb") as f:
        f.read(12)
        n, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(n))
    pr = [p for m in g["meshes"] for p in m["primitives"]]
    node = next((n for n in g["nodes"] if "mesh" in n), {})
    move, k0 = node.get("translation", [0, 0, 0]), node.get("scale", [1])[0]  # see compact()
    lo = [move[k] + k0 * min(g["accessors"][p["attributes"]["POSITION"]]["min"][k] for p in pr) for k in range(3)]
    hi = [move[k] + k0 * max(g["accessors"][p["attributes"]["POSITION"]]["max"][k] for p in pr) for k in range(3)]
    return dict(names=[g["nodes"][i]["name"] for i in g["scenes"][0]["nodes"]],
                tris=sum(g["accessors"][p["indices"]]["count"] for p in pr) // 3, draws=len(pr),
                size=os.path.getsize(path), lo=(lo[0], -hi[2], lo[1]), hi=(hi[0], -lo[2], hi[1]))


def edge_length(p, i):
    return math.dist(p[i], p[(i + 1) % len(p)])
