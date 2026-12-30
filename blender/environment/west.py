"""Mechanical entrance on the west avenue, the staff canteen beside it, and the way from the Civil walk to the car park.

Seen in tzpDhLtVKkI@07:36 to 07:45 and 09:42 to 09:48, and SqJ0lHejuaM@03:00 to 03:04. Sizes are judged by eye. The canteen's place is
approximate: it stands behind the direction board, but how far along the avenue was not measured. On which side of the steps
the ramp lies, and where the roof of the walk begins, are guesses.
The ground of the app is flat, so the two steps rise 4 cm each and the raised floor slopes back to the ground behind them.
"""
import math
import random

import detail
import foliage
import geom
import sites
from builder import Builder, Wall
from foliage import Shape, TAU, UP, flat_dir, rgb
from props import UNIT, disc

P = sites.P
P.update({k: rgb(v) for k, v in {
    "buff": "C4A468", "buffdark": "AD8D55", "ceiling": "D9D5CA", "cream": "DAD0B4", "cement": "BDB6A6", "nose": "8B8474", "riser": "9A9281", "sign": "2B4C8E", "signedge": "DDE0E2",
    "arrow": "3E6E96", "frame": "E3E1D8", "drum": "D9961F", "drum1": "C08217", "stone0": "A9705F", "stone1": "B98472", "stone2": "96604F", "tilegreen": "3F6B52", "tilegreen1": "4A785D",
    "joint": "A9B3A0", "bench": "2F5148", "plank": "A89880"}.items()})
detail.GLYPHS.setdefault("P", (.72, detail.GLYPHS["R"][1][:1]))
WALK, AVENUE = "osm-996232818", "osm-182032320"
GAP = ((-11.4, -113.1), (27.9, -88.1))  # ends of the path to the car park; the numbers of added paths change with the layout
STEPS, ROOF, END = 5.7, 21.0, 61.0  # metres along the walk from the middle of the avenue: first step, begin and end of the roof
CANTEEN = (11.3, 4.8)  # to the right of the walk, and behind the first step


class Narrow:
    """A wall on which everything is squeezed sideways, for tall narrow letters."""

    def __init__(self, wall, start, k):
        self.p = lambda s, d, z: wall.p(start + s * k, d, z)


def words(b, w, text, start, wide, z, big, d, stroke):
    """Pale capitals on a board, at most this wide."""
    k = min(.8, wide / detail.letters(None, None, w, text, 0, z, big, space=.3))
    detail.letters(b, "signedge", Narrow(w, start, k), text, 0, z, big, d=d, out=.005, stroke=stroke, space=.3, sides=False)


def steps():
    """Two wide low steps with a ramp on their left. +y leads into the campus, the first step begins at y = 0."""
    b = Builder("steps")

    def tread(x0, x1, y0, y1, z0, z1):
        b.face("cement", (x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1))
    for y0, y1, z in ((0, .45, .04), (.45, 4.6, .08)):
        tread(-2.0, 2.6, y0, y1, z, z)
        b.face("riser", (-2.0, y0, z - .04), (2.6, y0, z - .04), (2.6, y0, z), (-2.0, y0, z))
        b.face("nose", *((x, y, z + .002 if z < .07 else .08) for x, y in ((-2.0, y0), (2.6, y0), (2.6, y0 + .07), (-2.0, y0 + .07))))
        b.face("riser", (2.6, y0, 0), (2.6, y1, 0), (2.6, y1, z), (2.6, y0, z))
    tread(-1.7, 1.7, 4.6, 7.6, .08, .032)
    tread(-3.5, -2.04, -.1, 2.6, .004, .078)
    tread(-3.5, -2.04, 2.6, 4.6, .078, .078)
    for k in range(6):  # rough lines across the ramp
        y = .3 + .4 * k
        z = .004 + .074 * (y + .1) / 2.7 + .002
        b.face("nose", (-3.4, y, z), (-2.14, y, z), (-2.14, y + .03, z), (-3.4, y + .03, z))
    return Shape().flat(b, P)


