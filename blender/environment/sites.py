"""Places with measured positions: fountain plaza, DMS garden, cricket nets, covered walks, avenue strips, courts and ground fence.

Positions come from research/vlogs/*.json (error about 2 to 3 m; more than 10 m near the running track). What those notes do
not show is a guess and is marked "guess" below.
The app gives every copy of a mesh one solid box round everything below 1.9 m. So anything one can walk into or through is
made of separate posts and short panels. build.py takes away each piece that would stand in a way, a door or a building:
that is what leaves the openings in fences, hedges, walls and kerbs.
Names that start with "flat-" are not solid. Paving also goes to paving.json, so that the app can keep grass off it.
"""
import math
import random

from mathutils import Vector

import foliage
import geom
import plants
from builder import Builder
from foliage import Shape, TAU, UP, flat_dir, rgb
from props import P as COLOURS, UNIT, disc, slab

P = COLOURS | {k: rgb(v) for k, v in {
    "tile0": "B0675F", "tile1": "A85F58", "tile2": "BC766D", "tile3": "9C5750", "grout": "8E7B72", "pool": "5C95A4", "deep": "3F7585", "jet": "D5E6EA",
    "letter": "EFEFEA", "heart": "B3282D", "net": "4B4F4E", "cage": "5A5D5C", "pad": "8D8A84", "beam": "D8C99C", "rib": "A4957A", "post": "CFC4A6",
    "beam36": "C9BDA2", "rib36": "8D8474", "basin": "3F78A8", "basin1": "5B93BD", "rimwhite": "E6E6E0", "pale": "BDB4A2", "slab0": "B5AC9B", "slab1": "ADA493",
    "brick0": "C79A8E", "brick1": "B78A80", "brick2": "D2AC9F", "kyellow": "A88D42", "kblack": "35342F", "kgreen": "35543F", "kwhite": "CFCDC2",
    "maroon": "5A2B2B", "mesh": "6F7471", "kerb": "A9A498", "court": "D9CDAE", "courtdark": "C4B795", "grey": "8F9496", "ch0": "2F3031", "ch1": "D9D6CB",
    "pa0": "C98F93", "pa1": "8FB3A3", "pa2": "D6BF7E", "pa3": "88A3C2", "table": "4A3A2C", "atm": "8E9496", "atmblue": "2F5C94", "panel": "D5D4CD", "buff0": "C9B58E", "buff1": "C2AD86", "buff2": "CFBD98", "sheet0": "A9C0D2", "sheet1": "9DB6CB", "sheet2": "C4D5E0"}.items()}
FOUNTAIN, FRONT = (-69.5, -104), (.545, -.839)  # middle, and the direction from the auditorium to the plaza
NETS = [(104, -61), (115, -60), (115, -43), (103, -43)]
BED_31 = [(-172, 3), (-166, -3), (-149, 8), (-155, 14)]
GARDEN_PATH = [(78, 0), (78.5, -6), (77.6, -11), (79.4, -15), (79.6, -20), (76.8, -24), (74.6, -28), (74.8, -34)]  # round the basin
BASIN = (74.5, -17.8)
FAN_PALMS = [(73, -3.9), (69.4, -7), (65.4, -13), (64.6, -19), (66.6, -25), (69.6, -31), (75, -40), (78, -46)]  # up to 1.6 m inwards from the notes, off the road
TABLES = [(89.6, -7.4), (93.0, -4.4), (96.2, -1.6)]
CIVIL_TREES = ((-41.5, -147), (-16.5, -141))
ROUND_TABLES = [(-108.1, 206.4), (-103.4, 209.1), (-98.6, 211.8)]  # terrace of the students' cafeteria
POTS = [(-108.1, 203.9), (-105.2, 205.5), (-102.3, 207.1), (-99.5, 208.7), (-96.6, 210.3)]
SHIFT = (1.0, -1.6)  # the notes put the boards on the edge of the lane, so both are moved 1.9 m towards the cafeteria
CHESS, BOARD = ([(x + SHIFT[0], y + SHIFT[1]) for x, y in q] for q in ([(93, 7), (94, 2), (89, 1), (87, 5)], [(83.5, .6), (85.5, -3), (81.5, -5), (79.5, -1.7)]))
CAR_SHADE = [(30, 200), (12, 228), (7, 225), (25, 197)]  # north-east end of CIS
COURTS = [("electronic", (17, 152), (.843, .538)), ("textile", (42, 100), (.843, .538))]  # a point inside each court, and the direction of its long side
TEXTILE_DOOR = (25.4, 94.7)  # seen in the films; the map has its door on another side
ISLAND = (47, -24)  # small island in the open asphalt of the roundabout; the app draws its kerb
LIBRARY_PATH = [(-250, -1), (-246, 10), (-240, 25), (-238, 37)]
MAST = (128, -36)


def plate(b, mat, poly, y0, y1):
    """Upright plate: a convex polygon of (x, z) with thickness from y0 to y1; the front looks towards +y."""
    area = sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(poly, poly[1:] + poly[:1]))
    q = poly if area > 0 else poly[::-1]
    b.face(mat, *((x, y0, z) for x, z in q))
    b.face(mat, *((x, y1, z) for x, z in q[::-1]))
    for (x0, z0), (x1, z1) in zip(q, q[1:] + q[:1]):
        b.face(mat, (x0, y1, z0), (x1, y1, z1), (x1, y0, z1), (x0, y0, z0))


# --- Fountain plaza ---------------------------------------------------------------------------------------------------

def rim():
    """One side of the eight-sided basin, 15 m across. The origin is the middle of the basin, the side lies towards +y."""
    b, t = Builder("rim"), math.tan(math.pi / 8)
    out, inn, h, n = 7.5, 6.95, .52, 15

    def at(k, d, z):
        return (d * t * (2 * k / n - 1), d, z)
    for k in range(n):
        for j, (d0, z0, d1, z1) in enumerate(((out, 0, out, .26), (out, .26, out, h), (out, h, (out + inn) / 2, h + .01), ((out + inn) / 2, h + .01, inn, h), (inn, h, inn, .2))):
            b.face(f"tile{(k * 7 + j * 3) % 4}", at(k + 1, d0, z0), at(k, d0, z0), at(k, d1, z1), at(k + 1, d1, z1))
    for x in (-1.6, 0, 1.6):  # round lights on the inner face
        b.face("light", *((x + .11 * math.cos(a), inn - .006, .36 + .11 * math.sin(a)) for a in (TAU * i / 8 for i in range(8))))
    b.face("pool", *((x * inn * t, y * inn, .22) for x, y in ((-1, 1), (0, 0), (1, 1))))
    return Shape().flat(b, P)


def jet():
    """Small pyramid in the middle with the water jet."""
    b, s = Builder("jet"), Shape()
    for k, (r, z0, z1) in enumerate(((1.15, 0, .36), (.85, .36, .6), (.55, .6, .84), (.3, .84, 1.08))):
        b.free_box(f"tile{k}", (0, 0), UNIT, r, r, z0, z1)
    s.flat(b, P)
    s.tube([(0, 0, 1.05), (0, 0, 2.2), (0, 0, 3.0)], [.035, .06, .02], 7, P["jet"])
    for k in range(10):
        d = flat_dir(TAU * k / 10)
        s.tube([UP * 2.9, d * .3 + UP * 3.1, d * .7 + UP * 2.4, d * 1.0 + UP * .9], [.02, .03, .028, .015], 3, P["jet"])
    return s


def letters():
    """#I (heart) NED in white letters 1.15 m high, on the rim. It is read from the +y side, so it runs from +x to -x."""
    b, h = Builder("letters"), 1.15

    def bar(x, p, q, w, mat="letter"):
        (x0, z0), (x1, z1) = p, q
        l = math.dist(p, q)
        nx, nz = -(z1 - z0) / l * w / 2, (x1 - x0) / l * w / 2
        plate(b, mat, [(-(x + u), z * h + .53) for u, z in ((x0 - nx, z0 - nz / h), (x0 + nx, z0 + nz / h), (x1 + nx, z1 + nz / h), (x1 - nx, z1 - nz / h))], -.09, .09)
    x = -2.75
    for u in (.2, .5):
        bar(x, (u, 0), (u + .12, 1), .11)
    for z in (.33, .67):
        bar(x, (0, z), (.82, z), .13)
    x += 1.05
    bar(x, (.1, 0), (.1, 1), .2)
    x += .42
    heart = [(.5 + .5 * math.sin(a) ** 3, .56 + .034 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in (TAU * k / 20 for k in range(20))]
    for k in range(20):  # a heart is not convex: triangles round its middle
        (x0, z0), (x1, z1) = heart[k], heart[(k + 1) % 20]
        plate(b, "heart", [(-(x + u), z * h + .5) for u, z in ((.5, .55), (x0, z0), (x1, z1))], -.09, .09)
    x += 1.2
    bar(x, (.1, 0), (.1, 1), .2)
    bar(x, (.14, .96), (.7, .04), .2)
    bar(x, (.74, 0), (.74, 1), .2)
    x += 1.05
    bar(x, (.1, 0), (.1, 1), .2)
    for z in (.085, .5, .915):
        bar(x, (.1, z), (.65, z), .19)
    x += .85
    bar(x, (.1, 0), (.1, 1), .2)
    arc = [(.1 + .62 * math.sin(a), .5 + .415 * math.cos(a)) for a in (math.pi * k / 8 for k in range(9))]
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):  # each piece a little longer, to close the joints
        bar(x, (x0 - (x1 - x0) * .13, z0 - (z1 - z0) * .13), (x1 + (x1 - x0) * .13, z1 + (z1 - z0) * .13), .19)
    return Shape().flat(b, P)


