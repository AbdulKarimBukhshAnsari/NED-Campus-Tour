"""Trees, shrubs and hedges built from many small leaves. Each function returns a Shape with its origin on the ground.

near is the level of detail: FINE (leaves with a real outline, set along twigs, and bark with relief) for plants
beside a path, MID (simple leaves) for the others, FAR (few large leaves) for the light file. All three share the trunk
line and the crown outline, so that one can replace the other without a visible jump. seed picks the variant.
Leaf normals point away from the crown centre, so a crown is lit like one soft volume and not like loose cards.
"""
import math
import random

from mathutils import Vector

import glb

UP = Vector((0, 0, 1))
TAU = 2 * math.pi
FINE, MID, FAR = 2, 1, 0


def rgb(h):
    return Vector(glb.linear(h))


def flat_dir(a):
    return Vector((math.cos(a), math.sin(a), 0))


def ball(r):
    """Random direction, even over the sphere."""
    z = r.uniform(-1, 1)
    return flat_dir(r.uniform(0, TAU)) * math.sqrt(1 - z * z) + UP * z


class Shape:
    """Mesh with its own normal and colour (linear) at each corner."""

    def __init__(self):
        self.pos, self.nor, self.col, self.idx = [], [], [], []

    def vert(self, p, n, c):
        self.pos.append((round(p[0], 3), round(p[2], 3), round(-p[1], 3)))
        self.nor.append((n[0], n[2], -n[1]))
        self.col.append((*(max(0, min(255, round(x * 255))) for x in c), 255))
        return len(self.pos) - 1

    def flat(self, builder, colours):
        """Adds the faces of a Builder, each with one normal."""
        pos, nor, col, idx = glb.arrays(builder, colours)
        k = len(self.pos)
        self.pos += pos
        self.nor += nor
        self.col += col
        self.idx += [i + k for i in idx]
        return self

    def tri(self, pts, normals, cols):
        a, b, c = pts
        if (b - a).cross(c - a).dot(normals[0] + normals[1] + normals[2]) < 0:  # front side towards the light
            pts, normals, cols = (a, c, b), (normals[0], normals[2], normals[1]), (cols[0], cols[2], cols[1])
        self.idx += [self.vert(*v) for v in zip(pts, normals, cols)]

    def leaf(self, base, way, side, length, width, normal, c0, c1):
        """One pointed leaf (or spray of leaves) from base towards way."""
        s = side * (width / 2)
        self.tri((base - s, base + s, base + way * length), (normal,) * 3, (c0, c0, c1))

    def leaf6(self, base, way, side, length, width, normal, c0, c1, curl=.12):
        """Leaf with a rounded outline of six corners, arched across and bent down at the tip: four triangles."""
        if way.cross(side).dot(normal) > 0:
            side = -side
        w, low = side * (width / 2), normal * width * .16
        a, b = base + way * length * .3 - normal * length * curl * .1, base + way * length * .68 - normal * length * curl * .45
        tip, l, r = base + way * length - normal * length * curl, (normal - side * .4).normalized(), (normal + side * .4).normalized()
        mid = c0.lerp(c1, .5)
        i = [self.vert(base, normal, c0), self.vert(a - w * .95 - low, l, mid), self.vert(a + w * .95 - low, r, mid * .92),
             self.vert(b - w * .78 - low, l, c1), self.vert(b + w * .78 - low, r, c1 * .92), self.vert(tip, normal, c1)]
        self.idx += [i[0], i[2], i[1], i[1], i[2], i[4], i[1], i[4], i[3], i[3], i[4], i[5]]

    def wavy(self, base, way, side, out, length, width, c0, c1, phase):
        """Long narrow hanging leaf with wavy edges (mast tree): eight corners, six triangles."""
        rows = [self.vert(base, out, c0)]
        last = None
        for k, (t, w) in enumerate(((.2, .8), (.5, 1), (.8, .62))):
            c = base + way * length * t + out * (math.sin(phase + 2.6 * k) * width * .35) - out * length * .1 * t * t
            col = c0.lerp(c1, t)
            pair = [self.vert(c + side * sg * width * w / 2, (out + side * sg * .45).normalized(), col * (1 if sg > 0 else .88)) for sg in (-1, 1)]
            self.idx += [rows[0], pair[0], pair[1]] if last is None else [last[0], pair[0], pair[1], last[0], pair[1], last[1]]
            last = pair
        self.idx += [last[0], self.vert(base + way * length - out * length * .1, out, c1), last[1]]

    def bark(self, pts, radii, n, colour, rng, flare=0, lobes=5, depth=.07):
        """Trunk or limb with upright ridges: every other corner lies deeper and darker, and they wander a little."""
        pts = [Vector(p) for p in pts]
        side, rings = None, []
        for i, (p, r) in enumerate(zip(pts, radii)):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = side or (Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0)))
            side = (side - t * side.dot(t)).normalized()
            up, c, ring = t.cross(side), colour[i] if isinstance(colour, list) else colour, []
            wide = flare * max(0, 1 - i / 2) ** 2
            for k in range(n):
                a = TAU * (k + rng.uniform(-.18, .18)) / n
                d, groove = side * math.cos(a) + up * math.sin(a), k % 2
                q = r * (1 + wide * (.5 + .5 * math.cos(lobes * a)) - (depth * rng.uniform(.6, 1.5) if groove else -depth * .3))
                ring.append(self.vert(p + d * q, d, c * (rng.uniform(.58, .75) if groove else rng.uniform(.95, 1.18))))
            rings.append(ring)
        for p, q in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n
                self.idx += [p[k], p[j], q[j], p[k], q[j], q[k]]

    def tube(self, pts, radii, n, colour, rng=None, flare=0, lobes=5, rough=.12, cap=False, twist=0):
        """Round limb with smooth normals. flare widens the first ring into root lobes. twist turns each ring by that part of a side. colour may be one per ring."""
        pts = [Vector(p) for p in pts]
        side, rings = None, []
        for i, (p, r) in enumerate(zip(pts, radii)):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = side or (Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0)))
            side = (side - t * side.dot(t)).normalized()
            up = t.cross(side)
            c = colour[i] if isinstance(colour, list) else colour
            ring = []
            for k in range(n):
                a = TAU * (k + i * twist) / n
                d = side * math.cos(a) + up * math.sin(a)
                q = r * (1 + (flare * (.5 + .5 * math.cos(lobes * a)) if i == 0 else 0))
                ring.append(self.vert(p + d * q, d, c * (1 + (rng.uniform(-rough, rough) if rng else 0))))
            rings.append(ring)
        for p, q in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n
                self.idx += [p[k], p[j], q[j], p[k], q[j], q[k]]
        if cap:
            for k in range(1, n - 1):
                self.idx += [rings[-1][0], rings[-1][k], rings[-1][k + 1]]

    def lump(self, c, r, colour, rng, detail=1, rough=.2, low=.6):
        """Uneven rounded mass, used for the dark inside of a crown and for stones."""
        n, m = (6, 2) if detail else (4, 1)
        rows = [[self._on(c, r, 0, -1, colour * low, rng, rough)]]
        for i in range(m):
            z = -1 + 2 * (i + 1) / (m + 1)
            rows.append([self._on(c, r, TAU * (k + .5 * i) / n, z, colour * (low + (1 - low) * (z + 1) / 2), rng, rough) for k in range(n)])
        for k in range(n):
            self.idx += [rows[0][0], rows[1][(k + 1) % n], rows[1][k]]
        for p, q in zip(rows[1:], rows[2:]):
            for k in range(n):
                j = (k + 1) % n
                self.idx += [p[k], p[j], q[k], p[j], q[j], q[k]]
        top = self._on(c, r, 0, 1, colour, rng, rough)
        for k in range(n):
            self.idx += [top, rows[-1][k], rows[-1][(k + 1) % n]]

    def _on(self, c, r, a, z, colour, rng, rough):
        d = flat_dir(a) * math.sqrt(max(0, 1 - z * z)) + UP * z
        k = 1 + rng.uniform(-rough, rough)
        return self.vert(Vector((c[0] + d.x * r[0] * k, c[1] + d.y * r[1] * k, c[2] + d.z * r[2] * k)), d, colour)

    def arrays(self):
        return self.pos, self.nor, self.col, self.idx


