"""Outdoor objects that the environment builds as things of their own: the I heart NED sign, the DMS cafeteria's fountain
garden (fountain, palms, brick wall, chessboard, tables) and the students' cafeteria's tables and pots.

b must be a House (house.py), or a Kit (landmarks/kit.py): the palms use b.rng, palms and sign use b.beam. All positions are
campus metres; the defaults are the measured places (research/vlogs/plaza.json and avenue.json). Materials: materials.py.
"""
import math

import geom
from builder import Wall, edges

SIGN, SIGN_FACING = (-65.0, -111.0), (.53, -.85)  # beside the plaza fountain at about (-69.5, -104), read from the south-east
LAWN = [(80, 2), (70, -5), (64, -13), (63, -21), (66, -28), (71, -36), (82, -30), (90, -13)]
FOUNTAIN, FOUNTAIN_R = (74.5, -17.8), 3.7
PALMS = [(73, -3.9), (69.4, -7), (65.4, -13), (64.6, -19), (66.6, -25), (69.6, -31), (75, -40), (78, -46)]
TERRACE, AXIS = (86.7, .8), (math.cos(math.radians(37)), math.sin(math.radians(37)))  # paving with both boards
TABLES = [(89.6, -7.4), (93.0, -4.4), (96.2, -1.6)]


