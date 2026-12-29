"""Everyday things: bins, poles, bumps, covers, signs, pots, vehicles, coolers, AC units and litter.

Each function returns a Shape with its origin on the ground and its front towards +y. No brands, plates or words.
TYPES lists what placement.json may use: type -> (function, node name, half width, half depth, room to keep free round it).
Node names that start with "flat-" are things people and cars pass over; check.py lets them lie on roads.
"""
import math
import random

from mathutils import Vector

import foliage
import plants
from builder import Builder
from foliage import Shape, TAU, UP, ball, flat_dir, rgb

UNIT = (1, 0)
STEEL, RUST, CONCRETE, RUBBER = rgb("7D8285"), rgb("6E4630"), rgb("A29D92"), rgb("1E1F20")
P = {k: rgb(v) for k, v in {
    "concrete": "A29D92", "steel": "7D8285", "dark": "2A2C2E", "yellow": "B9963A", "tar": "3A3A3B", "iron": "4B4744", "iron2": "5A544F", "hole": "141414",
    "blue": "3F5F78", "green": "3F5A45", "pale": "C9C4B6", "body": "EDEDEA", "glass": "0E1316", "light": "D9DCDA", "red": "8E2B24", "seat": "232325",
    "tin": "A9ADAE", "white": "D8D6CD", "rust": "6E4630", "amber": "B9832C", "amber0": "8A6129", "amber1": "A87628", "lid": "34503B", "brown": "7A5A3A"}.items()}


def disc(s, c, r, colour, n=10, up=UP, r1=None):
    """Flat round face; up is where it looks."""
    up = Vector(up).normalized()
    side = up.cross(Vector((1, 0, 0)) if abs(up.x) < .9 else Vector((0, 1, 0))).normalized()
    other, c = up.cross(side), Vector(c)
    ring = [s.vert(c + (side * math.cos(TAU * k / n) + other * math.sin(TAU * k / n)) * r, up, colour) for k in range(n)]
    for k in range(1, n - 1):
        s.idx += [ring[0], ring[k], ring[k + 1]]


def drum():
    """Old oil drum used as a bin: faded paint, rust at the rims."""
    s, r = Shape(), random.Random(3)
    blue = rgb("4A6675")
    z = [0, .05, .28, .3, .32, .56, .58, .6, .84, .87]
    col = [RUST * .7, RUST, blue * .85, RUST * 1.1, blue * .9, blue, RUST * 1.1, blue, blue * 1.05, RUST]
    s.tube([(0, 0, h) for h in z], [.285, .285, .28, .297, .28, .28, .297, .28, .28, .292], 12, col, r, rough=.16)
    s.tube([(0, 0, .87), (0, 0, .62)], [.275, .27], 12, [RUST * .6, P["hole"]])
    for i in range(len(s.idx) - 72, len(s.idx), 3):  # the inside looks inwards
        s.idx[i], s.idx[i + 1] = s.idx[i + 1], s.idx[i]
    disc(s, (0, 0, .66), .272, P["hole"], 12)
    for _ in range(7):
        w = flat_dir(r.uniform(0, TAU))
        s.leaf(w * r.uniform(0, .15) + UP * .67, (w + UP * r.uniform(.2, .8)).normalized(), flat_dir(r.uniform(0, TAU)), .16, .12, UP, *(rgb(r.choice(("B9B4A4", "8A7A5A", "9AA5A8"))),) * 2)
    return s


def square_bin():
    """Tall square metal bin, scuffed yellow-orange, with slots under a pointed top."""
    b = Builder("bin")
    b.free_box("amber0", (0, 0), UNIT, .21, .21, .05, .22)
    b.free_box("amber", (0, 0), UNIT, .21, .21, .22, .92)
    b.free_box("amber1", (0, 0), UNIT, .225, .225, .92, 1.0, "")
    for x in (-.17, .17):
        for y in (-.17, .17):
            b.free_box("rust", (x, y), UNIT, .025, .025, 0, .05)
    for k in range(4):
        a = math.pi / 2 * k
        b.free_box("hole", (.2135 * math.sin(a), .2135 * math.cos(a)), (math.cos(a), -math.sin(a)), .14, .003, .74, .86, "")
        q = [(-.24, .24, 1.0), (.24, .24, 1.0), (0, 0, 1.2)]
        b.face("amber", *[(x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a), z) for x, y, z in q[::-1]])
    return Shape().flat(b, P)