def canopy_roof():
    """Four metres of the flat roof over the walk, 3 m wide, with buff painted edges."""
    b = Builder("roof")
    b.free_box("ceiling", (0, 0), UNIT, 2.005, 1.44, 2.95, 3.1, "lr")
    for y in (-1.45, 1.45):
        b.free_box("buff", (0, y), UNIT, 2.005, .05, 2.86, 3.36, "lr")
    b.free_box("buffdark", (0, 0), UNIT, .06, 1.4, 2.86, 2.95, "t")
    return Shape().flat(b, P)


def canopy_sign():
    """Front edge of the roof with the blue board of the department. It looks towards +y."""
    b, w = Builder("sign"), Wall((1.75, .07), (-1.75, .07))
    b.free_box("buff", (0, 0), UNIT, 1.75, .07, 2.9, 3.52, "")
    b.free_box("signedge", (0, .1), UNIT, 1.27, .02, 2.95, 3.44, "")
    b.free_box("sign", (0, .125), UNIT, 1.245, .012, 2.975, 3.415, "")
    words(b, w, "MECHANICAL ENGG. DEPTT.", .59, 2.32, 3.06, .27, .068, .058)
    return Shape().flat(b, P)


def direction_board(texts=("MECHANICAL ENGG.DEPTT.", "ELECTRICAL ENGG.DEPTT.", "AUDITORIUM", "STAFF CENTRE"), half=.6):
    """White tube frame with blue arrow boards. It looks towards +y and the arrows point to the left of the reader."""
    b, s, c, e = Builder("board"), Shape(), P["frame"], half - .16
    w = Wall((half, .0), (-half, .0))
    for k, text in enumerate(texts):
        z = 1.83 - .245 * k
        for m, o, g in (("signedge", .028, 0), ("arrow", .034, .012)):
            b.face(m, *((x, o, z + h) for x, h in ((-e + g, -.105 + g), (-e + g, .105 - g), (e, .105 - g), (e + .11 - g * 1.5, 0), (e, -.105 + g))))
        b.face("signedge", *((x, .01, z + h) for x, h in ((-e, -.105), (-e, .105), (e, .105), (e + .11, 0), (e, -.105))[::-1]))
        words(b, w, text, .2, half * 2 - .38, z - .05, .1, .036, .024)
    s.flat(b, P)
    x = half
    s.tube([(-x, 0, 0), (-x, 0, 2.0), (-x + .05, 0, 2.08), (x - .05, 0, 2.08), (x, 0, 2.0), (x, 0, 0)], [.026] * 6, 7, c)
    s.tube([(-x, 0, .35), (x, 0, .35)], [.02, .02], 6, c)
    for x in (-half / 2, half / 2):
        s.tube([(x, -.0, .35), (x, -.0, 2.07)], [.016, .016], 5, c)
    return s


def shelter(sc):
    """Wavy timber shelter between the roundabout and the water tower. It was filmed from a distance: that it looks like the one of the
    staff canteen is likely, its exact place is a guess."""
    (x, y), turn = SHELTER, math.radians(-38)
    co, si = math.cos(turn), math.sin(turn)
    sc.put("canteen-roof", SHELTER, turn, 1, (.86, .84, .8))
    sc.put("canteen-floor", SHELTER, turn)
    sites.paved.append([[round(x + co * a - si * b, 2), round(y + si * a + co * b, 2)] for a, b in ((-3.2, -3.2), (3.2, -3.2), (3.2, 3.2), (-3.2, 3.2))])
    for k, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        sc.put("canteen-bundle", (x + 2.3 * (co * a - si * b), y + 2.3 * (si * a + co * b)), turn + math.pi / 2 * k)


def civil_board(sc):
    """Direction board at the start of the walk to Civil Engineering; its arrows point along the walk. Two long names are shortened."""
    sc.put("civil-board", (-154.7, -203.5), sites.face((-.5, .868)))


