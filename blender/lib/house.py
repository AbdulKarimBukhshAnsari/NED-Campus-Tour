"""House: a Builder with the small things that make a wall look built. Every function works in wall
coordinates (s along, d outward, z up), see builder.py.

lod 0 is full detail; 1 leaves out window transoms and fan grilles; 2 also leaves out mullions, which the
app's window shader draws anyway. The shader divides glass every 1.15 m and puts a bar at 68 % of the height,
so real mullions are placed on the same lines.
"""
import math
import random

import bmesh

from builder import Builder, Wall

SMOOTH = {"dome", "plaster-dome", "roof-old", "roof-new", "plaster-round"}


class House(Builder):
    def __init__(self, name, colours=None):
        super().__init__(name)
        self.colours = colours or {}
        self.rng = random.Random("ned-" + name)
        self.lod = 0

    # --- openings ------------------------------------------------------------------------------
    def opening(self, w, s0, s1, z0, z1, depth=.18, fill="glass-window", reveal="plaster-wall", kind="window",
                cols=None, rows=None, frame="metal-frame", ajar=False, grille=None, top=.55):
        """kind: window, door (leaves of `fill` under a glass top light of height `top`), shutter, or plain."""
        P, r = w.p, -depth
        self.face(reveal, P(s0, 0, z0), P(s1, 0, z0), P(s1, r, z0), P(s0, r, z0))
        self.face(reveal, P(s0, r, z1), P(s1, r, z1), P(s1, 0, z1), P(s0, 0, z1))
        self.face(reveal, P(s0, 0, z0), P(s0, r, z0), P(s0, r, z1), P(s0, 0, z1))
        self.face(reveal, P(s1, r, z0), P(s1, 0, z0), P(s1, 0, z1), P(s1, r, z1))
        wide, high, t = s1 - s0, z1 - z0, .03
        if kind == "door":
            zt = z1 - top if top and high > 2.5 else z1
            n = cols or max(1, round(wide / 1.0))
            self.face(fill, P(s0, r, z0), P(s1, r, z0), P(s1, r, zt), P(s0, r, zt))
            if zt < z1:
                self.face("glass-window", P(s0, r, zt), P(s1, r, zt), P(s1, r, z1), P(s0, r, z1))
                self.box(frame, w, s0, s1, r, r + .06, zt - .04, zt + .04, "klr")
            for i in range(1, n):
                s = s0 + wide * i / n
                self.box(frame, w, s - t, s + t, r, r + .05, z0, z1 if "glass" in fill else zt, "ktb")
            for i in range(n) if self.lod < 2 else ():
                a, c = s0 + wide * i / n, s0 + wide * (i + 1) / n
                if "glass" not in fill:  # two raised panels a leaf
                    for za, zb in ((z0 + .16, z0 + .92), (z0 + 1.08, zt - .14)):
                        self.box(fill, w, a + .13, c - .13, r, r + .025, za, zb, "k")
                h = c - .1 if i % 2 == 0 else a + .1
                self.box("metal-pipe", w, h - .015, h + .015, r + .03, r + .07, z0 + .95, z0 + 1.2, "k")
            return
        self.face(fill, P(s0, r, z0), P(s1, r, z0), P(s1, r, z1), P(s0, r, z1))
        if kind == "shutter":
            n = max(3, round(high / .28))
            for i in range(1, n):
                z = z0 + high * i / n
                self.box(fill, w, s0, s1, r, r + .03, z - .03, z + .03, "klr")
            return
        if kind == "plain":
            return
        n = cols or max(1, math.floor(wide / 1.15 + .5))
        if self.lod < 2:
            for i in range(1, n):
                s = s0 + wide * i / n
                self.box(frame, w, s - t, s + t, r, r + .06, z0, z1, "ktb")
        if rows:
            for i in range(1, rows):
                z = z0 + high * i / rows
                self.box(frame, w, s0, s1, r, r + .05, z - t, z + t, "klr")
        elif high > 1.5 and self.lod < 1:
            z = z0 + high * .68
            self.box(frame, w, s0, s1, r, r + .05, z - .025, z + .025, "klr")
        if ajar and n > 1:  # one casement pushed open
            i = self.rng.choice((0, n - 1))
            hinge = s0 + .03 if i == 0 else s1 - .03
            reach, a = wide / n - .05, self.rng.uniform(.6, 1.35)
            ds, dd = math.cos(a) * reach * (1 if i == 0 else -1), math.sin(a) * reach
            zt = z0 + high * (.66 if high > 1.5 else .97)
            q = [P(hinge, r + .07, z0 + .04), P(hinge + ds, r + .07 + dd, z0 + .04),
                 P(hinge + ds, r + .07 + dd, zt), P(hinge, r + .07, zt)]
            self.face(fill, *q)
            self.face(fill, *q[::-1])
        if grille == "bars":
            m = max(2, round(high / .3))
            for i in range(1, m):
                z = z0 + high * i / m
                self.face("metal-dark", P(s0, -.04, z - .012), P(s1, -.04, z - .012), P(s1, -.04, z + .012), P(s0, -.04, z + .012))
            for s in (s0 + wide / 3, s1 - wide / 3):
                self.face("metal-dark", P(s - .012, -.035, z0), P(s + .012, -.035, z0), P(s + .012, -.035, z1), P(s - .012, -.035, z1))
        elif grille == "diamond":
            self.lattice(w, s0, s1, z0, z1, -.04, .42)

    def lattice(self, w, s0, s1, z0, z1, d, step, mat="metal-white", t=.014):
        """Diamond grille: slanting flat bars clipped to a rectangle."""
        wide, high, P = s1 - s0, z1 - z0, w.p
        n = max(2, round((wide + high) / step))
        for i in range(1, n):
            c = (wide + high) * i / n
            a, e = (max(0, c - high), min(c, high)), (min(c, wide), max(0, c - wide))
            for flip in (False, True):
                (xa, za), (xb, zb) = a, e
                if flip:
                    xa, xb = wide - xb, wide - xa
                    za, zb = zb, za
                self.face(mat, P(s0 + xa, d, z0 + za - t), P(s0 + xb, d, z0 + zb - t),
                          P(s0 + xb, d, z0 + zb + t), P(s0 + xa, d, z0 + za + t))

    def sill(self, w, s0, s1, z, mat="concrete-trim", out=.09, t=.08):
        self.box(mat, w, s0 - .08, s1 + .08, 0, out, z - t, z, "k" if self.lod < 2 else "klrb")

    def hood(self, w, s0, s1, z, out=.6, drop=.3, t=.09, mat="concrete-trim", cheeks=0):
        """Sloping concrete sun shade: fixed to the wall at z, its front edge lower by drop.
        cheeks: height of the side plates that come down beside the window."""
        P = w.p
        a0, a1, b0, b1 = P(s0, 0, z), P(s1, 0, z), P(s0, out, z - drop), P(s1, out, z - drop)

        def dn(q):
            return (q[0], q[1], q[2] - t)
        self.face(mat, b0, b1, a1, a0)
        self.face(mat, dn(a0), dn(a1), dn(b1), dn(b0))
        self.face(mat, dn(b0), dn(b1), b1, b0)
        self.face(mat, dn(a0), dn(b0), b0, a0)
        self.face(mat, dn(b1), dn(a1), a1, b1)
        if cheeks:
            for s in (s0, s1 - .09):
                q = [P(s, 0, z - t - cheeks), P(s, out * .8, z - drop * .8 - t - cheeks * .15), P(s, out * .8, z - drop * .8 - t), P(s, 0, z - t)]
                k = [P(s + .09, *w_d) for w_d in ((0, z - t - cheeks), (out * .8, z - drop * .8 - t - cheeks * .15), (out * .8, z - drop * .8 - t), (0, z - t))]
                self.face(mat, *q)
                self.face(mat, *k[::-1])
                self.face(mat, q[0], k[0], k[1], q[1])

    # --- services on walls ---------------------------------------------------------------------
    def downpipe(self, w, s, z1, z0=.15, d=.16, mat="metal-pipe"):
        """Rainwater pipe with a hopper on top, brackets, and a shoe at the foot."""
        self.box(mat, w, s - .05, s + .05, d, d + .1, z0, z1, "ktb")
        self.box(mat, w, s - .12, s + .12, 0, d + .14, z1, z1 + .22, "k")
        self.box(mat, w, s - .05, s + .05, d + .1, d + .2, z0, z0 + .1, "k")
        z = z0 + 1.1
        while z < z1 - .4 and self.lod < 2:
            self.box(mat, w, s - .08, s + .08, 0, d + .115, z, z + .05, "k")
            z += 2.3

    def ac(self, w, s, z, pipe=.5):
        """Outdoor unit on two steel brackets, with its fan, drain and pipe."""
        z += self.rng.uniform(-.04, .04)
        self.box("paint-ac", w, s - .42, s + .42, .12, .43, z, z + .58, "")
        for x in (s - .3, s + .27):
            self.box("metal-dark", w, x, x + .035, 0, .45, z - .05, z, "k")
            if self.lod < 1:
                P = w.p
                self.face("metal-dark", P(x, 0, z - .35), P(x, .04, z - .35), P(x, .42, z - .05), P(x, .38, z - .05))
                self.face("metal-dark", P(x + .035, .38, z - .05), P(x + .035, .42, z - .05), P(x + .035, .04, z - .35), P(x + .035, 0, z - .35))
        c, r = s - .1, .22
        self.face("metal-dark", *(w.p(c + r * math.cos(k * math.pi / 4), .434, z + .29 + r * math.sin(k * math.pi / 4)) for k in range(8)))
        if pipe:
            self.box("paint-ac", w, s + .46, s + .51, 0, .05, z + .2, z + .2 + pipe, "kb")
            self.box("paint-ac", w, s + .4, s + .51, 0, .3, z + .2, z + .25, "k")

    def conduit(self, w, s0, s1, z, d=0, mat="metal-dark"):
        self.box(mat, w, s0, s1, d, d + .035, z, z + .035, "k")

    def rail(self, w, s0, s1, d, z, h=1.0, mat="metal-pipe", posts=None, bars=1):
        """Tube railing along the wall direction at depth d."""
        n = posts or max(1, round((s1 - s0) / 1.4))
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            self.box(mat, w, s - .02, s + .02, d - .02, d + .02, z, z + h, "b")
        for i in range(bars + 1):
            zz = z + h * (1 - i / (bars + 1))
            self.box(mat, w, s0, s1, d - .025, d + .025, zz - .05, zz, "lr")

    def slope_rail(self, w, s, d0, z0, d1, z1, h=.9, mat="metal-pipe"):
        """Handrail running outward from depth d0 to d1, following steps or a ramp."""
        for d, z in ((d0, z0), (d1, z1)):
            self.box(mat, w, s - .022, s + .022, d - .022, d + .022, z, z + h, "b")
        self.beam(mat, w.p(s, d0, z0 + h), w.p(s, d1, z1 + h), .028)
        self.beam(mat, w.p(s, d0, z0 + h * .5), w.p(s, d1, z1 + h * .5), .018)

    def beam(self, mat, p, q, r, r2=None, caps=False):
        """Straight bar between two points in space: half width r across, half height r2."""
        r2 = r2 or r
        dx, dy, dz = (q[i] - p[i] for i in range(3))
        flat = math.hypot(dx, dy)
        if flat < 1e-6:
            side, up = (1, 0, 0), (0, 1, 0)
            if dz < 0:
                side = (-1, 0, 0)
        else:
            side = (dy / flat, -dx / flat, 0)  # to the right
            l = math.dist(p, q)
            up = (-dx * dz / (flat * l), -dy * dz / (flat * l), flat / l)
        ring = [(r, -r2), (r, r2), (-r, r2), (-r, -r2)]

        def at(o, k):
            a, b = ring[k]
            return tuple(o[i] + side[i] * a + up[i] * b for i in range(3))
        for k in range(4):
            j = (k + 1) % 4
            self.face(mat, at(p, k), at(q, k), at(q, j), at(p, j))
        if caps:
            self.face(mat, *(at(p, k) for k in range(4)))
            self.face(mat, *(at(q, k) for k in (3, 2, 1, 0)))

    # --- ground and roof items -----------------------------------------------------------------
    def ramp(self, w, s0, s1, d0, d1, z, mat="paving-steps"):
        """Sloping walk from height z at depth d0 down to the ground at d1."""
        P = w.p
        self.face(mat, P(s0, d1, .02), P(s1, d1, .02), P(s1, d0, z), P(s0, d0, z))
        self.face(mat, P(s0, d0, 0), P(s0, d1, 0), P(s0, d1, .02), P(s0, d0, z))
        self.face(mat, P(s1, d1, 0), P(s1, d0, 0), P(s1, d0, z), P(s1, d1, .02))

    def lying_tank(self, c, u, z, r=.62, half=1.1, mat="tank-white", n=10):
        """White plastic tank lying on two concrete saddles."""
        w = Wall((c[0] - u[0] * half, c[1] - u[1] * half), (c[0] + u[0] * half, c[1] + u[1] * half))
        for s in (.4, 2 * half - .4):
            self.box("concrete-raw", w, s - .1, s + .1, -r * .8, r * .8, z, z + .42, "b")
        zc = z + .32 + r
        q = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for (d0, h0), (d1, h1) in zip(q, q[1:] + q[:1]):
            self.face(mat, w.p(2 * half, d0, zc + h0), w.p(2 * half, d1, zc + h1), w.p(0, d1, zc + h1), w.p(0, d0, zc + h0))
        self.face(mat, *(w.p(0, d, zc + h) for d, h in q))
        self.face(mat, *(w.p(2 * half, d, zc + h) for d, h in q[::-1]))
        self.cylinder(mat, w.xy(half), .2, zc + r - .03, zc + r + .1, 8)

    def standing_tank(self, c, z, r=.6, h=1.35, mat="tank-white"):
        self.cylinder(mat, c, r, z, z + h, 10, top=False)
        self.cylinder(mat, c, r, z + h, z + h + .28, 10, r1=.24)

    def vent(self, c, u, z, h=.55):
        self.free_box("concrete-raw", c, u, .14, .14, z, z + h, "tb")
        self.free_box("concrete-raw", c, u, .22, .22, z + h, z + h + .07, "")

    def solar_row(self, c, u, z, n, tilt=.35, size=(1.05, 1.9)):
        """Row of n panels centred on c, running along u, tilted to the south."""
        L, D = n * size[0], size[1]
        side = 1 if u[0] >= 0 else -1  # so that the low edge (outside of the wall) faces south
        w = Wall((c[0] - side * u[0] * L / 2, c[1] - side * u[1] * L / 2), (c[0] + side * u[0] * L / 2, c[1] + side * u[1] * L / 2))
        lo, hi, d = z + .3, z + .3 + D * math.sin(tilt), D * math.cos(tilt) / 2
        P = w.p
        for i in range(n):
            a, b = i * size[0] + .015, (i + 1) * size[0] - .015
            self.face("glass-solar", P(a, d, lo), P(b, d, lo), P(b, -d, hi), P(a, -d, hi))
        self.face("metal-pipe", P(0, -d, hi - .04), P(L, -d, hi - .04), P(L, d, lo - .04), P(0, d, lo - .04))
        self.face("metal-pipe", P(0, d, lo - .04), P(L, d, lo - .04), P(L, d, lo), P(0, d, lo))
        for i in range(max(2, round(L / 3)) + 1):
            s = .1 + (L - .2) * i / max(2, round(L / 3))
            self.box("metal-pipe", w, s - .025, s + .025, -d + .05, -d + .1, z, hi - .05, "tb")
            self.box("metal-pipe", w, s - .025, s + .025, d - .1, d - .05, z, lo - .03, "tb")

    # --- roofs and stairs ----------------------------------------------------------------------
    def vault(self, w, s0, s1, d0, d1, z, rise, mat, t=.13, seg=12, ribs=0, over=.35, gable="plaster-white"):
        """Barrel roof over s0-s1 whose axis runs from depth d0 (back) to d1 (front). z is the springing height."""
        P, half = w.p, (s1 - s0) / 2
        R = (half * half + rise * rise) / (2 * rise)
        end = math.asin(min(1, half / R))
        zc, mid = z + rise - R, (s0 + s1) / 2

        def arc(r):
            return [(mid + r * math.sin(a), zc + r * math.cos(a)) for a in (end - 2 * end * k / seg for k in range(seg + 1))]
        out, inn = arc(R + t), arc(R)
        a, c = d0 - over, d1 + over
        for (x0, h0), (x1, h1) in zip(out, out[1:]):  # runs from the right side over the top to the left
            self.face(mat, P(x0, c, h0), P(x0, a, h0), P(x1, a, h1), P(x1, c, h1))
        for k in range(seg):
            (x0, h0), (x1, h1), (i0, g0), (i1, g1) = out[k], out[k + 1], inn[k], inn[k + 1]
            for d, f in ((c, 1), (a, 0)):  # white edge of the shell
                q = [P(i0, d, g0), P(x0, d, h0), P(x1, d, h1), P(i1, d, g1)]
                self.face(gable, *(q if f else q[::-1]))
            for da, dc in ((d1, c), (a, d0)):  # underside of the overhang
                self.face(gable, P(i0, da, g0), P(i0, dc, g0), P(i1, dc, g1), P(i1, da, g1))
        for i in range(ribs):
            d = a + (c - a) * (i + 1) / (ribs + 1)
            top = arc(R + t + .05)
            for k in range(seg):
                (x0, h0), (x1, h1), (y0, e0), (y1, e1) = top[k], top[k + 1], out[k], out[k + 1]
                self.face(mat + "-rib", P(x0, d + .06, h0), P(x0, d - .06, h0), P(x1, d - .06, h1), P(x1, d + .06, h1))
                self.face(mat + "-rib", P(y0, d + .06, e0), P(x0, d + .06, h0), P(x1, d + .06, h1), P(y1, d + .06, e1))
                self.face(mat + "-rib", P(x0, d - .06, h0), P(y0, d - .06, e0), P(y1, d - .06, e1), P(x1, d - .06, h1))
        return inn[::-1]  # the arch, from left to right, for the gable wall

    def gable(self, mat, w, d, arch, z, front=True, light=None):
        """Wall under a vault at depth d, from height z up to the arch. light: (material, height) of a band of
        glazing or louvres set back in the upper part."""
        P = w.p
        for (x0, h0), (x1, h1) in zip(arch, arch[1:]):
            q = [P(x0, d, z), P(x1, d, z), P(x1, d, h1), P(x0, d, h0)]
            self.face(mat, *(q if front else q[::-1]))
        if light:
            m, inset = light
            c = (arch[0][0] + arch[-1][0]) / 2
            small = [(c + (x - c) * inset, z + (h - z) * inset - .02) for x, h in arch]
            e = d + (.03 if front else -.03)
            for (x0, h0), (x1, h1) in zip(small, small[1:]):
                q = [P(x0, e, z + .06), P(x1, e, z + .06), P(x1, e, max(h1, z + .07)), P(x0, e, max(h0, z + .07))]
                self.face(m, *(q if front else q[::-1]))

    def spiral_stair(self, c, z1, r=1.0, mat="metal-white", per=13, z0=0):
        """Steel spiral stair with treads, pole and handrail."""
        n = max(6, round((z1 - z0) / .22))
        self.cylinder(mat, c, .07, z0, z1 + 1.0, 6)
        last = None
        for k in range(n):
            a, b = 2 * math.pi * k / per, 2 * math.pi * (k + 1) / per
            z = z0 + (z1 - z0) * (k + 1) / n
            p0, p1 = ((c[0] + r * math.cos(x), c[1] + r * math.sin(x), z) for x in (a, b))
            self.face(mat, (*c, z), p0, p1)
            self.face(mat, (*c, z - .03), (*p1[:2], z - .03), (*p0[:2], z - .03))
            self.face(mat, (*p0[:2], z - .05), (*p1[:2], z - .05), p1, p0)
            top = (*p0[:2], z + .95)
            if last:
                self.beam(mat, last, top, .022)
            if k % 2 == 0:
                self.beam(mat, p0, top, .012)
            last = top

    def flight(self, w, s0, s1, d0, d1, z0, z1, mat="concrete-raw", rail=True, n=None):
        """Straight stair along the wall from (s0, z0) up to (s1, z1), between depths d0 and d1, with a slab below."""
        n = max(n or 0, 3, round(abs(z1 - z0) / .17) if not n else math.ceil(abs(z1 - z0) / .19))  # no riser over 19 cm
        P = w.p
        run, going = (s1 - s0) / n, 1 if s1 > s0 else -1
        for k in range(n):
            a, z = s0 + run * k, z0 + (z1 - z0) * (k + 1) / n
            lo, hi = sorted((a, a + run))
            self.box(mat, w, lo, hi, d0, d1, z - (z1 - z0) / n, z, "kbr" if going > 0 else "kbl")
        q = [(s0, z0 - .02), (s1, z1 - .2), (s1, z1), (s0, z0 + .12)]
        for d, f in ((d1, 1), (d0, 0)):
            pts = [P(s, d, z) for s, z in (q if going > 0 else [q[1], q[0], q[3], q[2]])]
            self.face(mat, *(pts if f else pts[::-1]))
        under = [P(s0, d0, z0 - .02), P(s1, d0, z1 - .2), P(s1, d1, z1 - .2), P(s0, d1, z0 - .02)]
        self.face(mat, *(under if going > 0 else under[::-1]))
        if rail:
            for d in (d0 + .06, d1 - .06):
                self.beam("metal-pipe", P(s0, d, z0 + .95), P(s1, d, z1 + .95), .025)
                for k in range(0, n + 1, 4):
                    t = k / n
                    self.box("metal-pipe", w, s0 + (s1 - s0) * t - .015, s0 + (s1 - s0) * t + .015, d - .015, d + .015,
                             z0 + (z1 - z0) * t, z0 + (z1 - z0) * t + .93, "tb")

    # --- finish --------------------------------------------------------------------------------
    def object(self):
        """As in Builder, with round shading for domes and vaults."""
        ob = super().object()
        me = ob.data
        soft = {i for i, m in enumerate(self.mats) if m in SMOOTH}
        if soft:
            bm = bmesh.new()
            bm.from_mesh(me)
            fs = [f for f in bm.faces if f.material_index in soft]
            bmesh.ops.remove_doubles(bm, verts=list({v for f in fs for v in f.verts}), dist=1e-4)
            for f in bm.faces:
                f.smooth = f.material_index in soft
            bm.to_mesh(me)
            bm.free()
        return ob