# --- Cricket nets, covered walks, fences -----------------------------------------------------------------------------

def post(h, half, mat, cap=False):
    b = Builder("post")
    b.free_box(mat, (0, 0), UNIT, half, half, 0, h, "b" if cap else "tb")
    return Shape().flat(b, P)


def netting(w, z0, z1, step, mat, rails=(), wire=.007):
    """Wire net in a w metre wide bay along x, with rails at the given heights."""
    b = Builder("net")
    n, m = round(w / step), round((z1 - z0) / step)
    for k in range(1, n):
        x = -w / 2 + w * k / n
        b.face(mat, (x - wire, 0, z0), (x + wire, 0, z0), (x + wire, 0, z1), (x - wire, 0, z1))
    for k in range(m + 1):
        z = z0 + (z1 - z0) * k / m
        b.face(mat, (-w / 2, 0, z - wire), (w / 2, 0, z - wire), (w / 2, 0, z + wire), (-w / 2, 0, z + wire))
    for z, colour, r in rails:
        b.free_box(colour, (0, 0), UNIT, w / 2, r, z - r, z + r, "lr")
    return Shape().flat(b, P)


def cage_net():
    return netting(3, .05, 4, .2, "net", ((4, "cage", .03), (2, "cage", .02)))


def cage_top():
    """Net over a 3 x 3 m field at the top of the cage."""
    b = Builder("top")
    for k in range(10):
        a = -1.5 + k / 3
        b.face("net", (a - .008, -1.5, 4), (a + .008, -1.5, 4), (a + .008, 1.5, 4), (a - .008, 1.5, 4))
        b.face("net", (-1.5, a - .008, 4), (1.5, a - .008, 4), (1.5, a + .008, 4), (-1.5, a + .008, 4))
    return Shape().flat(b, P)


def ground_fence():
    """Three metres of chain-link fence with maroon rails, 2.2 m high, on a pale kerb."""
    b = Builder("fence")
    b.free_box("kerb", (0, 0), UNIT, 1.5, .1, 0, .22, "blr")
    b.free_box("maroon", (-1.47, 0), UNIT, .035, .035, .2, 2.3)
    s = Shape().flat(b, P)
    net = netting(3, .28, 2.2, .16, "mesh", ((2.2, "maroon", .025), (.3, "maroon", .02), (1.2, "maroon", .015)), .004)
    k = len(s.pos)
    s.pos += net.pos
    s.nor += net.nor
    s.col += net.col
    s.uv += net.uv
    s.idx += [i + k for i in net.idx]
    return s


# --- Avenue ------------------------------------------------------------------------------------------------------------

def kerb(a, c):
    """Two painted kerb stones, 2 m long together, for the edges of beds. The app draws all kerbs along roads."""
    def make():
        b = Builder("kerb")
        for x, mat in ((-.5, a), (.5, c)):
            q = [(-.16, 0), (-.115, .162), (.115, .162), (.17, 0)]
            for (y0, z0), (y1, z1) in zip(q, q[1:]):
                b.face(mat, (x - .5, y1, z1), (x - .5, y0, z0), (x + .5, y0, z0), (x + .5, y1, z1))
        return Shape().flat(b, P)
    return make


def paving(w, l=2.0, n=2):
    """Paving slabs w metres wide (across y) and l metres long (along x), with open joints."""
    def make():
        b, m = Builder("paving"), max(1, round(w / 1.1))
        for i in range(n):
            for j in range(m):
                x0, y0 = -l / 2 + l * i / n, -w / 2 + w * j / m
                b.face(f"slab{(i + j) % 2}", *((x, y, .035) for x, y in ((x0 + .012, y0 + .012), (x0 + l / n - .012, y0 + .012), (x0 + l / n - .012, y0 + w / m - .012), (x0 + .012, y0 + w / m - .012))))
        b.face("grout", *((x, y, .03) for x, y in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))))
        return Shape().flat(b, P)
    return make


def double_lamp(glow=False):
    """Tall street lamp with an arm to each side (+y and -y)."""
    s, b, steel = Shape(), Builder("lamp"), rgb("8B9092")
    if glow:
        for sg in (1, -1):
            b.face("light", *((x, sg * y, 8.24) for x, y in ((-.1, 1.4), (-.1, 2.0), (.1, 2.0), (.1, 1.4))[::sg]))
        s.flat(b, plants.PAINT | {"light": plants.PAINT["lamp"]})
        for sg in (1, -1):
            s.vert((0, sg * 1.7, 8.0), (0, 0, -1), plants.PAINT["lamp"])  # not drawn, see plants.lamp
        return s
    b.free_box("kerb", (0, 0), UNIT, .22, .22, 0, .24)
    for sg in (1, -1):
        b.free_box("steel", (0, sg * 1.72), UNIT, .14, .42, 8.25, 8.34, "")
    s.flat(b, P)
    s.tube([(0, 0, .24), (0, 0, 1.4), (0, 0, 1.44), (0, 0, 7.9)], [.1, .095, .075, .05], 8, steel)
    for sg in (1, -1):
        s.tube([(0, 0, 7.8), (0, sg * .5, 8.15), (0, sg * 1.35, 8.29)], [.04, .035, .03], 6, steel)
    return s


# --- DMS garden ----------------------------------------------------------------------------------------------------------

def basin_rim():
    """A twelfth of the round blue basin, 7.6 m across; the origin is its middle and the piece lies towards +y."""
    b, t = Builder("basin"), math.pi / 12
    prof = [(3.8, 0, "basin"), (3.8, .42, "rimwhite"), (3.72, .5, "rimwhite"), (3.5, .5, "basin1"), (3.5, .12, None)]
    for (r0, z0, mat), (r1, z1, _) in zip(prof, prof[1:]):
        for a in (-t, 0):
            q = [(math.sin(x) * r, math.cos(x) * r, z) for x, r, z in ((a + t, r0, z0), (a, r0, z0), (a, r1, z1), (a + t, r1, z1))]
            b.face(mat, *q)
    b.face("pool", (0, 0, .3), (math.sin(t) * 3.52, math.cos(t) * 3.52, .3), (0, 3.52, .3), (-math.sin(t) * 3.52, math.cos(t) * 3.52, .3))
    return Shape().flat(b, P)


def tiers():
    """White centre of the garden fountain with three bowls."""
    s, w = Shape(), P["rimwhite"]
    s.tube([(0, 0, z) for z in (0, .5, .55, .95, 1.1, 1.16)], [.42, .3, .22, .2, 1.05, 1.1], 14, w)
    disc(s, (0, 0, 1.13), 1.04, P["pool"], 14)
    s.tube([(0, 0, z) for z in (1.1, 1.6, 1.72, 1.77)], [.16, .13, .68, .72], 12, w)
    disc(s, (0, 0, 1.74), .68, P["pool"], 12)
    s.tube([(0, 0, z) for z in (1.7, 2.1, 2.2, 2.24)], [.1, .08, .38, .4], 10, w)
    s.tube([(0, 0, 2.2), (0, 0, 2.75)], [.03, .015], 5, P["jet"])
    for k in range(10):
        d = flat_dir(TAU * k / 10)
        s.tube([d * .7 + UP * 1.75, d * .95 + UP * 1.55, d * 1.02 + UP * 1.14], [.012, .014, .012], 3, P["jet"])
        s.tube([d * 1.08 + UP * 1.14, d * 1.5 + UP * .9, d * 1.7 + UP * .3], [.012, .016, .012], 3, P["jet"])
    return s