def curve(a, b, bend, n):
    """n + 1 points from a to b, bowed by the vector bend in the middle."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, k / n) + bend * (4 * (k / n) * (1 - k / n)) for k in range(n + 1)]


def wander(pts, amount, r):
    """The same line with small bends; both ends stay."""
    return [pts[0], *(p + ball(r) * amount for p in pts[1:-1]), pts[-1]]


def twigs(s, r, c, size, count, leaf, cols, centre, reach, droop, bloom, share, floor):
    """Fine version of cluster: thin twigs grow out of the middle and carry their leaves in two rows."""
    inside, outside, fresh = cols
    each, hue = 8, r.uniform(-.08, .08)
    n = max(4, count // each)
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        d = (flat_dir(2.39996 * i + r.uniform(-.5, .5)) * math.sqrt(1 - z * z) + UP * z + ball(r) * .2).normalized()
        full = Vector((d.x * size[0], d.y * size[1], d.z * size[2]))
        p0, p1 = c + full * r.uniform(.1, .3), c + full * r.uniform(.82, 1.1) - UP * droop * size[2] * .4
        along = (p1 - p0).normalized()
        flank = along.cross(d + ball(r) * .9)
        flank = flank.normalized() if flank.length > .05 else along.cross(UP + ball(r) * .3).normalized()
        face = flank.cross(along).normalized()
        face = face if face.dot(d + UP * .6) > 0 else -face
        bark, w = rgb("5E5040") * .7, .012
        s.tri((p0 - flank * w, p0 + flank * w, p1), (face,) * 3, (bark,) * 3)
        flower = bloom and r.random() < share and d.z > -.3
        young = r.random() < .16
        for k in range(each):
            t = (k + 1) / each
            p = p0.lerp(p1, .22 + .78 * t) - UP * droop * .12 * t * t
            sg = 1 if k % 2 else -1
            way = along if k == each - 1 else (along * r.uniform(.45, .8) + flank * sg + face * r.uniform(-.25, .35) - UP * droop * .8).normalized()
            if p.z < floor:
                p.z = floor + r.uniform(0, .4) * size[2]
            out = p - centre
            normal = (out.normalized() * .6 + d * .4 + face * .45 + UP * .25).normalized()
            across = way.cross(normal)
            across = across.normalized() if across.length > .05 else flank
            lean = (normal - way * normal.dot(way)).normalized()
            light = max(0, min(1, .55 * t + .28 * (d.z + 1) / 2 + .4 * out.length / reach - .3)) * r.uniform(.8, 1.12)
            tone = inside.lerp(outside, light)
            tone = tone.lerp(fresh, .55 * light) if young else tone
            tone = Vector((tone.x * (1 + hue), tone.y, tone.z * (1 - hue)))
            z = r.uniform(.78, 1.22) * (.75 + .5 * math.sin(math.pi * min(1, t * .9)))
            if flower and k >= each - 5:
                tone = bloom * r.uniform(.6, 1.0)
                s.leaf6(p, way, across, leaf[0] * .8 * z, leaf[1] * 1.25 * z, lean, tone * .85, tone * 1.12, .02)
            else:
                s.leaf6(p, way, across, leaf[0] * z, leaf[1] * z, lean, tone * .85, tone * 1.15)
    # Dark leaves in the middle close the view through the crown.
    for i in range(max(3, n // 3)):
        d, way = ball(r), ball(r)
        p = c + Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * .4
        p.z = max(p.z, floor + .2)
        across = way.cross(d)
        if across.length > .05:
            s.leaf6(p, way, across.normalized(), leaf[0] * 1.7, leaf[1] * 2.4, d, inside * .8, inside)


def cluster(s, r, c, size, count, leaf, cols, centre, reach, near, droop=.25, bloom=None, share=0, floor=.04):
    """Ball of leaves round c. cols is (inside, outside, fresh). bloom colours that share of the leaves that look up."""
    if near == FINE:
        return twigs(s, r, Vector(c), size, round(count * 1.0), (leaf[0] * .72, leaf[1] * .72), cols, centre, reach, droop, bloom, share, floor)
    inside, outside, fresh = cols
    c = Vector(c)
    hue = r.uniform(-.1, .1)
    for i in range(count):
        # Even spread over the ball, with some leaves further in.
        z = 1 - 2 * (i + .5) / count
        d = flat_dir(2.39996 * i + r.uniform(-.5, .5)) * math.sqrt(1 - z * z) + UP * z
        deep = r.uniform(.15, .7) if i % 3 == 0 else r.uniform(.66, 1.1)
        p = c + Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * deep
        if p.z < floor:  # nothing hangs into the way of people and buses
            p.z = floor + r.uniform(0, .5) * size[2]
        out = (p - centre)
        normal = (out.normalized() * .55 + d * .6 + UP * .25 + ball(r) * .16).normalized()
        # Sprays lie along the surface like loose shingles, so they cover the inside; a few stick out.
        way = ball(r)
        way = (way - d * way.dot(d) + d * r.uniform(-.1, .75) - UP * droop).normalized()
        side = way.cross(d + ball(r) * .5).normalized()
        light = max(0, min(1, .6 * deep + .3 * (d.z + 1) / 2 + .4 * out.length / reach - .3)) * r.uniform(.75, 1.12)
        tone = inside.lerp(outside, light)
        if r.random() < .14:
            tone = tone.lerp(fresh, .6 * light)
        tone = Vector((tone.x * (1 + hue), tone.y, tone.z * (1 - hue)))
        tip = tone * r.uniform(1.12, 1.4)
        if bloom and d.z > .05 and r.random() < share:
            tone, tip = bloom * r.uniform(.6, .85), bloom * r.uniform(.95, 1.2)
        k = r.uniform(.8, 1.2) * (1.25 if deep < .6 else 1)  # inner leaves are larger and close the view
        s.leaf(p - way * leaf[0] * .4 * k, way, side, leaf[0] * k, leaf[1] * k, normal, tone, tip)


def broadleaf(seed, near, bark, cols, fork, top, spread, forks, size, count, leaf, trunk=.23, flat=0, bloom=None, share=0, droop=.25, crown=2, wash=False):
    """Tree with a flared trunk, forked limbs and a ball of leaves at each limb end."""
    r, q, s = random.Random(seed * 101), random.Random(seed * 7 + 1), Shape()
    bark = rgb(bark)
    lean = flat_dir(r.uniform(0, TAU)) * r.uniform(.05, .22)
    head = lean + UP * fork
    path = curve((0, 0, 0), head, flat_dir(r.uniform(0, TAU)) * .07, 4)
    path.insert(1, path[0].lerp(path[1], .45))
    k = trunk
    rough, white = random.Random(seed * 5 + 2), rgb("C9C4B4")
    line = [path[0], *(path[0].lerp(path[1], x) for x in (.35, .8)), path[2], path[2].lerp(path[3], .5), path[2].lerp(path[3], .53), *path[3:]]
    wide = [k * x for x in (1.45, 1.2, 1.08, 1.02, .97, .97, .92, .86, .8)]
    tone = [white * x for x in (.5, .8, .95, 1, .95)] + [bark * x for x in (1, 1, .95, .85)] if wash else [bark * x for x in (.6, .78, .9, .97, 1, 1, .97, .92, .8)]
    if near == FINE:
        s.bark(wander(line, k * .12, rough), wide, 14, tone, q, .55)
    elif near:
        s.tube(line, wide, 8, tone, q, .35)
    else:
        s.tube([line[0], line[3], line[5], line[-1]], [wide[0], wide[3], wide[5], wide[-1]], 5, [tone[0], tone[3], tone[5], tone[5]])

    def limb(p, z, bend, r0, r1, n, sides, shade):
        """Tapering limb with bends; detailed ones get relief."""
        n = n + 2 if near == FINE else n if near else 1
        pts = wander(curve(p, z, bend, n), (z - p).length * .045, rough) if near else [p, z]
        rad = [r0 + (r1 - r0) * (i / n) ** .8 for i in range(n + 1)]
        if near == FINE:
            s.bark(pts, rad, sides * 2, bark * shade, q, 0, 5, .05)
        else:
            s.tube(pts, rad, sides if near else 3, bark * shade, q if near else None)
    centre, balls = Vector((lean.x, lean.y, (fork + top) / 2)), []
    turn = r.uniform(0, TAU)
    for i in range(forks):
        a = turn + TAU * i / forks + r.uniform(-.3, .3)
        rise = r.uniform(.45, .75) * (1 - flat)
        elbow = head + flat_dir(a) * spread * r.uniform(.46, .6) + UP * (top - fork) * (.3 + .25 * rise)
        root = head - UP * (.12 + (fork * .2) * (i % 3) / 2)  # forks at different heights
        limb(root, elbow, UP * -.12 + flat_dir(a + 1.5) * r.uniform(-.15, .15), k * .66, k * .36, 2, 5, .87)
        for j in (-1, 1):
            b = a + j * r.uniform(.35, .7)
            low = j == (1 if i % 2 else -1)  # one of each pair hangs lower and further out
            tip = head + flat_dir(b) * spread * (r.uniform(.86, 1.02) if low else r.uniform(.58, .74)) + \
                UP * (top - fork) * ((.34 if low else .62) + r.uniform(-.05, .07) + flat * (.36 if low else .24))
            if near:
                limb(elbow, tip, UP * .1, k * .35, k * .1, 1, 3, .75)
            balls.append((tip, 1))
    for i in range(crown):  # the leading shoots
        a = turn + TAU * i / crown + .5
        tip = head + flat_dir(a) * spread * (.36 if crown > 1 else .1) * r.uniform(.8, 1.2) + UP * (top - fork) * r.uniform(.84, .97)
        limb(head - UP * .2, tip, flat_dir(a) * .12, k * .62, k * .11, 2, 4, .8)
        balls.append((tip, 1.08))
    for tip, big in balls:
        z = big * r.uniform(.72, 1.2)
        tip = tip + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(-.3, .25) * (1 - flat)))
        sz = (size[0] * z * r.uniform(.9, 1.12), size[0] * z * r.uniform(.9, 1.12), size[1] * z)
        cluster(s, q, tip, sz, round(count * z * z * (1.9 if near == FINE else 1)) if near else max(12, count // 6), leaf if near else (leaf[0] * 2.1, leaf[1] * 2.7), cols, centre,
                spread + size[0], near, droop, bloom=bloom, share=share, floor=3.1)
    return s


def neem(seed, near=True):
    cols = tuple(map(rgb, ("24381A", "648A3A", "A0B04C")))
    top = (8.0, 7.3, 8.6)[seed - 1]
    return broadleaf(seed, near, "6B5D50", cols, (2.5, 2.2, 2.8)[seed - 1], top, 2.5, (4, 4, 3)[seed - 1], (1.5, 1.12), (100, 100, 112)[seed - 1], (.5, .2),
                     crown=(2, 2, 3)[seed - 1], wash=seed != 2)


def eucalyptus(seed, near=True):
    """Tall pale-barked tree with a thin, high crown of hanging grey-green leaves."""
    cols = tuple(map(rgb, ("2B3D25", "6F8F53", "9DAE68")))
    return broadleaf(seed + 20, near, "BDB3A2", cols, (4.2, 3.6, 4.8)[seed - 1], (11.5, 10.2, 12.4)[seed - 1], 1.75, 3, (1.15, 1.3), (80, 80, 88)[seed - 1], (.56, .16),
                     trunk=.2, droop=.8, crown=3, wash=True)


def young_tree(seed, near=True):
    """Small tree of the planted median: a slim trunk and a compact round crown above the traffic."""
    cols = tuple(map(rgb, ("223A18", "5C8737", "9AAF48")))
    return broadleaf(seed + 30, near, "7A6C5C", cols, 2.3, (4.7, 5.1)[seed - 1], .85, 3, (.85, .72), 44, (.4, .19), trunk=.085, crown=2, wash=seed == 1)


def verge_shrub(seed, near=True):
    """Bushy dark shrub, about 1.2 m high, for the long rows beside the main avenue."""
    r, s = random.Random(seed * 61 + 7), Shape()
    cols = tuple(map(rgb, ("203817", "517F33", "8FA846")))
    for i in range(4):
        c = Vector((0, 0, .85)) if i == 3 else flat_dir(TAU * i / 3 + r.uniform(-.4, .4)) * r.uniform(.25, .42) + UP * r.uniform(.38, .6)
        cluster(s, r, c, (.52, .5, .48), (90 if near == FINE else 32) if near else 8, (.27, .16) if near else (.5, .36), cols, Vector((0, 0, .5)), 1.0, near, -.2)
    return s


def gulmohar(seed, near=True):
    """Wide flat crown, feathery, with orange-red flowers on top."""
    cols = tuple(map(rgb, ("2C4219", "7A9A40", "AEBB55")))
    return broadleaf(seed + 10, near, "9A8874", cols, (2.3, 2.6, 2.1)[seed - 1], (6.1, 6.6, 5.8)[seed - 1], 3.0, (4, 5, 4)[seed - 1], (1.55, .66), (80, 68, 80)[seed - 1], (.58, .19),
                     trunk=.22, flat=.65, bloom=rgb("C4492A"), share=(.34, .08, .2)[seed - 1], droop=.1)


def champa(seed, near=True):
    """Small ornamental tree: thick bare forks that end in rosettes of long leaves and white flowers."""
    r, s = random.Random(seed * 13 + 5), Shape()
    bark, dark, green, white = rgb("8C8375"), rgb("2E461F"), rgb("6A913F"), rgb("F4EBD0")
    s.tube([(0, 0, 0), (0, 0, .25), (.04, .02, .85)], [.17, .11, .1], 7 if near else 4, bark, r if near else None, .3, 4)
    centre, tips = Vector((0, 0, 1.9)), []
    for i in range(4):
        a = TAU * i / 4 + r.uniform(-.3, .3)
        el = Vector((.04, .02, .8)) + flat_dir(a) * r.uniform(.5, .7) + UP * r.uniform(.5, .8)
        s.tube(curve((.04, .02, .78), el, UP * -.06, 1), [.085, .06], 5 if near else 3, bark * .95)
        for j in (-1, 0, 1):
            tip = el + flat_dir(a + j * .85) * r.uniform(.4, .75) + UP * r.uniform(.45, 1.0)
            if near:
                s.tube([el, tip], [.055, .035], 3, bark * .9)
            tips.append(tip)
    for tip in tips:
        n = 14 if near else 4
        for k in range(n):
            a = TAU * k / n + r.uniform(-.2, .2)
            up = r.uniform(-.25, .75)
            way = (flat_dir(a) + UP * up).normalized()
            side = way.cross(UP).normalized()
            normal = (UP * .7 + (tip - centre).normalized() * .6 + flat_dir(a) * .3).normalized()
            l, w = r.uniform(.42, .6), (.19 if near else .42)
            tone = dark.lerp(green, r.uniform(.45, 1))
            mid = tip + way * l * .6 + UP * .03
            s.tri((tip, mid - side * w / 2, mid + side * w / 2), (normal,) * 3, (dark, tone, tone))
            s.tri((mid + side * w / 2, mid - side * w / 2, tip + way * l - UP * .1), (normal,) * 3, (tone, tone, tone * 1.25))
        for k in range(5 if near else 1):
            p = tip + ball(r) * .13 + UP * .16
            s.leaf(p, flat_dir(r.uniform(0, TAU)), flat_dir(r.uniform(0, TAU)), .16 if near else .3, .16 if near else .3, UP, white * .9, white)
    return s


def ashoka(seed, near=True):
    """Mast tree: a narrow column of long hanging leaves."""
    r, s = random.Random(seed * 31), Shape()
    h, wide = (8.6, 7.6, 9.4)[seed - 1], (.86, .92, .8)[seed - 1]
    dark, green, fresh, bark = rgb("1F351A"), rgb("4C7A35"), rgb("8DA647"), rgb("6D5D4C")
    s.tube([(0, 0, 0), (0, 0, .3), (0, 0, 1.3)], [.18, .12, .1], 6 if near else 4, bark, r if near else None, .35)
    bow = flat_dir(r.uniform(0, TAU)) * .16
    line = lambda t: bow * math.sin(t * 3) + UP * (.75 + (h - .75) * t)  # noqa: E731
    girth = lambda t: wide * (min(1, .5 + t * 4) * (1 - t) ** .55 * (1 + .1 * math.sin(t * 23 + seed)))  # noqa: E731
    n = 6 if near else 5
    ts = (0, .12, .35, .6, .82, .97) if near else (0, .15, .55, .97)
    k = .34 if near else .88
    s.tube([line(t) for t in ts], [max(.04, girth(t) * k * (.5 if t == 0 else 1)) for t in ts], n, [dark.lerp(green, (.1 if near else .35) + .3 * t) for t in ts], r, rough=.25)
    count = (520 if near == FINE else 300) if near else 60
    for i in range(count):
        t = 1 - (1 - (i + .5) / count) ** .72  # more leaves where the tree is wide
        a = 2.39996 * i + r.uniform(-.4, .4)
        d = flat_dir(a)
        p = line(t) + d * girth(t) * (r.uniform(.36, .7) if near and i % 3 == 0 else r.uniform(.64, 1.0)) + UP * .28
        way = (d * r.uniform(.08, .42) - UP + flat_dir(a + 1.57) * r.uniform(-.3, .3)).normalized()
        side = way.cross(d).normalized()
        side = (side + d * r.uniform(-.6, .6)).normalized()
        l = r.uniform(.4, .68) * (1 if near else 1.9) * (.75 if t > .9 else 1)
        c = dark.lerp(green, r.uniform(.25, 1) * (.65 + .35 * t))
        if r.random() < .1:
            c = c.lerp(fresh, .5)
        l = min(l, p.z - .5)
        out = (d * .85 + UP * .35 + ball(r) * .12).normalized()
        if near == FINE:
            out = (out - way * out.dot(way)).normalized()
            s.wavy(p, way, way.cross(out).normalized(), out, l, .085, c * .75, c * 1.3, r.uniform(0, 6))
        else:
            s.leaf(p, way, side, l, .125 if near else .5, out, c * .8, c * 1.35)
    for i in range(5):  # the leading shoot
        s.leaf(line(.95) + flat_dir(1.26 * i) * .05, (UP + flat_dir(1.26 * i) * .25).normalized(), flat_dir(1.26 * i + 1.57), .7, .12, (flat_dir(1.26 * i) + UP * .4).normalized(), green, fresh)
    return s


def frond(s, r, top, a, lift, length, drop, pairs, width, hang, cols, near, stiff=0.0, tatty=0.0):
    """One palm frond: a curved rib with separate leaflets on both sides that hang down more or less."""
    dark, green, rib = cols
    out, side = flat_dir(a), flat_dir(a + math.pi / 2)
    sway = r.uniform(-.25, .25)
    rise, run = math.sin(lift), math.cos(lift)

    def at(t):
        return top + out * length * (run * t * (1 - .12 * t * t)) + UP * length * (rise * t - drop * t * t) + side * sway * t * t
    ts = [0, .3, .62, 1] if near else [0, .5, 1]
    pts = [at(t) for t in ts]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):  # rib: a narrow strip that also closes the middle of the frond
        w0, w1 = (.05, .035, .025, .01)[i] if near else .1, (.035, .025, .01)[i] if near else .06
        nn = (UP + out * .3).normalized()
        c = rib * r.uniform(.85, 1.1)
        i0 = [s.vert(p - side * w0, nn, c), s.vert(p + side * w0, nn, c), s.vert(q + side * w1, nn, c), s.vert(q - side * w1, nn, c)]
        s.idx += [i0[0], i0[2], i0[1], i0[0], i0[3], i0[2]]
    n = pairs if near else max(3, pairs // 3)
    for k in range(n):
        t = .17 + .83 * (k + .5) / n
        p, step = at(t), at(min(1, t + .03)) - at(t - .03)
        step.normalize()
        l = width * (math.sin(min(1, t * 1.25 + .12) * math.pi * .62) if t < .6 else 1.02 - .62 * (t - .6) / .4)
        for sg in (1, -1):
            if r.random() < tatty:
                continue
            h = hang * r.uniform(.7, 1.3)
            way = (side * sg + step * r.uniform(.55, .85) - UP * h + UP * stiff).normalized()
            nn = (UP * .8 + side * sg * .35 + out * .35).normalized()
            c = dark.lerp(green, r.uniform(.45, 1))
            (s.leaf6 if near == FINE else s.leaf)(p, way, step, l * r.uniform(.88, 1.1), length * .8 / n * (.62 if near else .95), nn, c * .75, c * 1.2)


def date_palm(seed, near=True):
    """Thick trunk covered with cut frond bases, stiff grey-green fronds and a skirt of dry ones."""
    r, s = random.Random(seed * 17), Shape()
    h = (5.6, 6.6, 4.8)[seed - 1]
    bark, dark, green, dry = rgb("6A5A49"), rgb("374A2A"), rgb("7C9754"), rgb("9F8963")
    tip = flat_dir(r.uniform(0, TAU)) * r.uniform(.1, .35) + UP * h
    n = round(h / .56) * 2
    if near:  # rings in and out, each turned by half a side: the diamond pattern of cut frond bases
        pts = curve((0, 0, 0), tip, Vector((.1, 0, 0)), n)
        s.tube(pts, [.3, .215] + [.228 if i % 2 else .186 for i in range(2, n - 1)] + [.25, .27], 10 if near == FINE else 8,
               [bark * .55] + [bark * (r.uniform(1.0, 1.25) if i % 2 else .55) for i in range(1, n + 1)], r, .1, 3, .2, twist=.5)
    else:
        s.tube([(0, 0, 0), (0, 0, .4), tip], [.34, .25, .3], 5, [bark * .7, bark * .9, bark])
    s.lump(tip + UP * .1, (.25, .25, .42), bark * .8, r, int(near), .1)
    green_cols, count = (dark, green, rgb("96A05C")), 23 if near else 13
    for k in range(count):
        t = k / (count - 1)  # from the young upright fronds to the old hanging ones
        frond(s, r, tip + UP * (.38 - .3 * t), 2.39996 * k + r.uniform(-.2, .2), 1.32 - 1.5 * t + r.uniform(-.08, .08), r.uniform(2.35, 2.75),
              .42 + .16 * t, 13, .56, .1, green_cols, near, stiff=.38)
    dry_cols = (rgb("6E5838"), dry, rgb("8F7650"))
    for k in range(7 if near else 4):
        frond(s, r, tip - UP * r.uniform(.0, .22), TAU * k / (7 if near else 4) + r.uniform(-.25, .25), -.75 + r.uniform(-.25, .15), r.uniform(1.3, 1.75),
              .3, 6, .3, .7, dry_cols, near, tatty=.15)
    return s


def coconut_palm(seed, near=True):
    """Slim curved ringed trunk, long arching fronds with leaflets that hang."""
    r, s = random.Random(seed * 23), Shape()
    h = (8.2, 7.2, 9.0)[seed - 1]
    bark, dark, green, dry = rgb("A19583"), rgb("2F4A1E"), rgb("74973F"), rgb("9E855A")
    tip = flat_dir(r.uniform(0, TAU)) * r.uniform(.35, .8) + UP * h
    pts = curve((0, 0, 0), tip, Vector((tip.x, tip.y, 0)) * -.28, 6 if near else 3)
    if near:
        s.tube([pts[0], pts[0].lerp(pts[1], .35), *pts[1:]], [.33, .2] + [.165 - .005 * k for k in range(6)], 9, [bark * x for x in (.6, .8, 1, .8, 1.05, .85, 1, .82, 1.02, .85, .9)], r, .15, 3)
    else:
        s.tube(pts, [.28, .16, .14, .13], 4, bark * .92)
    s.lump(tip + UP * .1, (.2, .2, .45), rgb("7F8A4A"), r, int(near), .08)
    count = 20 if near else 12
    for k in range(count):
        t = k / (count - 1)
        frond(s, r, tip + UP * (.42 - .25 * t), 2.39996 * k + r.uniform(-.2, .2), 1.25 - 1.35 * t + r.uniform(-.1, .1), r.uniform(2.9, 3.35),
              .56 + .12 * t, 16, .68, .95, (dark, green, rgb("A2A852")), near)
    for k in range(4 if near else 2):
        frond(s, r, tip, TAU * k / 4 + r.uniform(-.4, .4), -1.0, r.uniform(1.7, 2.1), .22, 7, .34, 1.1, (rgb("70572F"), dry, rgb("8F7650")), near, tatty=.2)
    if near:
        for k in range(5):
            s.lump(tip + flat_dir(1.3 * k) * .27 - UP * .14, (.13, .13, .16), rgb("7D9140") if k % 2 else rgb("9C7B3C"), r, 0, .05)
    return s


def bougainvillea(seed, near=True):
    """Loose arching shrub; most outer sprays are coloured bracts."""
    r, s = random.Random(seed * 41), Shape()
    cols = tuple(map(rgb, ("28401B", "5F873A", "97AA4C")))
    bloom = rgb(("C2417A", "CF7A3C", "E4DDD0")[seed - 1])
    centre = Vector((0, 0, .5))
    for i in range(5):
        a = TAU * i / 4 + r.uniform(-.3, .3)
        c = Vector((0, 0, .85)) if i == 4 else flat_dir(a) * r.uniform(.36, .46) + UP * r.uniform(.34, .55)
        z = r.uniform(.4, .5)
        cluster(s, r, c, (z, z, z * .95), (170 if near == FINE else 48) if near else 14, (.21, .135) if near else (.4, .28), cols, centre, 1.0, near, .1, bloom, .34)
    for i in range(6 if near == MID else 0):  # long shoots that stick out
        d = (flat_dir(r.uniform(0, TAU)) + UP * r.uniform(.4, 1.6)).normalized()
        p = centre + d * r.uniform(.5, .65)
        side = d.cross(UP).normalized()
        for k in range(3):
            s.leaf(p + d * .13 * k, (d + side * (.8 if k % 2 else -.8)).normalized(), UP.cross(side).normalized(), .2, .12, (d + UP * .4).normalized(), bloom * .7, bloom)
    return s


def round_shrub(seed, near=True):
    """Plain round garden shrub."""
    r, s = random.Random(seed * 43 + 3), Shape()
    cols = tuple(map(rgb, ("27401B", "64903A", "A6B84E")))
    centre = Vector((0, 0, .4))
    for i in range(3):
        c = flat_dir(TAU * i / 3 + r.uniform(-.3, .3)) * .3 + UP * r.uniform(.28, .42)
        cluster(s, r, c, (.46, .46, .42), (200 if near == FINE else 48) if near else 14, (.2, .115) if near else (.36, .26), cols, centre, .8, near, -.35)
    return s


def hedge(seed, near=True, length=1.6):
    """Piece of clipped hedge along x. The body is dark, the outline is made of leaves; ends overlap the next piece."""
    r, s = random.Random(seed * 47), Shape()
    dark, green, fresh = rgb("263F1A"), rgb("5A8736"), rgb("9DB24A")
    half, deep, h = length / 2, .27, .78
    ring = [(-deep, .0), (-deep * 1.02, h * .8), (-deep * .7, h), (deep * .7, h), (deep * 1.02, h * .8), (deep, .0)]
    ends = [-half, half]
    body = dark.lerp(green, .12 if near else .45)
    nor = [Vector((0, -1, 0)), Vector((0, -.9, .4)), Vector((0, -.4, .9)), Vector((0, .4, .9)), Vector((0, .9, .4)), Vector((0, 1, 0))]
    v = [[s.vert(Vector((x, y, z)), m, body * (.6 + .5 * z / h)) for (y, z), m in zip(ring, nor)] for x in ends]
    for k in range(5):
        s.idx += [v[0][k], v[1][k], v[1][k + 1], v[0][k], v[1][k + 1], v[0][k + 1]]
    for e, sg in ((v[0], -1), (v[1], 1)):
        e = [s.vert(Vector((ends[sg > 0], y, z)), Vector((sg, 0, 0)), body * .8) for y, z in ring]
        for k in range(1, 5):
            s.idx += [e[0], e[k], e[k + 1]] if sg < 0 else [e[0], e[k + 1], e[k]]
    for i in range((130 if near == FINE else 60) if near else 18):
        x, u = r.uniform(-half, half), r.random()
        if u < .36:
            p, d = Vector((x, r.uniform(-deep, deep), h)), UP
        else:
            sg = 1 if u < .68 else -1
            p, d = Vector((x, sg * deep, h * r.uniform(.06, 1))), Vector((0, sg, .15)).normalized()
        way = (d * .5 + ball(r) * .8 + UP * .25).normalized()
        c = dark.lerp(green, r.uniform(.35, 1) * (.6 + .4 * p.z / h))
        if r.random() < .12:
            c = c.lerp(fresh, .6)
        k = r.uniform(.11, .19) * (1 if near else 2)
        n = (d + UP * .3 + ball(r) * .25).normalized()
        if near == FINE:
            s.leaf6(p - way * k * .3, way, way.cross(n).normalized(), k * .8, k * .45, n, c * .8, c * 1.25)
        else:
            s.leaf(p - way * k * .35, way, way.cross(d + ball(r) * .6).normalized(), k, k * .6, n, c * .8, c * 1.3)
    return s


def litter(seed):
    """Dry leaves and a few stones, for the ground round a trunk. About 1 m in radius."""
    r, s = random.Random(seed * 53), Shape()
    tones = [rgb(h) for h in ("9B7A45", "7E5E36", "B39A5A", "6E6A38")]
    for _ in range(30):
        q = flat_dir(r.uniform(0, TAU)) * (.3 + .66 * r.random() ** .8)
        k, w = r.uniform(.07, .13), flat_dir(r.uniform(0, TAU))
        c = r.choice(tones) * r.uniform(.8, 1.15)
        s.leaf(q + UP * r.uniform(.02, .035), (w + UP * r.uniform(0, .25)).normalized(), flat_dir(math.atan2(w.y, w.x) + 1.57), k, k * .55, UP, c, c * 1.15)
    for _ in range(3):
        k = r.uniform(.035, .085)
        s.lump(flat_dir(r.uniform(0, TAU)) * r.uniform(.45, .88) + UP * k * .4, (k * 1.3, k, k * .8), rgb("A59C8C") * r.uniform(.75, 1.1), r, 0, .2)
    return s


NEAR_FAR = {  # species: (function, number of variants)
    "neem": (neem, 3), "date-palm": (date_palm, 3), "coconut-palm": (coconut_palm, 3), "gulmohar": (gulmohar, 3), "ashoka": (ashoka, 3),
    "champa": (champa, 2), "eucalyptus": (eucalyptus, 3), "young-tree": (young_tree, 2), "verge": (verge_shrub, 2), "bougainvillea": (bougainvillea, 3), "round": (round_shrub, 2), "clipped": (hedge, 2)}