def yellow_drum():
    """Yellow drum that tips between two posts."""
    s, r, y = Shape(), random.Random(2), P["drum"]
    s.tube([(0, 0, z) for z in (.2, .22, .55, .93, .95)], [.25, .265, .262, .265, .268], 16, [P["rust"], y * .85, y, y, P["rust"]], r, rough=.05)
    disc(s, (0, 0, .9), .255, P["hole"], 14)
    disc(s, (0, 0, .2), .25, P["rust"], 14, (0, 0, -1))
    for x in (-.37, .37):
        s.tube([(x, 0, 0), (x, 0, .9), (x, 0, .98)], [.032, .032, .004], 4, P["drum1"])
        s.tube([(x, 0, .74), (x * .7, 0, .74)], [.022, .022], 5, y)
    return s


def bundle():
    """Round planter of red stone, from which a bundle of brown rods spreads out to carry the roof."""
    b, s, r = Builder("planter"), Shape(), random.Random(8)
    n = 18
    for row in range(3):
        for k in range(n):
            a0, a1 = (TAU * (k + j + row * .5) / n for j in (.02, .98))
            z0, z1 = .14 * row + .006, .14 * row + .134
            b.face(f"stone{r.randrange(3)}", *((1.0 * math.cos(a), 1.0 * math.sin(a), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))))
    b.cylinder("joint", (0, 0), .985, 0, .42, n, top=False)
    s.flat(b, P)
    s.tube([(0, 0, .42), (0, 0, .421)], [1.02, .8], 18, P["stone1"])
    disc(s, (0, 0, .4), .82, rgb("5A4634"), 16)
    for k in range(26):
        a, d = TAU * k * .382, .1 + .33 * ((k + .5) / 26) ** .5
        o, tone = flat_dir(a), rgb(r.choice(("8A4B2C", "9C5A34", "7A4026", "A9683F")))
        top = o * d * r.uniform(2.3, 2.75) + flat_dir(a + r.uniform(-.5, .5)) * .1
        s.tube([o * d + UP * .38, o * d * 1.12 + UP * 1.3, top + UP * roof_height(2.3 + top.x, 2.3 + top.y)], [.03, .028, .024], 5, [tone * .8, tone, tone * .9])
    return s


def roof_height(x, y):
    x, y = abs(x), abs(y)
    return 3.3 + .3 * (math.cos(math.pi * (x - 2.3) / 2.3) + math.cos(math.pi * (y - 2.3) / 2.3)) + .3 * (max(x, y) / 4.7) ** 8


def canteen_roof():
    """Thatched roof with a peak above each bundle and turned-up edges, 9.4 m square, on battens."""
    b, n, a, r = Builder("roof"), 24, 4.7, random.Random(4)
    s = Shape()
    q = [-a + 2 * a * k / n for k in range(n + 1)]
    tones = [rgb(c) for c in ("7C5F43", "8B6D4E", "6E5239", "96795A", "84664A")]

    def normal(x, y):
        e = .05
        d = (roof_height(x + e, y) - roof_height(x - e, y)) / (2 * e), (roof_height(x, y + e) - roof_height(x, y - e)) / (2 * e)
        return foliage.Vector((-d[0], -d[1], 1)).normalized()
    for i in range(n):
        for j in range(n):
            f = [(q[i], q[j]), (q[i + 1], q[j]), (q[i + 1], q[j + 1]), (q[i], q[j + 1])]
            c = r.choice(tones)
            for up, lift, k in ((1, .05, 1), (-1, 0, .42)):
                v = [s.vert((x, y, roof_height(x, y) + lift), normal(x, y) * up, c * k * (1 if m % 2 else .88)) for m, (x, y) in enumerate(f)]
                s.idx += [v[0], v[1], v[2], v[0], v[2], v[3]] if up > 0 else [v[0], v[2], v[1], v[0], v[3], v[2]]
    edge = rgb("9A6B42")
    for x0, y0, x1, y1 in ((-a, -a, a, -a), (a, -a, a, a), (a, a, -a, a), (-a, a, -a, -a)):
        pts = [(x0 + (x1 - x0) * k / 16, y0 + (y1 - y0) * k / 16) for k in range(17)]
        s.tube([(x, y, roof_height(x, y) + .02) for x, y in pts], [.045] * 17, 5, edge)
    for k in range(-4, 5):
        for swap in (0, 1):
            pts = [(1.02 * k, -4.6 + 9.2 * m / 14) for m in range(15)]
            pts = [p[::-1] for p in pts] if swap else pts
            s.tube([(x, y, roof_height(x, y) - .04 - .03 * swap) for x, y in pts], [.026] * 15, 3, rgb("7A4A2C"))
    return s.flat(b, P)