def squares(quad, n, colours):
    """Board of n x n squares on an outline given in campus metres."""
    def make():
        b, (p, q, r, s) = Builder("squares"), quad
        cw = sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(quad, quad[1:] + quad[:1])) < 0

        def at(u, v):
            return tuple((p[i] * (1 - u) + q[i] * u) * (1 - v) + (s[i] * (1 - u) + r[i] * u) * v for i in (0, 1))
        for i in range(n):
            for j in range(n):
                f = [(*at(u / n, v / n), .045) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                b.face(colours[(i + j) % 2 if len(colours) == 2 else (i * 3 + j * 5 + i * j) % len(colours)], *(f[::-1] if cw else f))
        return Shape().flat(b, P)
    return make


def dms_floor():
    """Outline of the paved terrace that carries both boards and the picnic tables: their convex hull and .9 m more."""
    pts = sorted(CHESS + BOARD + TABLES)
    hull = []
    for some in (pts, pts[::-1]):
        part = []
        for p in some:
            while len(part) > 1 and (part[-1][0] - part[-2][0]) * (p[1] - part[-2][1]) <= (part[-1][1] - part[-2][1]) * (p[0] - part[-2][0]):
                part.pop()
            part.append(p)
        hull += part[:-1]
    return geom.offset(geom.clean(hull), .9)


def dms_terrace():
    b = Builder("floor")
    b.polygon("pale", dms_floor(), .038)
    return Shape().flat(b, P)


def chessman(tall):
    def make():
        s = Shape()
        z, r = ((0, .08, .12, .5, .56, .72, .8), (.17, .17, .11, .07, .12, .1, .0)) if tall else ((0, .06, .1, .28, .32, .42, .47), (.14, .14, .09, .05, .09, .08, .0))
        s.tube([(0, 0, h) for h in z], r, 8, rgb("F0EEE6"))
        return s
    return make


def picnic_table():
    b = Builder("table")
    b.free_box("table", (0, 0), UNIT, .85, .36, .7, .75, "")
    for sg in (1, -1):
        b.free_box("table", (0, sg * .68), UNIT, .85, .14, .42, .46, "")
    for x in (-.6, .6):
        b.free_box("table", (x, 0), UNIT, .04, .68, .36, .42, "")
        b.free_box("table", (x, 0), UNIT, .05, .3, 0, .7)
        for sg in (1, -1):
            b.free_box("table", (x, sg * .62), UNIT, .04, .04, 0, .36)
    return Shape().flat(b, P)


def bollard():
    """Low garden light; the top glows at night because "lamp" is in its name."""
    s = Shape()
    s.tube([(0, 0, z) for z in (0, .08, .1, .72)], [.09, .09, .055, .05], 8, P["dark"])
    s.tube([(0, 0, .72), (0, 0, .86)], [.06, .075], 8, P["light"])
    s.tube([(0, 0, .86), (0, 0, .92)], [.1, .0], 8, P["light"])
    return s


def brick_edge():
    """A metre and a half of low stepped wall of pink stone blocks."""
    b = Builder("brick")
    for i, (y0, y1, h) in enumerate(((-.16, .42, .22), (-.16, .13, .46))):
        for r in range(2 if i else 1):
            for k in range(3):
                x, z = -.75 + .5 * k + (.04 * r), .23 * r
                b.face(f"brick{(k * 2 + r + i) % 3}", (x + .455, y1 + .006, z + .015), (x, y1 + .006, z + .015), (x, y1 + .006, z + .2), (x + .455, y1 + .006, z + .2))
                if i:
                    b.face(f"brick{(k + r * 2) % 3}", (x, y0 - .006, z + .015), (x + .455, y0 - .006, z + .015), (x + .455, y0 - .006, z + .2), (x, y0 - .006, z + .2))
        b.free_box("brick1", (0, (y0 + y1) / 2), UNIT, .75, (y1 - y0) / 2, 0, h)
    return Shape().flat(b, P)


def palm_ring():
    """Round kerb at the foot of a palm."""
    s = Shape()
    s.tube([(0, 0, 0), (0, 0, .2), (0, 0, .21)], [.62, .62, .48], 14, [P["kerb"] * .8, P["kerb"], P["kerb"]])
    s.tube([(0, 0, .2), (0, 0, .1)], [.48, .48], 14, P["kerb"] * .7)
    disc(s, (0, 0, .12), .49, rgb("5A4634"), 14)
    return s


# --- Courts and library ----------------------------------------------------------------------------------------------------

def court_wall():
    """Two and a half metres of cream court wall with a shallow pilaster and a grey railing on top."""
    b = Builder("court")
    b.free_box("courtdark", (0, 0), UNIT, 1.25, .13, 0, .3, "blr")
    b.free_box("court", (0, 0), UNIT, 1.25, .1, .3, 2.2, "blr")
    b.free_box("courtdark", (0, 0), UNIT, 1.25, .15, 2.2, 2.28, "lr")
    b.free_box("court", (-1.1, 0), UNIT, .15, .16, 0, 2.2, "bt")
    for z in (2.55, 2.8):
        b.free_box("grey", (0, 0), UNIT, 1.25, .018, z - .018, z + .018, "lr")
    for k in range(4):
        b.free_box("grey", (-1.1 + .62 * k, 0), UNIT, .016, .016, 2.28, 2.8, "bt")
    return Shape().flat(b, P)


def gate_beam():
    """Beam over the gateway of the courts, 4.4 m long. The real one carries a name; this one is left blank."""
    b = Builder("beam")
    b.free_box("court", (0, 0), UNIT, 2.2, .2, 2.75, 3.4, "")
    b.free_box("courtdark", (0, 0), UNIT, 2.25, .25, 3.4, 3.5, "")
    return Shape().flat(b, P)


def display_panel():
    """Two and a half metres of the display wall by the library, with a thin sloping white edge."""
    b = Builder("display")
    b.free_box("grey", (0, 0), UNIT, 1.25, .12, 0, .3, "blr")
    b.free_box("grey", (-.62, 0), UNIT, .62, .08, .3, 2.3, "b")
    b.free_box("panel", (.62, 0), UNIT, .62, .08, .3, 2.3, "b")
    slab(b, "white", [(1.27, -.25, 2.4), (1.27, .4, 2.62), (-1.27, .4, 2.62), (-1.27, -.25, 2.4)], .06)
    return Shape().flat(b, P)


def hoop():
    """Basketball hoop; the board looks towards +y."""
    b, s = Builder("hoop"), Shape()
    b.free_box("grey", (0, 0), UNIT, .07, .07, 0, 3.3)
    b.free_box("grey", (0, .75), UNIT, .04, .75, 3.2, 3.28, "")
    b.free_box("white", (0, 1.5), UNIT, .9, .02, 2.9, 3.95, "")
    s.flat(b, P)
    s.tube([Vector((.23 * math.cos(a), 1.85 + .23 * math.sin(a), 3.05)) for a in (TAU * k / 12 for k in range(13))], [.012] * 13, 4, P["heart"])
    return s


def flowers(s, wide, z, count):
    """Yellow and orange flowers between green leaves."""
    r = random.Random(count)
    for k in range(count):
        a, d = r.uniform(0, TAU), wide * r.random() ** .5
        c = flat_dir(a) * d + UP * (z + r.uniform(.02, .32) * (1.1 - d / wide))
        n = (flat_dir(a) * d / wide + UP * 1.2).normalized()
        x = n.cross(flat_dir(r.uniform(0, TAU))).normalized()
        y, w = n.cross(x), r.uniform(.05, .08)
        col = rgb(("4F7A33", "5F8C3C", "E0A91F", "E8BE2E", "D9771E")[k % 5])
        if k % 5 < 2:
            s.tri((c - x * w, c + x * w, c + y * w * 2.4), (n, n, n), (col * .8, col, col))
            continue
        for q in ((x, y), (y, -x), (-x, -y), (-y, x)):
            s.tri((c, c + (q[0] + q[1] * .4) * w, c + (q[1] + q[0] * .4) * w), (n, n, n), (col * .8, col, col))


def bowl():
    """Big white flower bowl on a stem."""
    s = Shape()
    s.tube([(0, 0, z) for z in (0, .15, .2, .7, .85, 1.15, 1.3, 1.31)], [.5, .45, .2, .17, .5, 1.0, 1.1, 1.0], 18, P["rimwhite"])
    disc(s, (0, 0, 1.27), 1.03, rgb("5A4634"), 18)
    flowers(s, .95, 1.3, 120)
    return s


def pot():
    """White pot with yellow and orange flowers."""
    s = Shape()
    s.tube([(0, 0, z) for z in (0, .05, .5, .55, .551)], [.2, .22, .33, .35, .3], 12, P["rimwhite"])
    disc(s, (0, 0, .52), .3, rgb("5A4634"), 12)
    flowers(s, .3, .54, 45)
    return s


def cart():
    """Small old wooden cart with two spoked wheels."""
    b, s, dark = Builder("cart"), Shape(), rgb("3A2C22")
    b.free_box("table", (0, 0), UNIT, .95, .5, .72, .8, "")
    for y in (-.5, .5):
        b.free_box("table", (0, y), UNIT, .95, .025, .8, 1.08, "")
    b.free_box("table", (-.95, 0), UNIT, .025, .5, .8, 1.08, "")
    s.flat(b, P)
    for y in (-.62, .62):
        s.tube([Vector((.55 * math.cos(a), y, .56 + .55 * math.sin(a))) for a in (TAU * k / 18 for k in range(19))], [.03] * 19, 4, dark)
        for k in range(5):
            d = Vector((math.cos(math.pi * k / 5), 0, math.sin(math.pi * k / 5))) * .55
            s.tube([Vector((0, y, .56)) - d, Vector((0, y, .56)) + d], [.018, .018], 4, dark)
    s.tube([(0, -.68, .56), (0, .68, .56)], [.04, .04], 6, dark)
    for y in (-.35, .35):
        s.tube([(.9, y, .74), (2.3, y * .8, .5)], [.035, .025], 5, dark)
    s.tube([(-.85, 0, .74), (-.85, 0, 0)], [.03, .03], 5, dark)
    return s


def round_table():
    """White round table of the students' cafeteria."""
    b = Builder("table")
    b.cylinder("rimwhite", (0, 0), .14, 0, .65, 8, top=False)
    b.cylinder("rimwhite", (0, 0), .62, .65, .73, 16, bottom=True)
    return Shape().flat(b, P)


def curved_seat():
    """Curved white bench of a round table; the table is at the origin."""
    b = Builder("seat")
    arc = [(math.cos(-.8 + .32 * m), math.sin(-.8 + .32 * m)) for m in range(6)]
    for (x0, y0), (x1, y1) in zip(arc, arc[1:]):
        b.prism("rimwhite", [(x0, y0), (x0 * 1.35, y0 * 1.35), (x1 * 1.35, y1 * 1.35), (x1, y1)], 0, .43)
    return Shape().flat(b, P)


def terrace_wall():
    """Two metres of low stone wall."""
    b, r = Builder("stone"), random.Random(5)
    b.free_box("grout", (0, 0), UNIT, 1, .14, 0, .5, "blr")
    b.free_box("pale", (0, 0), UNIT, 1, .17, .5, .56, "lr")
    for side in (1, -1):
        for row in range(3):
            x = -1.0
            while x < .98:
                w = min(r.uniform(.24, .46), 1 - x)
                f = [(x + .008, side * .147, .165 * row + .008), (x + w - .008, side * .147, .165 * row + .008), (x + w - .008, side * .147, .165 * row + .157), (x + .008, side * .147, .165 * row + .157)]
                b.face(r.choice(("slab0", "slab1", "kerb", "pad")), *(f[::-1] if side > 0 else f))
                x += w
    return Shape().flat(b, P)


def shade_frame():
    """Blue steel post with a Y-shaped head and the curved rib that it carries. It forks above head height, so only the post is solid."""
    s, blue = Shape(), rgb("2F6386")
    s.tube([(0, 0, 0), (0, 0, 2.05)], [.075, .07], 8, blue)
    s.tube([(0, 0, 0), (0, 0, .06)], [.17, .17], 8, P["concrete"], cap=True)
    for sg in (1, -1):
        s.tube([(0, 0, 2.0), (0, sg * .55, 2.45), (0, sg * 1.7, shade_height(1.7) - .07)], [.055, .05, .04], 6, blue)
    s.tube([(0, y, shade_height(y) - .06) for y in (-3, -2.2, -1.4, -.7, 0, .7, 1.4, 2.2, 3)], [.045] * 9, 6, blue)
    return s


def shade_height(y):
    return 3.05 - .062 * y * y


def shade_roof():
    """Four metres of the curved canopy of blue-white sheets, 6.2 m wide."""
    b, s, ys = Builder("shade"), Shape(), [-3.1 + 6.2 * k / 10 for k in range(11)]
    for i in range(4):
        x0, x1 = -2 + i, -1 + i
        for y0, y1 in zip(ys, ys[1:]):
            for d, sheet in ((0, ("sheet0", "sheet1")[i % 2]), (-.012, "sheet2")):
                f = [(x0, y0, shade_height(y0) + d), (x1, y0, shade_height(y0) + d), (x1, y1, shade_height(y1) + d), (x0, y1, shade_height(y1) + d)]
                b.face(sheet, *(f if d == 0 else f[::-1]))
    s.flat(b, P)
    for y in (-3.0, -1.5, 0, 1.5, 3.0):
        s.tube([(-2, y, shade_height(y) - .04), (2, y, shade_height(y) - .04)], [.025, .025], 4, rgb("2F6386"))
    return s


def court_round():
    """Round paved centre of the crossing paths, 5.4 m across, with a paler middle."""
    s = Shape()
    disc(s, (0, 0, .034), 2.7, P["grout"], 32)
    disc(s, (0, 0, .038), 2.55, P["slab0"], 32)
    disc(s, (0, 0, .042), .9, P["kerb"], 24)
    return s


def panel_wall():
    """Two metres of the wall in front of the MBQ hostel: buff concrete block panels between posts."""
    b, r = Builder("panels"), random.Random(9)
    b.free_box("court", (0, 0), UNIT, 1, .05, 0, 1.9, "blr")
    b.free_box("courtdark", (0, 0), UNIT, 1, .07, 1.9, 1.96, "lr")
    b.free_box("post", (-.94, 0), UNIT, .07, .09, 0, 2.06)
    for row in range(5):
        for k in range(4):
            x0, z0 = -.86 + .465 * k, .03 + .374 * row
            f = [(x0 + .012, z0 + .012), (x0 + .453, z0 + .012), (x0 + .453, z0 + .362), (x0 + .012, z0 + .362)]
            tone = r.choice(("buff0", "buff1", "buff2"))
            b.face(tone, *((x, -.056, z) for x, z in f))
            b.face(tone, *((x, .056, z) for x, z in f[::-1]))
    return Shape().flat(b, P)


def clay_pot():
    """Red clay pot with a leafy plant."""
    s, r, clay = Shape(), random.Random(6), rgb("9A4E36")
    s.tube([(0, 0, z) for z in (0, .03, .34, .35, .42, .421)], [.13, .14, .22, .25, .25, .21], 12, clay)
    disc(s, (0, 0, .4), .21, rgb("4A392B"), 12)
    for k in range(26):
        d = flat_dir(TAU * k / 26 + r.uniform(-.2, .2))
        out, top = r.uniform(.12, .36), r.uniform(.3, .62)
        c, side = d * .05 + UP * .4, UP.cross(d) * r.uniform(.03, .05)
        m, n = c + d * out * .6 + UP * top, (d * .5 + UP).normalized()
        tip, col = c + d * out * 1.3 + UP * top * .85, rgb(r.choice(("3F6B2E", "57843A", "6E9A45")))
        s.tri((c, m + side, m - side), (n, n, n), (col * .6, col, col))
        s.tri((m + side, tip, m - side), (n, n, n), (col, col * 1.15, col))
    return s


KINDS = {
    "panel-wall": (panel_wall, "prop-panel-wall"), "clay-pot": (clay_pot, "prop-clay-pot"), "kerb-plain": (kerb("kerb", "pad"), "flat-kerb-plain"),
    "court-round": (court_round, "flat-court-round"),
    "shade-frame": (shade_frame, "prop-shade-frame"), "shade-roof": (shade_roof, "prop-shade-roof"),  # kind: (function, node name)
    "rim": (rim, "prop-fountain-rim"), "jet": (jet, "prop-fountain-jet"), "letters": (letters, "prop-fountain-letters"),
    "cage-post": (lambda: post(4.05, .045, "cage"), "prop-cage-post"), "cage-net": (cage_net, "prop-cage-net"), "cage-top": (cage_top, "wires-cage-top"),
    "ground-fence": (ground_fence, "prop-ground-fence"), "kerb": (kerb("kyellow", "kblack"), "flat-kerb"),
    "footpath": (paving(2.2), "flat-footpath"), "garden-path": (paving(1.9, 1.0, 1), "flat-garden-path"), "pad": (paving(3, 3.0, 2), "flat-pad"),
    "lamp-double": (double_lamp, "prop-light-pole-double"),
    "basin": (basin_rim, "prop-basin-rim"), "tiers": (tiers, "prop-basin-tiers"),
    "chessboard": (squares(CHESS, 8, ("ch0", "ch1")), "flat-chessboard"), "colour-board": (squares(BOARD, 6, ("pa0", "pa1", "pa2", "pa3")), "flat-colour-board"),
    "pawn": (chessman(False), "prop-chess-small"), "king": (chessman(True), "prop-chess-tall"), "picnic": (picnic_table, "prop-picnic-table"),
    "bollard": (bollard, "prop-lamp-bollard"), "brick": (brick_edge, "prop-brick-edge"), "palm-ring": (palm_ring, "prop-palm-ring"),
    "court-wall": (court_wall, "prop-court-wall"), "court-post": (lambda: post(2.75, .22, "court", True), "prop-court-post"), "gate-beam": (gate_beam, "prop-court-beam"),
    "display": (display_panel, "prop-display-panel"), "hoop": (hoop, "prop-hoop"), "bowl": (bowl, "prop-flower-bowl"), "pot": (pot, "prop-flower-pot"), "cart": (cart, "prop-old-cart"),
    "round-table": (round_table, "prop-round-table"), "seat": (curved_seat, "prop-curved-seat"), "stone-wall": (terrace_wall, "prop-stone-wall"), "dms-terrace": (dms_terrace, "flat-dms-terrace")}
FLAT = ("court-round", "footpath", "garden-path", "pad", "chessboard", "colour-board", "dms-terrace")
PLANT = {"verge": (.6, .6), "clipped": (.78, .36), "round": (.45, .45), "flower-bed": (.5, .35), "bougainvillea-pink": (.6, .6), "bougainvillea-white": (.6, .6), "fan-palm": (.3, .3), "neem": (.3, .3), "young-tree": (.3, .3), "yard-tree": (2, 2), "car-small": (1, 2.1), "car-sedan": (1, 2.2), "motorbike": (.38, 1.0), "planter": (.4, .4)}
GREEN = ("verge", "clipped", "round", "flower-bed", "bougainvillea-pink", "bougainvillea-white", "clay-pot")
PAINTS = ((.8, .8, .78), (.8, .8, .79), (.78, .78, .77), (.42, .44, .46), (.5, .51, .52), (.03, .032, .035), (.2, .21, .22), (.075, .012, .012))
AWAY = {"cage-top": 3.6, "cage-net": 3, "footpath": .62, "court-wall": 2}  # room for tree trunks
paved = []  # polygons for paving.json


def clear_spot(sp, q, road, path):
    """The free spot closest to q, at most 3 m away; the positions in the notes are 2 to 3 m off."""
    return min(((q[0] + r * .3 * math.cos(a), q[1] + r * .3 * math.sin(a)) for r in range(11) for a in (TAU * k / 16 for k in range(16 if r else 1))),
               key=lambda z: (sp.way(z, "road") < road or sp.way(z, "path") < path or sp.building(z) < .5, math.dist(z, q)))


def face(d):
    """Turn that makes +y of a mesh look along d."""
    return math.atan2(d[1], d[0]) - math.pi / 2


def smooth(line, times=3):
    """Line with its corners cut, for curved paths."""
    for _ in range(times):
        cut = [line[0]]
        for p, q in zip(line, line[1:]):
            cut += [(p[0] * (1 - t) + q[0] * t, p[1] * (1 - t) + q[1] * t) for t in (.25, .75)]
        line = cut + [line[-1]]
    return line


def slabs(sc, sp, line, size, skip=lambda q: False):
    """Curved path of slabs a metre long. size widens or narrows them (1 is 1.9 m)."""
    fine, left = smooth(line), .5
    for p, q in zip(fine, fine[1:]):
        l = math.dist(p, q)
        u, turn = ((q[0] - p[0]) / l, (q[1] - p[1]) / l), math.atan2(q[1] - p[1], q[0] - p[0])
        while left < l:
            z = (p[0] + u[0] * left, p[1] + u[1] * left)
            if not skip(z):
                sc.put("garden-path", z, turn, (1.12, size, 1))
                if sp.way(z, "road") > .4:
                    pave(z, turn, 1.12, 1.9 * size)
            left += 1
        left -= l


def along(p, q, step, start=0.0):
    """Middles of pieces of equal length close to step from p to q, with the turn of their x axis and that length."""
    l = math.dist(p, q)
    n = max(1, round(l / step))
    u = ((q[0] - p[0]) / l, (q[1] - p[1]) / l)
    return [((p[0] + u[0] * l * (k + .5) / n, p[1] + u[1] * l * (k + .5) / n), math.atan2(u[1], u[0]), l / n, u) for k in range(n)]


def pave(q, turn, l, w):
    c, s = math.cos(turn), math.sin(turn)
    paved.append([[round(q[0] + c * x - s * y, 2), round(q[1] + s * x + c * y, 2)] for x, y in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))])


