"""Trees, shrubs and hedges. Each function returns a Shape with its origin on the ground.

Crowns are made of leaf cards: quads that each show a twig full of real leaf outlines (see cards.py). near=True gives the
detailed plant, near=False a light one with the same trunk line and crown outline, so that one can replace the other
without a visible jump. seed picks the variant. Trunks and branches lie on the solid tile of the same material.
Normals point away from the crown centre, so a crown is lit like one soft volume and not like loose cards.
"""
import math
import random

from mathutils import Vector

import glb
from cards import TILE

UP = Vector((0, 0, 1))
TAU = 2 * math.pi
SOLID = (.5, .5, TILE["solid"], 0)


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
        self.pos, self.nor, self.col, self.idx, self.uv = [], [], [], [], []

    def vert(self, p, n, c, uv=SOLID):
        self.uv.append(uv)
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
        self.uv += [SOLID] * len(pos)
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

    def card(self, tile, root, way, across, size, normal, c0, c1, rng, floor=None):
        """Leaf card: root is the stalk end, way the direction of the twig, size (width, length). normal(point) gives the
        soft normal of a corner; the colour runs from c0 at the stalk to c1 at the tip."""
        w, l = across * (size[0] / 2), way * size[1]
        p = [root - w, root + w, root + l + w, root + l - w]
        if floor is not None:
            up = UP * max(0, floor - min(q.z for q in p))
            p = [q + up for q in p]
        flip, seed = rng.random() < .5, round(rng.random(), 3)
        uv = [(1, 0), (0, 0), (0, 1), (1, 1)] if flip else [(0, 0), (1, 0), (1, 1), (0, 1)]
        i = [self.vert(q, normal(q), c, (*u, TILE[tile], seed)) for q, u, c in zip(p, uv, (c0, c0, c1, c1))]
        if across.cross(way).dot(normal(p[0].lerp(p[2], .5))) < 0:
            i = i[::-1]
        self.idx += [i[0], i[1], i[2], i[0], i[2], i[3]]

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
        return (self.pos, self.nor, self.col, self.idx) + ((self.uv,) if any(u[2] != TILE["solid"] for u in self.uv) else ())


