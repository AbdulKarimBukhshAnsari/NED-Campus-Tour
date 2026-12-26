"""Campus gates: heavy square posts under one long flat beam, with the metal leaves standing open.

blender/run.sh blender/landmarks/gates.py     exports web/public/models/gate-*.glb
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


def unit(a, b):
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def gate_plan(layout, g):
    """Line of the gate (outside on the right-hand side), post positions on it, and whether it stands
    across a road that meets the boundary at a flat angle instead of on the boundary itself."""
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
        return dict(wall=w, posts=[-LANE, LANE], skew=True, dir=d, q=q)
    w = Wall(q, (q[0] + line.u[0], q[1] + line.u[1]))
    at = sorted((e[0] - q[0]) * w.u[0] + (e[1] - q[1]) * w.u[1] for e, _ in ways)
    posts = [at[0] - LANE] + [(a + b) / 2 for a, b in zip(at, at[1:])] + [at[-1] + LANE]
    return dict(wall=w, posts=posts, skew=False, dir=d, q=q)


def build(b, plan):
    w, posts = plan["wall"], plan["posts"]
    z0, z1 = 5.3, 6.5
    for s in posts:
        b.box("gate-stone", w, s - POST, s + POST, -POST, POST, 0, z0, "tb")
        b.box("dark-concrete", w, s - POST - .12, s + POST + .12, -POST - .12, POST + .12, 0, .7, "b")
        for z in (1.9, 3.1, 4.3):
            b.box("concrete", w, s - POST - .03, s + POST + .03, -POST - .03, POST + .03, z, z + .1, "")
    a, c = posts[0] - POST - .5, posts[-1] + POST + .5
    b.box("gate-stone", w, a, c, -.75, .75, z0, z1, "")
    b.box("dark-concrete", w, a - .15, c + .15, -.9, .9, z1, z1 + .22, "")
    b.box("dark-concrete", w, a + .6, c - .6, .75, .8, z0 + .3, z1 - .3, "k")  # plain name panel, no letters
    b.box("dark-concrete", w, a + .6, c - .6, -.8, -.75, z0 + .3, z1 - .3, "f")
    # Open metal leaves, folded back into the campus beside each lane.
    for k, s in enumerate(posts):
        sides = [1] * (k < len(posts) - 1) + [-1] * (k > 0)
        for side in sides:
            x = s + side * (POST - .1)
            leaf = Wall(w.xy(x, -POST - .15), w.xy(x, -POST - 3.75))
            for z in (.18, 1.2, 2.25):
                b.box("metal", leaf, 0, leaf.L, -.035, .035, z, z + .09, "")
            for j in range(13):
                p = leaf.L * j / 12
                b.box("metal", leaf, max(0, p - .02), min(leaf.L, p + .02), -.02, .02, .12, 2.5, "")


def main():
    layout = campus.load()
    for g in layout["gates"]:
        campus.reset()
        b = Kit(g["id"])
        plan = gate_plan(layout, g)
        build(b, plan)
        print(g["id"], "posts", [round(s, 1) for s in plan["posts"]], "across the road" if plan["skew"] else "on the boundary")
        finish(b)


if __name__ == "__main__":
    main()