def hedge_line(sc, p, q, high=1.0, gap=0):
    """Clipped hedge from p to q. gap leaves an opening of 3 m after so many metres."""
    run = 0
    for z, turn, l, _ in along(p, q, 1.5):
        run += l
        if gap and run > gap:
            if run > gap + 3:
                run = 0
            continue
        sc.put("clipped", z, turn, (l / 1.55, 1, high), (1, 1, 1))


def plaza(sc, sp, area):
    turn = face(FRONT)
    for k in range(8):
        sc.put("rim", FOUNTAIN, turn + TAU * k / 8)
    sc.put("jet", FOUNTAIN, turn)
    sc.put("letters", (FOUNTAIN[0] + FRONT[0] * 7.22, FOUNTAIN[1] + FRONT[1] * 7.22), turn)
    ring = geom.offset(geom.clean(area), -.6)
    for p, q in zip(ring, ring[1:] + ring[:1]):  # low hedges; where their openings are is a guess
        if abs((q[0] - p[0]) * FRONT[0] + (q[1] - p[1]) * FRONT[1]) > .5 * math.dist(p, q) or (p[0] + q[0]) * FRONT[0] + (p[1] + q[1]) * FRONT[1] > 2 * (FOUNTAIN[0] * FRONT[0] + FOUNTAIN[1] * FRONT[1]):
            hedge_line(sc, p, q, .62, 9)


