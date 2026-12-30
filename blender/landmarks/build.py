"""Hand-made landmark buildings, exported to web/public/models/<id>.glb.

blender/run.sh blender/landmarks/build.py                 all five
blender/run.sh blender/landmarks/build.py library,mosque  some of them
Shapes and colours follow research/looks.json; what is still assumed: looks.json beside this file.
Nothing below head height leaves the layout footprint.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Kit, Plan, finish  # noqa: E402  (sets up blender/lib)
import campus  # noqa: E402
import facade  # noqa: E402
import geom  # noqa: E402
import parts  # noqa: E402
from builder import Wall, edges  # noqa: E402
from detail import bed, bronze, letters, potted, seams, shopfront, shrub, tray  # noqa: E402
from facade import cut  # noqa: E402


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def along(w, q):
    """Distance along wall w of the point closest to q."""
    return (q[0] - w.a[0]) * w.u[0] + (q[1] - w.a[1]) * w.u[1]


def spread(a, c, bay):
    """Centres of equal bays between a and c."""
    n = max(1, round((c - a) / bay))
    return [a + (c - a) * (j + .5) / n for j in range(n)]


def free_wall(w, around, reach=1.8):
    """False for walls that stand against the building next door."""
    return all(around.clear(w, w.L * t, reach) for t in (.1, .3, .5, .7, .9))


# --- Administration Block ("White House") -----------------------------------------------------------
def applied(b, w, s0, s1, z0, z1, d, panes=2, frame="metal-bronze"):
    """Window on a wall at depth d that has no hole for it, as at the back of an open loggia."""
    P = w.p
    b.face("glass-window", P(s0, d + .01, z0), P(s1, d + .01, z0), P(s1, d + .01, z1), P(s0, d + .01, z1))
    for x0, x1, a, c in ((s0, s0 + .05, z0, z1), (s1 - .05, s1, z0, z1), (s0, s1, z0, z0 + .05), (s0, s1, z1 - .05, z1),
                         *((s0 + (s1 - s0) * k / panes - .025, s0 + (s1 - s0) * k / panes + .025, z0, z1) for k in range(1, panes))):
        b.box(frame, w, x0, x1, d, d + .06, a, c, "k")


def sideways(w, s, d0, d1, sign):
    """Wall line whose outside points along w (sign 1: to the right), for ramps that run beside a front."""
    return Wall(w.xy(s, d1), w.xy(s, d0)) if sign > 0 else Wall(w.xy(s, d0), w.xy(s, d1))


def admin_block(b, p, door, around):
    """The White House: long white three-storey front. The top storey stands forward as one long panel with deep-set windows
    and an open loggia in the middle; below it window pairs, a recess over a flat car porch, and flat hoods over the ground
    floor. Clad stair towers with stacked dark windows, a door and a ramp stand near both ends."""
    b.colours |= {"plaster-wall": "#e2e3de", "plaster-white": "#ebebe6", "plaster-tower": "#d3dbdf", "concrete-trim": "#cfcdc5", "metal-bronze": "#6a6660",
                  "concrete-seam": "#9aa3a6"}
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    L, e, D, base, fh = pl.L, .75, 44.6, .45, 3.4
    roof, floors = base + 3 * fh, [base + k * fh for k in range(3)]
    top = roof + .85
    F, B1, W = 5.0, 17.5, 11.5  # front line, back of the front block, wing width
    body = pl.poly((e, F), (L - e, F), (L - e, D), (L - e - W, D), (L - e - W, B1), (s0 + 5.5, B1), (s0 + 5.5, D - 8),
                   (s0 - 5.5, D - 8), (s0 - 5.5, B1), (e + W, B1), (e + W, D), (e, D))
    walls = edges(body)
    T, tw = .35, 4.6  # towers: distance from the end, width
    w, c, wall = walls[0], s0 - e, "plaster-wall"
    # Front wall up to the forward panel, with three window groups on each side and one more beside each tower.
    half = min(c, w.L - c) - (T + tw - e) - 2.9  # half length of the forward panel
    low, porch = floors[2] - .15, 2.9
    at = [c + g * x * half for g in (-1, 1) for x in (.29, .55, .82)]
    ends = [c - half - 1.35, c + half + 1.35]
    ops = [dict(s0=c - porch, s1=c + porch, z0=base, z1=base + 2.9, depth=2.0, kind="plain", fill="plaster-inside", reveal=wall),
           dict(s0=c - porch, s1=c + porch, z0=floors[1] + .55, z1=low - .15, depth=.95, kind="plain", fill="plaster-inside", reveal=wall)]
    for s in at + ends:
        for x in (-.72, .72):
            ops.append(bronze(b, w, s + x - .4, s + x + .4, base + .95, base + 2.1, .14, 0))
            ops.append(bronze(b, w, s + x - .4, s + x + .4, floors[1] + 1.0, floors[1] + 2.3, .14, 0))
        b.box("plaster-white", w, s - 1.5, s + 1.5, 0, .8, base + 2.35, base + 2.5, "k")
        b.box("concrete-trim", w, s - 1.5, s + 1.5, .7, .76, base + 2.32, base + 2.35, "kt")  # drip edge
    for s in ends:
        for z in (floors[1] + 2.42, floors[2] + 2.0):
            b.box("plaster-white", w, s - 1.3, s + 1.3, 0, .55, z, z + .12, "k")
    b.wall(wall, w, 0, low, ops)
    for a, k in ((0, c - half), (c + half, w.L)):  # upper wall beside the panel
        q = Wall(w.xy(a), w.xy(k))
        m = (ends[0] if a == 0 else ends[1]) - a
        b.wall(wall, q, low, top, [bronze(b, q, m - .6, m + .6, floors[2] + .95, floors[2] + 1.85, .14, 0)])
    # Forward panel.
    out = .4
    q = Wall(w.xy(c - half, out), w.xy(c + half, out))
    lg = dict(s0=half - porch, s1=half + porch, z0=floors[2] + .75, z1=roof - .15, depth=2.3, kind="plain", fill="plaster-inside", reveal=wall)
    holes = [lg]
    for s in at:
        x = s - c + half
        holes.append(dict(s0=x - .95, s1=x + .95, z0=floors[2] + .95, z1=floors[2] + 1.95, depth=.5, kind="plain", fill="glass-window", reveal=wall))
        for k in (-.95, -.33, .29, .89):
            b.box("metal-bronze", q, x + k, x + k + .06, -.5, -.44, floors[2] + .95, floors[2] + 1.95, "ktb")
        b.box("metal-bronze", q, x - .95, x + .95, -.5, -.45, floors[2] + .95, floors[2] + 1.01, "kblr")
    b.wall(wall, q, low, top, holes)
    b.box(wall, w, c - half, c + half, 0, out, low, top, "fkt")
    b.box("concrete-trim", w, c - half - .03, c + half + .03, -.05, out + .05, top - .1, top + .02, "k")
    b.box("concrete-trim", w, c - half, c + half, out, out + .04, low, low + .1, "k")
    for x in (-1.5, 0, 1.5):  # small upright windows at the back of the loggia
        applied(b, q, half + x - .3, half + x + .3, floors[2] + 1.0, roof - .75, -2.3, 1)
    b.box("plaster-white", q, half - porch, half + porch, -.12, .03, floors[2] + .68, floors[2] + .8, "")
    b.box("paint-ac", q, half - 1.9, half - 1.05, -1.9, -1.55, floors[2] + .8, floors[2] + 1.4, "")
    for x in (-2.0, -.7, .7, 2.0):  # four windows over the porch
        applied(b, w, c + x - .3, c + x + .3, floors[1] + 1.05, floors[1] + 2.4, -.95, 1)
    for x in (c - half * .28, c + half * .28):  # lamps on the parapet
        b.box("metal-dark", w, x - .13, x + .13, .1, .3, top + .1, top + .32, "")
        b.box("metal-dark", w, x - .02, x + .02, .18, .22, top, top + .1, "tb")
    # Entrance under the porch: three dark doors between piers.
    wide = (2 * porch - 4 * .45) / 3
    shopfront(b, w, c - porch, [("pier", .45)] + [q for _ in range(3) for q in (("door", wide), ("pier", .45))], base, base + .5, base + 2.35,
              base + 2.88, base + 2.89, -1.94, frame="metal-bronze", pier="concrete-trim", vents=False, pier_out=.16)
    for k in range(4):
        b.box("paving-steps", w, c - porch, c + porch, 0, 1.75 - .4 * k, base * k / 4, base * (k + 1) / 4, "kb")
    for s in (-porch - .16, porch):  # low side walls of the steps
        b.box("concrete-trim", w, c + s, c + s + .16, 0, 1.8, 0, base + .1, "kb")
    # Car porch: deep flat canopy on four heavy posts.
    f, wd = pl.w, 4.3
    b.box("concrete-trim", f, s0 - wd, s0 + wd, -F, -.45, 3.45, 4.2, "k")
    b.box("concrete-dark", f, s0 - wd + .05, s0 + wd - .05, -.5, -.44, 3.42, 3.45, "kt")
    b.box("roof-old", f, s0 - wd + .2, s0 + wd - .2, -F, -.65, 4.2, 4.206, "kflrb")
    for s in (-wd + .75, wd - .75):
        for d in (-1.35, -4.45):
            b.box("concrete-trim", f, s0 + s - .3, s0 + s + .3, d - .42, d + .42, 0, 3.45, "tb")
            b.box("concrete-dark", f, s0 + s - .33, s0 + s + .33, d - .45, d + .45, 0, .3, "b")
        potted(b, f.xy(s0 + s * .84, -3.0), 0, .2, .8)
    for s in (-1.5, 1.5):
        b.box("metal-white", f, s0 + s - .3, s0 + s + .3, -3.0, -2.4, 3.42, 3.45, "t")
    # Planting along the foot of the front.
    for a, k in ((T + tw - e + 2.2, c - 5.0), (c + 5.0, w.L - (T + tw - e) - 2.2)):
        bed(b, w, a, k, 0, 2.7, .16)
        n = round((k - a) / 1.55)
        for j in range(n):
            s = a + (k - a) * (j + .5) / n
            tall = b.rng.uniform(.8, 1.5)
            shrub(b, w.xy(s, .95 + .25 * (j % 2)), b.rng.uniform(.6, .85), tall, .08, ("leaf", "leaf-dark", "leaf", "leaf-lime")[j % 4], 7)
            if j % 2:
                shrub(b, w.xy(s + .5, 2.0), .48, .6, .08, ("leaf-lime", "leaf")[j % 4 == 1], 6)
    # Sides, courts and wing ends.
    for k in range(1, 12):
        w = walls[k]
        outer = k in (1, 11)
        if outer:
            near = (lambda y: y) if k == 1 else (lambda y, w=w: w.L - y)
            at = [near(14.6 + 2.8 * j) for j in range(9)]
            facade.window_wall(b, w, wall, 0, top, floors, at, 1.5, .95, 1.45, hood="slope", hood_out=.72, ac=.2, depth=.25, trim="plaster-white")
            if k == 11:  # tall outline with a round head and a climbing plant, seen on the end to the left of the front only
                m = near((B1 - F) / 2)
                b.arch_outline("concrete-trim", w, m - .75, m + .75, .3, top - 2.6, .16, .16)
                for j in range(4):
                    z = top - 2.7 + j * .28
                    b.box("concrete-trim", w, m - .75, m + .75, .03, .08, z, z + .05, "k")
                for j in range(13):
                    y = .3 + j * .56
                    g = max(.5, (1.5 - j * .07) * b.rng.uniform(.75, 1.1))
                    shrub(b, w.xy(m + b.rng.uniform(-.15, .15), .42 - g), g, 1.0, y, ("leaf-dark", "leaf")[j % 3 == 0], 7)
            facade.drains(b, w, [near(13.1), near(28.4)], roof)
            continue
        facade.window_wall(b, w, wall, 0, top, floors, parts.bays(w, 1.2, 1.2, 3.1), 1.5, .95, 1.45, hood="flat", hood_out=.5,
                           sills=w.L > 12, ac=.3)
        if w.L > 12:
            facade.drains(b, w, [.6, w.L - .6], roof)
    b.ring("concrete-dark", body, 0, .05, 0, .2, "kb")
    facade.flat_roof(b, wall, body, roof, top)
    # Stair towers: panel joints, one small window on top, two tall dark ones, the door below; tall green glass on the inner side.
    h, fwd = top + 2.0, 1.9
    for n, t0 in enumerate((T, L - T - tw)):
        q = pl.rect(t0, t0 + tw, F - fwd, F - fwd + tw)
        inner = 1 if n == 0 else 3
        for k, w in enumerate(edges(q)):
            zs = [.0, 2.75, 5.75, 8.75, h - .75]
            if k == 0:
                x0 = 1.35 if n == 0 else tw - 1.35 - 1.6
                ops = [dict(s0=x0, s1=x0 + 1.6, z0=z, z1=z1, depth=.3, kind="plain", fill="glass-dark", reveal="plaster-tower") for z, z1 in ((3.3, 5.3), (6.3, 8.3))]
                ops.append(bronze(b, w, x0 + .15, x0 + 1.45, h - 2.45, h - 1.45, .25, 0))
                ops.append(dict(s0=x0, s1=x0 + 1.6, z0=base, z1=2.6, kind="door", fill="glass-dark", cols=2, depth=.35, frame="metal-alu"))
                b.wall("plaster-tower", w, 0, h, ops)
                for z, z1 in ((3.3, 5.3), (6.3, 8.3)):
                    for x in (x0, x0 + 1.55):
                        b.box("metal-bronze", w, x, x + .05, -.3, -.22, z, z1, "ktb")
                    b.box("metal-bronze", w, x0, x0 + 1.6, -.3, -.24, z + 1.45, z + 1.5, "klr")
                seams(b, w, 0, x0, 0, h, (), zs[1:])
                seams(b, w, x0 + 1.6, tw, 0, h, (), zs[1:])
                seams(b, w, x0, x0 + 1.6, 2.75, h, (), [5.75, 8.75, h - .75])
                # Landing with steps on one side and a railed ramp on the other.
                g = 1 if n == 0 else -1
                a = x0 - .2 if g > 0 else x0 + 1.8
                lo_s, hi_s = sorted((a, a + g * 2.0))
                b.box("paving-steps", w, lo_s, hi_s, 0, 1.45, 0, base, "kb")
                for j in range(2):
                    b.box("paving-steps", w, lo_s, hi_s, 1.45, 1.45 + .32 * (2 - j), base * j / 3, base * (j + 1) / 3, "kb")
                r = sideways(w, a + g * 2.0, .1, 1.4, g)
                b.ramp(r, 0, r.L, 0, 3.4, base, "concrete-dark")
                P = r.p
                b.face("paving-steps", P(.08, 3.35, .035), P(r.L - .08, 3.35, .035), P(r.L - .08, 0, base + .012), P(.08, 0, base + .012))
                for x in (.06, r.L - .06):
                    b.slope_rail(r, x, .1, base, 3.3, .03, .85)
                    b.slope_rail(r, x, 1.7, base * .5, 1.75, base * .5, .85)
                continue
            ops = []
            if k == inner:
                x0, x1 = (.12, fwd - .12) if n == 0 else (tw - fwd + .12, tw - .12)
                ops.append(dict(s0=x0, s1=x1, z0=.9, z1=h - 1.0, rows=9, cols=2, fill="glass-green-tall", reveal="plaster-tower", frame="metal-dark", depth=.12))
            b.wall("plaster-tower", w, roof if k == 2 else 0, h, ops)
            if k != 2:
                if k == inner:
                    seams(b, w, *((fwd, tw) if n == 0 else (0, tw - fwd)), 0, h, (), zs[1:])
                else:
                    seams(b, w, 0, tw, 0, h, (tw / 2,), zs[1:])
        b.polygon("roof-flat", q, h)
        b.ring("plaster-white", q, -.25, .08, h, h + .3, "")
    # Courts: paving with lawns and round shrubs.
    for x0, x1 in ((e + W, s0 - 5.5), (s0 + 5.5, L - e - W)):
        b.polygon("paving-pavers", pl.rect(x0, x1, B1, D), .04)
        b.polygon("lawn", pl.rect(x0 + 1.4, x1 - 1.4, B1 + 1.6, D - 1), .08)
        for y in range(4):
            shrub(b, pl.pt((x0 + x1) / 2 + (-1) ** y * 1.6, B1 + 4 + y * 5), 1.0, 1.7, .05, "leaf", 7)
    # Roof: white stair block behind the loggia with a plain wooden door, and a white screen wall to its right.
    block = pl.rect(s0 - 6.2, s0 + 1.6, F + 3.6, F + 9.5)
    for k, w in enumerate(edges(block)):
        door_here = [dict(s0=w.L - 2.2, s1=w.L - 1.2, z0=roof + .1, z1=roof + 2.2, kind="door", fill="wood-plain", cols=1, depth=.12)] if k == 0 else []
        b.wall("plaster-white", w, roof, roof + 3.2, door_here)
    facade.flat_roof(b, "plaster-white", block, roof + 2.8, roof + 3.2)
    b.cylinder("metal-pipe", pl.pt(s0 - 5, F + 5), .03, roof + 2.8, roof + 6.2, 5)
    b.box("plaster-white", pl.w, s0 + 3.4, s0 + 9, -F - 8.2, -F - 8.0, roof, roof + 2.6, "b")
    b.box("plaster-white", pl.w, s0 + 3.4, s0 + 3.6, -F - 8.0, -F - 4.6, roof, roof + 3.0, "b")
    taken = [(pl.pt(s0 - 2.3, F + 6.5), 5.4), (pl.pt(s0 + 6, F + 6.5), 4.2), *((pl.pt(t0 + tw / 2, F + .4), 4.0) for t0 in (T, L - T - tw))]
    facade.clutter(b, body, roof, stairs=0, tanks=("lying", "lying"), vents=6, acs=6, solar=20, taken=taken)


# --- Library ---------------------------------------------------------------------------------------
def library(b, p, door, around):
    """Cream walls with a deep projecting band at the second floor and another at the roof, windows in threes with bronze
    frames and a diamond mesh, long raised trays over the lower ones. The entrance is a low porch below a grey beam with
    raised letters; the floors above it stand back behind a small terrace."""
    b.colours |= {"plaster-white": "#e9e6dc", "concrete-trim": "#cfc9bb", "metal-bronze": "#6d5f4e", "paint-screen": "#b2434d", "paving-steps": "#b4b0a7",
                  "metal-letter-dark": "#56605c", "plaster-inside": "#e3d492"}
    base, wall = .6, "plaster-wall"
    body = geom.offset(p, -.65)
    front, _ = geom.nearest_edge(p, door)
    band, roof, top = (6.6, 7.85), 10.55, 11.35
    fr = edges(body)[front]
    back = 3.3  # how far the upper floors stand back over the entrance
    upper = geom.shift_edge(body, front, -back)
    porch_top = 4.4

    def windows(w, rows, piers):
        """Window rows of one wall: three narrow ones and a wider one in each stretch."""
        n = max(1, round(w.L / 8.4))
        u, ops, groups = w.L / n, [], []
        for k in range(n):
            if u > 5.4:
                g = [(.16, 1.05), (.35, 1.05), (.54, 1.05), (.84, 1.25)]
            else:
                g = [(.3, 1.05), (.7, 1.05)]
            groups.append([(u * (k + x), ww) for x, ww in g])
        for g in groups:
            for s, ww in g:
                for z0, z1 in rows:
                    ops.append(bronze(b, w, s - ww / 2, s + ww / 2, z0, z1, .13, .19 if z0 < 4 else .24, 2, fill="glass-window"))
                if piers:
                    for x in (s - ww / 2 - .2, s + ww / 2 + .02):
                        b.box("concrete-trim", w, x, x + .18, 0, .2, 0, band[0], "ktb")
            if not piers and rows[0][0] < 2:
                a, c = g[0][0] - g[0][1] / 2 - .5, g[-1][0] + g[-1][1] / 2 + .3
                tray(b, w, max(.1, a), min(w.L - .1, c), 2.62, 2.95, .55, "concrete-trim")
        return ops

    north = max(range(len(p)), key=lambda i: edges(p)[i].n[1] - edges(p)[i].n[0] if edges(p)[i].L > 12 else -9)  # side towards the mosque road
    south = max(range(len(p)), key=lambda i: -edges(p)[i].n[1] + (edges(p)[i].n[0] > 0) * .3 if edges(p)[i].L > 12 else -9)
    lower, high = [(1.0, 2.35), (4.75, 6.4)], [(8.35, 9.75)]
    beside = ((front - 1) % len(p), (front + 1) % len(p))
    for i, w in enumerate(edges(body)):
        if i == front:
            continue
        open_side = free_wall(w, around) and w.L > 3
        long = open_side and w.L > 3
        # The two walls beside the entrance end at the terrace; above it the set-back upper walls take over.
        rows, h = (lower[:1], porch_top) if i in beside else (lower, band[0] + .1)
        b.wall(wall, w, 0, h, windows(w, rows, i in (north, south)) if long else [])
        b.box("concrete-dark", w, 0, w.L, 0, .04, 0, .25, "kb")
    for i, w in enumerate(edges(upper)):
        z0 = 4.0 if i == front else porch_top if i in beside else band[0]
        ops = []
        if i == front:  # three windows over the terrace
            ops = [bronze(b, w, w.L * x - .55, w.L * x + .55, 5.05, 6.35, .13) for x in (.32, .5, .68)]
        if free_wall(w, around) and w.L > 3:
            ops += windows(w, (lower[1:] if i in beside else []) + high, False)
        b.wall(wall, w, z0, roof + .1, ops)
        for x in ([.35, w.L - .35] if w.L > 12 else [.35] if w.L > 6 and i != front else []):
            if free_wall(w, around):
                if i != front and i not in beside:
                    b.box("metal-white", w, x - .05, x + .05, .05, .15, .1, band[0], "ktb")
                b.box("metal-white", w, x - .05, x + .05, .05, .15, band[1], roof - .5, "ktb")
        if w.L > 6 and free_wall(w, around):
            for x in (w.L * .37, w.L * .8):  # short spouts through the bands
                b.box("metal-white", w, x - .05, x + .05, .5, .82, band[0] + .52, band[0] + .62, "k")
            q = b.rng.uniform(.45, .7) * w.L
            b.conduit(w, max(.3, q - 2.2), q, 8.12, 0, "metal-pipe")
    eave = geom.offset(upper, .55)
    b.ring("plaster-wall", eave, -.55, 0, band[0], band[1], "k")
    b.ring("concrete-trim", eave, -.02, .05, band[0], band[0] + .13, "k")
    b.ring("concrete-trim", eave, -.12, .03, band[1], band[1] + .07, "")
    b.ring("plaster-wall", eave, -.55, 0, roof - .5, top, "kt")
    b.ring("concrete-trim", eave, -.02, .05, roof - .5, roof - .37, "k")
    facade.flat_roof(b, wall, eave, roof, top, out=.03)
    # Porch: side walls, back wall, roof terrace, and the name on the beam.
    w, L = fr, fr.L
    hs, ramp = (L - 9.0) / 2, 1.45
    x0, x1 = hs, L - hs  # the opening
    b.wall(wall, w, 0, porch_top - .1, [dict(s0=x0, s1=x1, z0=0, z1=3.25, depth=back, kind="plain", fill="plaster-inside", reveal=wall)])
    P = w.p
    b.face("plaster-white", P(x0, -back, 3.24), P(x1, -back, 3.24), P(x1, 0, 3.24), P(x0, 0, 3.24))
    b.box("concrete-beam", w, x0 - .12, x1 + .12, -.4, .5, 3.25, porch_top, "k")
    b.box("plaster-white", w, x0 - .16, x1 + .16, -.45, .54, porch_top, porch_top + .06, "k")
    b.box("concrete-seam", w, x0 - .1, x1 + .1, .36, .4, 3.235, 3.25, "tk")
    letters(b, "metal-letter-dark", w, "ENGR. ABUL KALAM LIBRARY", x0 + .85, 3.63, .43, .5, .05, fit=7.3, space=.6, gap=.2)
    b.box("roof-old", w, 0, L, -back, -.2, 4.0, 4.03, "kflrb")
    for a, c in ((0, .15), (L - .15, L)):
        b.box(wall, w, a, c, -back, 0, 4.0, porch_top, "bk")
    b.box(wall, w, 0, L, -.15, 0, porch_top - .11, porch_top, "b")
    for s in (x0 + .35, x1 - .35):  # round spot lamps at both ends of the beam
        b.box("metal-frame", w, s - .07, s + .07, .5, .56, 3.72, 3.86, "k")
        b.cylinder("metal-white", w.xy(s, .62), .075, 3.6, 3.78, 8, bottom=True)
    b.box("metal-frame", w, L * .54, L * .54 + .42, -.1, .02, porch_top + .16, porch_top + .46, "")  # flood lamp
    b.box("metal-dark", w, L * .54 + .19, L * .54 + .23, -.06, -.02, porch_top, porch_top + .16, "tb")
    for s in (L * .72, L * .9):  # units on the terrace
        b.box("paint-ac", w, s, s + .85, -1.5, -1.15, 4.1, 4.75, "")
        b.face("metal-dark", *(P(s + .33 + .22 * math.cos(k * math.pi / 4), -1.145, 4.42 + .22 * math.sin(k * math.pi / 4)) for k in range(8)))
    # Steps, landing, glazing and the ramp at the right end.
    r0, g = x1 - ramp, -1.75
    for k in range(4):
        b.box("paving-steps", w, x0 + 1.0, r0 - .12, g - .1, -.12 - .33 * k, base * k / 4, base * (k + 1) / 4, "kb")
        b.box("concrete-seam", w, x0 + 1.0, r0 - .12, -.121 - .33 * k, -.112 - .33 * k, base * (k + 1) / 4 - .035, base * (k + 1) / 4 - .02, "kblrt")
    b.box("paving-steps", w, r0 - .12, r0, g - .1, -.05, 0, base + .02, "kb")
    b.box("paving-steps", w, r0, x1, -back, -2.35, 0, base, "kbl")
    b.face("paving-steps", P(r0, .3, .02), P(x1, .3, .02), P(x1, -2.35, base), P(r0, -2.35, base))
    b.face("paving-steps", P(r0, .3, 0), P(r0, .3, .02), P(r0, -2.35, base), P(r0, -2.35, 0))
    b.box("paving-steps", w, x0, x1, -.13, .012, 0, .014, "kb")
    b.box("concrete-dark", w, L * .36, L * .36 + 1.5, -.1, .5, .012, .03, "kb")  # door mat in front of the steps
    for z in (.88, .6, .32):  # steel handrail beside the ramp, with posts
        b.beam("metal-frame", P(r0 - .06, -2.2, base + z), P(r0 - .06, .25, .05 + z), .024 if z > .8 else .014)
    for d in (-2.2, -1.4, -.55, .25):
        z = base + (.05 - base) * (d + 2.2) / 2.45
        b.box("metal-frame", w, r0 - .083, r0 - .037, d - .023, d + .023, min(z, base) - .02, z + .88, "tb")
    shopfront(b, w, x0 + .02, [("pane", 1.75), ("pane", 1.55), ("door", 1.7), ("pane", r0 - x0 - 5.04)], base, base + .45, base + 2.2, 3.2, 3.24, g,
              frame="metal-white", low="metal-white", vents=False)
    b.box("metal-white", w, r0 - .06, r0 + .02, g - .08, g + .05, base, 3.24, "tb")
    b.face("glass-window", P(r0, g, base), P(r0, -back, base), P(r0, -back, 3.24), P(r0, g, 3.24))
    applied(b, w, r0 + .25, x1 - .3, base + .6, base + 2.1, -back + .02, 2)
    b.lattice(w, r0 + .3, x1 - .35, base + .65, base + 2.05, -back + .09, .3, "metal-bronze", .008)
    b.box("wood-plain", w, x1 - .05, x1, -3.15, -2.4, base, base + 2.1, "krb")  # door at the end of the ramp
    b.box("plaster-cream", w, x0 + .02, x0 + 1.0, g + .06, .05, 0, .85, "kb")  # planter to the left of the steps
    b.box("roof-bed", w, x0 + .12, x0 + .9, g + .1, -.05, .85, .856, "kflrb")
    for d in (-.45, -1.2):
        potted(b, w.xy(x0 + .5, d), .5, .22, 1.3, "fan")
    b.downpipe(w, L - hs * .45, porch_top - .3, d=.03, mat="metal-white")
    # Roof: a large block with a wide cap, a stair head at the north end, blocks of solar panels.
    u = geom.main_dir(eave)
    m = lerp(p[0], p[3], .42)
    taken = []
    if geom.rect_fits(eave, m, u, 4.2, 3.4, .8):
        b.free_box(wall, m, u, 4.0, 3.2, roof, roof + 2.0, "bt")
        b.free_box("concrete-trim", m, u, 4.5, 3.7, roof + 2.0, roof + 2.35, "")
        taken.append((m, 5.6))
    nw = edges(eave)[north]
    b.box(wall, nw, .1, 4.3, -5.2, -.05, roof, top + 1.7, "b")
    b.box("concrete-trim", nw, -.0, 4.4, -5.3, .02, top + 1.7, top + 1.84, "")
    for k in range(4):  # upright slits of the stairs
        b.box("paint-hole", nw, .8 + .8 * k, 1.0 + .8 * k, -.05, -.04, roof + .9, roof + 2.4, "kb")
    taken.append((nw.xy(2.2, -2.6), 3.6))
    facade.clutter(b, eave, roof, stairs=0, tanks=("lying",), vents=6, acs=5, solar=16, near=m, taken=taken)
    # Memorial on the forecourt, to the left of the steps: four red-pink fins with framed plaques between them. It stands
    # against the low wing next door, outside the library's own outline.
    b.yard = len(b.v)
    wing = next((q for q in around.others if min(math.dist(v, p[front]) for v in q) < 2.5), None)
    if wing:
        f = max(edges(wing), key=lambda e: e.L > 5 and sum(x * y for x, y in zip(e.n, w.u)))
        end = f.L - 2.0
        for k in range(4):
            s = end - 3.9 + 1.3 * k
            b.box("paint-screen", f, s - .15, s + .15, 0, .72, 0, 3.0, "kb")
            if k == 3:
                continue
            b.box("plaster-cream", f, s + .15, s + 1.15, .1, .5, 2.55, 2.8, "klr")
            b.box("plaster-cream", f, s + .22, s + 1.08, .12, .22, 1.05, 2.4, "k")
            b.box("tile-panel", f, s + .29, s + 1.01, .22, .235, 1.12, 2.33, "k")
            shrub(b, f.xy(s + .65, .42), .36, .55, 0, ("leaf", "leaf-dark")[k % 2], 8)


def library_circulation(b, p, door, around):
    """Circulation building: two storeys, long bands of windows, a large plain flat roof with rows of vents."""
    base, fh, wall = .4, 3.5, "plaster-wall"
    body = geom.offset(p, -.6)
    front, _ = geom.nearest_edge(p, door)
    floors, roof = [base, base + fh], base + 2 * fh
    top = roof + .75
    for i, w in enumerate(edges(body)):
        s0, ops, m = along(w, door), [], .9
        if free_wall(w, around) and w.L > 5:
            gap = [(s0 - 3.4, s0 + 3.4)] if i == front else []
            for k, z in enumerate(floors):
                for x0, x1 in cut(m, w.L - m, gap if k == 0 else [], 1.5):
                    n = max(1, round((x1 - x0) / 4.6))
                    for j in range(n):
                        a, c = x0 + (x1 - x0) * j / n + .16, x0 + (x1 - x0) * (j + 1) / n - .16
                        ops.append(dict(s0=a, s1=c, z0=z + 1.0, z1=z + 2.5, depth=.28, ajar=b.rng.random() < .35, frame="metal-bronze"))
                        if k == 0:  # upright piers between the bays, from the ground to the roof band
                            for x in ([a - .16] if j else [a - .16, x1]):
                                b.box("concrete-trim", w, x - .17, x + .17, 0, .22, 0, roof - .15, "ktb")
                        if b.rng.random() < .3:
                            b.ac(w, a + b.rng.uniform(.7, c - a - .7), z + .22)
                    parts.shade(b, "concrete-trim", w, x0, x1, z + 2.72, .75, .13)
                    b.box("concrete-trim", w, x0, x1, 0, .1, z + .9, z + 1.0, "k")
            b.box("concrete-trim", w, 0, w.L, 0, .12, floors[1] - .35, floors[1] - .05, "k")
            facade.drains(b, w, [.45, w.L - .45] + ([w.L * .5 + 5.1] if w.L > 30 else []), roof, .16)
        if i == front:
            ops.append(dict(s0=s0 - 1.6, s1=s0 + 1.6, z0=base, z1=base + 2.7, kind="door", fill="glass-window", cols=3, depth=.5))
            for x in (-2.6, 2.6):
                ops.append(dict(s0=s0 + x - .6, s1=s0 + x + .6, z0=base + .5, z1=base + 2.7, depth=.3))
        b.wall(wall, w, 0, top, ops)
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, base - .06, "kb")
        if i == front:
            parts.canopy(b, "concrete-trim", w, s0 - 3.3, s0 + 3.3, .9, base + 2.85, .3)
            for k in range(2):
                b.box("paving-steps", w, s0 - 2.6, s0 + 2.6, 0, .58 - .28 * k, base * k / 2, base * (k + 1) / 2, "kb")
    b.ring("concrete-trim", body, 0, .3, roof - .15, roof, "k")
    facade.flat_roof(b, wall, body, roof, top)
    # Rows of small vents.
    sp = parts.RoofSpace(body, b.rng)
    parts.stair_head(b, sp, roof, wall, "concrete-trim", near=p[7])
    c = sp.take(1.35, .8, near=p[8])
    if c:
        b.lying_tank(c, sp.u, roof)
    u, v = sp.u, (-sp.u[1], sp.u[0])
    m = (sum(q[0] for q in body) / len(body), sum(q[1] for q in body) / len(body))
    for i in range(-6, 7):
        for j in (-6.5, -1.5, 3.5, 8.5):
            q = (m[0] + u[0] * i * 3.4 + v[0] * j, m[1] + u[1] * i * 3.4 + v[1] * j)
            if geom.inside(body, q) and geom.edge_dist(body, q) > 1 and all(math.dist(q, k) > r + .4 for k, r in sp.used):
                b.vent(q, u, roof, .42)


# --- Auditorium ------------------------------------------------------------------------------------
PLAZA = (.53, -.85)  # the hall closes the north-west side of the fountain plaza, so its front looks south-east


def hall_outline(p):
    """The footprint from the layout. A placeholder with few corners gets cut corners and a front of three facets that
    form a shallow bow; a measured outline is used as it is."""
    if len(p) > 6:
        return [tuple(q) for q in p]
    n = len(p)
    f = max(range(n), key=lambda i: sum(x * y for x, y in zip(Wall(p[i], p[(i + 1) % n]).n, PLAZA)))
    out = []
    for i in range(n):
        a, c, d = p[i - 1], p[i], p[(i + 1) % n]
        if i == f:  # start of the front: the side turns slightly back
            w = Wall(c, d)
            out += [lerp(c, a, .1), w.xy(0, -1.3) if w.L < 14 else w.xy(w.L * .03, -1.6), w.xy(w.L * .34), w.xy(w.L * .66),
                    w.xy(w.L, -1.3) if w.L < 14 else w.xy(w.L * .97, -1.6)]
        elif i == (f + 1) % n:
            out.append(lerp(c, d, .1))
        else:
            out += [lerp(c, a, min(.4, 3.0 / math.dist(a, c))), lerp(c, d, min(.4, 3.0 / math.dist(c, d)))]
    return geom.clean(out)


def auditorium(b, p, door, around):
    """Plain many-sided mass that leans out over a set-back glass ground floor. The front towards the plaza is a shallow bow
    of three facets: cream, a narrow grey one between cream ribs, cream. Behind it: a deep sloping soffit with lamps, two
    slab columns, a tiled terrace with steps and planting beds, and a white-framed glass front in bays between pilasters."""
    b.colours |= {"plaster-cream": "#dacda0", "concrete-panel": "#aca28d", "paint-column": "#b9c7d1", "plaster-side": "#c3cdd6",
                  "plaster-wall": "#d3c6a0", "concrete-soffit": "#aeaab0", "paving-steps": "#c4bcae"}
    fan = hall_outline(p)
    m = len(fan)
    low, knee, top, base = 3.95, 6.0, 10.9, .42
    face = [sum(x * y for x, y in zip(w.n, PLAZA)) for w in edges(fan)]
    mid = max(range(m), key=lambda i: face[i])
    front = [(mid - 1) % m, mid, (mid + 1) % m]
    lo, body, hi = geom.offset(fan, -.3), geom.offset(fan, -.1), geom.offset(fan, .15)
    waist = knee + 1.5  # above it the walls are almost upright; below it both ends of the front are cut back
    lo[front[0]] = Wall(lo[front[0]], lo[mid]).xy(1.0)
    e = (front[2] + 1) % m
    lo[e] = Wall(lo[e], lo[front[2]]).xy(1.0)
    # Outline of the ground floor: far back behind the three facets, close to the edge elsewhere.
    deep, near = geom.offset(fan, -4.7), geom.offset(fan, -1.0)
    inner = {i: deep[i] if i in front or i == (front[2] + 1) % m else near[i] for i in range(m)}
    ends = (front[0], (front[2] + 1) % m)  # vertices where the glass front ends
    # Upper mass, soffit, joints.
    for i in range(m):
        j = (i + 1) % m
        skin = "concrete-panel" if i == mid else "plaster-cream" if i in front else "plaster-wall"
        q0, q1 = (deep if i in front else near)[i], (deep if i in front else near)[j]
        c0, c1 = lerp(q0, lo[i], .22), lerp(q1, lo[j], .22)
        za, zb = low, low + .1  # almost level by the glass, then rising to the edge
        b.face("concrete-soffit", (*q0, za), (*q1, za), (*c1, zb), (*c0, zb))
        b.face("concrete-soffit", (*c0, zb), (*c1, zb), (*lo[j], knee), (*lo[i], knee))
        b.face(skin, (*lo[i], knee), (*lo[j], knee), (*body[j], waist), (*body[i], waist))
        b.face(skin, (*body[i], waist), (*body[j], waist), (*hi[j], top), (*hi[i], top))
        b.wall(skin, Wall(hi[i], hi[j]), top, top + .6)
        if i in front:  # lamps let into the soffit, in two rows
            n = 1 if i == mid else 4
            for k in range(n):
                for f in (.3, .68):
                    t = (k + .5) / n
                    q = lerp(lerp(c0, c1, t), lerp(lo[i], lo[j], t), f)
                    z = zb + (knee - zb) * f - .012
                    b.face("paint-hole", *((q[0] + .11 * math.cos(a * math.pi / 4), q[1] + .11 * math.sin(a * math.pi / 4), z - .02) for a in range(8, 0, -1)))
            continue
        w, k = Wall(body[i], body[j]), max(1, round(math.dist(lo[i], lo[j]) / 4.2))
        for x in range(1, k):  # a few wide cast joints on the sides
            q0, q1 = lerp(body[i], body[j], x / k), lerp(hi[i], hi[j], x / k)
            o, du = (w.n[0] * .014, w.n[1] * .014), (w.u[0] * .015, w.u[1] * .015)
            b.face("concrete-trim", (q0[0] - du[0] + o[0], q0[1] - du[1] + o[1], waist), (q0[0] + du[0] + o[0], q0[1] + du[1] + o[1], waist),
                   (q1[0] + du[0] + o[0], q1[1] + du[1] + o[1], top), (q1[0] - du[0] + o[0], q1[1] - du[1] + o[1], top))
    for c in ends:  # the recess has an end wall that runs out to the edge: close the soffit there
        q, r = deep[c], near[c]
        b.face("concrete-soffit", (*q, low), (*r, low), (*lo[c], knee))
        b.face("concrete-soffit", (*q, low), (*lo[c], knee), (*r, low))
    w0, w1 = Wall(lo[mid], lo[(mid + 1) % m]), Wall(hi[mid], hi[(mid + 1) % m])
    for a0, a1, c0, c1 in ((0, .2, 0, .2), (w0.L - .2, w0.L, w1.L - .2, w1.L)):  # cream ribs beside the grey panel
        P, Q = w0.p, w1.p
        b.face("plaster-cream", P(a0, .14, knee - .02), P(a1, .14, knee - .02), Q(c1, .14, top), Q(c0, .14, top))
        for s, c, out in ((a0, c0, False), (a1, c1, True)):
            q = [P(s, .14, knee - .02), P(s, 0, knee - .02), Q(c, 0, top), Q(c, .14, top)]
            b.face("plaster-cream", *(q if out else q[::-1]))
        b.box("plaster-cream", w1, c0, c1, 0, .14, top, top + .6, "k")
    b.ring("concrete-trim", lo, -.02, .05, knee - .06, knee + .02, "k")  # drip edge
    facade.flat_roof(b, "plaster-wall", hi, top, top + .6, out=.06)
    # Roof: the small block over the front with a slim mast.
    c = w1.xy(w1.L / 2, -2.2)
    b.free_box("plaster-wall", c, w1.u, .45, .45, top, top + 1.2)
    b.free_box("concrete-trim", c, w1.u, .55, .55, top + 1.2, top + 1.3, "")
    b.cylinder("metal-pipe", c, .035, top + 1.3, top + 4.2, 5)
    # Glass front: bays of white-framed glass between pilasters, louvres on top, three pairs of doors.
    for i in front:
        w = Wall(deep[i], deep[(i + 1) % m])
        L = w.L
        if i == mid:
            side = (L - 2 * .42 - 1.7) / 2
            panels = [("pier", .42), ("pane", side), ("door", 1.7), ("pane", side), ("pier", .42)]
        else:  # from the outer end: two panes, pilaster, three panes, doors, three panes
            wide = (L - .42 - 1.7 - .1) / 8
            panels = [("pane", wide), ("pane", wide), ("pier", .42), ("pane", wide), ("pane", wide), ("pane", wide), ("door", 1.7),
                      ("pane", wide), ("pane", wide), ("pane", wide)]
            panels = panels if i == front[0] else panels[::-1]
        shopfront(b, w, 0 if i != front[2] else .1, panels, base, base + .75, base + 2.38, base + 2.82, low + .02, 0, frame="metal-white")
        # Clay pots against the low wall.
        free = [L * f for f in (.16, .3, .42, .76, .9)] if i == front[0] else [L * f for f in (.1, .22, .58, .7, .86)] if i == front[2] else [.5, L - .5]
        for k, s in enumerate(free):
            potted(b, w.xy(s, .5 + .1 * (k % 2)), base, .19 + .03 * (k % 3), (.75, 1.05, .9)[k % 3], ("bush", "fan", "bush")[(k + i) % 3])
    # Walls: white end walls of the recess, plain cream sides. Nobody has filmed the back, so it has no windows.
    for c, n in ((ends[0], -1), (ends[1], 1)):
        w = Wall(near[c], deep[c]) if n < 0 else Wall(deep[c], near[c])
        b.wall("plaster-side", w, 0, low + .05)
        b.box("plaster-back", w, 0, w.L, 0, .03, base, base + .95, "kb")
    for i in range(m):
        if i in front:
            continue
        w = Wall(near[i], near[(i + 1) % m])
        b.wall("plaster-wall", w, 0, low + .2)
        b.box("concrete-trim", w, 0, w.L, 0, .04, 1.3, 1.36, "k")  # painted dado line
        b.box("concrete-dark", w, 0, w.L, 0, .04, 0, .3, "kb")
    for c in ends:  # pale fin at the outer end of each recess
        w = Wall(near[c], lo[c])
        b.free_box("plaster-side", near[c], (w.n[0], w.n[1]), .19, .3, 0, low + .45, "b")
    # Terrace with its steps and planting beds, all within the outline of the mass above.
    edge = geom.offset(fan, -1.75)
    floor = [q for i in (*front, ends[1]) for q in (edge[i],)] + [near[ends[1]], deep[ends[1]], deep[front[2]], deep[mid], deep[ends[0]], near[ends[0]]]
    b.polygon("paving-steps", floor, base)
    for i in front:
        w = Wall(edge[i], edge[(i + 1) % m])
        L = w.L

        def stairs(s0, s1):
            for k in range(3):
                b.box("paving-steps", w, s0, s1, 0, 1.05 - .35 * k, base * k / 3, base * (k + 1) / 3, "kb")
                b.box("concrete-seam", w, s0, s1, 1.045 - .35 * k, 1.058 - .35 * k, base * (k + 1) / 3 - .035, base * (k + 1) / 3 - .02, "kblrt")
        if i == mid:
            stairs(-.1, L + .1)
            continue
        flip = i == front[2]
        spans = [(0, L * .13), (L * .3, L - .35)]  # beds; the side steps lie between them
        if flip:
            spans = [(L - c, L - a) for a, c in spans[::-1]]
        gap = (spans[0][1], spans[1][0])
        stairs(*gap)
        for a, c in spans:
            bed(b, w, a, c, 0, 1.12, base)
            n = max(1, round((c - a) / 1.25))
            for k in range(n):
                s = a + (c - a) * (k + .5) / n
                sq = (k + i) % 3 != 1
                shrub(b, w.xy(s, .55), .5 if sq else .42, .95 if sq else .8, base - .08, ("leaf", "leaf-lime", "leaf-dark")[(k + i) % 3], 11, sq)
            for k in range(1, max(2, round((c - a) / 3))):  # joints in the kerb
                s = a + (c - a) * k / max(2, round((c - a) / 3))
                b.box("concrete-seam", w, s - .012, s + .012, 1.12, 1.126, 0, base, "kb")
    for i in range(m):  # apron under the other sides
        if i not in front:
            w = edges(fan)[i]
            b.box("concrete-raw", w, .3, w.L - .3, -1.1, -.35, 0, .12, "kb")
    # Two deep slab columns, narrow side to the plaza.
    w = Wall(edge[mid], edge[(mid + 1) % m])
    for s in (-.18, w.L + .18):
        b.box("paint-column", w, s - .19, s + .19, .2, 1.1, 0, knee - .1, "tb")
        b.box("concrete-dark", w, s - .2, s + .2, .19, 1.11, 0, .1, "b")


# --- Mosque ----------------------------------------------------------------------------------------
def minaret(b, c, z0, top, turn, k=.62):
    """Slim white shaft in steps, with two small galleries and a pointed cap."""
    m, h = "plaster-white", top - z0

    def turned(mat, prof, n):
        b.lathe(mat, c, [(r * k, z) for r, z in prof], n, turn)
    turned(m, [(.82, 0), (.82, z0 + .5), (.62, z0 + .8), (.6, z0 + h * .42)], 8)
    for z, r in ((z0 + h * .42, .6), (z0 + h * .68, .48)):
        turned(m, [(r, z), (r + .32, z + .2), (r + .32, z + .5), (r + .26, z + .5), (r + .26, z + .24), (0, z + .24)], 8)
    turned(m, [(.48, z0 + h * .42 + .34), (.46, z0 + h * .68)], 8)
    turned(m, [(.36, z0 + h * .68 + .34), (.34, z0 + h * .82), (.5, z0 + h * .84), (.5, z0 + h * .86), (.3, z0 + h * .88),
                   (.05, top - .5), (0, top - .5)], 8)
    turned("metal-frame", [(.03, top - .6), (.11, top - .4), (.03, top - .25), (0, top + .3)], 6)


def pyramid(b, w, s, d, z, h=.62):
    """Blue glass skylight on a curb."""
    r = .8
    b.box("plaster-white", w, s - r - .1, s + r + .1, d - r - .1, d + r + .1, z, z + .25, "b")
    q = [w.p(s - r, d + r, z + .25), w.p(s + r, d + r, z + .25), w.p(s + r, d - r, z + .25), w.p(s - r, d - r, z + .25)]
    tip = w.p(s, d, z + .25 + h)
    for k in range(4):
        b.face("glass-sky", q[k], q[(k + 1) % 4], tip)
        b.beam("metal-white", q[k], tip, .025)


def mosque(b, p, door, around):
    """Jama Masjid Bait al Ma'moor: flat square hall with one ribbed white dome and four thin minarets, all lower
    than they look in close views. Along the road a long solid cream front with separate narrow pointed arches and a brown door
    in the middle, a steel canopy with a row of pale panels at its top, a crenellated parapet behind; a separate square ribbed tower, and a link roof with two rows of blue skylights."""
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    f, L, base, H = pl.w, pl.L, .45, 7.0
    y0, y1, low = 2.3, 5.4, 4.7  # arcade front, hall front, arcade height
    hall = pl.rect(.95, 23.6, y1, 22.7)
    turn = math.atan2(f.u[1], f.u[0]) + math.pi / 8
    # Hall: tall pointed windows between flat pilasters and a row of small openings above.
    for k, w in enumerate(edges(hall)):
        n = 7 if k in (0, 2) else 5
        bay, ops = (w.L - 2) / n, []
        for j in range(n):
            s = 1 + (j + .5) * bay
            if k == 0:
                door_here = j % 2 == 1
                ops.append(dict(s0=s - (.95 if door_here else .75), s1=s + (.95 if door_here else .75), z0=base if door_here else 1.3, z1=3.7,
                                arch=1.15 if door_here else .95, fill="wood-door" if door_here else "glass-window", depth=.35, cols=2, reveal="plaster-white"))
            else:
                ops.append(dict(s0=s - .8, s1=s + .8, z0=1.3, z1=3.7, arch=1.0, depth=.35, cols=2, rows=3, reveal="plaster-white"))
                b.sill(w, s - .8, s + .8, 1.3)
            ops.append(dict(s0=s - .42, s1=s + .42, z0=4.65, z1=5.75, arch=.5, depth=.28, reveal="plaster-white"))
        b.wall("plaster-white", w, 0, H, ops)
        for j in range(n + 1):
            s = 1 + j * bay
            b.box("plaster-white", w, s - .2, s + .2, 0, .14, base, 6.1, "kb")
        b.box("concrete-trim", w, 0, w.L, 0, .2, 6.1, 6.25, "k")
        if k in (0, 1, 3):  # battlements
            m = round(w.L / 1.15)
            for j in range(m):
                s = w.L * (j + .5) / m
                b.box("plaster-white", w, s - .3, s + .3, -.18, .07, H, H + .45, "b")
        b.box("concrete-trim", w, 0, w.L, 0, .12, 0, base, "kb")
        if k == 2:
            facade.drains(b, w, [1.9], H - .7)
            b.ac(w, 3.0, 4.1)
    facade.flat_roof(b, "plaster-white", hall, H - .7, H)
    for q in ((1.05, y1 + .1), (23.5, y1 + .1), (23.5, 22.6), (1.05, 22.6)):
        minaret(b, pl.pt(*q), H, 15.5, turn)
    # Dome: a low drum with small openings, then a ribbed white shell and a finial.
    m, r, n = pl.pt(10.9, 13.4), 4.75, 20
    ring = [(m[0] + r * math.cos(2 * math.pi * k / n), m[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    b.prism("plaster-white", geom.offset(ring, .45), H - .7, H + .35)
    for w in edges(ring):
        h = w.L / 2
        b.wall("plaster-white", w, H + .35, H + 1.15, [dict(s0=h - .27, s1=h + .27, z0=H + .48, z1=H + 1.0, arch=.25, depth=.25, reveal="plaster-white")])
    b.ring("concrete-trim", ring, -.25, .16, H + 1.15, H + 1.27, "")
    z, R, low_ = H + 1.25, 4.7, .5
    shell = [(R * k, z + h * low_) for k, h in ((.985, 0), (1.01, .7), (1.0, 1.6), (.96, 2.6), (.885, 3.6), (.775, 4.55), (.63, 5.4), (.46, 6.05),
                                         (.29, 6.5), (.14, 6.8), (.04, 7.05), (0, 7.1))]
    b.lathe("plaster-dome", m, shell, 40)
    for k in range(20):  # ribs
        a = 2 * math.pi * k / 20
        ca, sa = math.cos(a), math.sin(a)
        for (r0, h0), (r1, h1) in zip(shell[:9], shell[1:10]):
            t0, t1 = .05 * min(1, r0 / 3), .05 * min(1, r1 / 3)

            def pt(rr, h, side, out):
                return (m[0] + ca * (rr + out) - sa * side, m[1] + sa * (rr + out) + ca * side, h + out * .3)
            b.face("plaster-white", pt(r0, h0, -t0, .04), pt(r0, h0, t0, .04), pt(r1, h1, t1, .04), pt(r1, h1, -t1, .04))
            b.face("plaster-white", pt(r0, h0, t0, .04), pt(r0, h0, t0, -.05), pt(r1, h1, t1, -.05), pt(r1, h1, t1, .04))
            b.face("plaster-white", pt(r0, h0, -t0, -.05), pt(r0, h0, -t0, .04), pt(r1, h1, -t1, .04), pt(r1, h1, -t1, -.05))
    b.lathe("metal-frame", m, [(r_, z + 3.5 + h_ * .5) for r_, h_ in ((.12, 0), (.1, .5), (.24, .8), (.08, 1.1), (.16, 1.35), (.04, 1.6), (0, 2.4))], 10)
    # Wide low arcade along the road: cream walls, pointed arches, dark depth behind them.
    front = Plan(pl.pt(.35, y0), pl.pt(L - .35, y0)).w
    bays = 9
    bw = (front.L - 1.2) / bays
    for k in range(bays):
        x0 = .6 + k * bw
        b.arch_panel("plaster-cream", front, x0, x0 + bw, 0, low, x0 + bw / 2 - .8, x0 + bw / 2 + .8, 1.75, 1.0, -.45, 0, 7, back=True, sill=False)
        if k == bays // 2:  # brown double door
            for x in (-.78, .02):
                b.box("wood-door", front, x0 + bw / 2 + x, x0 + bw / 2 + x + .76, -.4, -.34, base, 2.2, "k")
    b.box("concrete-trim", front, 0, front.L, 0, .05, 0, .3, "kb")
    for x0, x1 in ((0, .6), (front.L - .6, front.L)):
        b.box("plaster-cream", front, x0, x1, y0 - y1, 0, 0, low, "tb")
    b.box("roof-flat", front, 0, front.L, y0 - y1, -.2, low - .55, low - .5, "fklr")
    b.box("plaster-cream", front, .6, front.L - .6, y0 - y1, -.45, low - .75, low - .5, "tklr")
    b.box("plaster-cream", front, 0, front.L, -.2, -.199, low - .5, low, "ftblr")
    b.box("concrete-trim", front, -.05, front.L + .05, -.26, .1, low, low + .14, "")
    b.box("paving-steps", front, .6, front.L - .6, y0 - y1, -.5, 0, base, "kb")
    for j in range(2):  # treads of 15 cm in the depth of the wall
        b.box("paving-steps", front, .6, front.L - .6, -.5, -.05 - .22 * j, base * j / 3, base * (j + 1) / 3, "kb")
    # Steel canopy on lattice posts, with a row of pale panels along its edge.
    q = Plan(pl.pt(1.2, .25), pl.pt(L - 1.2, .25)).w
    n, zc = 8, 3.85
    for k in range(n + 1):
        s = q.L * k / n
        for x in (-.11, .11):
            b.box("metal-dark", q, s + x - .022, s + x + .022, -.13, -.085, 0, zc, "tb")
        for j in range(9):
            z0 = zc * j / 9
            b.beam("metal-dark", q.p(s - .11 * (-1) ** j, -.107, z0 + .04), q.p(s + .11 * (-1) ** j, -.107, z0 + zc / 9), .012)
        b.box("metal-dark", q, s - .03, s + .03, -2.0, .1, zc, zc + .1, "k")
        if k < n:
            b.box("plaster-panel", q, s + .06, s + q.L / n - .06, .06, .12, zc - .02, zc + .68, "")
    for d in (.03, -1.0, -1.9):
        b.box("metal-dark", q, -.1, q.L + .1, d - .025, d + .025, zc + .1, zc + .16, "")
    b.box("roof-sheet-pale", q, -.1, q.L + .1, -2.05, .05, zc + .16, zc + .2, "")
    # Road side wing with the link roof and its skylights.
    wing = pl.rect(23.6, 31.2, y1, 22.2)
    for k, w in enumerate(edges(wing)):
        if k == 3:
            continue
        at = spread(.7, w.L - .7, 2.6)
        b.wall("plaster-cream", w, 0, low, [dict(s0=s - .65, s1=s + .65, z0=1.2, z1=3.3, arch=.9, depth=.3, cols=2, reveal="plaster-cream") for s in at])
        b.box("concrete-trim", w, 0, w.L, 0, .1, 0, base, "kb")
        for s in at:
            b.sill(w, s - .65, s + .65, 1.2)
    facade.flat_roof(b, "plaster-cream", wing, low - .5, low)
    for k in range(5):
        for s in (25.8, 28.9):
            pyramid(b, f, s, -(y1 + 2.1 + k * 3.1), low - .5)
    # Separate square tower with vertical ribs and a flat cap.
    tower, th = pl.rect(32.2, 35.5, 6.2, 9.5), 10.3
    for k, w in enumerate(edges(tower)):
        ops = [dict(s0=w.L / 2 - .28, s1=w.L / 2 + .28, z0=z, z1=z + 1.5, depth=.3, fill="glass-window", cols=1, reveal="plaster-cream") for z in (3.4, 5.7)]
        if k == 1:
            ops.append(dict(s0=w.L / 2 - .5, s1=w.L / 2 + .5, z0=.15, z1=2.35, kind="door", fill="wood-door", cols=1, reveal="plaster-cream"))
        ops += [dict(s0=w.L / 2 - 1.05 + .75 * j, s1=w.L / 2 - .45 + .75 * j, z0=th - 1.75, z1=th - .55, kind="plain", fill="metal-dark", depth=.4, reveal="plaster-cream") for j in range(3)]
        b.wall("plaster-cream", w, 0, th, ops)
        for j in range(6):
            s = .18 + (w.L - .36) * j / 5
            lowest = 2.6 if k == 1 and 1 < j < 4 else 0
            if abs(s - w.L / 2) > .32:
                b.box("plaster-cream", w, s - .1, s + .1, 0, .16, lowest, th - 2.1, "kb")
        b.box("concrete-trim", w, -.05, w.L + .05, 0, .12, th - 2.1, th - 1.95, "k")
    b.prism("concrete-trim", geom.offset(tower, .55), th, th + .3, bottom=True)
    b.prism("plaster-cream", geom.offset(tower, -.6), th + .3, th + .75)
    # Small two-part flat block at the back.
    for x0, x1, y, h in ((11.8, 19.6, 36.4, 4.3), (19.6, 27.6, 34.6, 3.6)):
        q = pl.rect(x0, x1, 22.7, y)
        for k, w in enumerate(edges(q)):
            if k == 0:
                continue
            at = spread(.7, w.L - .7, 3.0)
            doors = [dict(s0=w.L / 2 - .55, s1=w.L / 2 + .55, z0=.15, z1=2.35, kind="door", fill="wood-door", cols=1)] if k == 2 else []
            facade.window_wall(b, w, "plaster-white", 0, h, [.15], at, 1.2, 1.0, 1.2, doors=doors, hood="flat", hood_out=.45, ac=.3, ajar=.2,
                               skip=lambda s, _, w=w, k=k: k == 2 and abs(s - w.L / 2) < 1.4)
        facade.flat_roof(b, "plaster-white", q, h - .4, h)
    b.lying_tank(pl.pt(15.5, 30), f.u, 3.9)
    for x, y in ((3, 20.5), (21, 20), (21, 8), (18.5, 21), (13, 26), (24.5, 25), (25, 31)):
        b.vent(pl.pt(x, y), f.u, H - .7 if y < 22.7 else (3.9 if x < 19.6 else 3.2))


MAKE = {"admin-block": admin_block, "library": library, "library-circulation": library_circulation,
        "auditorium": auditorium, "mosque": mosque}
EXTRA = {"library": {"paint-screen": "accent"}, "mosque": {"glass-sky": "accent"}, "auditorium": {},
         "admin-block": {}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    layout = campus.load()
    with open(os.path.join(campus.ROOT, "research", "looks.json"), encoding="utf-8") as f:
        seen = json.load(f)
    info = {x["id"]: x for x in layout["buildings"]}
    for bid in args[0].split(",") if args else MAKE:
        campus.reset()
        p = [tuple(map(float, q)) for q in info[bid]["footprint"]]
        assert geom.area(p) > 0
        look = seen[bid]
        colours = {"plaster-wall": look["wall"], "concrete-trim": look["trim"], "concrete-beam": look["trim"], "glass-window": look["window"],
                   **{name: look[key] for name, key in EXTRA.get(bid, {}).items()}}
        if bid == "mosque":
            colours["plaster-white"] = look["wall"]
        if bid == "admin-block":
            colours["glass-green-tall"] = "#24484e"
        b, e = Kit(bid, colours), info[bid]["entrances"][0]
        MAKE[bid](b, p, (e["x"], e["y"]), campus.Surroundings(layout, bid).near(p))
        assert b.tris <= 30000, f"{bid}: {b.tris} triangles"
        finish(b, p)


main()