def curve(a, b, bend, n):
    """n + 1 points from a to b, bowed by the vector bend in the middle."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, k / n) + bend * (4 * (k / n) * (1 - k / n)) for k in range(n + 1)]


def wander(pts, amount, r):
    """The same line with small bends; both ends stay."""
    return [pts[0], *(p + ball(r) * amount for p in pts[1:-1]), pts[-1]]


def square(way, rng):
    """Random direction at right angles to way."""
    while True:
        d = way.cross(ball(rng))
        if d.length > .2:
            return d.normalized()


def cluster(s, r, c, size, count, card, cols, centre, reach, tile="oval", droop=.25, bloom=None, share=0, floor=None):
    """Part of a crown: twigs that point out of its middle c in all directions. cols is (inside, outside, fresh);
    share of the outer cards show flowers in the colour bloom."""
    inside, outside, fresh = cols
    c, hue = Vector(c), r.uniform(-.1, .1)
    for i in range(count):
        z = 1 - 2 * (i + .5) / count
        d = (flat_dir(2.39996 * i + r.uniform(-.6, .6)) * math.sqrt(1 - z * z) + UP * z + ball(r) * .25).normalized()
        full = Vector((d.x * size[0], d.y * size[1], d.z * size[2]))
        deep = r.uniform(.5, .82) if i % 3 else r.uniform(.0, .35)  # a third of the twigs fill the middle
        k = r.uniform(.8, 1.2) * (1.15 if deep < .4 else 1)
        way = (d * .75 + ball(r) * .5 + UP * (.2 - droop)).normalized()
        root = c + full * deep - way * card[1] * k * .45

        def normal(q, d=d):
            return ((q - centre).normalized() * .6 + d * .35 + UP * .25).normalized()
        out = ((c + full * deep) - centre).length / reach
        light = max(0, min(1, .2 + .5 * deep + .3 * out + .22 * d.z)) * r.uniform(.82, 1.12)
        tone = inside.lerp(outside, min(1, light))
        if r.random() < .3:
            tone = tone.lerp(fresh, r.uniform(.2, .6) * min(1, light))
        tone = Vector((tone.x * (1 + hue), tone.y, tone.z * (1 - hue)))
        if bloom and deep > .4 and r.random() < share:
            flower = bloom * r.uniform(.75, 1.1)
            s.card("bracts", root + way * card[1] * .25, way, square(way, r), (card[0] * .9 * k, card[1] * .9 * k), normal, flower * .8, flower, r, floor)
        else:
            s.card(tile, root, way, square(way, r), (card[0] * k, card[1] * k), normal, tone * .72, tone * 1.12, r, floor)


def grow(s, pts, radii, sides, colour, rng, flare=0.0):
    """Trunk or limb as one smooth skin. Shallow ridges and streaks run along it without a break, and flare widens the
    first rings into roots."""
    pts, side, rings, n = [Vector(p) for p in pts], None, [], sides
    ridge = [rng.uniform(-.09, .09) for _ in range(n)]
    streak = [rng.uniform(.8, 1.16) for _ in range(n)]
    for i, (p, r) in enumerate(zip(pts, radii)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = side or (Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0)))
        side = (side - t * side.dot(t)).normalized()
        up, wide, ring = t.cross(side), flare * max(0, 1 - i / 3) ** 2, []
        for k in range(n):
            a = TAU * k / n + .05 * i
            d = side * math.cos(a) + up * math.sin(a)
            q = r * (1 + ridge[k] * (1 + wide * 2) + wide * (.6 + .4 * math.cos(3 * a + 1)))
            ring.append(s.vert(p + d * q, d, (colour[i] if isinstance(colour, list) else colour) * streak[k] * rng.uniform(.95, 1.05)))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            s.idx += [p[k], p[j], q[j], p[k], q[j], q[k]]


def bow(a, way, b, n):
    """Curve from a, which it leaves in the direction way, to b: a limb that grows out of its parent without a corner."""
    a, b = Vector(a), Vector(b)
    l = (b - a).length
    p, q = a + way.normalized() * l * .42, b - (b - a).normalized().lerp(UP, .35).normalized() * l * .3
    return [a * (1 - t) ** 3 + p * (3 * t * (1 - t) ** 2) + q * (3 * t * t * (1 - t)) + b * t ** 3 for t in (k / n for k in range(n + 1))]


def shade_tree(seed, near, bark, cols, high, low, wide, stems, trunk, clumps, count, card, tile="compound", fork=1.7, droop=.25, plump=1.0, solid=.56, bloom=None, share=0, waist=.36):
    """Tree with one dense, uneven crown. Overlapping masses of twigs lie on a dome from the height low to high and up to wide
    from the trunk; dark cores inside keep the sky out. Every limb leaves the stem in the direction of the stem and thins out
    towards the mass that it carries. stems > 1: several stems from one foot."""
    r, q, w, s = random.Random(seed * 101), random.Random(seed * 7 + 1), random.Random(seed * 5 + 2), Shape()
    bark, inside = rgb(bark), cols[0]
    middle = flat_dir(r.uniform(0, TAU)) * r.uniform(.15, .45) + UP * (low + (high - low) * waist)
    turn, sway = r.uniform(0, TAU), (r.uniform(0, TAU), r.uniform(0, TAU))
    masses = []
    for i in range(clumps):
        z = 1 - 1.5 * (i + .5) / clumps
        a = turn + 2.39996 * i + r.uniform(-.35, .35)
        size = wide * r.uniform(.36, .5) * plump
        far = (.96 + .17 * math.sin(2 * a + sway[0]) + .1 * math.sin(3 * a + sway[1])) * r.uniform(.84, 1.06)
        flat = math.sqrt(1 - z * z)
        up = (high - middle.z - size * .62) if z > 0 else (middle.z - low - size * .4)
        c = middle + flat_dir(a) * (wide - size * .8) * far * flat + UP * up * z * r.uniform(.8, 1.04)
        masses.append((c, size, (flat_dir(a) * flat + UP * z).normalized()))
    tips = sorted(range(clumps), key=lambda i: -masses[i][0].z)
    foot = [Vector((0, 0, -.05))] if stems == 1 else [flat_dir(turn + TAU * k / stems) * trunk * .55 - UP * .05 for k in range(stems)]
    thick = trunk if stems == 1 else trunk * .62
    parents = []
    for k, p in enumerate(foot):
        out = flat_dir(turn + TAU * k / stems + r.uniform(-.3, .3))
        goal = masses[tips[k]][0] if stems > 1 else middle + UP * (high - low) * .22
        lean = (UP + out * (r.uniform(.05, .12) if stems == 1 else r.uniform(.2, .36))).normalized()
        n = 7 if near else 3
        path = bow(p, lean, goal, n)
        if near:
            path = wander(path, thick * .16, w)
        t = [i / n for i in range(n + 1)]
        path.insert(1, path[0].lerp(path[1], .3))
        t.insert(1, .3 / n)
        grow(s, path, [thick * (1.12 - .82 * x ** .8) for x in t], (10 if stems == 1 else 7) if near else 4, [bark * (.72 + .3 * min(1, x * 5)) for x in t], w, .55)
        parents.append(path)
    carried = [i for i in tips if stems == 1 or i not in tips[:stems]]
    for m, i in enumerate(carried):
        c, size, d = masses[i]
        path = min(parents, key=lambda path: (Vector((path[-1].x, path[-1].y, 0)) - Vector((c.x, c.y, 0))).length)
        l, share_ = len(path) - 1, r.uniform(.5, .66)
        at = max(1.0, min(l - 1.0, l * (fork / high + .3 * (c.z - low) / (high - low) + .06 * (m % 3))))
        k = int(at)
        root, way = path[k].lerp(path[k + 1], at - k), (path[k + 1] - path[k]).normalized()
        thin = thick * (1.12 - .82 * (at / l) ** .8) * share_
        if m % 2 if not near else masses[i][2].z > .25:  # the top hides its own limbs
            continue
        line = bow(root - way * thin, way + (c - root).normalized() * .45, c, 3 if near else 2)
        if near:
            line = wander(line, thin * .3, w)
        grow(s, line, [thin * (1 - .78 * j / (len(line) - 1)) for j in range(len(line))], 5 if near else 3, bark * .84, w)
    reach = max(wide, high - middle.z)
    for c, size, d in masses:
        s.lump(c - d * size * .22 + UP * size * .1, (size * solid, size * solid, size * solid * .74), inside * 1.15, q, 0, .16, .75)
    s.lump(middle + UP * (high - low) * .1, (wide * .6, wide * .6, (high - low) * .34), inside, q, 0, .12, .75)
    for c, size, d in masses:
        twigs(s, q, c, (size, size, size * .82), count if near else max(7, count // 3), card if near else (card[0] * 1.45, card[1] * 1.4), cols, middle, reach, d, tile, droop, bloom, share, low - .15, wide * 1.13)
    return s


def twigs(s, r, c, size, count, card, cols, centre, reach, out, tile, droop, bloom, share, floor, limit):
    """The leaves of one mass of a crown: twigs all over the side that faces out, bright on top and dark below and within."""
    inside, outside, fresh = cols
    hue, mood = r.uniform(-.05, .05), r.uniform(.94, 1.05)
    for i in range(count):
        z = 1 - 1.86 * (i + .5) / count
        d = (flat_dir(2.39996 * i + r.uniform(-.5, .5)) * math.sqrt(max(0, 1 - z * z)) + UP * z + ball(r) * .22).normalized()
        if d.dot(out) < -.35:  # hidden in the crown: bring it to the outer side
            d = (d - out * 1.7 * d.dot(out)).normalized()
        full = Vector((d.x * size[0], d.y * size[1], d.z * size[2]))
        deep, k = r.uniform(.62, 1.02), r.uniform(.78, 1.2)
        way = (d * .7 + ball(r) * .5 + UP * (.15 - droop)).normalized()
        root = c + full * deep - way * card[1] * k * .55
        for p in (root + way * card[1] * k, root):  # nothing reaches further out than the crown that build.py makes room for
            over = math.hypot(p.x, p.y) + card[0] * k * .5 - limit
            if over > 0:
                root = root - Vector((p.x, p.y, 0)).normalized() * over

        def normal(q, d=d):
            return ((q - centre).normalized() * .55 + d * .45 + UP * .2).normalized()
        high = ((c + full).z - centre.z) / reach
        light = max(.04, min(1, .34 + .34 * d.z + .3 * high + .35 * (deep - .7))) * r.uniform(.93, 1.07) * mood
        tone = inside.lerp(outside, min(1, light))
        if r.random() < .4 and d.z > -.15:
            tone = tone.lerp(fresh, r.uniform(.08, .32) * min(1, light))
        tone = Vector((tone.x * (1 + hue), tone.y, tone.z * (1 - hue)))
        if bloom and d.z > .1 and r.random() < share:
            flower = bloom * r.uniform(.75, 1.1)
            s.card("bracts", root + way * card[1] * .25, way, square(way, r), (card[0] * .85 * k, card[1] * .85 * k), normal, flower * .8, flower, r, floor)
        else:
            s.card(tile, root, way, square(way, r), (card[0] * k, card[1] * k), normal, tone * .86, tone * 1.06, r, floor)


def neem(seed, near=True):
    """The big shade tree of the campus: a wide, dark, closed dome on a short leaning trunk or on several stems."""
    cols = tuple(map(rgb, ("1B2E14", "4C7A2F", "8FAE45")))
    i = seed - 1
    return shade_tree(seed, near, "5E5A53", cols, (8.8, 8.3, 9.7)[i], (3.1, 3.0, 3.3)[i], (4.5, 4.7, 4.3)[i], (1, 3, 1)[i], (.27, .32, .29)[i], (15, 15, 15)[i], 26, (1.58, 1.6), fork=(1.9, 1.3, 2.4)[i])


def yard_tree(seed, near=True):
    """Yellow-green tree of the yards: several thin stems under a round crown."""
    cols = tuple(map(rgb, ("263A16", "6F9A38", "B4C552")))
    i = seed - 1
    return shade_tree(seed + 40, near, "736E67", cols, (6.8, 6.3)[i], (2.95, 2.95)[i], (3.1, 3.3)[i], (3, 4)[i], (.24, .26)[i], 11, 24, (1.2, 1.24), "compound", fork=1.2, droop=.1)


def mango(seed, near=True):
    """Round, very dense, dark tree with long hanging leaves."""
    cols = tuple(map(rgb, ("182A14", "42702E", "86A244")))
    return shade_tree(seed + 60, near, "55504A", cols, 7.4, 3.0, 3.5, 1, .24, 13, 28, (1.2, 1.44), "hanging", fork=1.4, droop=.5, plump=1.06, solid=.66)


def eucalyptus(seed, near=True):
    """Tall pale-barked tree; its dark hanging leaves close into a high, uneven crown."""
    cols = tuple(map(rgb, ("24361E", "5B8142", "93A95A")))
    i = seed - 1
    return shade_tree(seed + 20, near, "BDB3A2", cols, (12.0, 10.8, 13.0)[i], (3.9, 3.5, 4.3)[i], (3.1, 3.4, 3.0)[i], (1, 2, 1)[i], (.18, .22, .2)[i], 14, 24, (1.36, 1.92), "hanging", fork=(3.2, 2.2, 3.8)[i], droop=.9, plump=1.05)


def young_tree(seed, near=True):
    """Small tree of the planted median: a slim trunk and a compact round crown above the traffic."""
    cols = tuple(map(rgb, ("223A18", "598935", "A0B64C")))
    return shade_tree(seed + 30, near, "6B655D", cols, (5.2, 5.6)[seed - 1], 2.75, 1.6, 1, .1, 8, 22, (.86, .92), "compound", fork=1.9, plump=1.12)


def verge_shrub(seed, near=True):
    """Bushy dark shrub, about 1.2 m high, for the long rows beside the main avenue."""
    r, s = random.Random(seed * 61 + 7), Shape()
    cols = tuple(map(rgb, ("203817", "517F33", "8FA846")))
    for i in range(4):
        c = Vector((0, 0, .85)) if i == 3 else flat_dir(TAU * i / 3 + r.uniform(-.4, .4)) * r.uniform(.25, .42) + UP * r.uniform(.22, .48)
        cluster(s, r, c, (.52, .5, .48), 20 if near else 5, (.52, .54) if near else (.8, .8), cols, Vector((0, 0, .5)), 1.0, "oval", 0, floor=0)
    return s


def gulmohar(seed, near=True):
    """Wide low umbrella of feathery leaves, with a few late orange-red flowers."""
    cols = tuple(map(rgb, ("2A4018", "6F9738", "B2C052")))
    i = seed - 1
    return shade_tree(seed + 10, near, "7F776C", cols, (6.6, 7.0, 6.2)[i], (3.05, 3.15, 3.0)[i], (4.5, 4.7, 4.3)[i], (1, 1, 2)[i], .26, 13, 27, (1.5, 1.4), "compound", fork=1.7, droop=.1,
                      bloom=rgb("A8452C"), share=(.07, .02, .04)[i], waist=.5)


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
            s.tube([el, tip], [.055, .035], 5 if near else 3, bark * .9)
            tips.append(tip)
    for tip in tips:
        out = (tip - centre).normalized()

        def normal(q, out=out, tip=tip):
            return ((q - tip) * 1.2 + out * .6 + UP * .6).normalized()
        for k in range(3 if near else 1):
            up = (UP + out * .5 + ball(r) * (.25 + .2 * k)).normalized()
            way, l = square(up, r), r.uniform(.95, 1.2) * (1 if near else 1.25)
            tone = dark.lerp(green, .45 + .27 * k)
            s.card("rosette", tip + up * .07 * k - way * l / 2, way, way.cross(up), (l, l), normal, tone, tone * 1.1, r)
        if near or r.random() < .5:
            way = (UP + ball(r) * .5).normalized()
            s.card("bracts", tip + UP * .02, way, square(way, r), (.34, .36), normal, white * .85, white, r)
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
    k = .42 if near else .6
    s.tube([line(t) for t in ts], [max(.04, girth(t) * k * (.5 if t == 0 else 1)) for t in ts], n, [dark.lerp(green, .12 + .15 * t) for t in ts], r, rough=.25)
    count = 180 if near else 42
    for i in range(count):
        t = 1 - (1 - (i + .5) / count) ** .72  # more leaves where the tree is wide
        d = flat_dir(2.39996 * i + r.uniform(-.4, .4))
        big = r.uniform(.85, 1.15) * (1 if near else 1.45) * (1 - .35 * t)
        way = (d * r.uniform(.12, .5) - UP + flat_dir(r.uniform(0, TAU)) * .15).normalized()
        across = (way.cross(d).normalized() + d * r.uniform(-.7, .7)).normalized()
        p = line(t) + d * girth(t) * r.uniform(.42, .8) + UP * .45 * big

        def normal(q, d=d):
            return (d * .9 + UP * .3).normalized()
        c = dark.lerp(green, r.uniform(.3, 1) * (.7 + .3 * t))
        if r.random() < .22:
            c = c.lerp(fresh, .35)
        s.card("hanging", p, way, (across - way * across.dot(way)).normalized(), (.7 * big, 1.0 * big), normal, c * .8, c * 1.2, r, .35)
    for i in range(4):  # the leading shoot
        d = flat_dir(1.6 * i)
        s.card("hanging", line(.93), (UP + d * .22).normalized(), flat_dir(1.6 * i + 1.57), (.4, .8), lambda q, d=d: (d + UP * .4).normalized(), green, fresh, r)
    return s


def frond(s, r, top, a, lift, length, drop, width, hang, cols, near):
    """One palm frond: a curved strip, folded along its rib, that shows separate leaflets. hang is how far the two halves
    drop from the level (negative: they stand up in a V)."""
    dark, green, _ = cols
    out, side = flat_dir(a), flat_dir(a + math.pi / 2)
    sway, rise, run = r.uniform(-.25, .25), math.sin(lift), math.cos(lift)

    def at(t):
        return top + out * length * (run * t * (1 - .12 * t * t)) + UP * length * (rise * t - drop * t * t) + side * sway * t * t
    n, seed = 5 if near else 2, round(r.random(), 3)
    tone = dark.lerp(green, r.uniform(.5, 1))
    for sg in (-1, 1):
        fold = hang + r.uniform(-.12, .12)
        rows = []
        for k in range(n + 1):
            t = k / n
            nn = (UP * .85 + side * sg * .3 + out * .3).normalized()
            c = tone * (.72 + .45 * t)
            rows.append((s.vert(at(t), nn, c * .8, (.5, t, TILE["frond"], seed)),
                         s.vert(at(t) + (side * sg * math.cos(fold) - UP * math.sin(fold)) * width, nn, c * 1.1, (.5 + sg * .5, t, TILE["frond"], seed))))
        for (a0, b0), (a1, b1) in zip(rows, rows[1:]):
            s.idx += [a0, b0, b1, a0, b1, a1] if sg < 0 else [a0, b1, b0, a0, a1, b1]


def date_palm(seed, near=True):
    """Thick trunk covered with cut frond bases, stiff grey-green fronds and a skirt of dry ones."""
    r, s = random.Random(seed * 17), Shape()
    h = (5.6, 6.6, 4.8)[seed - 1]
    bark, dark, green, dry = rgb("6A5A49"), rgb("374A2A"), rgb("7C9754"), rgb("9F8963")
    tip = flat_dir(r.uniform(0, TAU)) * r.uniform(.1, .35) + UP * h
    n = round(h / .38) * 2
    if near:  # worn stubs of old fronds: a quiet diamond pattern on an almost straight trunk
        n //= 2
        s.tube(curve((0, 0, 0), tip, Vector((.1, 0, 0)), n), [.33, .27] + [.232 + .035 * (1 - i / n) ** 2 + r.uniform(-.006, .006) for i in range(2, n - 1)] + [.24, .26], 10,
               [bark * .7] + [bark * r.uniform(.86, 1.12) for i in range(1, n + 1)], r, .12, 3, .16, twist=.5)
    else:
        s.tube([(0, 0, 0), (0, 0, .4), tip], [.34, .27, .26], 5, [bark * .7, bark * .9, bark])
    s.lump(tip + UP * .1, (.25, .25, .42), bark * .8, r, int(near), .1)
    count = 34 if near else 15
    for k in range(count):
        t = k / (count - 1)  # from the young upright fronds to the old hanging ones
        frond(s, r, tip + UP * (.38 - .3 * t), 2.39996 * k + r.uniform(-.2, .2), 1.35 - 1.6 * t + r.uniform(-.08, .08), r.uniform(2.45, 2.95),
              .4 + .18 * t, (.5 if near else .62) * r.uniform(.9, 1.1), -.35, (dark, green.lerp(rgb("9DAA58"), r.uniform(0, .6)), None), near)
    dry_cols = (rgb("6E5838"), dry, None)
    for k in range(9 if near else 4):
        frond(s, r, tip - UP * r.uniform(.0, .25), TAU * k / (9 if near else 4) + r.uniform(-.25, .25), -.8 + r.uniform(-.25, .15), r.uniform(1.2, 1.7),
              .3, .3, .7, dry_cols, near)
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
    count = 26 if near else 13
    for k in range(count):
        t = k / (count - 1)
        frond(s, r, tip + UP * (.42 - .25 * t), 2.39996 * k + r.uniform(-.2, .2), 1.3 - 1.45 * t + r.uniform(-.1, .1), r.uniform(3.1, 3.7),
              .56 + .14 * t, (.68 if near else .8) * r.uniform(.9, 1.1), .35 + .5 * t, (dark, green.lerp(rgb("A2A852"), r.uniform(0, .5)), None), near)
    for k in range(4 if near else 2):
        frond(s, r, tip, TAU * k / 4 + r.uniform(-.4, .4), -1.0, r.uniform(1.8, 2.3), .22, .34, 1.1, (rgb("70572F"), dry, None), near)
    if near:
        for k in range(5):
            s.lump(tip + flat_dir(1.3 * k) * .27 - UP * .14, (.13, .13, .16), rgb("7D9140") if k % 2 else rgb("9C7B3C"), r, 0, .05)
    return s


def fan_palm(seed, near=True):
    """Low palm with a stout trunk and round fan leaves on long stalks."""
    r, s = random.Random(seed * 71), Shape()
    h, bark = (2.6, 3.2)[seed - 1], rgb("75644F")
    tip = flat_dir(r.uniform(0, TAU)) * .08 + UP * h
    n = 9 if near else 2
    s.tube(curve((0, 0, 0), tip, Vector((.03, 0, 0)), n), [.2] + [.15 + .012 * (i % 2) for i in range(n)], 8 if near else 5, [bark * (.7 if i % 2 else 1) for i in range(n + 1)], r)
    dark, green, dry = rgb("2F4A22"), rgb("7C9E48"), rgb("9A8258")
    count = 26 if near else 11
    for k in range(count):
        t = k / (count - 1)
        d = flat_dir(2.39996 * k + r.uniform(-.2, .2))
        lift = 1.25 - 2.0 * t
        out = (d * math.cos(lift) + UP * math.sin(lift)).normalized()
        c = tip + UP * .1 + out * r.uniform(.75, .95)
        tone = dry * r.uniform(.8, 1.1) if t > .88 else dark.lerp(green, r.uniform(.5, 1) * (1 - .3 * t))
        if near:
            s.tube([tip + UP * .05, c], [.018, .012], 3, green * .7)
        across = UP.cross(out).normalized()
        l = r.uniform(1.05, 1.25) * (1 if near else 1.3)
        n_ = lambda q, tip=tip: ((q - tip).normalized() * .6 + UP * .5).normalized()  # noqa: E731
        way = (out * .75 - UP * (.35 + .4 * t)).normalized()
        s.card("rosette", c - way * l * .32, way, across, (l * 1.1, l), n_, tone * .85, tone * 1.15, r)
    return s


def bougainvillea(seed, near=True):
    """Loose arching shrub; most outer sprays are coloured bracts."""
    r, s = random.Random(seed * 41), Shape()
    cols = tuple(map(rgb, ("28401B", "5F873A", "97AA4C")))
    bloom = rgb(("C2417A", "CF7A3C", "E4DDD0")[seed - 1])
    centre = Vector((0, 0, .5))
    for i in range(5):
        a = TAU * i / 4 + r.uniform(-.3, .3)
        c = Vector((0, 0, .85)) if i == 4 else flat_dir(a) * r.uniform(.36, .46) + UP * r.uniform(.2, .44)
        z = r.uniform(.4, .5)
        cluster(s, r, c, (z, z, z * .95), 23 if near else 6, (.44, .48) if near else (.66, .68), cols, centre, 1.0, "oval", .05, bloom, .5, 0)
    for i in range(7 if near else 0):  # long shoots that stick out
        d = (flat_dir(r.uniform(0, TAU)) + UP * r.uniform(.4, 1.6)).normalized()
        s.card("bracts", centre + d * .45, d, square(d, r), (.42, .75), lambda q, d=d: d, bloom * .8, bloom, r)
    return s


def round_shrub(seed, near=True):
    """Plain round garden shrub."""
    r, s = random.Random(seed * 43 + 3), Shape()
    cols = tuple(map(rgb, ("27401B", "64903A", "A6B84E")))
    centre = Vector((0, 0, .4))
    for i in range(3):
        c = flat_dir(TAU * i / 3 + r.uniform(-.3, .3)) * .3 + UP * r.uniform(.12, .26)
        cluster(s, r, c, (.46, .46, .42), 34 if near else 6, (.34, .36) if near else (.6, .6), cols, centre, .8, "oval", 0, floor=0)
    return s


def hedge(seed, near=True, length=1.6):
    """Piece of clipped hedge along x. The body is dark, the outline is made of leaves; ends overlap the next piece."""
    r, s = random.Random(seed * 47), Shape()
    dark, green, fresh = rgb("263F1A"), rgb("5A8736"), rgb("9DB24A")
    half, deep, h = length / 2, .27, .78
    ring = [(-deep, .0), (-deep * 1.02, h * .8), (-deep * .7, h), (deep * .7, h), (deep * 1.02, h * .8), (deep, .0)]
    ends = [-half, half]
    body = dark.lerp(green, .42)
    nor = [Vector((0, -1, 0)), Vector((0, -.9, .4)), Vector((0, -.4, .9)), Vector((0, .4, .9)), Vector((0, .9, .4)), Vector((0, 1, 0))]
    v = [[s.vert(Vector((x, y, z)), m, body * (.6 + .5 * z / h)) for (y, z), m in zip(ring, nor)] for x in ends]
    for k in range(5):
        s.idx += [v[0][k], v[1][k], v[1][k + 1], v[0][k], v[1][k + 1], v[0][k + 1]]
    for e, sg in ((v[0], -1), (v[1], 1)):
        e = [s.vert(Vector((ends[sg > 0], y, z)), Vector((sg, 0, 0)), body * .8) for y, z in ring]
        for k in range(1, 5):
            s.idx += [e[0], e[k], e[k + 1]] if sg < 0 else [e[0], e[k + 1], e[k]]
    count = 66 if near else 16
    for i in range(count):
        x, u = half * (2 * (i * .7549 % 1) - 1), (i + .5) / count  # spread evenly
        if near and i < 6:  # the ends, which show where a hedge stops
            sg = 1 if i % 2 else -1
            p, d = Vector((sg * half, r.uniform(-.7, .7) * deep, h * (.25 + .27 * (i // 2)))), Vector((sg, 0, .1)).normalized()
        elif u < .4:
            p, d = Vector((x, r.uniform(-deep, deep) * .9, h)), UP
        else:
            sg = 1 if u < .7 else -1
            p, d = Vector((x, sg * deep, h * (.12 + .86 * (i * .5698 % 1)))), Vector((0, sg, .1)).normalized()
        k = r.uniform(.36, .46) * (1 if near else 1.4)
        way = (square(d, r) + d * r.uniform(.05, .45)).normalized()  # nearly flat on the clipped face
        across = way.cross(d + ball(r) * .35).normalized()
        c = dark.lerp(green, r.uniform(.6, .85) * (.7 + .3 * p.z / h))
        if r.random() < .3:
            c = c.lerp(fresh, .15)
        s.card("oval", p + d * .02 - way * k * .5, way, across, (k, k), lambda q, d=d: (d + UP * .35).normalized(), c * .92, c * 1.1, r, .0)
    return s


def flower_bed(seed, near=True):
    """Low bed of flowers, 1.5 m long and .8 m wide, on dark watered soil."""
    r, s = random.Random(seed * 59), Shape()
    leaf = tuple(map(rgb, ("27401B", "5C8A35", "9DB24A")))
    tones = [rgb(h) for h in (("D98A22", "E3B02E", "C9621F"), ("B93A55", "D9849B", "E6DDD2"), ("E4DED2", "8C5BA3", "C95C8E"))[seed - 1]]
    s.lump((0, 0, -.02), (.76, .42, .09), rgb("4A3826"), r, 1, .12, .6)
    for i in range(38 if near else 10):
        q, a = math.sqrt((i + .5) / (38 if near else 10)), 2.39996 * i
        p = Vector((math.cos(a) * q * .66, math.sin(a) * q * .34, .02))
        way = (UP + flat_dir(a) * .35 * q + ball(r) * .3).normalized()
        k = r.uniform(.3, .42) * (1 if near else 1.6)
        c = leaf[0].lerp(leaf[1], r.uniform(.5, 1))
        up = lambda n, a=a: (UP + flat_dir(a) * .4).normalized()  # noqa: E731
        s.card("oval", p, way, square(way, r), (k, k), up, c * .8, c * 1.2, r)
        if i % 5 < 3 or not near:
            c = tones[i % 3] * r.uniform(.85, 1.1)
            s.card("bracts", p + UP * .1, way, square(way, r), (k * .95, k * .9), up, c * .8, c, r)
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
    "champa": (champa, 2), "eucalyptus": (eucalyptus, 3), "young-tree": (young_tree, 2), "yard-tree": (yard_tree, 2), "mango": (mango, 1), "verge": (verge_shrub, 2), "bougainvillea": (bougainvillea, 3), "round": (round_shrub, 2), "clipped": (hedge, 2), "flower-bed": (flower_bed, 3), "fan-palm": (fan_palm, 2),
    "bougainvillea-pink": (lambda seed, near=True: bougainvillea(1, near), 1), "bougainvillea-white": (lambda seed, near=True: bougainvillea(3, near), 1)}