def nets(sc, sp):
    ring = geom.clean(NETS)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        bays = along(p, q, 3)
        for k, (z, turn, l, u) in enumerate(bays):
            sc.put("cage-post", (z[0] - u[0] * l / 2, z[1] - u[1] * l / 2))
            if not (i == 0 and k == len(bays) // 2):  # the way in, on the south-east side, is a guess
                sc.put("cage-net", z, turn, (l / 3, 1, 1))
    for x in (106.8, 110.8):  # nets between the lanes, open at both ends
        for y in (-56, -53, -50):
            sc.put("cage-net", (x, y), math.pi / 2)
    x0, y0 = 103.6, -60.4
    for i in range(4):
        for j in range(6):
            q = (x0 + 1.42 + 2.84 * i, y0 + 1.42 + 2.84 * j)
            sc.put("cage-top", q, 0, (.947, .947, 1))
            sc.put("pad", q, 0, (.947, .947, 1))
            pave(q, 0, 2.84, 2.84)


def bed(sc):
    ring = geom.offset(geom.clean(BED_31), -.4)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        hedge_line(sc, p, q, 1.05)


def garden(sc, sp, rng):
    """DMS garden. Bollards, bushes at the terrace, and the exact place of the tables are guesses within the notes."""
    for k in range(12):
        sc.put("basin", BASIN, TAU * k / 12)
    sc.put("tiers", BASIN)
    for k in range(18):  # flowers round the rim, open where the path arrives
        a = TAU * k / 18
        if min(abs((a - w + math.pi) % TAU - math.pi) for w in (1.4, 4.4)) > .35:
            sc.put("flower-bed", (BASIN[0] + 4.25 * math.cos(a), BASIN[1] + 4.25 * math.sin(a)), a + math.pi / 2, (.95, .75, .8), (1, 1, 1))
    slabs(sc, sp, GARDEN_PATH, 1, lambda q: math.dist(q, BASIN) < 5.6)
    for k in range(32):  # paved ring round the basin
        a = TAU * k / 32
        z = (BASIN[0] + 5.6 * math.cos(a), BASIN[1] + 5.6 * math.sin(a))
        sc.put("garden-path", z, a + math.pi / 2, (1.24, .68, 1))
        pave(z, a + math.pi / 2, 1.2, 1.3)
    sc.put("chessboard", (0, 0))
    sc.put("colour-board", (0, 0))
    paved.append([[round(x, 2), round(y, 2)] for x, y in dms_floor()])
    p, q, r, s = CHESS
    for i in range(8):
        for j in (0, 1, 6, 7):
            u, v = (i + .5) / 8, (j + .5) / 8
            z = [(p[m] * (1 - u) + q[m] * u) * (1 - v) + (s[m] * (1 - u) + r[m] * u) * v for m in (0, 1)]
            sc.put("king" if j in (0, 7) else "pawn", z, 0, 1 if j in (1, 6) else (1, 1, (.8, .9, 1, 1.25, 1.35, 1, .9, .8)[i]), (.93, .92, .87) if j < 4 else (.03, .03, .032))
    for z in TABLES:
        sc.put("picnic", z, math.radians(37))
    sc.put("dms-terrace", (0, 0))
    for z in ((67.4, -16.4), (71.4, -8.6), (82.6, -24.6), (69.4, -23.6)):  # clipped shrubs on the lawn
        sc.put("round", z, 0, (.85, .85, 1.1))
    a, b = (83, -31), (72, -38)
    for k, (z, turn, l, u) in enumerate(along(a, b, 2.2)):
        for s in (1, -1):
            for o in (1.9, 2.3, 2.8, 3.4):
                g = (z[0] - u[1] * o * s, z[1] + u[0] * o * s)
                if sp.way(g, "path") > .8 and sp.building(g) > .5:
                    sc.put("bollard" if k % 2 == 0 else "round", g, 0, 1 if k % 2 == 0 else (.62, .62, .85), (1, 1, 1))
                    break
    edge = [(80, 2), (70, -5), (64, -13), (63, -21), (66, -28), (71, -36)]
    mid = (75, -17)
    for k, p in enumerate(edge):
        while sp.way(p, "road") < .9:
            p = (p[0] + (mid[0] - p[0]) * .02, p[1] + (mid[1] - p[1]) * .02)
        edge[k] = p
    for p, q in zip(edge, edge[1:]):
        for z, turn, l, u in along(p, q, 1.5):
            sc.put("brick", z, turn, (l / 1.5, 1, 1))
        for z, turn, l, u in along(p, q, 2):
            sc.put("kerb", (z[0] + u[1] * .42, z[1] - u[0] * .42), turn, (l / 2, 1, 1))
    for g in FAN_PALMS:
        g = clear_spot(sp, g, 1.6, 1.5)
        sc.put("fan-palm", g, rng.uniform(0, TAU), rng.uniform(.9, 1.1), (1, 1, 1))
        sc.put("palm-ring", g)
    for p, q in (((84, -27), (91, -12)), ((91, -12), (82, 1))):
        for z, _, _, u in along(p, q, 2.4):
            g = (z[0] - u[1] * 1.4, z[1] + u[0] * 1.4)
            if geom.inside(dms_floor(), g) or geom.edge_dist(dms_floor(), g) < .9:
                continue
            sc.put("bougainvillea-pink", g, rng.uniform(0, 6), rng.uniform(.6, .8), (1, 1, 1))


def avenue_strips(sc, sp, line, other, middle, walk, inbound):
    """Cross-section of the main avenue, from each carriageway outwards: kerb (drawn by the app), planted strip, footpath and, on the side of
    the cricket ground, the fence. Where the fence begins and ends is a guess."""
    for q, u in walk(line, 2, 1):
        s = middle(q, u, other)

        def side(o, sg):
            return (q[0] - u[1] * o * s * sg, q[1] + u[0] * o * s * sg)
        if not geom.inside(sp.ring, q):
            continue
        z = side(7.7 if inbound else 6.9, -1)
        sc.put("footpath", z, math.atan2(u[1], u[0]), 1.0)
        pave(z, math.atan2(u[1], u[0]), 2, 2.2)
    if inbound:
        for q, u in walk(line, 3, 1.5):
            s = middle(q, u, other)
            z = (q[0] + u[1] * 9.4 * s, q[1] - u[0] * 9.4 * s)
            if -218 < z[1] < -66:
                sc.put("ground-fence", z, math.atan2(u[1], u[0]))


def courts(sc, sp, area):
    """Walls round the basketball courts on the map outline. Openings at the corners and a gateway towards the gymnasium;
    which corners are open is a guess, and the real courts are longer and narrower."""
    ring = geom.clean(area)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        gym = min(range(len(ring)), key=lambda k: math.dist(((ring[k][0] + ring[(k + 1) % len(ring)][0]) / 2, (ring[k][1] + ring[(k + 1) % len(ring)][1]) / 2), (215, 42))) == i
        l, u = math.dist(p, q), None
        u = ((q[0] - p[0]) / l, (q[1] - p[1]) / l)

        def at(s):
            return (p[0] + u[0] * s, p[1] + u[1] * s)
        parts = [(2.4, l / 2 - 2), (l / 2 + 2, l)] if gym else [(2.4 if i % 2 else 0, l)]
        for a, b in parts:
            for z, turn, d, _ in along(at(a), at(b), 2.5):
                sc.put("court-wall", z, turn, (d / 2.5, 1, 1))
        for s in ([l / 2 - 2, l / 2 + 2, 2.4] if gym else [2.4] if i % 2 else []):
            sc.put("court-post", at(s), math.atan2(u[1], u[0]))
        if gym:
            sc.put("gate-beam", at(l / 2), math.atan2(u[1], u[0]))


def library_walk(sc, sp):
    slabs(sc, sp, LIBRARY_PATH, .85)
    p, q = LIBRARY_PATH[1:3]  # which side of the path the display wall stands on is a guess
    m, u = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q))
    for k in range(4):
        s = -3.75 + 2.5 * k
        sc.put("display", (m[0] + u[0] * s + u[1] * 2.6, m[1] + u[1] * s - u[0] * 2.6), math.atan2(u[1], u[0]))


