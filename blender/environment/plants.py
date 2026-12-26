"""Shapes that are repeated round the campus. Each function returns a Builder with its origin on the ground."""
import math
import random

from builder import Builder
from mathutils import Vector

COLOURS = {  # sRGB
    "bark": "7A6350", "bark-pale": "A08C73", "neem": "5C8A3A", "gulmohar": "6B9440", "flower": "D8542B", "ashoka": "3F7035",
    "palm": "6E9743", "palm-dry": "A98F55", "bush": "557F38", "bloom": "C2417F", "hedge": "4F7A36",
    "steel": "4C5155", "lamp": "F6EDCF", "wood": "8A5A38", "concrete": "A9A498", "wall": "D8C7A6", "coping": "9A8B74",
    "stone": "D9CFBA", "water": "4F9DB0", "spray": "D8EEF2", "white": "F2F0EA", "pitch": "C9B27E", "red": "B9432F",
}
UNIT = (1, 0)


def limb(b, mat, p, q, r0, r1, n=5):
    p, q = Vector(p), Vector(q)
    t = (q - p).normalized()
    side = t.cross(Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))).normalized()
    up = t.cross(side)
    ring = [math.cos(2 * math.pi * k / n) * side + math.sin(2 * math.pi * k / n) * up for k in range(n)]
    for k in range(n):
        a, c = ring[k], ring[(k + 1) % n]
        b.face(mat, tuple(p + a * r0), tuple(p + c * r0), tuple(q + c * r1), tuple(q + a * r1))