def ned_sign(b, o=SIGN, facing=SIGN_FACING):
    """White letters and a pink heart on a pink tiled base, 5.6 x 0.9 m and 1.7 m high."""
    u = (-facing[1], facing[0])
    w = Wall((o[0] - u[0] * 2.6, o[1] - u[1] * 2.6), (o[0] + u[0] * 2.6, o[1] + u[1] * 2.6))
    b.box("tile-pink", w, -.2, w.L + .2, -.45, .45, 0, .45, "b")
    z, h = .45, 1.25

    def bar(x0, x1, z0, z1):
        b.box("plaster-white", w, x0, x1, -.14, .14, z + z0, z + z1, "")
    bar(.1, .38, 0, h)  # I
    heart = [(math.sin(a) ** 3, (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in (2 * math.pi * k / 24 for k in range(24))]
    heart = [(1.15 + x * .6, z + .66 + y * .6) for x, y in heart][::-1]
    b.face("tile-pink", *(w.p(x, .14, y) for x, y in heart))
    b.face("tile-pink", *(w.p(x, -.14, y) for x, y in heart[::-1]))
    for (x0, y0), (x1, y1) in zip(heart, heart[1:] + heart[:1]):
        b.face("tile-pink", w.p(x0, -.14, y0), w.p(x1, -.14, y1), w.p(x1, .14, y1), w.p(x0, .14, y0))
    bar(2.0, 2.24, 0, h)  # N
    bar(2.76, 3.0, 0, h)
    b.beam("plaster-white", w.p(2.12, 0, z + h - .1), w.p(2.88, 0, z + .1), .14, .12, caps=True)
    bar(3.2, 3.44, 0, h)  # E
    for x0 in (0, h / 2 - .12, h - .24):
        bar(3.44, 3.98, x0, x0 + .24)
    bar(4.2, 4.44, 0, h)  # D
    bar(4.44, 4.82, 0, .24)
    bar(4.44, 4.82, h - .24, h)
    bar(4.82, 5.06, .06, h - .06)


def lawn(b):
    """The lawn, flat and just above the ground."""
    b.polygon("lawn-garden", geom.clean(LAWN), .05)


def lawn_wall(b):
    """Low stepped brick wall between the lawn and the pavement."""
    edge = LAWN[:6]
    for q0, q1 in zip(edge, edge[1:]):
        w = Wall(q0, q1)
        n = max(1, round(w.L / 2.4))
        for k in range(n):
            h = .5 if k % 2 else .32
            b.box("brick-wall", w, w.L * k / n, w.L * (k + 1) / n, -.13, .13, 0, h, "b")


def walks(b):
    """Two paved walks, bollard lamps, clipped balls and tiered shrubs."""
    # A straight walk from the entrance steps to the avenue, and a curved path from the terrace past the fountain.
    straight = [(86.2, -29.7), (83.0, -31.4), (72.0, -38.0)]
    curved = [(78.0, 0), (78.5, -6), (77.6, -11), (78.9, -15), (79.0, -20), (76.8, -24), (74.6, -28), (74.8, -34)]
    for way, half in ((straight, 1.2), (curved, .95)):
        for q0, q1 in zip(way, way[1:]):
            w = Wall(q0, q1)
            b.box("paving-pavers", w, -.25, w.L + .25, -half, half, .05, .075, "kb")
    w = Wall((83.0, -31.4), (72.0, -38.0))
    for k in range(6):  # bollard lamps and clipped balls along the walk
        for side in (-1.45, 1.45):
            q = w.xy(.6 + 2.2 * k, side)
            if k % 2:
                b.cylinder("leaf-palm", q, .2, .05, .3, 8, r1=.42)
                b.cylinder("leaf-palm", q, .42, .3, .75, 8, r1=.18)
            else:
                b.cylinder("metal-dark", q, .06, .05, .7, 6)
    for q in ((67.4, -16.4), (71.4, -8.6), (82.6, -24.6), (69.4, -23.6)):  # clipped shrubs in tiers
        for ra, z0, z1 in ((.75, .05, .5), (.52, .5, .9), (.3, .9, 1.25)):
            b.cylinder("leaf-palm", q, ra, z0, z1, 9, r1=ra * .9)


def fountain(b, c=FOUNTAIN, r=FOUNTAIN_R):
    """Round white basin with a blue rim and a tiered centre, in a round paved spot."""
    b.cylinder("paving-pavers", c, r + 1.5, .05, .085, 24)
    for a, z0, z1, m in ((r, 0, .5, "plaster-white"),):
        b.cylinder(m, c, a, z0, z1, 24, top=False)
    ring = [(c[0] + r * math.cos(2 * math.pi * k / 24), c[1] + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    b.ring("paint-rim", ring, -.34, .06, .46, .58, "")
    inner = geom.offset(ring, -.34)
    for w in edges(inner[::-1]):
        b.face("tile-pool", w.p(0, 0, .2), w.p(w.L, 0, .2), w.p(w.L, 0, .46), w.p(0, 0, .46))
    b.polygon("glass-water", inner, .4)
    b.cylinder("plaster-white", c, .3, .2, 1.05, 10, r1=.16)
    b.cylinder("paint-rim", c, .2, 1.05, 1.22, 14, r1=.85, bottom=True)
    b.cylinder("plaster-white", c, .1, 1.22, 1.7, 8, r1=.05)


def fan_palms(b, at=PALMS):
    """Small fan palms in white ring kerbs."""
    for q in PALMS:
        ring = [(q[0] + .75 * math.cos(2 * math.pi * k / 10), q[1] + .75 * math.sin(2 * math.pi * k / 10)) for k in range(10)]
        b.ring("plaster-white", ring, -.14, 0, 0, .24, "b")
        b.polygon("roof-soil", geom.offset(ring, -.14), .12)
        h = b.rng.uniform(1.1, 1.9)
        b.cylinder("wood-trunk", q, .17, .1, h, 7, r1=.11)
        for j in range(11):
            a, tilt = 2 * math.pi * j / 11 + b.rng.random() * .3, b.rng.uniform(-.15, .75)
            d, s = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            stem = (q[0] + d[0] * .5, q[1] + d[1] * .5, h + .15 + tilt * .4)
            tip = [(q[0] + d[0] * 1.15 + s[0] * x, q[1] + d[1] * 1.15 + s[1] * x, h + .1 + tilt * .8 - abs(x) * .35) for x in (-.42, 0, .42)]
            for f in ((stem, tip[0], tip[1]), (stem, tip[1], tip[2])):
                b.face("leaf-palm", *f)
                b.face("leaf-palm", *f[::-1])
            b.beam("leaf-palm", (q[0], q[1], h), stem, .015)


def chessboard(b):
    """Paved terrace with the giant chessboard (5 x 5 m, pieces up to 1.05 m) and the coloured board."""
    u, v = AXIS, (-AXIS[1], AXIS[0])

    def at(x, y):
        return (TERRACE[0] + u[0] * x + v[0] * y, TERRACE[1] + u[1] * x + v[1] * y)
    b.free_box("paving-pavers", TERRACE, u, 8.4, 3.6, 0, .06)
    g = .62
    b.free_box("tile-white", at(5.28, 0), u, 4 * g + .12, 4 * g + .12, .06, .068)
    for i in range(8):
        for j in range(8):
            if (i + j) % 2 == 0:
                q = at(5.28 + (i - 3.5) * g, (j - 3.5) * g)
                b.free_box("tile-black", q, u, g / 2, g / 2, .068, .074, "bfklr")
    men = [(0, .85), (1, .6), (2, .68), (3, 1.0), (4, 1.05), (5, .68), (6, .6), (7, .85)]
    for mat, row, pawn in (("plaster-white", 0, 1), ("paint-pot", 7, 6)):
        for i, h in men:
            q = at(5.28 + (i - 3.5) * g, (row - 3.5) * g)
            b.cylinder(mat, q, .17, .07, h * .75, 7, r1=.08, top=False)
            b.cylinder(mat, q, .13, h * .75, h, 7, r1=.05)
            if i not in (2, 5):  # some pawns are missing
                q = at(5.28 + (i - 3.5) * g, (pawn - 3.5) * g)
                b.cylinder(mat, q, .14, .07, .34, 6, r1=.07, top=False)
                b.cylinder(mat, q, .1, .34, .52, 6, r1=.05)
    colours = ("tile-red", "tile-yellow", "tile-blue", "tile-green", "tile-white")
    for i in range(8):
        for j in range(8):
            q = at(-5.28 + (i - 3.5) * .5, (j - 3.5) * .5)
            b.free_box(colours[(i * 3 + j * 2 + (i * j) % 3) % 5], q, u, .24, .24, .06, .068, "bfklr")


def picnic_tables(b, at=TABLES):
    u, v = AXIS, (-AXIS[1], AXIS[0])
    for q in at:
        b.free_box("wood-table", q, u, .9, .38, .7, .76, "")
        for k in (-.68, .68):
            c0 = (q[0] + v[0] * k, q[1] + v[1] * k)
            b.free_box("wood-table", c0, u, .9, .14, .42, .47, "")
        for k in (-.6, .6):
            c0 = (q[0] + u[0] * k, q[1] + u[1] * k)
            b.free_box("wood-table", c0, u, .04, .72, .36, .42, "")
            b.free_box("wood-table", c0, u, .04, .06, 0, .7, "tb")


def dms_garden(b):
    """Everything between the DMS cafeteria and the roundabout."""
    for part in (lawn, lawn_wall, walks, fountain, fan_palms, chessboard, picnic_tables):
        part(b)


def round_table(b, c, turn=0):
    """White round table with two curved benches (students' cafeteria). Stands on paving .07 m high."""
    b.cylinder("tile-white", c, .14, .07, .72, 8, top=False)
    b.cylinder("tile-white", c, .62, .72, .8, 14, bottom=True)
    for g in (turn, turn + math.pi):
        arc = [(math.cos(g - .8 + 1.6 * m / 5), math.sin(g - .8 + 1.6 * m / 5)) for m in range(6)]
        ring = [(c[0] + 1.35 * x, c[1] + 1.35 * y) for x, y in arc] + [(c[0] + 1.0 * x, c[1] + 1.0 * y) for x, y in arc[::-1]]
        b.prism("tile-white", ring, .07, .5)


def flower_pot(b, c):
    b.cylinder("paint-pot", c, .2, .07, .5, 8, r1=.28)
    b.cylinder("leaf-palm", c, .25, .5, .85, 7, r1=.1)