def terrace(sc, sp, layout):
    """Tables, pots and the low stone wall on the terrace of the students' cafeteria. The paving, .07 m high, belongs to the
    building. The wall runs along the south-east edge; both short ends of the terrace stay open."""
    turn = math.radians(29.5)
    for q in ROUND_TABLES:
        sc.put("round-table", q, turn, high=.07)
        for t in (0, math.pi):
            sc.put("seat", q, turn + t, high=.07)
    for k, q in enumerate(POTS):
        sc.put("pot", q, k, high=.07)
    for z, a, l, _ in along((-108.4, 202.7), (-95.3, 210.1), 2):
        sc.put("stone-wall", z, a, (l / 2, 1, 1))


def hostel_lane(sc, sp, lane, rng):
    """Low kerb, grass strip with young trees and a two metre panel wall between the lane and the MBQ hostel. The wall opens where
    a footpath crosses it and at both ends; exactly where it ends is a guess."""
    for p, q in zip(lane, lane[1:]):
        if q[0] < -78 or p[0] > 0 or math.dist(p, q) < .5:
            continue
        for z, turn, l, u in along(p, q, 2):
            n = (u[1], -u[0]) if u[0] < 0 else (-u[1], u[0])  # towards the hostel, north of the lane
            if z[0] < -74 or z[0] > -6:
                continue
            sc.put("kerb-plain", (z[0] + n[0] * 1.42, z[1] + n[1] * 1.42), turn, (l / 2, 1, .7))
            sc.put("panel-wall", (z[0] + n[0] * 4.8, z[1] + n[1] * 4.8), turn, (l / 2, 1, 1))
            if rng.random() < .3:
                sc.put("young-tree", (z[0] + n[0] * 3.1, z[1] + n[1] * 3.1), rng.uniform(0, TAU), rng.uniform(.85, 1.1))


def textile_entrance(sc):
    """Paved ramp between planted beds and red clay pots at the filmed entrance of Textile Engineering, at the north-west end
    of its avenue side. The number of beds and pots is a guess."""
    n = (-.847, -.53)
    u = (-n[1], n[0])
    turn = face(n)

    def at(s, o):
        return (TEXTILE_DOOR[0] + u[0] * s + n[0] * o, TEXTILE_DOOR[1] + u[1] * s + n[1] * o)
    for k in range(4):
        sc.put("garden-path", at(0, .6 + k), turn + math.pi / 2, (1.02, 1.1, 1))
        pave(at(0, .6 + k), turn + math.pi / 2, 1.02, 2.1)
    for s in (-1.8, 1.8):
        for o in (1.75, 2.9, 4.05):
            sc.put("flower-bed", at(s, o), turn + math.pi / 2)
        sc.put("clay-pot", at(s, 4.9), s)
    south = 1 if u[1] < 0 else -1  # the rest of the front lies on this side
    for k in range(6):
        sc.put("flower-bed" if k % 2 else "clay-pot", at(south * (3.2 + 1.5 * k), 1.0), turn)


