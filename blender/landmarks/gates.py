"""Campus gates. The main gate follows the videos (looks.json): one very long flat concrete beam on square posts,
a thick centre pier with a gear-shaped crest, white grid gates standing open, a foot opening and a slim post at the
right end, and green railings on a low wall towards the bank. The other two gates have not been seen: they are
plain, shorter versions.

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

LANE = 4.7  # from the middle of the road to the middle of a post
POST = .55
LEFT, FOOT, RAIL = 3.9, 2.1, 24.0  # main gate: panel bay on the left, foot opening on the right, railing beyond it
COLOURS = {"plaster-round": "#d6d0c4", "concrete-gate": "#c3b8a8", "plaster-post": "#d6d0c4", "concrete-panel": "#a89b8b"}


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
    end, d = min(ways, key=lambda w: math.dist(w[0], q))
    skew = abs(d[0] * line.u[1] - d[1] * line.u[0]) < .64
    if skew:
        u = (d[1], -d[0])  # across the road; the campus is on the left
        u = (-u[0], -u[1]) if u[0] * -d[1] + u[1] * d[0] > 0 else u
        w = Wall(q, (q[0] + u[0], q[1] + u[1]))
        return dict(wall=w, posts=[-LANE, LANE], lanes=[-LANE, LANE], skew=True, dir=d, q=q)
    w = Wall(q, (q[0] + line.u[0], q[1] + line.u[1]))
    at = sorted((e[0] - q[0]) * w.u[0] + (e[1] - q[1]) * w.u[1] for e, _ in ways)
    lanes = [at[0] - LANE] + [(a + b) / 2 for a, b in zip(at, at[1:])] + [at[-1] + LANE]
    posts = [lanes[0] - LEFT, *lanes, lanes[-1] + FOOT, lanes[-1] + FOOT + RAIL] if g["id"] == "gate-main" else lanes
    return dict(wall=w, posts=posts, lanes=lanes, skew=False, dir=d, q=q)


def leaf(b, w, hinge, side, width, angle, h=2.6):
    """White steel grid gate leaf, swung into the campus by angle (0 = closed). side: 1 opens towards +s."""
    a = w.xy(hinge, -.1)
    ds, dd = math.cos(angle) * side * width, -math.sin(angle) * width
    f = Wall(a, w.xy(hinge + ds, -.1 + dd))
    m, t = "metal-white", .03
    for s in (0, width / 2, width):
        b.box(m, f, s - t, s + t, -t, t, .12, h, "b")
    for z in (.14, h * .5, h - .06):
        b.box(m, f, 0, width, -t, t, z, z + .06, "lr")
    n = round(width / .17)
    for k in range(1, n):
        s = width * k / n
        b.box(m, f, s - .009, s + .009, -.009, .009, .2, h - .06, "tb")
    for k in range(1, 9):
        z = .2 + (h - .3) * k / 9
        if abs(z - h * .5) > .1:
            b.box(m, f, 0, width, -.008, .008, z - .008, z + .008, "lrb")
    b.box("metal-dark", f, width - .1, width + .02, -.05, .05, .02, .14, "")  # wheel
    b.box("metal-dark", f, width - .16, width - .06, -.05, .05, h * .46, h * .56, "")  # lock box
    for z in (.5, h - .5):
        b.box("metal-dark", f, -.06, .1, -.05, .05, z, z + .1, "")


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


def beam(b, w, a, c, half, z0, z1, piece=3.0):
    """Flat concrete beam cast in pieces with open joints, a drip edge below and a cap on top."""
    n = max(1, round((c - a) / piece))
    b.box("concrete-dark", w, a + .03, c - .03, -half + .04, half - .04, z0 + .03, z1, "")
    for k in range(n):
        x0, x1 = a + (c - a) * k / n + .012, a + (c - a) * (k + 1) / n - .012
        b.box("concrete-gate", w, x0, x1, -half, half, z0, z1, "")
        for d0, d1 in ((half - .1, half - .06), (-half + .06, -half + .1)):  # drip strips
            b.box("concrete-gate", w, x0, x1, d0, d1, z0 - .04, z0, "t")
    b.box("concrete-gate", w, a - .06, c + .06, -half - .06, half + .06, z1, z1 + .12, "")


def main_gate(b, plan):
    w, lanes = plan["wall"], plan["lanes"]
    z0, z1, half = 4.35, 5.75, .62
    left, foot = lanes[0] - LEFT, lanes[-1] + FOOT
    for k, s in enumerate(lanes):
        mid = 0 < k < len(lanes) - 1
        post(b, w, s, .95 if mid else .5, .72 if mid else .5, z0)
        if mid:
            gear(b, w, s, 3.15, .72, .72)
            b.box("plaster-post", w, s - .95, s + .95, half, half + .1, z0, z1 - .12, "k")
    post(b, w, left, .45, .45, z0)
    post(b, w, foot, .24, .24, z0)
    beam(b, w, left - .5, foot + .32, half, z0, z1)
    # Darker panel between the posts on the left, with a coping and board marks.
    a, c = left + .45, lanes[0] - .5
    b.box("concrete-panel", w, a, c, -.14, .14, 0, 3.5, "b")
    for k in range(1, 3):
        b.box("concrete-dark", w, a + (c - a) * k / 3 - .015, a + (c - a) * k / 3 + .015, -.146, .146, .3, 3.5, "tb")
    b.box("concrete-gate", w, a, c, -.22, .22, 3.5, 3.64, "lr")
    b.box("concrete-dark", w, a, c, -.18, .18, 0, .3, "b")
    # Lane gates: two leaves each, pushed open by slightly different angles.
    for k, (x0, x1) in enumerate(zip(lanes, lanes[1:])):
        h0, h1 = x0 + (.95 if k else .5) + .1, x1 - (.95 if k + 2 < len(lanes) else .5) - .1
        width = (h1 - h0) / 2 - .06
        leaf(b, w, h0, 1, width, math.radians((86, 92)[k % 2]))
        leaf(b, w, h1, -1, width, math.radians((90, 79)[k % 2]))
        # Worn steel stop and guide rail in the road.
        b.box("metal-dark", w, (h0 + h1) / 2 - .1, (h0 + h1) / 2 + .1, -.2, 0, 0, .05, "b")
    # Foot opening with one narrow leaf.
    leaf(b, w, lanes[-1] + .56, 1, FOOT - .24 - .62, math.radians(74), 2.2)
    b.box("concrete-gate", w, lanes[-1] + .5, foot - .24, -.3, .3, 0, .06, "b")
    # A pipe for the lamp cable and two flood lamps under the beam's edge.
    b.box("metal-pipe", w, lanes[0] + .1, lanes[0] + .14, .5, .54, .45, z0, "k")
    b.conduit(w, lanes[0] + .1, lanes[1] - .95, z0 - .06, .5, "metal-pipe")
    # Low wall with green railings towards the bank.
    r0, r1 = foot + .24, plan["posts"][-1]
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
            b.box("metal-green", w, x - .009, x + .009, -.009, .009, .7, 1.95, "tb")


def small_gate(b, plan):
    """Unseen gates: two plain posts, a thin beam and open leaves."""
    w, (a, c) = plan["wall"], (plan["lanes"][0], plan["lanes"][-1])
    for s in (a, c):
        post(b, w, s, .5, .45, 4.3)
    beam(b, w, a - .75, c + .75, .45, 4.3, 5.0)
    width = (c - a) / 2 - .65
    leaf(b, w, a + .6, 1, width, math.radians(88))
    leaf(b, w, c - .6, -1, width, math.radians(83))


def main():
    layout = campus.load()
    only = sys.argv[sys.argv.index("--") + 1:]
    for g in layout["gates"]:
        if only and g["id"] not in only:
            continue
        campus.reset()
        b = Kit(g["id"], COLOURS)
        plan = gate_plan(layout, g)
        (main_gate if g["id"] == "gate-main" else small_gate)(b, plan)
        print(g["id"], "posts", [round(s, 1) for s in plan["posts"]], "across the road" if plan["skew"] else "on the boundary")
        finish(b)


if __name__ == "__main__":
    main()