def _ico():
    g = (1 + 5 ** .5) / 2
    v = [Vector(p).normalized() for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g),
                                          (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    mid, out = {}, []

    def m(i, j):
        k = (min(i, j), max(i, j))
        if k not in mid:
            mid[k] = len(v)
            v.append((v[i] + v[j]).normalized())
        return mid[k]
    for a, c, e in f:
        x, y, z = m(a, c), m(c, e), m(e, a)
        out += [(a, x, z), (c, y, x), (e, z, y), (x, y, z)]
    return v, out


ICO = _ico()


def blob(b, mat, c, r, rng, rough=.16, top=None):
    """Lumpy ball of leaves. top is another material for faces that look up."""
    v = [Vector((c[0] + p.x * r[0] * k, c[1] + p.y * r[1] * k, c[2] + p.z * r[2] * k)) for p in ICO[0] for k in [1 + rng.uniform(-rough, rough)]]
    for i, j, k in ICO[1]:
        up = (ICO[0][i] + ICO[0][j] + ICO[0][k]).z
        b.face(top if top and up > .9 and rng.random() < .75 else mat, tuple(v[i]), tuple(v[j]), tuple(v[k]))


def neem(seed):
    b, r = Builder(f"neem-{seed}"), random.Random(seed)
    limb(b, "bark", (0, 0, 0), (.08, .04, 2.6), .24, .17, 6)
    tips = []
    for k in range(3):
        a = 2.1 * k + r.uniform(0, .6)
        tips.append((1.35 * math.cos(a), 1.35 * math.sin(a), 4.3 + r.uniform(-.2, .5)))
        limb(b, "bark", (.08, .04, 2.5), tips[-1], .13, .06, 4)
    for x, y, z in tips:
        blob(b, "neem", (x, y, z + .5), (1.9 + r.uniform(-.2, .25), 1.9, 1.45), r)
    blob(b, "neem", (0, 0, 6.0), (1.9, 1.8, 1.35), r)
    return b


def gulmohar():
    b, r = Builder("gulmohar"), random.Random(8)
    limb(b, "bark-pale", (0, 0, 0), (.15, 0, 2.2), .22, .16, 6)
    for k in range(3):
        a = 2.1 * k + .4
        limb(b, "bark-pale", (.15, 0, 2.1), (1.7 * math.cos(a), 1.7 * math.sin(a), 4.1), .12, .05, 4)
        blob(b, "gulmohar", (2.0 * math.cos(a), 2.0 * math.sin(a), 4.5), (2.1, 2.1, .85), r, .15, "flower")
    blob(b, "gulmohar", (.1, 0, 5.0), (2.0, 2.0, .8), r, .15, "flower")
    return b


def ashoka():
    """Tall, narrow mast tree, common along paths in Karachi."""
    b, r, n = Builder("ashoka"), random.Random(3), 7
    limb(b, "bark", (0, 0, 0), (0, 0, 1.0), .12, .1, 5)
    prof = [(.15, .8), (.72, 1.3), (.66, 2.5), (.78, 2.7), (.6, 4.0), (.7, 4.2), (.45, 5.6), (.5, 5.8), (0, 7.6)]
    rings = [[(q * r.uniform(.88, 1.1) * math.cos(2 * math.pi * (k + i * .5) / n), q * math.sin(2 * math.pi * (k + i * .5) / n), z) for k in range(n)]
             for i, (q, z) in enumerate(prof)]
    for i, (p, q) in enumerate(zip(rings, rings[1:])):
        for k in range(n):
            j = (k + 1) % n
            b.face("ashoka", p[k], p[j], q[k])
            if prof[i + 1][0]:
                b.face("ashoka", p[j], q[j], q[k])
    return b


def palm():
    b, r = Builder("palm"), random.Random(5)
    pts = [(0, 0, 0), (.06, .02, 2.2), (.2, .05, 4.4), (.42, .08, 6.5)]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        limb(b, "bark-pale", p, q, (.2, .15, .13)[k], (.15, .13, .15)[k], 6)
    top = Vector(pts[-1])
    for k in range(13):
        dry, a = k >= 11, 2 * math.pi * k / 11 + r.uniform(-.12, .12)
        out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        lift = -.5 if dry else (.95 if k % 2 else .35)
        length, drop = (1.7, 1.3) if dry else (2.7, 1.9)
        spine = [top + out * length * t + Vector((0, 0, lift * t * 1.5 - drop * t * t)) for t in (0, .35, .7, 1)]
        for (p, q), (w0, w1) in zip(zip(spine, spine[1:]), ((.1, .42), (.42, .34), (.34, 0))):
            for s in (1, -1):
                sag = Vector((0, 0, -.45))
                e = [p, p + side * s * w0 + sag * w0, q + side * s * w1 + sag * w1, q]
                b.face("palm-dry" if dry else "palm", *(tuple(x) for x in (e if s < 0 else e[::-1]) if True))
    return b


def bush():
    b, r = Builder("bush"), random.Random(6)
    blob(b, "bush", (0, 0, .5), (.75, .7, .62), r, .2, "bloom")
    return b


def hedge():
    """One metre of clipped hedge along x; copies are stretched to length."""
    b = Builder("hedge")
    b.free_box("hedge", (0, 0), UNIT, .5, .32, 0, .72, "tb")
    p = [(-.5, -.32, .72), (.5, -.32, .72), (.5, -.22, .84), (-.5, -.22, .84), (.5, .22, .84), (-.5, .22, .84), (.5, .32, .72), (-.5, .32, .72)]
    for f in ((0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7), (1, 6, 4, 2), (7, 0, 3, 5)):
        b.face("hedge", *(p[i] for i in f))
    return b


def lamp():
    """Street lamp; the arm reaches towards +y."""
    b = Builder("lamp")
    b.free_box("concrete", (0, 0), UNIT, .2, .2, 0, .3)
    limb(b, "steel", (0, 0, .3), (0, 0, 5.6), .075, .05, 6)
    limb(b, "steel", (0, 0, 5.55), (0, 1.15, 6.0), .04, .035, 5)
    b.free_box("steel", (0, 1.4), UNIT, .13, .36, 5.96, 6.08, "")
    b.free_box("lamp", (0, 1.42), UNIT, .1, .3, 5.93, 5.96, "t")
    return b


def bench():
    """Bench 1.7 m long; people sit facing +y."""
    b = Builder("bench")
    for x in (-.65, .65):
        b.free_box("concrete", (x, 0), UNIT, .06, .22, 0, .42)
        b.free_box("concrete", (x, -.25), UNIT, .05, .04, .3, .88)
    for y in (-.14, .02, .18):
        b.free_box("wood", (0, y), UNIT, .85, .065, .42, .47, "")
    for z in (.58, .75):
        b.free_box("wood", (0, -.2), UNIT, .85, .02, z, z + .12, "")
    return b


def fountain():
    """Eight-sided tiered fountain with a rim wide enough to sit on."""
    b = Builder("fountain")

    def tier(mat, prof, n=8):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(n):
                a, c = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                p = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(c), r0 * math.sin(c), z0),
                     (r1 * math.cos(c), r1 * math.sin(c), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
                b.face(mat, *(p if r0 > 1e-6 and r1 > 1e-6 else p[:3] if r1 <= 1e-6 else (p[0], p[2], p[3])))
    tier("stone", [(5.0, 0), (5.0, .1), (4.1, .1)])
    tier("concrete", [(4.1, .1), (4.1, .5)])
    tier("stone", [(4.2, .5), (4.2, .62), (3.55, .62), (3.55, .3)])
    tier("water", [(3.55, .46), (0, .46)])
    tier("stone", [(.75, .3), (.45, .7), (.4, 1.35), (1.55, 1.7), (1.6, 1.85), (1.42, 1.85), (1.35, 1.75)], 12)
    tier("water", [(1.42, 1.78), (0, 1.78)], 12)
    tier("stone", [(.3, 1.75), (.2, 2.3), (.75, 2.55), (.78, 2.65), (.65, 2.65)], 10)
    tier("water", [(.66, 2.62), (0, 2.62)], 10)
    tier("spray", [(.05, 2.6), (.1, 3.3), (0, 3.6)], 6)
    for k in range(12):  # thin arcs of water falling from the upper bowl
        a = 2 * math.pi * k / 12
        p = [Vector((math.cos(a) * q, math.sin(a) * q, z)) for q, z in ((1.55, 1.84), (1.95, 1.75), (2.25, 1.2), (2.4, .47))]
        for u, v in zip(p, p[1:]):
            limb(b, "spray", u, v, .03, .035, 3)
    return b


def goal():
    """Football goal 7.32 m wide, opening towards +y."""
    b = Builder("goal")
    for x in (-3.72, 3.72):
        limb(b, "white", (x, 0, 0), (x, 0, 2.5), .06, .06, 6)
        limb(b, "white", (x, 0, 2.46), (x, -1.0, 2.3), .035, .035, 4)
        limb(b, "white", (x, -1.0, 2.3), (x, -2.0, 0), .035, .035, 4)
    limb(b, "white", (-3.78, 0, 2.5), (3.78, 0, 2.5), .06, .06, 6)
    limb(b, "white", (-3.72, -2.0, .04), (3.72, -2.0, .04), .035, .035, 4)
    limb(b, "white", (-3.72, -1.0, 2.3), (3.72, -1.0, 2.3), .03, .03, 4)
    for k in range(1, 12):  # net
        x = -3.72 + 7.44 * k / 12
        limb(b, "white", (x, -1.0, 2.3), (x, -2.0, 0), .008, .008, 3)
    for k in range(1, 5):
        t = k / 5
        limb(b, "white", (-3.72, -1 - t, 2.3 - 2.3 * t), (3.72, -1 - t, 2.3 - 2.3 * t), .008, .008, 3)
    return b


def cricket_pitch():
    """Pitch 20.12 m between the stumps, along y, with creases and stumps."""
    b = Builder("cricket-pitch")
    b.free_box("pitch", (0, 0), UNIT, 1.52, 11.3, 0, .03)
    for s in (-1, 1):
        for y, half in ((10.06, 1.32), (8.84, 1.5)):
            b.free_box("white", (0, s * y), UNIT, half, .03, .03, .036)
        for x in (-1.32, 1.32):
            b.free_box("white", (x, s * 9.9), UNIT, .03, 1.1, .03, .036)
        for x in (-.1, 0, .1):
            limb(b, "wood", (x, s * 10.06, .03), (x, s * 10.06, .74), .02, .02, 5)
        b.free_box("wood", (0, s * 10.06), UNIT, .12, .015, .74, .765, "")
    return b