def car_shade(sc, sp, rng):
    """Open car shade beside CIS with cars under it. The number of posts and cars is a guess."""
    a, b, c, d = CAR_SHADE
    p, q = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
    bays = along(p, q, 4)
    for k, (z, turn, l, u) in enumerate(bays):
        sc.put("shade-roof", z, turn, (l / 4, 1, 1))
        for s in (-1, 1) if k == len(bays) - 1 else (-1,):
            if k % 2 == 0 or s > 0:
                sc.put("shade-frame", (z[0] + u[0] * l / 2 * s, z[1] + u[1] * l / 2 * s), turn)
    for z, turn, l, u in along(p, q, bays[0][2]):
        for o in (-1.0, 1.05):
            g = (z[0] + u[0] * o, z[1] + u[1] * o)
            if rng.random() < .75:
                c = rng.choice(((.8, .8, .78), (.78, .78, .77), (.42, .44, .46), (.03, .032, .035), (.2, .21, .22), (.075, .012, .012)))
                sc.put(rng.choice(("car-small", "car-sedan")), g, turn + rng.choice((0, math.pi)), 1, c)


def court_box(sp, seed, u):
    """Biggest rectangle round seed, with sides along u and across, that stays a metre away from all buildings: middle,
    half length along u, half width across."""
    v, r = (-u[1], u[0]), [1.0, 1.0, 1.0, 1.0]  # reach along u, against u, along v, against v

    def at(a, b):
        return (seed[0] + u[0] * a + v[0] * b, seed[1] + u[1] * a + v[1] * b)
    grow = [True] * 4
    while any(grow):
        for k in range(4):
            if not grow[k]:
                continue
            d = r[k] + .5
            lo, hi = (-r[3], r[2]) if k < 2 else (-r[1], r[0])
            side = [lo + (hi - lo) * m / 12 for m in range(13)]
            line = [at(d, x) if k == 0 else at(-d, x) if k == 1 else at(x, d) if k == 2 else at(x, -d) for x in side]
            grow[k] = d < 40 and all(sp.building(q, 2) > 1 for q in line)
            r[k] = d if grow[k] else r[k]
    return at((r[0] - r[1]) / 2, (r[2] - r[3]) / 2), (r[0] + r[1]) / 2, (r[2] + r[3]) / 2


def courtyards(sc, sp, rng):
    """The planted courts of Electronic and Textile Engineering (research/vlogs/departments.json). Sizes come from the
    free space between the wings; the number of shrubs is a guess. Returns their outlines."""
    outlines = []
    for name, seed, u in COURTS:
        c, a, b = court_box(sp, seed, u)
        v, turn = (-u[1], u[0]), math.atan2(u[1], u[0])
        print(f"  court {name}: middle ({c[0]:.1f}, {c[1]:.1f}), {2 * a:.0f} x {2 * b:.0f} m")

        def at(x, y):
            return (c[0] + u[0] * x + v[0] * y, c[1] + u[1] * x + v[1] * y)
        outlines.append([at(-a, -b), at(a, -b), at(a, b), at(-a, b)])
        if name == "electronic":
            sc.put("court-round", c, turn)
            paved.append([[round(c[0] + 2.7 * math.cos(TAU * k / 12), 2), round(c[1] + 2.7 * math.sin(TAU * k / 12), 2)] for k in range(12)])
            for d, half, w in ((u, a, turn), (v, b, turn + math.pi / 2)):
                for k in range(int(half - 2)):
                    for sg in (1, -1):
                        z = (c[0] + d[0] * sg * (3 + k), c[1] + d[1] * sg * (3 + k))
                        sc.put("garden-path", z, w, (1.02, .9, 1))
                        pave(z, w, 1.02, 1.7)
            continue
        for k in range(int(2 * b)):  # straight path from the north range to the front block, round the bed
            y = -b + .5 + k
            if abs(y) > 2.6:
                sc.put("garden-path", at(0, y), turn + math.pi / 2, (1.02, .9, 1))
                pave(at(0, y), turn + math.pi / 2, 1.02, 1.7)
                if k % 2 and abs(y) < b - 1.5:
                    for sg in (1, -1):
                        sc.put("round", at(sg * 1.75, y), k, (.7, .7, .85))
        for k in range(12):
            g = TAU * k / 12
            sc.put("garden-path", at(2.35 * math.cos(g), 2.35 * math.sin(g)), turn + g + math.pi / 2, (1.35, .55, 1))
            pave(at(2.35 * math.cos(g), 2.35 * math.sin(g)), turn + g + math.pi / 2, 1.35, 1.05)
        for k in range(6):
            sc.put("flower-bed", at(1.0 * math.cos(TAU * k / 6), 1.0 * math.sin(TAU * k / 6)), turn + TAU * k / 6 + math.pi / 2, (.8, .8, .9))
        sc.put("mango", at(-a + 3.4, b - 4.6), 1, (.62, .62, 1.2), (.75, .8, .8))  # tall dark tree in the west corner, on the left when one looks at the north range
    return outlines


def frame(p):
    """Smallest box round an outline, as the app finds it for painted courts: middle, direction of its short side, half its width."""
    best = None
    for k in range(360):
        c, s = math.cos(math.pi * k / 360), math.sin(math.pi * k / 360)
        u, v = [x * c + y * s for x, y in p], [y * c - x * s for x, y in p]
        w, h, mu, mv = (max(u) - min(u)) / 2, (max(v) - min(v)) / 2, (max(u) + min(u)) / 2, (max(v) + min(v)) / 2
        if w <= h and (best is None or w * h < best[0] - 1e-9):
            best = (w * h, (mu * c - mv * s, mu * s + mv * c), (c, s), w)
    return best[1:]


def middle(p):
    """Centre of an area by weight."""
    k = [(a[0] * b[1] - b[0] * a[1], a[0] + b[0], a[1] + b[1]) for a, b in zip(p, p[1:] + p[:1])]
    area = 3 * sum(i[0] for i in k)
    return sum(i[0] * i[1] for i in k) / area, sum(i[0] * i[2] for i in k) / area


def lawns(sc, sp, rng):
    """Administration and STEM lawns, the planted island on the west avenue and the roundabout, as in the notes."""
    for z, turn, l, u in along((-243, -19), (-262, 22), 5.2):  # avenue side of the administration lawn
        o = next(o / 2 for o in range(5, 30) if sp.way((z[0] - u[1] * o / 2, z[1] + u[0] * o / 2), "road") > 1.4)
        for t in (-1.3, 1.3):  # low plants only: the front of the building stays in view
            sc.put("round" if t < 0 else "bougainvillea-pink", (z[0] - u[1] * o + u[0] * t, z[1] + u[0] * o + u[1] * t), rng.uniform(0, TAU), .75)
    for p, q in (((-253, -26), (-267, -6)), ((-267, -6), (-275, 21))):  # its drive side
        for k, (z, turn, l, u) in enumerate(along(p, q, 3.4)):
            g = (z[0] + u[1] * 2.6, z[1] - u[0] * 2.6)
            sc.put("date-palm" if k % 3 == 1 else "bougainvillea-white", g, rng.uniform(0, TAU), .9 if k % 3 == 1 else .8)
    sc.put("cart", (-259, -1), 1.1)
    for z, turn, l, u in along((-228, -4), (-221, -19), 3.2):  # row of low white benches; its exact line is a guess
        sc.put("bench-white", z, turn)
    for k in range(14):  # oval island
        a = TAU * k / 14
        sc.put("round" if k % 2 else "flower-bed", (-304 + 4.6 * math.cos(a), 66 + 3 * math.sin(a)), a + math.pi / 2, .7)
    for k in range(18):
        a = TAU * k / 18
        sc.put("kerb", (-304 + 6.6 * math.cos(a), 66 + 4.6 * math.sin(a)), math.atan2(4.6 * math.cos(a), -6.6 * math.sin(a)))
    sc.put("fan-palm", (-306, 66), 0, .8)
    sc.put("fan-palm", (-302, 66), 2, .7)
    sc.put("bowl", ISLAND, high=.09)
    for k in range(8):
        sc.put("pot", (ISLAND[0] + 1.8 * math.cos(TAU * (k + .5) / 8), ISLAND[1] + 1.05 * math.sin(TAU * (k + .5) / 8)), k, .75, high=.09)


def parked(sc, rng, q, way, bike=False):
    """A car or motorbike at q that points along the direction way."""
    turn = math.atan2(way[1], way[0]) - math.pi / 2 + rng.uniform(-.07, .07)
    if bike:
        sc.put("motorbike", q, turn, 1, rng.choice(((1, 1, 1), (1, 1, 1), (.5, .5, .55))))
    else:
        sc.put(rng.choice(("car-small", "car-small", "car-sedan")), q, turn, 1, rng.choice(PAINTS))