def wheelie():
    """Plastic bin on two wheels, dusty green."""
    b, s = Builder("wheelie"), Shape()

    def slab(mat, z0, z1, a, c):
        q = [[(x * w, y * d, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for (w, d), z in ((a, z0), (c, z1))]
        for k in range(4):
            j = (k + 1) % 4
            b.face(mat, q[0][k], q[0][j], q[1][j], q[1][k])
        b.face(mat, *q[1])
    slab("green", .06, .92, (.2, .24), (.27, .33))
    slab("lid", .92, .97, (.3, .36), (.29, .35))
    slab("lid", .97, 1.03, (.29, .35), (.2, .24))
    b.free_box("lid", (0, -.4), UNIT, .22, .02, .93, .97, "")
    s.flat(b, P)
    for x in (-.24, .24):
        s.tube([(x - .03, -.24, .1), (x + .03, -.24, .1)], [.1, .1], 10, RUBBER)
        disc(s, (x + math.copysign(.031, x), -.24, .1), .1, RUBBER * 1.6, 10, (math.copysign(1, x), 0, 0))
    return s


ARM, WIRE_HEIGHT = .72, 8.33  # where the wires sit on a pole


def electric_pole():
    """Concrete pole with a steel cross arm along x and three insulators. The wires run along y."""
    s, b = Shape(), Builder("pole")
    s.tube([(0, 0, 0), (0, 0, .5), (0, 0, 8.6)], [.17, .165, .1], 8, [CONCRETE * .75, CONCRETE, CONCRETE * .95], random.Random(2), cap=True)
    b.free_box("steel", (0, .13), UNIT, .85, .035, 8.02, 8.1, "")
    b.free_box("tin", (.0, .2), UNIT, .13, .07, 1.7, 2.05, "")  # fuse box
    s.flat(b, P)
    for x in (-ARM, 0, ARM):
        s.tube([(x, .13, 8.1), (x, .13, 8.18), (x, .13, 8.2), (x, .13, WIRE_HEIGHT)], [.02, .02, .05, .035], 6, rgb("6B4A38"))
    for x in (-.5, .5):
        s.tube([(x, .13, 8.03), (0, .1, 7.6)], [.015, .015], 4, STEEL)
    return s


def wires(spans):
    """Three sagging wires for each (pole, pole), where a pole is (x, y, turn in radians)."""
    s = Shape()
    for a, c in spans:
        def end(p, x):
            return Vector((p[0] + math.cos(p[2]) * x - math.sin(p[2]) * .13, p[1] + math.sin(p[2]) * x + math.cos(p[2]) * .13, WIRE_HEIGHT))
        flip = 1 if math.cos(a[2] - c[2]) > 0 else -1
        for k, x in enumerate((-ARM, 0, ARM)):
            p, q = end(a, x), end(c, x * flip)
            sag = .016 * (p - q).length * (1 + .25 * k)
            s.tube([p.lerp(q, i / 7) - UP * sag * 4 * (i / 7) * (1 - i / 7) for i in range(8)], [.011] * 8, 3, rgb("2B2B2C"))
    return s


def speed_bump():
    """Asphalt hump 1 m wide across x with worn yellow stripes. The placement's width stretches it to the road."""
    s, r, n = Shape(), random.Random(4), 10
    prof = [(-.42, .0), (-.26, .045), (0, .068), (.26, .045), (.42, .0)]
    nor = [Vector((0, y, 1)).normalized() for y in (-.35, -.2, 0, .2, .35)]
    for i in range(n):
        x0, x1 = -.5 + i / n, -.5 + (i + 1) / n
        c = P["yellow"] * r.uniform(.3, .5) if i % 2 else P["tar"] * .7
        v = [[s.vert((x, y, z), m, c * r.uniform(.85, 1.1)) for (y, z), m in zip(prof, nor)] for x in (x0, x1)]
        for k in range(4):
            s.idx += [v[0][k], v[1][k], v[1][k + 1], v[0][k], v[1][k + 1], v[0][k + 1]]
    return s


def manhole():
    """Iron cover with raised ribs in a square concrete collar."""
    b, s = Builder("cover"), Shape()
    b.free_box("concrete", (0, 0), UNIT, .46, .46, 0, .02)
    s.flat(b, P)
    disc(s, (0, 0, .023), .35, P["hole"], 16)
    disc(s, (0, 0, .027), .33, P["iron"], 16)
    b = Builder("ribs")
    for k in range(5):
        y = -.22 + .11 * k
        b.free_box("iron2", (0, y), UNIT, math.sqrt(.3 ** 2 - y * y), .014, .027, .035)
    return s.flat(b, P)


def drain():
    """Road drain: iron bars over a dark pit."""
    b = Builder("drain")
    b.free_box("concrete", (0, 0), UNIT, .52, .27, 0, .018)
    b.free_box("hole", (0, 0), UNIT, .44, .19, .018, .021)
    for k in range(9):
        b.free_box("iron", (-.4 + .1 * k, 0), UNIT, .022, .2, .021, .036)
    for y in (-.2, .2):
        b.free_box("iron2", (0, y), UNIT, .46, .02, .018, .038)
    return Shape().flat(b, P)


def direction_sign():
    """Pole with three blank pointing boards."""
    s, b = Shape(), Builder("sign")
    s.tube([(0, 0, 0), (0, 0, 2.75)], [.038, .035], 8, P["white"], cap=True)
    for z, d, mat in ((2.52, 1, "blue"), (2.24, -1, "blue"), (1.96, 1, "green")):
        for y, sg in ((.045, 1), (.02, -1)):
            for m, k, o in (("pale", 1, 0), (mat, .9, .003)):
                q = [(-.42 * d, -.115), (.5 * d, -.115), (.64 * d, 0), (.5 * d, .115), (-.42 * d, .115)]
                c = [(x * (k if abs(x) > .45 else .97) + .08 * d, y + o * sg, z + h * (k * .95 if k < 1 else 1)) for x, h in q]
                b.face(m, *(c[::-1] if (d > 0) == (sg > 0) else c))
    return s.flat(b, P)


def planter():
    """Black round pot with a gold rim and a leafy plant."""
    s, r = Shape(), random.Random(9)
    clay, gold = rgb("232323"), rgb("A5823F")
    s.tube([(0, 0, 0), (0, 0, .04), (0, 0, .4), (0, 0, .42), (0, 0, .5)], [.17, .19, .27, .305, .305], 12, [clay, clay, clay, gold, gold * .8], r)
    disc(s, (0, 0, .46), .3, rgb("4A3A2A"), 12)
    cols = tuple(map(rgb, ("27401B", "5C8A35", "9DB24A")))
    foliage.cluster(s, r, (0, 0, .82), (.34, .34, .38), 26, (.42, .42), cols, Vector((0, 0, .6)), .6, "oval", 0)
    return s


def railing():
    """Two metres of painted steel railing."""
    s, c = Shape(), rgb("5D6B66")
    for x in (-1, 1):
        s.tube([(x, 0, 0), (x, 0, 1.02)], [.028, .028], 6, [c * .7, c], cap=True)
    for z in (.18, .98):
        s.tube([(-1, 0, z), (1, 0, z)], [.02, .02], 5, c)
    for k in range(1, 10):
        s.tube([(-1 + .2 * k, 0, .18), (-1 + .2 * k, 0, .98)], [.009, .009], 3, c)
    return s


def wheel(s, c, r, w, n=14, hub="tin"):
    """Wheel with its axle along x."""
    x, y, z = c
    s.tube([(x - w, y, z), (x - w * .8, y, z), (x + w * .8, y, z), (x + w, y, z)], [r * .9, r, r, r * .9], n, RUBBER)
    for sg in (-1, 1):
        disc(s, (x + sg * w, y, z), r * .9, RUBBER * 1.4, n, (sg, 0, 0))
        disc(s, (x + sg * (w + .004), y, z), r * .6, P[hub] * .8, 10, (sg, 0, 0))
        disc(s, (x + sg * (w + .008), y, z), r * .2, P["dark"], 6, (sg, 0, 0))


def loft(s, sections, colour):
    """Smooth skin through sections (lists of points with the same length)."""
    m, n = len(sections), len(sections[0])
    at = [[Vector(p) for p in q] for q in sections]
    ids = []
    for i in range(m):
        row = []
        for k in range(n):
            along = at[min(i + 1, m - 1)][k] - at[max(i - 1, 0)][k]
            across = at[i][min(k + 1, n - 1)] - at[i][max(k - 1, 0)]
            nn = along.cross(across)
            row.append(s.vert(at[i][k], nn.normalized() if nn.length > 1e-6 else UP, colour(at[i][k]) if callable(colour) else colour))
        ids.append(row)
    for p, q in zip(ids, ids[1:]):
        for k in range(n - 1):
            s.idx += [p[k], q[k + 1], p[k + 1], p[k], q[k], q[k + 1]]


def car(sedan=False):
    """Small car, white so that each copy can be tinted. Faces +y."""
    s, b = Shape(), Builder("car")
    L, W, belt, top = (2.12, .84, .9, 1.44) if sedan else (1.78, .78, .92, 1.5)
    body = P["body"]
    # (y, half width, bottom, belt height) from the tail to the nose
    rows = [(-L, .8, .42, .74), (-L * .97, .93, .3, .86), (-L * .8, 1, .24, belt), (-L * .3, 1, .22, belt), (L * .3, 1, .22, belt - .02),
            (L * .56, .99, .22, belt - .06), (L * .86, .95, .24, belt - .2), (L * .97, .86, .3, belt - .3), (L, .74, .38, belt - .38)]
    secs = []
    for y, w, lo, hi in rows:
        w *= W
        half = [(w * .9, lo), (w, lo + .1), (w * 1.0, (lo + hi) / 2), (w * .98, hi - .1), (w * .9, hi - .01), (w * .5, hi + .025)]
        secs.append([(x, y, z) for x, z in half] + [(0, y, hi + .035)] + [(-x, y, z) for x, z in half[::-1]])
    loft(s, secs, lambda p: body * (.55 if p.z < .34 else .92 if p.z < .5 else 1))
    b.face("body", *[(x, -L, z) for x, y, z in secs[0]][::1])
    b.face("body", *[(x, L, z) for x, y, z in secs[-1]][::-1])
    # Cabin: roof skin over dark glass, with pillars left between the windows.
    back, front = (-L * .62, L * .42) if sedan else (-L * .93, L * .44)
    rb, rf = (-L * .3, L * .1) if sedan else (-L * .7, L * .1)
    lo, wr = belt - .02, W * .74
    base, roof = W * .9, top
    q = [(-base, back, lo), (base, back, lo), (base, front, lo), (-base, front, lo)]
    t = [(-wr, rb, roof - .05), (wr, rb, roof - .05), (wr, rf, roof - .05), (-wr, rf, roof - .05)]
    for k in range(4):
        j = (k + 1) % 4
        b.face("body", q[k], q[j], t[j], t[k])
        e = [Vector(v) for v in (q[k], q[j], t[j], t[k])]
        out = (e[1] - e[0]).cross(e[3] - e[0]).normalized() * .006

        def on(u, v, e=e, out=out):
            return tuple(e[0].lerp(e[1], u).lerp(e[3].lerp(e[2], u), v) + out)
        for u0, u1 in (((.05, .49), (.53, .95)) if k in (1, 3) else ((.06, .94),)):
            b.face("glass", on(u0, .1), on(u1, .1), on(u1, .93), on(u0, .93))
    m = [(x * .88, y * .94 + (rb + rf) * .03, roof) for x, y, _ in t]
    for k in range(4):
        j = (k + 1) % 4
        b.face("body", t[k], t[j], m[j], m[k])
    b.face("body", *m)
    for sg in (-1, 1):
        b.free_box("light", (sg * W * .55, L * .985), UNIT, .13, .05, .47, .585, "")
        b.free_box("red", (sg * W * .62, -L * .985), UNIT, .09, .05, .55, .7, "")
        b.free_box("body", (sg * (W + .07), L * .33), UNIT, .08, .05, belt, belt + .12, "")
    b.free_box("dark", (0, L * .985), UNIT, .27, .045, .48, .55, "")
    b.free_box("dark", (0, L * .985), UNIT, .42, .05, .37, .44, "")
    for y in (L, -L):
        b.free_box("dark", (0, y * .975), UNIT, W * .72, .06, .27, .34, "")
    s.flat(b, P)
    for x in (-1, 1):
        for y in (-.6, .62):
            disc(s, (x * (W + .003), L * y, .32), .355, P["hole"], 12, (x, 0, 0))
            wheel(s, (x * (W - .07), L * y, .29), .29, .085, 12)
    return s


def motorbike():
    """Common 70-125 cc commuter motorbike on its stand, leaning a little."""
    s, b, r = Shape(), Builder("bike"), .275
    red, black, tin = P["red"], P["dark"], P["tin"]
    for y in (.62, -.6):
        s.tube([(-.035, y, r), (.035, y, r)], [r, r], 14, RUBBER)
        for sg in (-1, 1):
            disc(s, (sg * .036, y, r), r, RUBBER * 1.3, 14, (sg, 0, 0))
            disc(s, (sg * .038, y, r), r * .74, rgb("8C8F90") * .7, 12, (sg, 0, 0))
            disc(s, (sg * .05, y, r), .07, tin, 8, (sg, 0, 0))
    s.tube([(0, .34, .92), (0, .1, .62), (0, -.12, .3)], [.024] * 3, 6, black)
    s.tube([(0, .3, .82), (0, -.15, .72), (0, -.62, .7)], [.022] * 3, 6, black)
    for x in (-.07, .07):
        s.tube([(x, .62, r), (x * .9, .38, .95)], [.02, .022], 6, tin)
        s.tube([(x, -.6, r), (x, -.12, .32)], [.016, .016], 5, black)
        s.tube([(x * 1.3, -.58, .3), (x * 1.2, -.42, .68)], [.026, .024], 6, tin)
    s.tube([(0, .34, .76), (0, .24, .8), (0, .02, .81), (0, -.1, .75)], [.03, .115, .11, .06], 8, [red * .9, red, red * 1.1, red * .9], cap=True)
    s.tube([(0, -.06, .77), (0, -.12, .79), (0, -.45, .8), (0, -.74, .82), (0, -.78, .8)], [.03, .095, .1, .085, .03], 8, P["seat"], cap=True)
    b.free_box("tin", (0, .02), UNIT, .1, .14, .26, .52, "")
    b.free_box("dark", (0, .15), UNIT, .07, .07, .34, .5, "")
    b.free_box("body", (0, .52), UNIT, .06, .015, .84, .98, "")
    b.free_box("red", (0, -.84), UNIT, .05, .03, .68, .75, "")
    s.flat(b, P)
    s.tube([(-.33, .22, 1.03), (-.12, .34, 1.0), (.12, .34, 1.0), (.33, .22, 1.03)], [.015] * 4, 6, tin)
    for x in (-1, 1):
        s.tube([(x * .33, .22, 1.03), (x * .23, .28, 1.015)], [.02, .02], 6, black)
        s.tube([(x * .2, .3, 1.02), (x * .27, .3, 1.2)], [.006, .006], 3, black)
        disc(s, (x * .28, .29, 1.23), .05, P["glass"], 8, (0, -1, 0))
        disc(s, (x * .28, .3, 1.23), .05, black, 8, (0, 1, 0))
    s.tube([(0, .4, .9), (0, .5, .9)], [.05, .085], 10, black)
    disc(s, (0, .501, .9), .08, P["light"], 10, (0, 1, 0))
    s.tube([(.11, .05, .28), (.12, -.3, .27), (.12, -.75, .34)], [.02, .03, .04], 7, tin, cap=True)
    for y0, a0, a1 in ((.62, 25, 160), (-.6, 20, 170)):  # mudguards
        arc = [(y0 + (r + .03) * math.cos(math.radians(a0 + (a1 - a0) * k / 6)), r + (r + .03) * math.sin(math.radians(a0 + (a1 - a0) * k / 6))) for k in range(7)]
        s.tube([(0, y, z) for y, z in arc], [.05] * 7, 5, red if y0 > 0 else black)
    s.tube([(-.06, .0, .28), (-.2, -.06, 0)], [.012, .012], 4, tin)
    return s


def water_cooler():
    """Steel drinking water cooler on a plinth, with taps and a drip tray."""
    b, s = Builder("cooler"), Shape()
    b.free_box("concrete", (0, 0), UNIT, .62, .42, 0, .16)
    b.free_box("tin", (0, -.08), UNIT, .5, .28, .16, 1.42, "b")
    b.free_box("steel", (0, .205), UNIT, .4, .006, .22, .62, "bflrt")
    b.free_box("steel", (0, .32), UNIT, .46, .12, .78, .83, "")
    b.free_box("dark", (0, .32), UNIT, .42, .09, .83, .835)
    b.free_box("blue", (0, .205), UNIT, .4, .006, 1.2, 1.32, "bflrt")
    s.flat(b, P)
    for x in (-.28, 0, .28):
        s.tube([(x, .2, 1.05), (x, .29, 1.05), (x, .3, .99)], [.014, .014, .012], 6, P["tin"] * .8)
    s.tube([(.56, -.2, .16), (.56, -.2, 1.0), (.5, -.2, 1.05)], [.014] * 3, 5, STEEL * .7)
    return s


def ac_unit():
    """Outdoor AC unit on brackets. The origin is its lowest point on the wall; it stands out towards +y."""
    b, s = Builder("ac"), Shape()
    b.free_box("white", (0, .25), UNIT, .4, .14, .06, .62, "")
    for x in (-.3, .3):
        b.free_box("rust", (x, .2), UNIT, .018, .2, .02, .06, "")
        b.free_box("rust", (x, .015), UNIT, .018, .015, -.22, .06, "")
    s.flat(b, P)
    disc(s, (-.09, .3915, .34), .235, P["dark"], 14, (0, 1, 0))
    disc(s, (-.09, .394, .34), .07, P["white"] * .8, 8, (0, 1, 0))
    for k in range(3):
        s.tube([(-.32, .396, .24 + .1 * k), (.14, .396, .24 + .1 * k)], [.005, .005], 3, P["tin"])
    s.tube([(.36, .12, .2), (.44, .05, .16), (.44, .03, -.7)], [.022] * 3, 5, rgb("CFCBBE"))
    s.tube([(.1, .12, .06), (.1, .05, -.5)], [.009, .009], 3, P["white"])
    streak = rgb("6E6A60")
    s.leaf(Vector((.1, .012, -.45)), Vector((0, 0, -1)), Vector((1, 0, 0)), .5, .06, Vector((0, 1, 0)), streak, streak)
    return s


def leaf_pile():
    """Swept heap of dry leaves."""
    s, r = Shape(), random.Random(12)
    s.lump((0, 0, 0), (.42, .36, .14), rgb("6B5230"), r, 1, .2, .7)
    tones = [rgb(h) for h in ("97774A", "7A5C38", "AC9560", "6C6440")]
    for i in range(95):
        q, k = r.random() ** .6, r.uniform(.07, .13)
        d = flat_dir(2.39996 * i)
        w, c = flat_dir(r.uniform(0, TAU)), r.choice(tones) * r.uniform(.8, 1.15)
        n = (UP + d * q).normalized()
        s.leaf(Vector((d.x * q * .58, d.y * q * .5, .02 + .15 * max(0, 1 - q * 1.35))), (w + UP * r.uniform(-.1, .35)).normalized(), w.cross(n).normalized(), k, k * .6, n, c * .85, c * 1.1)
    return s


def rubbish(seed=1):
    """A few dropped things: paper cup, wrappers, a water bottle, a crushed can, scraps of paper."""
    s, r = Shape(), random.Random(seed)

    def lying(p, a, l, r0, r1, c, n=8):
        d = flat_dir(a)
        q = Vector((p[0], p[1], max(r0, r1) + .004))
        s.tube([q, q + d * l], [r0, r1], n, c)
        disc(s, q, r0, c * .7, n, -d)
        disc(s, q + d * l, r1, c * .5, n, d)
    lying((.12, .05), 1.1, .085, .025, .036, rgb("D9D4C6"))
    lying((-.3, .2), 2.6, .15, .031, .031, rgb("A9BCC2"))
    s.tube([(-.3 + .15 * math.cos(2.6), .2 + .15 * math.sin(2.6), .035), (-.3 + .2 * math.cos(2.6), .2 + .2 * math.sin(2.6), .035)], [.028, .013], 7, rgb("5E86A0"))
    lying((.3, -.3), .3, .1, .03, .027, rgb("9A5A4A"))
    for c, k in (("B9AE93", .13), ("A8553F", .1), ("C9C5B8", .15), ("7E8E98", .09), ("C2A24C", .1)):
        p, a, c = flat_dir(r.uniform(0, TAU)) * r.uniform(.1, .5), r.uniform(0, TAU), rgb(c)
        u, v = flat_dir(a) * k, flat_dir(a + 1.57) * k * .7
        q = [p + UP * (.012 + r.uniform(0, .035)) for p in (p, p + u, p + u + v, p + v)]
        s.tri((q[0], q[1], q[2]), (UP,) * 3, (c, c * .85, c))
        s.tri((q[0], q[2], q[3]), (UP,) * 3, (c, c, c * .8))
    return s


def slab(b, mat, q, t):
    """Flat board from four corners, counter-clockwise from above, t thick downwards."""
    q = [Vector(p) for p in q]
    b.face(mat, *map(tuple, q))
    b.face(mat, *(tuple(p - UP * t) for p in q[::-1]))
    for k in range(4):
        p, o = q[k], q[(k + 1) % 4]
        b.face(mat, tuple(p - UP * t), tuple(o - UP * t), tuple(o), tuple(p))


def hump_sign():
    """Warning sign: red-edged white triangle on a slim pole."""
    s = Shape()
    s.tube([(0, 0, 0), (0, 0, 2.7)], [.03, .03], 7, STEEL, cap=True)
    for r, y, c in ((.42, .035, P["red"]), (.3, .039, P["white"]), (-.42, .03, STEEL)):
        n = Vector((0, 1 if r > 0 else -1, 0))
        s.tri([Vector((abs(r) * math.sin(a), y, 2.35 + abs(r) * math.cos(a))) for a in (0, TAU / 3, 2 * TAU / 3)], (n,) * 3, (c,) * 3)
    q = [Vector((x, .042, 2.27 + z)) for x, z in ((.14, 0), (.07, .06), (-.07, .06), (-.14, 0))]
    for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
        s.tri(f, (Vector((0, 1, 0)),) * 3, (P["dark"],) * 3)
    return s


def letter_box():
    """Dull red round pillar box."""
    s, red, b = Shape(), rgb("7E2A24"), Builder("slot")
    s.tube([(0, 0, h) for h in (0, .12, .14, 1.35, 1.37, 1.45, 1.52)], [.24, .24, .2, .2, .25, .25, .02], 14, [P["dark"], P["dark"], red * .8, red, red, red * 1.1, red * 1.1], random.Random(1), rough=.06)
    b.free_box("hole", (0, .2), UNIT, .1, .012, 1.16, 1.2, "")
    b.free_box("white", (0, .2), UNIT, .07, .01, .8, .98, "")
    return s.flat(b, P)


def map_board():
    """Large white board without text on brown metal posts."""
    b = Builder("map")
    for x in (-1.25, 1.25):
        b.free_box("brown", (x, 0), UNIT, .05, .05, 0, 2.55)
    b.free_box("brown", (0, 0), UNIT, 1.2, .03, .75, 2.4, "")
    b.free_box("white", (0, .035), UNIT, 1.12, .006, .82, 2.33, "bflrt")
    return Shape().flat(b, P)


def floodlight_mast():
    """Tall blue-grey pole with two rows of lights and a box at its foot."""
    s, b, c = Shape(), Builder("mast"), rgb("77848E")
    s.tube([(0, 0, 0), (0, 0, 7), (0, 0, 21)], [.26, .2, .11], 10, c)
    for z in (20.0, 20.9):
        b.free_box("steel", (0, .12), UNIT, 1.5, .04, z, z + .08, "")
        for k in range(4):
            x = -1.2 + .8 * k
            b.free_box("dark", (x, .28), UNIT, .24, .1, z + .1, z + .52, "")
            b.free_box("light", (x, .385), UNIT, .21, .006, z + .13, z + .49, "bflrt")
    b.free_box("steel", (0, .45), UNIT, .35, .22, .1, 1.3)
    b.free_box("concrete", (0, .1), UNIT, .7, .75, 0, .12)
    return s.flat(b, P)


def timber_pile():
    """Loose pile of timber props."""
    s, r = Shape(), random.Random(6)
    for i in range(26):
        layer, a = i // 7, r.uniform(-.16, .16)
        x, z, l = -1.0 + .32 * (i % 7) + .12 * layer, .07 + .13 * layer, r.uniform(1.5, 2.2)
        d = Vector((math.sin(a), math.cos(a), r.uniform(-.01, .03)))
        c = rgb(r.choice(("8E7556", "7A6247", "A08A68", "6A5743"))) * r.uniform(.8, 1.1)
        p, q = Vector((x, r.uniform(-.2, .2), z)) - d * l, Vector((x, 0, z)) + d * l
        p.z = max(p.z, .06)
        s.tube([p, q], [.055, .05], 6, c, cap=True)
        disc(s, p, .055, c * 1.2, 6, -d)
    return s


TYPES = {
    "hump-sign": (hump_sign, "prop-hump-sign", .4, .1, 2), "letter-box": (letter_box, "prop-letter-box", .28, .28, 1.5),
    "map-board": (map_board, "prop-map-board", 1.35, .1, 3), "floodlight-mast": (floodlight_mast, "prop-floodlight-mast", .75, .9, 4),
    "timber-pile": (timber_pile, "prop-timber-pile", 1.5, 2.4, 3.2),
    "dustbin-square": (square_bin, "prop-dustbin-square", .26, .26, 1.2),
    "dustbin-round": (plants.litter_bin, "prop-dustbin-round", .3, .3, 1.2), "dustbin-drum": (drum, "prop-dustbin-drum", .3, .3, 1.2),
    "dustbin-wheelie": (wheelie, "prop-dustbin-wheelie", .33, .45, 1.2), "electric-pole": (electric_pole, "prop-electric-pole", .2, .25, 3.0),
    "speed-bump": (speed_bump, "flat-speed-bump", .5, .42, 0), "manhole": (manhole, "flat-manhole", .46, .46, 0), "drain": (drain, "flat-drain", .52, .27, 0),
    "direction-sign": (direction_sign, "prop-direction-sign", .75, .1, 3.0), "notice-board": (plants.notice_board, "prop-notice-board", 1.0, .32, 2.6),
    "planter": (planter, "prop-planter", .4, .4, 1.2), "railing": (railing, "prop-railing", 1.0, .06, 1.2), "motorbike": (motorbike, "prop-motorbike", .4, .95, 1.5),
    "car-small": (car, "prop-car-small", .9, 1.85, 3.2), "car-sedan": (lambda: car(True), "prop-car-sedan", .95, 2.2, 3.4),
    "bicycle-stand": (plants.bicycle_stand, "prop-bicycle-stand", 1.6, .95, 2.6), "water-cooler": (water_cooler, "prop-water-cooler", .65, .45, 2.4),
    "ac-unit": (ac_unit, "wall-ac-unit", .46, .4, 0), "leaf-pile": (leaf_pile, "litter-a-pile", .7, .65, 0), "rubbish": (rubbish, "litter-a-rubbish", .65, .65, 0),
    "bench": (plants.bench, "prop-bench", .9, .36, 2.0)}
