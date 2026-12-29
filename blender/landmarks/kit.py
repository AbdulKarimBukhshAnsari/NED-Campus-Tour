"""Extra helpers for the hand-made models, on top of blender/lib: arches, lathed domes, local plans, checks."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import campus  # noqa: E402
import geom  # noqa: E402
import materials  # noqa: E402
from builder import Wall  # noqa: E402
from house import House  # noqa: E402

materials.PALETTE.update({
    "lawn": ("6F9150", 1, 0), "leaf": ("4C7038", 1, 0), "tower-panel": ("85857F", .9, 0),
    "dome": ("DCE3DC", .55, 0), "teal": ("4F8C88", .7, 0), "gold": ("B8954A", .4, .5),
    "paving": ("BFB5A0", 1, 0), "gate-stone": ("D8C7A6", .9, 0),
})
HEAD = 2.3  # nothing below this height may leave the footprint



class Plan:
    """Local plan of one footprint edge: s runs along it, y goes into the building."""

    def __init__(self, a, b):
        self.w = Wall(a, b)
        self.L = self.w.L

    def pt(self, s, y):
        return self.w.xy(s, -y)

    def poly(self, *pts):
        return [self.pt(*q) for q in pts]

    def rect(self, s0, s1, y0, y1):
        return self.poly((s0, y0), (s1, y0), (s1, y1), (s0, y1))


def arch_points(a0, a1, zs, rise, seg):
    """Arch from (a0, zs) to (a1, zs): round when rise is half the width, pointed when it is more."""
    h = (a1 - a0) / 2
    rise = max(rise, h)
    r = (rise * rise + h * h) / (2 * h)
    end = math.acos((r - h) / r)
    half = [(r - r * math.cos(end * i / seg), r * math.sin(end * i / seg)) for i in range(seg + 1)]
    return [(a0 + x, zs + z) for x, z in half] + [(a1 - x, zs + z) for x, z in half[-2::-1]]


class Kit(House):
    def arch_panel(self, mat, w, s0, s1, z0, z1, a0, a1, zs, rise, d0, d1, seg=5, fill=None, back=False, sill=True):
        """Wall panel s0-s1, z0-z1 between depths d0 (inside) and d1 (outside) with an arched hole a0-a1."""
        P, pts = w.p, arch_points(a0, a1, zs, rise, seg)

        def quad(d, front, x0, za, x1, zb, zc, zd):
            q = (P(x0, d, za), P(x1, d, zb), P(x1, d, zc), P(x0, d, zd))
            self.face(mat, *(q if front else q[::-1]))

        for d, front in ((d1, True), (d0, False)) if back else ((d1, True),):
            for x0, x1 in ((s0, a0), (a1, s1)):
                if x1 - x0 > 1e-3:
                    quad(d, front, x0, z0, x1, z0, z1, z1)
            for (x0, za), (x1, zb) in zip(pts, pts[1:]):
                quad(d, front, x0, za, x1, zb, z1, z1)
        self.face(mat, P(a0, d1, z0), P(a0, d0, z0), P(a0, d0, zs), P(a0, d1, zs))
        self.face(mat, P(a1, d0, z0), P(a1, d1, z0), P(a1, d1, zs), P(a1, d0, zs))
        if sill:
            self.face(mat, P(a0, d1, z0), P(a1, d1, z0), P(a1, d0, z0), P(a0, d0, z0))
        for (x0, za), (x1, zb) in zip(pts, pts[1:]):
            self.face(mat, P(x0, d0, za), P(x1, d0, zb), P(x1, d1, zb), P(x0, d1, za))
            if fill:
                self.face(fill, P(x0, d0, z0), P(x1, d0, z0), P(x1, d0, zb), P(x0, d0, za))

    def opening(self, w, s0, s1, z0, z1, arch=0, **k):
        """As in Builder, plus arch=height of a round or pointed head inside the opening."""
        if not arch:
            return super().opening(w, s0, s1, z0, z1, **k)
        r = -k.get("depth", .25)
        self.arch_panel(k.get("reveal", "plaster-white"), w, s0, s1, z0, z1, s0, s1, z1 - arch, arch, r, 0, fill=k.get("fill", "glass-window"))
        t, frame, mid = .035, k.get("frame", "metal-frame"), (s0 + s1) / 2
        for i in range(1, k.get("cols", 1)):
            s = s0 + (s1 - s0) * i / k["cols"]
            self.box(frame, w, s - t, s + t, r, r + .06, z0, z1 - .04 if abs(s - mid) < .01 else z1 - arch, "ktb")
        for i in range(1, k.get("rows", 1)):
            z = z0 + (z1 - arch - z0) * i / (k["rows"] - 1)
            self.box(frame, w, s0, s1, r, r + .05, z - t, z + t, "klr")

    def arch_outline(self, mat, w, a0, a1, z0, zs, t=.28, out=.14):
        """Raised outline of a tall, narrow shape with a rounded top."""
        P, h = w.p, (a1 - a0) / 2
        inner = [(a0, z0)] + arch_points(a0, a1, zs, h, 8) + [(a1, z0)]
        outer = [(a0 - t, z0)] + arch_points(a0 - t, a1 + t, zs, h + t, 8) + [(a1 + t, z0)]
        for (i0, i1), (o0, o1) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):
            q = lambda p, d: P(p[0], d, p[1])  # noqa: E731
            self.face(mat, q(i0, out), q(i1, out), q(o1, out), q(o0, out))
            self.face(mat, q(o0, out), q(o1, out), q(o1, 0), q(o0, 0))
            self.face(mat, q(i0, 0), q(i1, 0), q(i1, out), q(i0, out))

    def lathe(self, mat, c, profile, n=24, turn=0.0):
        """Surface of revolution. profile is (radius, z) from bottom to top."""
        ring = [(math.cos(2 * math.pi * i / n + turn), math.sin(2 * math.pi * i / n + turn)) for i in range(n)]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            for i in range(n):
                (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
                q = [(c[0] + x0 * r0, c[1] + y0 * r0, z0), (c[0] + x1 * r0, c[1] + y1 * r0, z0),
                     (c[0] + x1 * r1, c[1] + y1 * r1, z1), (c[0] + x0 * r1, c[1] + y0 * r1, z1)]
                if r0 < 1e-6:
                    q.pop(1)
                elif r1 < 1e-6:
                    q.pop(2)
                self.face(mat, *q)


def outside(b, poly):
    """(largest distance outside the footprint below head height, the same above it)."""
    low = high = 0.0
    for x, y, z in b.v[:getattr(b, "yard", None)]:  # b.yard: where things that stand outside begin
        if not geom.inside(poly, (x, y)):
            d = geom.edge_dist(poly, (x, y))
            if z < HEAD:
                low = max(low, d)
            else:
                high = max(high, d)
    return low, high


def finish(b, poly=None):
    """Create the object, export it and print its numbers. Fails if it leaves the footprint."""
    if poly:
        low, high = outside(b, poly)
        assert low < .2 and high < 1.2, f"{b.name} leaves its footprint: {low:.2f} m below head height, {high:.2f} m above"
    campus.export(b.object())
    s = campus.glb_stats(os.path.join(campus.MODELS, b.name + ".glb"))
    print(f"DONE {b.name}: {s['tris']} triangles, {s['draws']} materials, {s['size'] / 1000:.0f} kB, top {s['hi'][2]:.1f} m", flush=True)