def parking_street(sc, rng):
    """Cars and motorbikes on both sides of the concrete street from the roundabout to the plaza, as filmed. The middle stays open. The big
    tree by the girls' common room was filmed; which places are taken is a guess."""
    a, b = (20.6, -31.0), (-47.9, -73.7)
    l = math.dist(a, b)
    u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
    v = (u[1], -u[0])  # towards the workshops

    def at(s, o):
        return (a[0] + u[0] * s + v[0] * o, a[1] + u[1] * s + v[1] * o)
    doors = (31, 72)  # metres along the street, on the south side
    s = 9.0
    while s < l - 4:  # north: cars and rows of motorbikes in front of the covered walk of the workshop models
        if int(s // 9) % 2:
            for k in range(8):
                if rng.random() < .85:
                    parked(sc, rng, at(s + k * .8, 5.9), v, True)
            s += 7.6
        else:
            for k in range(3):
                if rng.random() < .85:
                    parked(sc, rng, at(s + 1.2 + k * 2.6, 4.75), v if rng.random() < .8 else (-v[0], -v[1]))
            s += 8.8
    s = 4.0
    while s < l - 8:  # south: cars with the nose to the wall, motorbikes between them
        if all(abs(s - d) > 3.4 for d in doors):
            if int(s // 11) % 3 == 1:
                parked(sc, rng, at(s - .5, -8.6), (-v[0], -v[1]), True)
                parked(sc, rng, at(s + .4, -8.6), (-v[0], -v[1]), True)
                s += 1.8
                continue
            if rng.random() < .85:
                parked(sc, rng, at(s, -7.6), (-v[0], -v[1]) if rng.random() < .8 else v)
        s += 2.7
    sc.put("eucalyptus", (-29.0, -70.2), 2, (1.05, 1.05, 1.1), (1, 1, 1))


def labs_court(sc):
    """White stone benches in the dry court beside the civil labs, as filmed. Their number and places are guesses."""
    u, n = (-.53, .85), (.85, .53)
    for s in (1.5, 10, 18.5, 26):
        for o in (-3.4, 3.4):
            sc.put("bench-white", (42 + u[0] * s + n[0] * o, -149 + u[1] * s + n[1] * o), math.atan2(u[1], u[0]) + (0 if o < 0 else math.pi))


fitted = set()  # plants right beside a model, placed by its real outline


def civil(sc, rng):
    """Planting of the way to Civil Engineering, as filmed: hedges beside the entrance walk with a lawn and round trees behind the right-hand
    one, loose shrubs between corridor and plaza, and two planted courts. civil-walk.glb is the corridor itself. Single plants are guesses."""
    def off(p, q, o):
        l = math.dist(p, q)
        n = ((q[1] - p[1]) / l * o, -(q[0] - p[0]) / l * o)  # to the right
        return (p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1])
    for p, q in (((-159.4, -202.0), (-135.4, -188.3)), ((-130.6, -185.5), (-102.0, -168.1))):
        for o in (-3.6, 3.6):
            for z, turn, l, _ in along(*off(p, q, o), 1.5):
                if o < 0 or math.dist(z, (-154.7, -203.5)) > 1.9:  # room for the direction board
                    sc.put("clipped", z, turn, (l / 1.5, 1.6, 1.26 + rng.uniform(-.03, .03)), (.95, .97, .85))
    for z, _, _, _ in along(*off((-157, -200.6), (-137, -189.2), 7.6), 5.5) + along(*off((-127, -183.4), (-104, -169.4), 7.6), 5.5):
        k = rng.uniform(.5, .6)
        sc.put("yard-tree", z, rng.uniform(0, TAU), (k, k, k * 1.05), (1.05, 1.08, .9))
    for z, _, _, _ in along(*off((-79.5, -155.9), (-22.5, -120.2), -2.85), 1.15):
        if z[0] > -79 and all(abs(z[0] - x) > 1.8 for x in (-63.6, -46.7, -29.7)):  # open at the steps
            k = rng.uniform(.8, .95)
            fitted.add(z)
            sc.put("verge", z, rng.uniform(0, TAU), (k, k, rng.uniform(1.15, 1.5)), (1.05, 1.06, .95))
    for court, tree in (([(-55, -146), (-40.5, -161.5), (-34.5, -157), (-27.5, -145), (-30.5, -128.5)], CIVIL_TREES[0]),
                        ([(-22.5, -151.5), (-13, -166), (-7, -147), (-20.5, -124.5)], CIVIL_TREES[1])):
        for x, y in geom.grid(court, 2.1):
            z = (x + rng.uniform(-.5, .5), y + rng.uniform(-.5, .5))
            if math.dist(z, tree) > 2.2 and rng.random() < .8:
                k = rng.uniform(.8, 1.1)
                sc.put(rng.choice(("verge", "round")), z, rng.uniform(0, TAU), (k, k, k * rng.uniform(.65, .9)), (1, 1.02, .95))


def yards(sc, rng):
    """Cars and motorbikes on the sandy yards: in front of the students' facilities centre, and between Economics and Electronic. Rows and
    sides are from the videos, single places are guesses. Planted beds beside the library ramp."""
    for p, q, way, step, bike, chance in (
            ((-159.9, -222.6), (-155.3, -219.9), (.51, -.86), .85, True, .9), ((-142.0, -212.1), (-135.5, -208.3), (.51, -.86), .85, True, .85),
            ((-164.0, -216.5), (-153.0, -210.0), (.51, -.86), 2.8, False, .85), ((-144.5, -205.0), (-134.0, -199.0), (.51, -.86), 2.7, False, .85),
            ((-61.0, 139.6), (-45.5, 149.8), (-.55, .84), .85, True, .7), ((-56.5, 122.0), (-45.5, 104.5), (.85, .53), 2.8, False, .85),
            ((-41.5, 146.5), (-29.5, 127.0), (.85, .53), 2.9, False, .6), ((-49, 121), (-42, 110), (.85, .53), 2.8, False, .5)):
        for z, _, _, _ in along(p, q, step):
            if rng.random() < chance:
                parked(sc, rng, z, way, bike)
    for p, q in (((-234.2, 43.0), (-229.2, 46.6)), ((-224.0, 41.2), (-209.0, 50.0)), ((-243.2, 53.4), (-238.4, 45.6))):
        for k, (z, turn, l, u) in enumerate(along(p, q, 1.5)):
            for o in (0, 1.1):
                sc.put("flower-bed" if (k + int(o)) % 3 else "round", (z[0] + u[1] * o, z[1] - u[0] * o), turn, .8)


def settle(sp, mine, shapes, sc):
    """Moves the pieces to the scene that are clear of ways, doors and buildings, and keeps their places free. Returns
    those that were left out."""
    lost = {}
    for kind, copies in mine.copies.items():
        pos = [(x, -z, y) for x, y, z in shapes[kind].pos] if kind in shapes else []
        if kind in PLANT:
            h, d = PLANT[kind]
            box = low = (-h, -d, h, d)
        elif pos:
            some = [p for p in pos if p[2] < 2.3]
            box, low = ((min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s)) if s else None for s in (pos, some))
        else:
            box = low = (-.35, -.35, .35, .35)
        for c in copies:
            def grid(b):
                if kind in ("chessboard", "colour-board", "dms-terrace"):  # these are drawn in campus metres
                    yield from {(p[0], p[1]) for p in pos}
                    return
                n, m = max(1, math.ceil((b[2] - b[0]) * c[4][0] / .5)), max(1, math.ceil((b[3] - b[1]) * c[4][1] / .5))
                co, si = math.cos(c[3]), math.sin(c[3])
                for i in range(n + 1):
                    for j in range(m + 1):
                        x, y = (b[0] + (b[2] - b[0]) * i / n) * c[4][0], (b[1] + (b[3] - b[1]) * j / m) * c[4][1]
                        yield c[0] + co * x - si * y, c[1] + si * x + co * y
            why = "building" if any(sp.building(q, 1) < .06 for q in grid(box)) else ""
            if not why and low:
                road, path = (.1, -99) if kind in FLAT else (.2, -99) if kind == "canopy-post" else (-.1, .3) if kind.startswith("kerb") else (.05 if kind in ("bowl", "pot") else .2, .65)
                for q in grid(low):
                    if sp.way(q, "road") < road and math.dist(q, ISLAND) > 2.3:
                        why = "road"
                    elif sp.way(q, "path") < path:
                        why = "path"
                    elif kind not in FLAT and any(math.dist(q, e) < 1.7 for e in sp.entrances):
                        why = "door"
            if not why and kind in GREEN and c[:2] not in fitted and any(sp.porch(q) < .9 for q in grid(low)):
                why = "porch"
            if why:
                lost.setdefault((kind, why), []).append((round(c[0], 1), round(c[1], 1)))
                continue
            sc.copies.setdefault(kind, []).append(c)
            if not kind.startswith("kerb"):
                for q in grid(box):
                    sp.fix(q, AWAY.get(kind, 1.0))
    return lost