def canteen_floor():
    """Dark green tiles with pale joints inside a kerb of red stone, 6.4 m square."""
    b, r, a = Builder("floor"), random.Random(3), 3.1
    b.face("joint", *((x, y, .03) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))))
    n = 10
    for i in range(n):
        for j in range(n):
            x, y, t = -a + 2 * a * i / n, -a + 2 * a * j / n, 2 * a / n
            b.face(r.choice(("tilegreen", "tilegreen1")), *((x + u * t, y + v * t, .036) for u, v in ((.06, .06), (.94, .06), (.94, .94), (.06, .94))))
    for x, y, u in ((0, -a - .06, (1, 0)), (0, a + .06, (1, 0)), (-a - .06, 0, (0, 1)), (a + .06, 0, (0, 1))):
        b.free_box("stone1", (x, y), u, a + .12, .07, 0, .07)
    return Shape().flat(b, P)


def plastic_bench():
    """Dark green moulded bench, 1.5 m long; people sit facing +y."""
    b = Builder("bench")
    for x in (-.62, .62):
        b.free_box("bench", (x, .0), UNIT, .04, .22, 0, .4)
        b.free_box("bench", (x, -.24), UNIT, .04, .03, .4, .86)
    b.free_box("bench", (0, .0), UNIT, .75, .23, .4, .45, "")
    for z in (.56, .68, .8):
        b.free_box("bench", (0, -.24), UNIT, .75, .02, z - .045, z + .045, "")
    return Shape().flat(b, P)


def plank_board():
    """Thick weathered plank on a post. The real one names the donors; this one is left blank."""
    b = Builder("plank")
    b.free_box("steel", (0, -.03), UNIT, .035, .035, 0, 1.3)
    sites.plate(b, "plank", [(-.62, 1.02), (.6, 1.0), (.63, 1.42), (.2, 1.52), (-.58, 1.48)], 0, .07)
    return Shape().flat(b, P)


def yellow_shrub():
    """Bush full of small yellow flowers."""
    s = foliage.verge_shrub(1)
    r, tones = random.Random(5), [rgb(c) for c in ("E8C22A", "F0CF3C", "DDAE1E")]
    for k in range(110):
        a, up = r.uniform(0, TAU), r.uniform(.05, 1)
        n = (flat_dir(a) * math.sqrt(1 - up * up) + UP * up).normalized()
        c = foliage.Vector((n.x * .82, n.y * .82, .5 + n.z * .82))
        x = n.cross(flat_dir(a + 1.3)).normalized()
        y, w, t = n.cross(x), r.uniform(.03, .05), r.choice(tones)
        for q in ((x, y), (-x, -y)):
            s.tri((c - q[0] * w, c + q[0] * w, c + q[1] * w * 1.3), (n, n, n), (t, t, t))
    return s


def mesh_fence():
    """Two and a half metres of steel mesh between pale posts on a low cream wall."""
    b = Builder("fence")
    b.free_box("cream", (0, 0), UNIT, 1.25, .1, 0, .62, "blr")
    b.free_box("cement", (0, 0), UNIT, 1.25, .13, .62, .68, "lr")
    for x in (-1.22, 0):
        b.free_box("frame", (x, 0), UNIT, .028, .028, .68, 2.42)
    s = Shape().flat(b, P)
    net = sites.netting(2.5, .78, 2.3, .13, "mesh", ((2.42, "frame", .03), (2.24, "frame", .018), (.8, "frame", .018)), .004)
    k = len(s.pos)
    s.pos, s.nor, s.col, s.uv = s.pos + net.pos, s.nor + net.nor, s.col + net.col, s.uv + net.uv
    s.idx += [i + k for i in net.idx]
    return s


KINDS = {  # kind: (function, node name)
    "entry-steps": (steps, "flat-entry-steps"), "canopy-post": (lambda: sites.post(2.95, .08, "post"), "prop-canopy-post"), "canopy-roof": (canopy_roof, "prop-canopy-roof"),
    "canopy-sign": (canopy_sign, "prop-canopy-sign"), "canopy-floor": (sites.paving(3, 2.0, 1), "flat-canopy-floor"), "direction-board": (direction_board, "prop-direction-board"),
    "civil-board": (lambda: direction_board(("URBAN & INFRASTRUCTURE ENGG.", "CIVIL ENGINEERING DEPARTMENT", "FIN PAKISTAN", "LABORATORIES", "CIVIL ENGG.DEPTT."), .85), "prop-civil-board"),
    "yellow-drum": (yellow_drum, "prop-dustbin-yellow"), "canteen-bundle": (bundle, "prop-canteen-bundle"), "canteen-roof": (canteen_roof, "prop-canteen-roof"),
    "canteen-floor": (canteen_floor, "flat-canteen-floor"), "plastic-bench": (plastic_bench, "prop-bench-plastic"), "plank-board": (plank_board, "prop-plank-board"),
    "yellow-shrub": (yellow_shrub, "shrub-yellow"), "mesh-fence": (mesh_fence, "prop-mesh-fence")}
FLAT = ("entry-steps", "canopy-floor", "canteen-floor")
AWAY = {"canteen-roof": 1.6, "canopy-roof": 1.4, "mesh-fence": .8, "canteen-floor": .6}


SHELTER = (21.5, -6.5)


def line_of(layout, i):
    return [tuple(p) for p in next(r for r in layout["roads"] if r["id"] == i)["points"]]


def frame(layout):
    """Function that turns (metres right of the Mechanical walk, metres behind the first step) into campus metres, and the directions."""
    p, q = line_of(layout, WALK)
    l = math.dist(p, q)
    u = ((q[0] - p[0]) / l, (q[1] - p[1]) / l)
    v = (u[1], -u[0])
    return (lambda x, y: (p[0] + u[0] * (STEPS + y) + v[0] * x, p[1] + u[1] * (STEPS + y) + v[1] * x)), u, v


def entrance(sc, sp, layout, walk, rng):
    at, u, v = frame(layout)
    turn = sites.face(u)
    sc.put("entry-steps", at(0, 0), turn)
    sites.paved.append([[round(c, 2) for c in at(*q)] for q in ((-3.5, -.1), (2.6, -.1), (2.6, 4.6), (1.7, 7.6), (-1.7, 7.6), (-3.5, 4.6))])
    for q, w in walk(line_of(layout, AVENUE), 2, 1):  # concrete footpath between kerb and steps
        side = 1 if w[0] * u[1] - w[1] * u[0] > 0 else -1
        z = (q[0] - w[1] * 4.5 * side, q[1] + w[0] * 4.5 * side)
        if -14 < (z[0] - at(0, 0)[0]) * v[0] + (z[1] - at(0, 0)[1]) * v[1] < 34 and math.dist(z, at(0, 0)) < 40:
            sc.put("footpath", z, math.atan2(w[1], w[0]), (1.12, 1, 1))
            sites.pave(z, math.atan2(w[1], w[0]), 2.2, 2.2)
    # Roof on posts. A post moves along the edge, or stays out, where people cross it.
    n = round((END - ROOF) / 4)
    long = (END - ROOF) / n
    for k in range(n):
        z = at(0, ROOF - STEPS + long * (k + .5))
        sc.put("canopy-roof", z, math.atan2(u[1], u[0]), (long / 4, 1, 1))
    for k in range(int(END - STEPS - 7.6) // 2):
        z = at(0, 8.6 + 2 * k)
        sc.put("canopy-floor", z, math.atan2(u[1], u[0]))
        sites.pave(z, math.atan2(u[1], u[0]), 2, 3)
    for k in range(n + 1):
        for x in (-1.39, 1.39):
            for o in (0, .6, -.6, 1.1, -1.1):
                z = at(x, ROOF - STEPS + long * k + (.1 if k == 0 else -.1 if k == n else 0) + (abs(o) if k == 0 else -abs(o) if k == n else o))
                if sp.walkers(z) > 1.03 and all(math.dist(z, e) > 1.9 for e in sp.entrances):
                    sc.put("canopy-post", z, turn)
                    break
    sc.put("canopy-sign", at(0, ROOF - STEPS - .08), sites.face((-u[0], -u[1])))
    for y in (1.0, 2.1, 3.2, 4.3, 5.4, 6.5, 7.6, 8.7):  # tall bushes on both sides
        for x in (-4.5, 3.75):
            if x < 0 or y > 1.5:
                sc.put("verge", at(x + rng.uniform(-.1, .1), y), rng.uniform(0, 6), (1.15, 1.15, rng.uniform(1.45, 1.75)), (1.05, 1.1, .95))
    d = (-v[0] * .85 - u[0] * .5, -v[1] * .85 - u[1] * .5)
    sc.put("direction-board", at(3.65, .55), sites.face(d))
    sc.put("yellow-drum", at(5.1, .3), sites.face(u))


def canteen(sc, layout, rng):
    """Open shelter on four bundles of rods. Position approximate."""
    at, u, v = frame(layout)
    (cx, cy), turn = CANTEEN, sites.face(u)
    c = at(cx, cy)
    sc.put("canteen-roof", c, turn)
    sc.put("canteen-floor", c, turn)
    sites.paved.append([[round(k, 2) for k in at(cx + x, cy + y)] for x, y in ((-3.2, -3.2), (3.2, -3.2), (3.2, 3.2), (-3.2, 3.2))])
    for k, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):  # the mesh stands in the corner +x +y
        sc.put("canteen-bundle", at(cx + 2.3 * x, cy + 2.3 * y), turn + math.pi / 2 * k)
    for x, y, a in ((-2.3, 0, -math.pi / 2), (0, 2.4, math.pi), (2.3, 0, math.pi / 2)):
        sc.put("plastic-bench", at(cx + x, cy + y), turn + a)
    sc.put("plank-board", at(6.6, 1.2), sites.face((-v[0] - u[0], -v[1] - u[1])))
    for x, y in ((6.3, 2.4), (6.9, 3.1)):
        sc.put("clay-pot", at(x, y), x)
    for k in range(7):  # flowering bushes between the footpath and the garden
        sc.put("yellow-shrub", at(17.6 + 2.0 * k + rng.uniform(-.3, .3), .9 + .02 * k), rng.uniform(0, 6), rng.uniform(.95, 1.25))


def car_park_way(sc, sp, layout, walk):
    """Hedge on the left and steel mesh on the right of the way from the Civil walk to the car park. The mesh stands where the survey
    lab, whose wall is a metre from the path, leaves room for it."""
    line = min(([tuple(p) for p in r["points"]] for r in layout["roads"]), key=lambda p: math.dist(p[0], GAP[0]) + math.dist(p[-1], GAP[1]))
    for p, q in zip(line, line[1:]):
        for z, turn, l, u in sites.along(p, q, 1.5):
            sc.put("clipped", (z[0] - u[1] * 2.05, z[1] + u[0] * 2.05), turn, (l / 1.5, 1.15, 1.75), (1.05, 1.08, .95))
        for z, turn, l, u in sites.along(p, q, 2.5) if p == line[0] else ():  # behind the lab there is room for one panel only
            sc.put("mesh-fence", (z[0] + u[1] * 1.72, z[1] - u[0] * 1.72), turn, (l / 2.5, 1, 1))
