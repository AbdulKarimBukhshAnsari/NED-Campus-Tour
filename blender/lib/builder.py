"""Mesh builder: collects faces by material and makes ONE object (one draw call per material).

A Wall is a vertical plane from a to b with the outside on the right-hand side, so the edges of a
counter-clockwise footprint face outward. Wall coordinates: s along, d outward, z up.
"""
import math

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import geom
import materials


class Wall:
    def __init__(self, a, b):
        self.a, self.b = a, b
        self.L = math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.u[1], -self.u[0])

    def xy(self, s, d=0):
        return (self.a[0] + self.u[0] * s + self.n[0] * d, self.a[1] + self.u[1] * s + self.n[1] * d)

    def p(self, s, d, z):
        return (*self.xy(s, d), z)

    def out(self, d):
        """Parallel wall moved outward by d."""
        return Wall(self.xy(0, d), self.xy(self.L, d))


def edges(poly):
    return [Wall(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]


class Builder:
    colours = None  # hex values that replace the shared palette for this model

    def __init__(self, name):
        self.name = name
        self.v, self.f, self.m, self.mats = [], [], [], []

    # --- faces ---------------------------------------------------------------------------------
    def face(self, mat, *pts):
        """Counter-clockwise when seen from outside."""
        if mat not in self.mats:
            self.mats.append(mat)
        k = len(self.v)
        self.v += pts
        self.f.append(tuple(range(k, k + len(pts))))
        self.m.append(self.mats.index(mat))

    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def polygon(self, mat, poly, z, up=True, holes=()):
        """Flat polygon with optional holes (courtyards)."""
        loops = [[Vector((x, y, 0)) for x, y in q] for q in (poly, *holes)]
        flat = [q for l in loops for q in l]
        for t in tessellate_polygon(loops):
            a, b, c = (flat[i] for i in t)
            s = (b - a).cross(c - a).z
            if abs(s) < 1e-6:
                continue
            if (s > 0) != up:
                b, c = c, b
            self.face(mat, *((q.x, q.y, z) for q in (a, b, c)))

    def prism(self, mat, poly, z0, z1, top=None, bottom=False):
        """Solid from a footprint. top is a material name, or None for the same as the sides."""
        for w in edges(poly):
            self.face(mat, w.p(0, 0, z0), w.p(w.L, 0, z0), w.p(w.L, 0, z1), w.p(0, 0, z1))
        self.polygon(top or mat, poly, z1)
        if bottom:
            self.polygon(mat, poly, z0, up=False)

    def box(self, mat, w, s0, s1, d0, d1, z0, z1, skip="k"):
        """Box in wall coordinates. skip: f front, k back, l left, r right, t top, b bottom."""
        P = w.p
        if "f" not in skip:
            self.face(mat, P(s0, d1, z0), P(s1, d1, z0), P(s1, d1, z1), P(s0, d1, z1))
        if "k" not in skip:
            self.face(mat, P(s1, d0, z0), P(s0, d0, z0), P(s0, d0, z1), P(s1, d0, z1))
        if "l" not in skip:
            self.face(mat, P(s0, d0, z0), P(s0, d1, z0), P(s0, d1, z1), P(s0, d0, z1))
        if "r" not in skip:
            self.face(mat, P(s1, d1, z0), P(s1, d0, z0), P(s1, d0, z1), P(s1, d1, z1))
        if "t" not in skip:
            self.face(mat, P(s0, d1, z1), P(s1, d1, z1), P(s1, d0, z1), P(s0, d0, z1))
        if "b" not in skip:
            self.face(mat, P(s0, d0, z0), P(s1, d0, z0), P(s1, d1, z0), P(s0, d1, z0))

    def free_box(self, mat, c, u, hx, hy, z0, z1, skip="b"):
        """Free-standing box: centre c, half size hx along u and hy across."""
        w = Wall((c[0] - u[0] * hx, c[1] - u[1] * hx), (c[0] + u[0] * hx, c[1] + u[1] * hx))
        self.box(mat, w, 0, w.L, -hy, hy, z0, z1, skip)

    def cylinder(self, mat, c, r, z0, z1, n=10, r1=None, top=True, bottom=False):
        r1 = r if r1 is None else r1
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
            self.face(mat, (c[0] + x0 * r, c[1] + y0 * r, z0), (c[0] + x1 * r, c[1] + y1 * r, z0),
                      (c[0] + x1 * r1, c[1] + y1 * r1, z1), (c[0] + x0 * r1, c[1] + y0 * r1, z1))
        if top:
            self.face(mat, *((c[0] + x * r1, c[1] + y * r1, z1) for x, y in ring))
        if bottom:
            self.face(mat, *((c[0] + x * r, c[1] + y * r, z0) for x, y in reversed(ring)))

    def ring(self, mat, poly, d0, d1, z0, z1, skip="k"):
        """Band round a footprint from offset d0 to d1 (floor slab edge, plinth, coping, shade)."""
        a, b = geom.offset(poly, d0), geom.offset(poly, d1)
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            A, B, C, D = a[i], a[j], b[j], b[i]
            if "f" not in skip:
                self.face(mat, (*D, z0), (*C, z0), (*C, z1), (*D, z1))
            if "k" not in skip:
                self.face(mat, (*B, z0), (*A, z0), (*A, z1), (*B, z1))
            if "t" not in skip:
                self.face(mat, (*D, z1), (*C, z1), (*B, z1), (*A, z1))
            if "b" not in skip:
                self.face(mat, (*A, z0), (*B, z0), (*C, z0), (*D, z0))

    # --- walls with real openings --------------------------------------------------------------
    def wall(self, mat, w, z0, z1, openings=()):
        """Wall with recessed openings: dicts with s0, s1, z0, z1, and optionally
        depth, fill (material), reveal (material), cols, rows (panes), frame (material)."""
        zs = sorted({z0, z1, *(z for o in openings for z in (o["z0"], o["z1"]) if z0 < z < z1)})
        live = {}  # solid strips that continue upward: (s0, s1) -> start z
        for k, z in enumerate(zs):
            spans = set()
            if k + 1 < len(zs):
                s, mid = 0.0, (z + zs[k + 1]) / 2
                for o in sorted(openings, key=lambda o: o["s0"]):
                    if o["z0"] < mid < o["z1"]:
                        if o["s0"] - s > 1e-4:
                            spans.add((s, o["s0"]))
                        s = o["s1"]
                if w.L - s > 1e-4:
                    spans.add((s, w.L))
            for q in [q for q in live if q not in spans]:
                b = live.pop(q)
                self.face(mat, w.p(q[0], 0, b), w.p(q[1], 0, b), w.p(q[1], 0, z), w.p(q[0], 0, z))
            for q in spans:
                live.setdefault(q, z)
        for o in openings:
            self.opening(w, reveal=o.get("reveal", mat), **{k: v for k, v in o.items() if k != "reveal"})

    def opening(self, w, s0, s1, z0, z1, depth=.25, fill="glass", reveal="concrete",
                cols=1, rows=1, frame="metal"):
        P, r = w.p, -depth
        self.face(reveal, P(s0, 0, z0), P(s1, 0, z0), P(s1, r, z0), P(s0, r, z0))
        self.face(reveal, P(s0, r, z1), P(s1, r, z1), P(s1, 0, z1), P(s0, 0, z1))
        self.face(reveal, P(s0, 0, z0), P(s0, r, z0), P(s0, r, z1), P(s0, 0, z1))
        self.face(reveal, P(s1, r, z0), P(s1, 0, z0), P(s1, 0, z1), P(s1, r, z1))
        self.face(fill, P(s0, r, z0), P(s1, r, z0), P(s1, r, z1), P(s0, r, z1))
        t = .035
        for i in range(1, cols):
            s = s0 + (s1 - s0) * i / cols
            self.box(frame, w, s - t, s + t, r, r + .07, z0, z1, "ktb")
        for i in range(1, rows):
            z = z0 + (z1 - z0) * i / rows
            self.box(frame, w, s0, s1, r, r + .06, z - t, z + t, "klr")

    # --- finish --------------------------------------------------------------------------------
    def object(self):
        """Create the Blender object, named after the building."""
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([Vector(p) for p in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(materials.get(m, self.colours))
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob
