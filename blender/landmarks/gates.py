"""Campus gates. The main gate follows the videos (looks.json): a very long flat concrete slab about 6 m up, a centre
pier on a wide block with the gear-shaped crest, a small room with corner windows in each side pier, a foot opening and
an end pier at both ends, dark steel grid gates with cream frames, and green railings towards the bank. The gate on
Abul Hasan Isphahani Road, at the end of the north-west lane, follows two vlogs: two square posts, a lettered beam and dark bar leaves. The south gate (visitors'
gate) has bar gates between white posts and no beam; long walls of blue-grey slate stand on both sides, the right one
with the name and the round crest. Barriers and other security equipment are left out on purpose.

blender/run.sh blender/landmarks/gates.py [gate-main]     exports web/public/models/gate-*.glb
gate_plan() is also used by blender/environment to leave the right gaps in the boundary wall.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Kit, finish  # noqa: E402
import campus  # noqa: E402
import geom  # noqa: E402
from builder import Wall  # noqa: E402
from detail import letters, seams  # noqa: E402

LANE = 4.7  # from the middle of the road to the middle of a post
POST = .55
ROOM, STRIP, FOOT, END, RAIL = 2.9, .6, 1.7, .85, 20.6  # main gate, from a lane outward: strip, room, strip, foot opening, end pier; then a railing on the right
SIDE = 3.4  # half the clear width of a lane
BEAM = "NED University <of> Engineering <&> Technology"
COLOURS = {"concrete-gate": "#8f8a81", "plaster-post": "#b5ac9a", "concrete-panel": "#747068", "concrete-booth": "#7b7770", "metal-letter": "#cfd1ce", "metal-letter-gold": "#96602a",
           "metal-crest": "#737c84", "glass-green-tall": "#23493f", "concrete-seam": "#5d5a54"}


def unit(a, b):
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def gate_plan(layout, g):
    """Line of the gate (outside on the right-hand side), post positions on it, and whether it stands
    across a road that meets the boundary at a flat angle instead of on the boundary itself.
    posts[0] and posts[-1] are the ends of everything the gate model builds; lanes are the posts beside the roads."""
    q, ring = (g["x"], g["y"]), geom.clean(layout["boundary"])
    i, _ = geom.nearest_edge(ring, q)
    line = Wall(ring[i], ring[(i + 1) % len(ring)])
    ways = []  # (road end at the gate, direction into the campus)
    for r in layout["roads"]:
        pts = [tuple(p) for p in r["points"]]
        for run in (pts, pts[::-1]):
            if r["kind"] == "road" and math.dist(run[0], q) < 14 and geom.seg_dist(run[0], line.a, line.b)[0] < 1.5:
                ways.append((run[0], unit(run[0], run[1])))
    if geom.edge_dist(ring, q) > 5:  # at the far end of a lane that leaves the campus
        ways = [(run[0], unit(run[0], run[1])) for r in layout["roads"] for run in ([tuple(p) for p in r["points"]][::k] for k in (1, -1)) if math.dist(run[0], q) < .1]
    end, d = min(ways, key=lambda w: math.dist(w[0], q))
    skew = abs(d[0] * line.u[1] - d[1] * line.u[0]) < .64 or geom.edge_dist(ring, q) > 5
    if skew:
        u = (d[1], -d[0])  # across the road; the campus is on the left
        u = (-u[0], -u[1]) if u[0] * -d[1] + u[1] * d[0] > 0 else u
        w = Wall(q, (q[0] + u[0], q[1] + u[1]))
        # join: how far from the gate the boundary wall takes over on the outer side. At the south gate that is the
        # corner at University Road, so that nothing stands across the way in and the slate wall has its back covered.
        return dict(wall=w, posts=[-LANE, LANE], lanes=[-LANE, LANE], skew=True, dir=d, q=q, ring=ring,
                    join=23.3 if g["id"] == "gate-south" else 7.5)
    w = Wall(q, (q[0] + line.u[0], q[1] + line.u[1]))
    at = sorted((e[0] - q[0]) * w.u[0] + (e[1] - q[1]) * w.u[1] for e, _ in ways)
    lanes = [at[0] - LANE] + [(a + b) / 2 for a, b in zip(at, at[1:])] + [at[-1] + LANE]
    posts = lanes
    if g["id"] == "gate-main":
        side = SIDE + 2 * STRIP + ROOM + FOOT + END
        posts = [at[0] - side, *lanes, at[-1] + side, at[-1] + side + RAIL]
    return dict(wall=w, posts=posts, lanes=lanes, skew=False, dir=d, q=q)


def leaf(b, w, hinge, side, width, angle, h=2.75, m="metal-gate", inner=None, frames=3, back=-.1, tips=False):
    """Steel grid gate leaf, swung into the campus by angle (0 = closed). side: 1 opens towards +s.
    inner: colour of the upright frames welded into it. tips: pointed bars above the top rail."""
    a = w.xy(hinge, back)
    ds, dd = math.cos(angle) * side * width, -math.sin(angle) * width
    f = Wall(a, w.xy(hinge + ds, back + dd))
    t = .03
    for s in (0, width):
        b.box(m, f, s - t, s + t, -t, t, .1, h, "b")
    for z in (.12, h - .05):
        b.box(m, f, 0, width, -t, t, z, z + .05, "lr")
    n = max(3, round(width / .3))
    for k in range(1, n):
        s = width * k / n
        b.box(m, f, s - .011, s + .011, -.011, .011, .16, h + (.12 if tips else -.05), "b" if tips else "tb")
    for k in range(1, 7):
        z = .15 + (h - .2) * k / 7
        b.box(m, f, 0, width, -.009, .009, z - .009, z + .009, "lrb")
    if inner:
        u = width / frames
        for k in range(frames):
            x0, x1, z0, z1 = u * k + u * .14, u * (k + 1) - u * .14, .42, h - .22
            for q in ((x0, x0 + .045, z0, z1), (x1 - .045, x1, z0, z1)):
                b.box(inner, f, q[0], q[1], -.024, .024, q[2], q[3], "tb")
            for z in (z0, z1 - .045):
                b.box(inner, f, x0, x1, -.024, .024, z, z + .045, "")
    b.box("metal-dark", f, width - .1, width + .02, -.05, .05, .02, .12, "")  # wheel
    b.box("metal-dark", f, width - .16, width - .05, -.05, .05, h * .42, h * .5, "")  # lock box
    for z in (.5, h - .5):
        b.box("metal-dark", f, -.08, .08, -.045, .045, z, z + .1, "")


def gear(b, w, s, z, r, d, teeth=16):
    """Plain round gear in dull metal. The crest's picture and words are left out."""
    P, m = w.p, "metal-crest"
    ring = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        for q, rr in ((-.28, .86), (-.16, 1), (.16, 1), (.28, .86)):
            x = a + q * 2 * math.pi / teeth
            ring.append((s + math.cos(x) * r * rr, z + math.sin(x) * r * rr))
    n = len(ring)
    inner = [(s + math.cos(2 * math.pi * (k - 1.5) / n) * r * .68, z + math.sin(2 * math.pi * (k - 1.5) / n) * r * .68) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        b.face(m, P(ring[k][0], d + .1, ring[k][1]), P(ring[j][0], d + .1, ring[j][1]), P(inner[j][0], d + .1, inner[j][1]), P(inner[k][0], d + .1, inner[k][1]))
        b.face(m, P(ring[k][0], d, ring[k][1]), P(ring[j][0], d, ring[j][1]), P(ring[j][0], d + .1, ring[j][1]), P(ring[k][0], d + .1, ring[k][1]))
        b.face(m, P(inner[j][0], d + .03, inner[j][1]), P(inner[k][0], d + .03, inner[k][1]), P(inner[k][0], d + .1, inner[k][1]), P(inner[j][0], d + .1, inner[j][1]))
    b.face("metal-crest", *(P(x, d + .03, h) for x, h in inner[::2]))
    for rr in (.42, .2):  # two raised rings on the disc
        c = [(s + math.cos(2 * math.pi * k / 20) * r * rr, z + math.sin(2 * math.pi * k / 20) * r * rr) for k in range(20)]
        i = [(s + (x - s) * .86, z + (h - z) * .86) for x, h in c]
        for k in range(20):
            j = (k + 1) % 20
            b.face(m, P(c[k][0], d + .07, c[k][1]), P(c[j][0], d + .07, c[j][1]), P(i[j][0], d + .07, i[j][1]), P(i[k][0], d + .07, i[k][1]))
            b.face(m, P(c[k][0], d + .03, c[k][1]), P(c[j][0], d + .03, c[j][1]), P(c[j][0], d + .07, c[j][1]), P(c[k][0], d + .07, c[k][1]))


def post(b, w, s, half, depth, z1, mat="plaster-post"):
    """Square post with a plinth, a shadow joint near the top, and chipped-edge sized arrises."""
    c = .05
    ring = [(s - half + c, depth), (s - half, depth - c), (s - half, -depth + c), (s - half + c, -depth),
            (s + half - c, -depth), (s + half, -depth + c), (s + half, depth - c), (s + half - c, depth)]
    for (s0, d0), (s1, d1) in zip(ring, ring[1:] + ring[:1]):
        b.face(mat, w.p(s1, d1, .45), w.p(s0, d0, .45), w.p(s0, d0, z1), w.p(s1, d1, z1))
    b.box("concrete-dark", w, s - half - .06, s + half + .06, -depth - .06, depth + .06, 0, .45, "b")
    b.box("concrete-dark", w, s - half - .012, s + half + .012, -depth - .012, depth + .012, z1 - .32, z1 - .27, "")


def clad(b, w, s0, s1, d0, d1, z0, z1, mat, at_z=(), at_s=(), at_d=(), skip="b"):
    """Box in concrete panels: open joints on all four sides."""
    b.box(mat, w, s0, s1, d0, d1, z0, z1, skip)
    f, r = Wall(w.xy(s0, d1), w.xy(s1, d1)), Wall(w.xy(s1, d1), w.xy(s1, d0))
    k, l = Wall(w.xy(s1, d0), w.xy(s0, d0)), Wall(w.xy(s0, d0), w.xy(s0, d1))
    for q, at in ((f, at_s), (k, [s0 + s1 - s for s in at_s]), (r, at_d), (l, at_d)):
        seams(b, q, 0, q.L, z0, z1, [x - s0 for x in at] if q in (f, k) else [q.L * x for x in at], at_z)


def slab(b, w, a, c, d0, d1, z0, z1, piece=1.9, ribs=(), end=0):
    """Hollow concrete slab over the gate: edge beams all round, a raised underside with cross beams, lamps below the front edge."""
    n, t = max(1, round((c - a) / piece)), .34
    joints = [a + (c - a) * k / n for k in range(1, n)]
    for x0, x1 in ((d1 - t, d1), (d0, d0 + t)):
        b.box("concrete-gate", w, a, c, x0, x1, z0, z1, "tlr")
    for s0, s1 in ((a, a + t), (c - t, c)):
        b.box("concrete-gate", w, s0, s1, d0, d1, z0, z1, "tfk")
    P = w.p
    b.face("concrete-panel", P(a + t, d0 + t, z0 + .42), P(c - t, d0 + t, z0 + .42), P(c - t, d1 - t, z0 + .42), P(a + t, d1 - t, z0 + .42))
    b.box("concrete-panel", w, a + t, c - t, (d0 + d1) / 2 - .15, (d0 + d1) / 2 + .15, z0 + .1, z0 + .42, "tlr")  # beam along the middle
    for s in ribs:
        b.box("concrete-panel", w, s - .1, s + .1, d0 + t, d1 - t, z0 + .16, z0 + .42, "tfk")
    b.box("roof-old", w, a, c, d0, d1, z1 - .06, z1, "klrbf")
    f, k = Wall(w.xy(a, d1), w.xy(c, d1)), Wall(w.xy(c, d0), w.xy(a, d0))
    for q in (f, k):
        seams(b, q, 0, q.L, z0, z1, [s - a if q is f else c - s for s in joints])
    for s in joints:  # small lamps
        b.box("metal-dark", w, s - .03, s + .03, d1 - .3, d1 - .24, z0 - .1, z0, "t")
        b.box("metal-frame", w, s - .045, s + .045, d1 - .315, d1 - .225, z0 - .2, z0 - .1, "")


def booth(b, w, s0, s1, d0, d1, top):
    """Small room in a side pier: a window round both front corners, a flush door with its own hood, and a step."""
    m = "concrete-booth"
    wide, back, z0, z1 = .78, .8, 1.35, 3.0
    front = Wall(w.xy(s0, d1), w.xy(s1, d1))
    L, mid = front.L, (s1 - s0) / 2
    walls = ((front, [(0, wide), (L - wide, L)]), (Wall(w.xy(s1, d1), w.xy(s1, d0)), [(0, back)]),
             (Wall(w.xy(s1, d0), w.xy(s0, d0)), []), (Wall(w.xy(s0, d0), w.xy(s0, d1)), [(d1 - d0 - back, d1 - d0)]))
    for f, holes in walls:
        ops = []
        for a, c in holes:
            ops.append(dict(s0=a, s1=c, z0=z0, z1=z1, kind="plain", fill="glass-green-tall", reveal=m, depth=.1))
            for x in (a, c - .05):
                b.box("metal-bronze", f, x, x + .05, -.1, .0, z0, z1, "kb")
            b.box("metal-bronze", f, a, c, -.1, -.02, z0 + .36, z0 + .42, "klr")
            b.box("metal-bronze", f, (a + c) / 2 - .025, (a + c) / 2 + .025, -.1, -.03, z0, z0 + .36, "ktb")
        if f is front:
            ops.append(dict(s0=mid - .45, s1=mid + .45, z0=.18, z1=2.32, kind="plain", fill="concrete-panel", reveal=m, depth=.07))
            b.box("metal-dark", f, mid + .3, mid + .36, -.07, -.02, 1.15, 1.3, "k")
            b.box("metal-pipe", f, mid + .24, mid + .36, -.02, 0, 1.24, 1.27, "")
            b.box(m, f, mid - .55, mid + .55, 0, .28, 2.45, 2.62, "k")
            b.box("concrete-gate", f, mid - .75, mid + .75, 0, .42, 0, .16, "kb")
        b.wall(m, f, 0, top, ops)
    for a, c, e in ((s0 - .18, s0 + wide + .1, 1), (s1 - wide - .1, s1 + .18, 1)):  # hoods and sills round the corners
        for z, h in ((z1, .2), (z0 - .18, .18)):
            b.box("metal-cream", w, a, c, d1 - back - .1, d1 + .18, z, z + h, "")
    t = .14  # low rim round the flat roof
    b.box("roof-old", w, s0 + t, s1 - t, d0 + t, d1 - t, top - .35, top - .22, "fklrb")
    for q in ((s0 + t, s1 - t, d0 + t, d0 + t + .001, "ktblr"), (s0 + t, s1 - t, d1 - t - .001, d1 - t, "ftblr"),
              (s0 + t - .001, s0 + t, d0 + t, d1 - t, "fktbl"), (s1 - t, s1 - t + .001, d0 + t, d1 - t, "fktbr")):
        b.box(m, w, *q[:4], top - .25, top, q[4])
    for q in ((s0, s1, d1 - t, d1), (s0, s1, d0, d0 + t), (s0, s0 + t, d0 + t, d1 - t), (s1 - t, s1, d0 + t, d1 - t)):
        b.box(m, w, *q, top - .01, top, "fklrb")


def side_pier(b, w, s, sign, z0, d0, d1):
    """From the edge s of a lane outward (sign): cream strip, room with a dark panel above it, cream strip, foot opening
    with its gate, end pier."""
    def span(a, c):
        return sorted((s + sign * a, s + sign * c))
    a, c = span(0, STRIP)
    joints = (1.3, 2.6, 3.95, 5.0)
    e = d1 - .85  # front of the strips and the panel
    clad(b, w, a, c, d0 + .5, e, 0, z0 + .02, "plaster-post", joints)
    r0, r1 = span(STRIP - .12, STRIP + ROOM + .02)
    booth(b, w, r0, r1, d0 + .6, e + .75, 3.55)
    p0, p1 = span(STRIP, STRIP + ROOM)
    clad(b, w, p0, p1, d0 + .9, e - .28, 3.3, z0 + .02, "concrete-panel", (4.6,), ((p0 + p1) / 2,))
    a, c = span(STRIP + ROOM, 2 * STRIP + ROOM)
    clad(b, w, a, c, d0 + .5, e, 0, z0 + .02, "plaster-post", joints)
    f0 = 2 * STRIP + ROOM
    a, c = span(f0 + FOOT, f0 + FOOT + END)
    clad(b, w, a, c, d0, d1 - .002, 0, z0 + .02, "concrete-gate", (1.25, 2.45, 3.7, 4.95), (), (.5,))
    leaf(b, w, s + sign * (f0 + .06), sign, FOOT - .14, math.radians(72), 2.7, inner="metal-cream", frames=1, back=.2)


def main_gate(b, plan):
    w, lanes = plan["wall"], plan["lanes"]
    z0, z1, d0, d1 = 5.95, 7.2, -1.55, 1.75
    centre = lanes[1]
    left, right = plan["posts"][0], plan["posts"][-2]
    l0, r0 = left + END + FOOT + 2 * STRIP + ROOM, right - END - FOOT - 2 * STRIP - ROOM  # outer edges of the two lanes
    ribs = [left + END + .2, l0 - .3, (l0 + centre) / 2 - 1.7, (l0 + centre) / 2 + 1.7, centre - .75, centre + .75, (r0 + centre) / 2 - 1.7, (r0 + centre) / 2 + 1.7, r0 + .3, right - END - .2]
    slab(b, w, left, right, d0, d1, z0, z1, ribs=ribs)
    # Raised letters: left end about a seventh of the way along, right end short of four fifths, as in the videos.
    total = right - left
    letters(b, "metal-letter", w, BEAM, left + total * .148, z0 + .27, .8, d1, .07, fit=total * .637, space=.3)
    side_pier(b, w, l0, -1, z0, d0, d1)
    side_pier(b, w, r0, 1, z0, d0, d1)
    # Centre pier: wide block with a hollow top, crest on its front; two posts with a recessed web up to the slab.
    h, half = 3.35, .95
    clad(b, w, centre - half, centre + half, -1.9, 1.95, 0, h, "concrete-gate", (.95, 1.9), (centre - .32, centre + .32), (.33, .66))
    b.box("concrete-dark", w, centre - half + .16, centre + half - .16, -1.7, 1.75, h, h + .012, "fklrb")
    for q in ((centre - half, centre + half, 1.79, 1.95), (centre - half, centre + half, -1.9, -1.74), (centre - half, centre - half + .16, -1.74, 1.79), (centre + half - .16, centre + half, -1.74, 1.79)):
        b.box("concrete-gate", w, *q, h, h + .14, "b")
    for s in (-1, 1):
        a, c = sorted((centre + s * .28, centre + s * .82))
        clad(b, w, a, c, -.7, .7, h, z0 + .02, "concrete-gate", (4.7,))
    b.box("concrete-panel", w, centre - .28, centre + .28, -.35, .35, h, z0 + .02, "tb")
    gear(b, w, centre, 2.42, .56, 1.95)
    # Lane gates: two leaves each, standing open.
    for k, (x0, x1) in enumerate(((l0, centre - half), (centre + half, r0))):
        width = (x1 - x0) / 2 - .1
        # The way out turns left just inside, so its left leaf hangs behind the pier and opens past a right angle.
        leaf(b, w, x0 + (-.15, .08)[k], 1, width, math.radians((97, 88)[k]), inner="metal-cream", back=(-1.12, -.9)[k])
        leaf(b, w, x1 - .08, -1, width, math.radians((87, 80)[k]), inner="metal-cream", back=-1.0)
        b.box("metal-dark", w, (x0 + x1) / 2 - .08, (x0 + x1) / 2 + .08, -.98, -.82, 0, .04, "b")  # stop in the road
    # Low wall with green railings towards the bank.
    r0, r1 = right, plan["posts"][-1]
    b.box("plaster-post", w, r0, r1, -.12, .12, 0, .62, "b")
    b.box("concrete-gate", w, r0, r1, -.17, .17, .62, .7, "b")
    n = round((r1 - r0) / 3)
    for k in range(1, n + 1):
        s = r0 + (r1 - r0) * k / n - (.12 if k == n else 0)
        b.box("plaster-post", w, s - .12, s + .12, -.16, .16, 0, 2.05, "b")
        b.box("concrete-gate", w, s - .17, s + .17, -.21, .21, 2.05, 2.13, "")
        p = r0 + (r1 - r0) * (k - 1) / n + (.12 if k > 1 else 0)
        for z in (.82, 1.78):
            b.box("metal-green", w, p, s - .12, -.02, .02, z, z + .04, "lr")
        m = round((s - p) / .15)
        for j in range(1, m):
            x = p + (s - .12 - p) * j / m
            b.box("metal-green", w, x - .011, x + .011, -.011, .011, .7, 1.98, "tb")
    entrance_board(b, w, l0 - 1.9, d1 + 2.6)


def entrance_board(b, w, s, d):
    """Blue board on a bent white tube frame in front of the left pier; its words were read in the videos."""
    for x in (-.72, .72):
        b.box("metal-white", w, s + x - .022, s + x + .022, d - .022, d + .022, 0, 1.55, "b")
    for z in (.62, 1.51):
        b.box("metal-white", w, s - .72, s + .72, d - .022, d + .022, z, z + .044, "lr")
    b.box("paint-sign-blue", w, s - .68, s + .68, d - .012, d + .012, .68, 1.49, "")
    letters(b, "paint-white", w, "MAIN GATE", s - .58, 1.22, .17, d + .012, .006, fit=1.16, sides=False)
    letters(b, "paint-white", w, "IN", s - .47, .76, .36, d + .012, .006, fit=.52, stroke=.22, sides=False)
    letters(b, "paint-white", w, "^", s + .27, .76, .36, d + .012, .006, sides=False)


def solar_lamp(b, w, s, d, out):
    """Street lamp with its own solar panel and battery box; the arm reaches along the road by out."""
    P = w.p
    b.box("concrete-raw", w, s - .2, s + .2, d - .2, d + .2, 0, .2, "b")
    b.cylinder("metal-frame", w.xy(s, d), .075, .2, 6.1, 8, r1=.05)
    b.beam("metal-frame", P(s, d, 6.05), P(s + out * .35, d, 6.45), .035)
    b.beam("metal-frame", P(s + out * .35, d, 6.45), P(s + out, d, 6.62), .035)
    x0, x1 = sorted((s + out, s + out * 1.45))
    b.box("metal-white", w, x0, x1, d - .13, d + .13, 6.56, 6.7, "")
    t = -1 if out > 0 else 1  # panel on the side away from the road
    q = [P(s + t * .1, d + .5, 5.65), P(s + t * .1, d - .5, 5.65), P(s + t * 1.45, d - .5, 5.05), P(s + t * 1.45, d + .5, 5.05)]
    q = q if t < 0 else q[::-1]
    b.face("glass-solar", *q[::-1])
    b.face("metal-frame", *((x, y, z - .04) for x, y, z in q))
    b.beam("metal-frame", P(s, d, 4.55), P(s + t * 1.2, d, 5.1), .025)
    x0, x1 = sorted((s + t * .1, s + t * .5))
    b.box("metal-frame", w, x0, x1, d - .2, d + .2, 4.15, 4.6, "")


def karachi_gate(b, plan):
    """One span: two square posts in cream concrete panels, a lettered beam on top, tall leaves of dark upright bars, solar lamps outside."""
    w, (a, c) = plan["wall"], (plan["lanes"][0], plan["lanes"][-1])
    z0, z1 = 5.6, 6.75
    for s in (a, c):
        clad(b, w, s - .5, s + .5, -.5, .5, 0, z0 + .05, "concrete-gate", (1.5, 2.85, 4.2))
    e0, e1 = a - .72, c + .72
    b.box("concrete-gate", w, e0, e1, -.85, .85, z0, z1, "")
    n = 4
    f, k = Wall(w.xy(e0, .85), w.xy(e1, .85)), Wall(w.xy(e1, -.85), w.xy(e0, -.85))
    for q in (f, k):
        seams(b, q, 0, q.L, z0, z1, [q.L * j / n for j in range(1, n)])
    b.box("concrete-panel", w, a + .5, c - .5, -.6, .6, z0 - .16, z0, "t")
    letters(b, "metal-cream", w, BEAM, e0 + .25, z0 + .36, .47, .85, .05, fit=e1 - e0 - .5, space=.4)
    width = (c - a) / 2 - .62
    leaf(b, w, a + .56, 1, width, math.radians(84), 2.9, "metal-dark", tips=True, back=.1)
    leaf(b, w, c - .56, -1, width, math.radians(92), 2.9, "metal-dark", tips=True, back=.1)
    solar_lamp(b, w, a - 1.35, .9, 1.7)
    solar_lamp(b, w, c + 1.35, .9, -1.7)


def slate_wall(b, w, line, h, thick=.27, tile=.3):
    """Wall faced with slate along a line of (s, d) points; the face is on the right of the direction of travel.
    Every tile is a face of its own, in one of four tones, with the dark wall showing between them."""
    for p, q in zip(line, line[1:]):
        f = Wall(w.xy(*p), w.xy(*q))
        b.box("tile-slate-dark", f, 0, f.L, -thick, 0, 0, h, "b")
        rows = round(h / tile)
        for k in range(rows):
            z0, z1, x = h * k / rows + .006, h * (k + 1) / rows - .006, 0
            while x < f.L - .01:
                y = min(f.L, x + b.rng.uniform(.24, .5))
                y = f.L if f.L - y < .15 else y
                t = b.rng.random()
                m = "tile-slate-pale" if t > (.75 if k == rows - 1 else .985) else "tile-slate-dark" if t < .2 else "tile-slate-soft" if t < .5 else "tile-slate"
                b.face(m, f.p(x + .006, .012, z0), f.p(y - .006, .012, z0), f.p(y - .006, .012, z1), f.p(x + .006, .012, z1))
                x = y


def striped_kerb(b, w, line, piece=.75):
    """Low kerb in black and yellow lengths, 0.15 m high."""
    n = 0
    for p, q in zip(line, line[1:]):
        f = Wall(w.xy(*p), w.xy(*q))
        k = max(1, round(f.L / piece))
        for j in range(k):
            b.box(("paint-kerb-yellow", "paint-kerb-black")[n % 2], f, f.L * j / k, f.L * (j + 1) / k, -.16, 0, 0, .15, "b" if j in (0, k - 1) else "blr")
            n += 1


def visitor_gate(b, plan):
    """South gate, as filmed from University Road: bar gates between square white posts, a foot opening on the right,
    no beam; low slate walls on both sides, a name board at the left post and three flagpoles behind the left wall."""
    w, a, c = plan["wall"], plan["lanes"][0], plan["lanes"][-1]
    h, m = 2.4, "plaster-gatepost"
    mid = c - 1.32  # post between the road and the foot opening
    for s, half in ((a + .1, .27), (mid, .18), (c - .02, .18)):
        b.box(m, w, s - half, s + half, -.27, .27, 0, h, "b")
        b.box("concrete-dark", w, s - half - .01, s + half + .01, -.28, .28, 0, .18, "tb")
    # Two leaves of upright bars, each with a round plate near its free end, standing open along the road.
    x0, x1 = a + .42, mid - .1
    width = (x1 - x0) / 2 - .06
    for hinge, side, angle in ((x0, 1, 87), (x1, -1, 92)):
        t = math.radians(angle)
        leaf(b, w, hinge, side, width, t, 2.1, "metal-bars", tips=True, back=-.3)
        ds, dd = math.cos(t) * side, -math.sin(t)
        f = Wall(w.xy(hinge, -.3), w.xy(hinge + ds, -.3 + dd))
        ring = [(width * .86 + .21 * math.cos(k * math.pi / 6), 1.45 + .21 * math.sin(k * math.pi / 6)) for k in range(12)]
        b.face("metal-dark", *(f.p(s, .035, z) for s, z in ring))
        b.face("metal-dark", *(f.p(s, -.035, z) for s, z in ring[::-1]))
    leaf(b, w, mid + .24, 1, c - mid - .5, math.radians(90), 2.1, "metal-bars", tips=True, back=-.3)
    # Right wall: from the end post out to the corner of the boundary, round it, and on along University Road.
    local = [((x - w.a[0]) * w.u[0] + (y - w.a[1]) * w.u[1], (x - w.a[0]) * w.n[0] + (y - w.a[1]) * w.n[1]) for x, y in plan["ring"]]
    i = min(range(len(local)), key=lambda k: math.dist(local[k], (6, 23)))
    k0, k1 = local[i], local[(i + 1) % len(local)]
    u = unit(k0, k1)
    out = (-u[1], u[0])  # towards the road
    off, start = .52, (c - .3, .95)
    road = lambda s, d=off: (k0[0] + u[0] * s + out[0] * d, k0[1] + u[1] * s + out[1] * d)
    corner = (k0[0] - off, k0[1] + off)
    v = unit(start, corner)
    p, q, r = (corner[0] - v[0] * .8, corner[1] - v[1] * .8), road(.3), .8
    bend = [tuple((1 - t) ** 2 * p[j] + 2 * t * (1 - t) * corner[j] + t * t * q[j] for j in (0, 1)) for t in (.25, .5, .75)]
    end = 24.5
    slate_wall(b, w, [start, p, *bend, q, road(end)], h)
    f = Wall(w.xy(*start), w.xy(*p))  # sloping end next to the foot opening
    P = f.p
    b.face("tile-slate", P(-.5, 0, 0), P(0, 0, 0), P(0, 0, h))
    b.face("tile-slate", P(0, -.27, 0), P(-.5, -.27, 0), P(0, -.27, h))
    b.face("tile-slate-dark", P(-.5, -.27, 0), P(-.5, 0, 0), P(0, 0, h), P(0, -.27, h))
    f = Wall(w.xy(*road(0)), w.xy(*road(end)))
    for text, z, wide in (("NED UNIVERSITY", 1.42, 2.65), ("OF", 1.03, .4), ("ENGINEERING & TECHNOLOGY", .63, 4.75), ("KARACHI", .25, 1.35)):
        x = 7.4 - wide / 2 - .1  # pale cement smears round the letters: they make the words readable from the road
        while x < 7.4 + wide / 2:
            run = b.rng.uniform(.35, .8)
            e = min(x + run, 7.4 + wide / 2 + .1)
            b.box("tile-slate-pale", f, x, e, 0, .02, z - b.rng.uniform(.02, .08), z + .31 + b.rng.uniform(.02, .07), "k")
            x = e
        letters(b, "metal-letter-gold", f, text, 7.4 - wide / 2, z, .31, .02, .06, fit=wide, gap=.2, space=.6, stroke=.17)
    gear(b, f, end - 2.6, 1.3, .62, .012)
    # Lawn strip with a painted kerb in front of the wall on the road side.
    lawn = [road(.6), road(1.2, 3.4), road(end, 3.4), road(end)]
    b.polygon("lawn", geom.clean([w.xy(*x) for x in lawn]), .07)
    striped_kerb(b, w, [lawn[0], lawn[1], lawn[2], lawn[3]])
    # Left wall, lower, turning gently away from the gate; the board and the flagpoles.
    left = [(a - 16.5, 3.4), (a - 11, 2.9), (a - 6.5, 1.9), (a - 3.2, .5)]
    slate_wall(b, w, left, 1.5)
    striped_kerb(b, w, [(a - 16.5, 5.4), (a - 10.6, 4.9), (a - 6, 3.9), (a - 2.6, 2.3)])
    ground = [w.xy(*x) for x in left + [(a - 2.6, 2.15), (a - 6, 3.75), (a - 10.6, 4.75), (a - 16.5, 5.25)]]
    b.polygon("lawn", geom.clean(ground), .07)
    s, d = a - 1.35, .9
    for x in (-.55, .55):
        b.box("metal-white", w, s + x - .03, s + x + .03, d - .03, d + .03, 0, 2.05, "b")
    b.box("metal-white", w, s - .58, s + .58, d - .02, d + .02, 1.18, 2.08, "")
    b.box("paint-sign-green", w, s - .53, s + .53, d - .03, d + .03, 1.23, 2.03, "")
    letters(b, "paint-white", w, "VISITORS", s - .46, 1.71, .16, d + .03, .006, fit=.92, gap=.24, sides=False)
    letters(b, "paint-white", w, "GATE", s - .25, 1.38, .16, d + .03, .006, fit=.5, gap=.24, sides=False)
    for x in (4.4, 5.7, 7.0):
        b.box("concrete-raw", w, a - x - .18, a - x + .18, -.88, -.52, 0, .25, "b")
        b.cylinder("metal-white", w.xy(a - x, -.7), .045, .25, 7.2, 7, r1=.03)


def main():
    layout = campus.load()
    only = sys.argv[sys.argv.index("--") + 1:]
    for g in layout["gates"]:
        if only and g["id"] not in only:
            continue
        campus.reset()
        b = Kit(g["id"], COLOURS)
        plan = gate_plan(layout, g)
        {"gate-main": main_gate, "gate-south": visitor_gate, "gate-ku": karachi_gate}[g["id"]](b, plan)
        print(g["id"], "posts", [round(s, 1) for s in plan["posts"]], "across the road" if plan["skew"] else "on the boundary")
        finish(b)


if __name__ == "__main__":
    main()
