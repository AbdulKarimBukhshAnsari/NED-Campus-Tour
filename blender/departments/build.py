"""Builds every building except the hand-made landmarks and exports web/public/models/<id>.glb.

blender/run.sh blender/departments/build.py --all
blender/run.sh blender/departments/build.py --only cis-labs,chemical
"""
import argparse
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import campus  # noqa: E402
import geom  # noqa: E402
import parts  # noqa: E402
from builder import Builder, Wall, edges  # noqa: E402

PLINTH = .3
LOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks.json")

# Looks taken from research/buildings.md. Everything else is an assumption.
SOURCED = {
    "cis-labs": "Brown-grey front bay with six deep square windows, cream walls, mustard strips. Which CIS footprint has it is not confirmed.",
    "chemical": "Cream walls, beige-brown frame, green-tinted windows, taller central bay with three window rows.",
    "mechanical-south": "White entrance walls, wooden double door, tall closely spaced concrete fins. Exact block not confirmed.",
    "medical": "One storey, plain cream walls, grey-beige band, dark-framed glass door, wide steps.",
}
BASED_ON = {
    "cis-electrical-block": "Patterned screen blocks in a concrete frame, from an unnamed long block beside CIS.",
    "students-cafeteria": "Mustard scalloped canopy, from a cafeteria photo that does not say which building it is.",
}
HOSTEL_NOTE = "White walls, blue bands and open corridors, from a hostel photo that does not say which block it is."

# wall, frame, accent, glass
COLOURS = [("cream", "concrete", "beige-brown", "glass"), ("white", "concrete", "dark-concrete", "glass"),
           ("sand", "concrete", "cream", "glass"), ("cream", "brown-grey", "concrete", "glass-green"),
           ("pale-grey", "dark-concrete", "white", "glass"), ("white", "beige-brown", "concrete", "glass-green")]


class Site:
    """Everything the style functions need to know about one building."""

    def __init__(self, layout, b, scale):
        self.id, self.kind = b["id"], b["kind"]
        self.rng = random.Random("ned-" + b["id"])
        self.poly = geom.clean(b["footprint"])
        self.around = campus.Surroundings(layout, b["id"]).near(self.poly)
        self.H, self.levels = b["height"], max(1, b["levels"])
        self.roof = self.H - (.8 if self.H > 4.2 else .55)
        self.fh = (self.roof - PLINTH) / self.levels
        self.floors = [PLINTH + k * self.fh for k in range(self.levels)]
        self.scale = scale  # widens the bays when a building would go over its triangle budget
        self.doors = {}
        for e in b["entrances"]:
            i, s = geom.nearest_edge(self.poly, (e["x"], e["y"]))
            self.doors.setdefault(i, []).append(s)
        self.front = next(iter(self.doors), 0)
        self.area = abs(geom.area(self.poly))
        self.b = Builder(self.id)
        self.wall, self.frame, self.accent, self.glass = COLOURS[0]

    def margins(self, i, out=.6):
        n = len(self.poly)
        return (geom.corner_margin(self.poly, i, out=out), geom.corner_margin(self.poly, (i + 1) % n, out=out))

    def limit_out(self, w, s, out):
        """Keep porches off the road."""
        return max(.9, min(out, self.around.road_gap(w.xy(s)) - .4))


def split(a, b, cuts, least=1.0):
    """Interval a-b without the cut intervals."""
    r = [(a, b)]
    for c, d in cuts:
        r = [q for x, y in r for q in ((x, min(y, c)), (max(x, d), y)) if q[1] - q[0] > least]
    return r


def entrance(t, w, s, kind, i, width=2.0):
    """Steps and canopy. Returns the door opening."""
    b, m = t.b, t.margins(i)
    s = max(m[0] + width / 2 - .3, min(w.L - m[1] - width / 2 + .3, s))
    low = t.H < 4.3
    h = 2.2 if low else 2.5
    fill = "wood" if kind in ("small", "wood") else "glass"
    door = parts.door(s, width, h, PLINTH, fill, .3, 2, reveal=t.frame)
    out = t.limit_out(w, s, {"small": 1.1, "wood": 2.0, "slab": 2.0, "posts": 3.0, "portal": 1.4, "wide": 2.2, "scallop": 2.2}[kind])
    side = min(width / 2 + (.5 if kind == "small" else 1.0), s - .05, w.L - s - .05)
    top = PLINTH + h + .12
    if kind == "scallop":
        parts.steps(b, "concrete", w, s - side, s + side, out * .7, PLINTH)
        half = min(4.8, s - .3, w.L - s - .3)
        parts.scallop_canopy(b, "mustard", w, s - half, s + half, out, top)
    elif kind == "portal":
        for x in (s - side, s + side - .3):
            b.box(t.frame, w, x, x + .3, 0, out, 0, top + .5, "kb")
        b.box(t.frame, w, s - side + .3, s + side - .3, 0, out, top, top + .5, "klr")
        parts.steps(b, "concrete", w, s - side + .35, s + side - .35, out, PLINTH)
    else:
        posts = t.frame if kind == "posts" else None
        parts.steps(b, "concrete", w, s - side, s + side, out if posts else out * .7, PLINTH)
        parts.canopy(b, "concrete" if kind == "small" else t.accent, w, s - side, s + side, out, top,
                     .16 if kind == "small" else .45, posts, base=PLINTH)
    t.cut = (s - side - .25, s + side + .25)
    return door


def blocked(t, w, s0, s1, out=1.5):
    return not all(t.around.clear(w, s, out) for s in (s0, (s0 + s1) / 2, s1))


# --- facade styles: each fills one wall, given its door openings ----------------------------------
def windows(t, w, i, doors, bay, width, sill=.9, head=None, cols=2, rows=1, shade=None, box=False, depth=.25,
            skip_ground=False, phase=None):
    """Separate windows, with a sun shade or a projecting surround."""
    ops, m = list(doors), t.margins(i)
    bay *= t.scale
    top = head or min(sill + 1.6, t.fh - .55)
    for s in parts.bays(w, *m, min(bay, max(width + .3, w.L - sum(m))), phase):
        s0, s1 = s - width / 2, s + width / 2
        if s0 < m[0] - .3 or s1 > w.L - m[1] + .3 or blocked(t, w, s0, s1):
            continue
        for k, z in enumerate(t.floors):
            if k == 0 and (skip_ground or doors and t.cut[0] < s1 and s0 < t.cut[1]):
                continue
            ops.append(dict(s0=s0, s1=s1, z0=z + sill, z1=z + top, cols=cols, rows=rows, depth=depth,
                            fill=t.glass, reveal=t.wall))
            if box:
                parts.surround(t.b, t.frame, w, s0, s1, z + sill, z + top)
            elif shade:
                parts.shade(t.b, t.frame, w, s0 - .2, s1 + .2, z + top + .12, shade)
    return ops


def style_frame(t, w, i, doors):
    """Exposed concrete frame with wide windows between pilasters."""
    if w.L < 5:
        return doors
    m, bay = t.margins(i), 4.2 * t.scale
    phase = (doors[0]["s0"] + doors[0]["s1"]) / 2 if doors else None
    at = parts.bays(w, *m, min(bay, w.L - sum(m)), phase)
    if not at:
        return doors
    bay = at[1] - at[0] if len(at) > 1 else min(bay, w.L - sum(m))
    for s in [at[0] - bay / 2] + [a + bay / 2 for a in at]:
        if t.around.clear(w, s) and .2 < s < w.L - .2:
            lift = doors and t.cut[0] < s < t.cut[1]
            t.b.box(t.frame, w, s - .18, s + .18, 0, .3, PLINTH + 3.15 if lift else 0, t.roof, "kb")
    return windows(t, w, i, doors, bay / t.scale, min(bay - 1.0, 3.4), cols=3, shade=.7, phase=phase or at[0])


def style_ribbon(t, w, i, doors):
    """Long strip windows under continuous sun shades; short ends stay plain."""
    m, ops = t.margins(i), list(doors)
    if w.L < 9 and not doors:
        return windows(t, w, i, doors, 5, 1.2, cols=1, shade=.5) if w.L > 5 else ops
    for k, z in enumerate(t.floors):
        cuts = [t.cut] if doors and k == 0 else []
        for a, c in split(m[0], w.L - m[1], cuts, 1.4):
            n = max(1, round((c - a) / 6.5))
            for j in range(n):
                s0, s1 = a + (c - a) * j / n + .18, a + (c - a) * (j + 1) / n - .18
                if blocked(t, w, s0, s1):
                    continue
                z1 = z + min(2.5, t.fh - .55)
                ops.append(dict(s0=s0, s1=s1, z0=z + 1.0, z1=z1, cols=max(2, round((s1 - s0) / 1.5 / t.scale)),
                                fill=t.glass, reveal=t.wall, depth=.22))
                parts.shade(t.b, t.frame, w, s0 - .1, s1 + .1, z1 + .2, .8, .14)
                t.b.box(t.frame, w, s0 - .1, s1 + .1, 0, .12, z + .88, z + 1.0, "kb")
    return ops


def style_fins(t, w, i, doors):
    """Strip windows behind tall, closely spaced vertical concrete fins."""
    m, ops = t.margins(i), list(doors)
    if w.L < 9 and not doors:
        return windows(t, w, i, doors, 5, 1.0, cols=1, box=True) if w.L > 5 else ops
    a, c = m[0], w.L - m[1]
    over = PLINTH + 3.15
    for k, z in enumerate(t.floors):
        for s0, s1 in split(a, c, [t.cut] if doors and k == 0 else []):
            if not blocked(t, w, s0, s1):
                ops.append(dict(s0=s0, s1=s1, z0=z + .9, z1=z + t.fh - .5, fill=t.glass, reveal=t.wall, depth=.2))
    n = max(2, round((c - a) / 1.15 / t.scale))
    at = [a + (c - a) * j / n for j in range(n + 1)]
    at = [s for s in at if t.around.clear(w, s, 1)]
    low = [s for s in at if doors and t.cut[0] < s < t.cut[1]]
    parts.fins(t.b, t.frame, w, [s for s in at if s not in low], .55, t.roof + .1, .5)
    if t.roof > over + .5:
        parts.fins(t.b, t.frame, w, low, over, t.roof + .1, .5)
    if at:
        t.b.box(t.frame, w, at[0] - .2, at[-1] + .2, 0, .62, t.roof + .1, t.roof + .4)
    return ops


def style_box(t, w, i, doors):
    """Deep square windows in projecting concrete surrounds."""
    if w.L < 4:
        return doors
    return windows(t, w, i, doors, 3.6, 1.7, .85, cols=1, box=True, depth=.4)


def style_screen(t, w, i, doors):
    """Concrete frame filled with patterned screen blocks."""
    b, m, ops = t.b, t.margins(i), list(doors)
    if w.L < 5:
        return ops
    n = max(1, round((w.L - sum(m)) / 4.4 / t.scale))
    bay = (w.L - sum(m)) / n
    for j in range(n + 1):
        s = m[0] + j * bay
        if t.around.clear(w, s, 1):
            lift = doors and t.cut[0] < s < t.cut[1]
            b.box(t.frame, w, s - .2, s + .2, 0, .32, PLINTH + 3.15 if lift else 0, t.roof, "kb")
    for j in range(n):
        s0, s1 = m[0] + j * bay + .35, m[0] + (j + 1) * bay - .35
        if blocked(t, w, s0, s1, 1):
            continue
        for k, z in enumerate(t.floors):
            if k == 0 and doors and t.cut[0] < s1 and s0 < t.cut[1]:
                continue
            jali = (j + k) % 3 != 2 and w.L > 9
            z0, z1 = z + (.6 if jali else .95), z + t.fh - .5
            ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, cols=1 if jali else 3, fill=t.glass, reveal=t.frame, depth=.28))
            if jali:
                parts.screen(b, t.accent, w, s0, s1, z0, z1, .28, .75 * t.scale)
    return ops


def style_hostel(t, w, i, doors):
    """One undivided window per room."""
    return windows(t, w, i, doors, 3.2, 1.4, cols=1, shade=.5) if w.L > 3 else doors


def style_pairs(t, w, i, doors):
    """Plain wall with small windows and individual shades."""
    return windows(t, w, i, doors, 3.4, 1.5, cols=2, shade=.55) if w.L > 3.4 else doors


def style_workshop(t, w, i, doors):
    """Tall laboratory hall: pilasters, high windows, roller shutters."""
    b, m, ops = t.b, t.margins(i), list(doors)
    if w.L < 5:
        return ops
    n = max(1, round((w.L - sum(m)) / 5 / t.scale))
    bay = (w.L - sum(m)) / n
    for j in range(n + 1):
        s = m[0] + j * bay
        if t.around.clear(w, s, 1) and not (doors and t.cut[0] < s < t.cut[1]):
            b.box(t.frame, w, s - .22, s + .22, 0, .35, 0, t.roof, "kb")
    for j in range(n):
        s0, s1 = m[0] + j * bay + .55, m[0] + (j + 1) * bay - .55
        if blocked(t, w, s0, s1, 1):
            continue
        near = doors and t.cut[0] < s1 and s0 < t.cut[1]
        if t.roof > 5.5:
            ops.append(dict(s0=s0, s1=s1, z0=t.roof - 1.9, z1=t.roof - .5, cols=3, fill=t.glass, reveal=t.wall))
        if near:
            continue
        mid = (s0 + s1) / 2
        if i != t.front and w.L > 25 and j % 4 == 1 and t.roof > 3.6:
            ops.append(dict(s0=mid - 1.5, s1=mid + 1.5, z0=.02, z1=3.0, rows=7, fill="metal", reveal=t.frame, frame="tank"))
            parts.shade(b, t.frame, w, mid - 1.8, mid + 1.8, 3.25, 1.0, .14)
        else:
            z1 = min(2.7, t.roof - .5)
            ops.append(dict(s0=s0, s1=s1, z0=1.3, z1=z1, cols=3, fill=t.glass, reveal=t.wall))
            parts.shade(b, t.frame, w, s0 - .1, s1 + .1, z1 + .15, .7)
    return ops


# --- whole buildings ------------------------------------------------------------------------------
def gallery_edges(t, want):
    """Edges that can carry an open corridor: long, unobstructed, between two outward corners."""
    p, n, r = t.poly, len(t.poly), []
    for i in sorted(range(n), key=lambda i: (i != t.front, -campus.edge_length(p, i))):
        w = Wall(p[i], p[(i + 1) % n])
        ok = w.L > 11 and all(geom.interior_angle(p, k % n) < 2.3 for k in (i, i + 1)) \
            and campus.edge_length(p, i - 1) > 6 and campus.edge_length(p, (i + 1) % n) > 6 \
            and not blocked(t, w, 1, w.L - 1) and not any(abs(i - k) in (1, n - 1) for k in r)
        if ok:
            r.append(i)
        if len(r) == want:
            break
    return r


def shell(t, style, porch="slab", galleries=(), bands=True, coping=None):
    """Walls, doors, floor bands and roof for the whole footprint. galleries: edges with open corridors."""
    b, body, setback = t.b, t.poly, 2.2
    for i in galleries:
        body = geom.shift_edge(body, i, -setback)
    lines, walls = edges(t.poly), edges(body)
    for i, w in enumerate(walls):
        t.cut, doors = (0, 0), []
        line = lines[i]
        if i in galleries:
            shift = math.dist(line.a, w.a)
            at0 = (t.doors.get(i) or [line.L / 2])[0]
            bay = 3.6 * t.scale
            cols = [at0 + (k + .5) * bay for k in range(-60, 60)]
            cols = [.25] + [c for c in cols if 1.3 < c < line.L - 1.3] + [line.L - .25]
            parts.gallery(b, line, setback, t.floors[1:], t.roof, cols, "concrete", t.frame, t.accent, PLINTH)
            parts.steps(b, "concrete", line, at0 - 1.4, at0 + 1.4, .4, PLINTH)
            off = (line.a[0] - w.a[0]) * w.u[0] + (line.a[1] - w.a[1]) * w.u[1]
            ops, c0 = [], at0 + off
            for k, z in enumerate(t.floors):
                for s in parts.bays(w, .5, .5, bay, c0):
                    if abs(s - c0) < .1 and k == 0:
                        ops.append(parts.door(s, 2.0, 2.4, z, "wood", .2, 2, reveal=t.wall))
                    elif round((s - c0) / bay) % 3 == 1:
                        ops.append(parts.door(s, 1.1, 2.2, z + .01, "wood", .15, 1, reveal=t.wall))
                    else:
                        ops.append(dict(s0=s - .9, s1=s + .9, z0=z + 1, z1=z + min(2.4, t.fh - .5), cols=2,
                                        fill=t.glass, reveal=t.wall, depth=.18))
            b.wall(t.wall, w, 0, t.roof, ops)
            b.box(t.wall, line, 0, line.L, -.2, 0, t.roof - .35, t.H, "tk")  # parapet over the corridor
            b.box(t.wall, line, 0, line.L, -.2, 0, t.roof - .35, t.roof, "flrtb")
            for s, side in ((0, "r"), (line.L, "l")):  # close the ends above the last slab
                b.box(t.wall, line, s, s + .001, -setback, -.2, t.roof - .35, t.H, "fktb" + side)
            continue
        if i in t.doors:
            doors = [entrance(t, w, s, porch, i) for s in t.doors[i][:1]]
        b.wall(t.wall, w, 0, t.H, style(t, w, i, doors))
    parts.roof(b, t.wall, t.poly, t.roof, t.H, coping or t.frame)
    if not galleries:
        if bands:
            for z in t.floors[1:]:
                b.ring(t.frame, t.poly, 0, .14, z - .32, z - .02)
        b.ring("dark-concrete", t.poly, 0, .05, 0, PLINTH - .04, "kb")
    t.space = parts.RoofSpace(t.poly, t.rng)
    return body


def rooftop(t, stairs=True, tank="box", ac=0):
    if stairs:
        parts.stair_head(t.b, t.space, t.roof, t.wall, t.frame)
    if tank:
        parts.water_tank(t.b, t.space, t.roof, tank)
    parts.ac_units(t.b, t.space, t.roof, ac)


def middle(poly):
    """The point furthest from the edges."""
    return max(geom.grid(poly, 1.5), key=lambda q: geom.edge_dist(poly, q))


def raised_hall(t, frac=.6, h=1.8):
    """Higher roof over the middle of a hall, with windows on its sides."""
    c, u = middle(t.poly), geom.main_dir(t.poly)
    hx = hy = 1.0
    while geom.rect_fits(t.poly, c, u, hx + .5, hy, 1.5) and hx < 14:
        hx += .5
    while geom.rect_fits(t.poly, c, u, hx, hy + .5, 1.5) and hy < 14:
        hy += .5
    hx, hy = hx * (.5 + frac / 2), hy * (.5 + frac / 2)
    if min(hx, hy) < 2:
        return
    v = (-u[1], u[0])
    q = [(c[0] + u[0] * a * hx + v[0] * k * hy, c[1] + u[1] * a * hx + v[1] * k * hy)
         for a, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for w in edges(q):
        at = parts.bays(w, .5, .5, max(2.6, w.L / 7))
        ops = [dict(s0=s - 1, s1=s + 1, z0=t.roof + .6, z1=t.roof + h - .3, cols=2, fill=t.glass, reveal=t.wall)
               for s in at]
        t.b.wall(t.wall, w, t.roof, t.roof + h, ops)
    t.b.prism(t.frame, geom.offset(q, .35), t.roof + h, t.roof + h + .25, "roof", True)
    t.space.used.append((c, math.hypot(hx, hy)))


def monitors(t, n):
    for _ in range(n):
        for hx in (12, 8, 5):
            if parts.roof_monitor(t.b, t.space, t.roof, hx, wall=t.wall, glass=t.glass, cap=t.frame):
                break


STYLES = [("frame", style_frame), ("ribbon", style_ribbon), ("fins", style_fins), ("box", style_box),
          ("gallery", style_pairs)]


def pick(t, layout):
    """Fixed style and colours per ID, different from the buildings next to it."""
    def choice(bid, taken=()):
        r = random.Random("style-" + bid)
        o = [(s, c) for s in range(len(STYLES)) for c in range(len(COLOURS))]
        r.shuffle(o)
        return next((q for q in o if all(q[0] != x[0] and q[1] != x[1] for x in taken)), o[0])
    c = [(b["id"], middle_of(b["footprint"])) for b in layout["buildings"] if b["kind"] in ("department", "lecture", "service")]
    done = {}
    for bid, q in sorted(c):
        near = [done[o] for o, r in sorted(c, key=lambda k: math.dist(k[1], q))[1:4] if o in done]
        done[bid] = choice(bid, near)
    return done.get(t.id) or choice(t.id)


def middle_of(p):
    return (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))


def build_department(t, layout):
    s, c = pick(t, layout)
    t.wall, t.frame, t.accent, t.glass = COLOURS[c]
    name, fn = STYLES[s]
    porch = t.rng.choice(["slab", "posts", "portal"])
    if "labs" in t.id and t.area > 480 and len(t.poly) <= 6:
        name = "workshop"
        shell(t, style_workshop, porch, bands=False)
        monitors(t, min(4, int(t.area / 300)))
        rooftop(t, False, t.rng.choice(["box", "round"]))
        return name
    g = gallery_edges(t, 2 if t.area > 900 else 1) if name == "gallery" else []
    if name == "gallery" and not g:
        name, fn = "frame", style_frame
    shell(t, fn, porch, g)
    if t.area > 1500:
        monitors(t, 3)
    rooftop(t, t.area > 150, t.rng.choice(["box", "round"]), min(6, int(t.area / 150)))
    if t.area > 1500:
        parts.water_tank(t.b, t.space, t.roof, "box")
    return name


def build_low(t, layout):
    """One-storey lecture halls and services."""
    _, c = pick(t, layout)
    t.wall, t.frame, t.accent, t.glass = COLOURS[c]
    hall = "hall" in t.id or "gym" in t.id or t.id == "video-conferencing"
    name = "hall" if hall else t.rng.choice(["frame", "ribbon", "pairs"])
    fn = {"hall": style_pairs, "frame": style_frame, "ribbon": style_ribbon, "pairs": style_pairs}[name]
    shell(t, fn, "small" if t.area < 110 else t.rng.choice(["slab", "posts", "portal"]))
    if hall:
        raised_hall(t, .8 if "gym" in t.id else .5, 2.4 if "gym" in t.id else 1.4)
    rooftop(t, False, "round" if t.area > 120 else None, min(4, int(t.area / 120)))
    return name


def build_simple(t, layout):
    """Unidentified buildings: plain walls, small windows, one door."""
    t.wall = t.rng.choice(["cream", "white", "pale-grey", "sand"])
    t.frame = t.accent = "concrete"
    bay, width = t.rng.choice([(4.0, 1.4), (4.6, 1.8), (3.6, 1.1)])
    shade = t.rng.choice([.45, .6])
    shell(t, lambda t, w, i, d: windows(t, w, i, d, bay, width, 1.0, cols=2, shade=shade) if w.L > 3.2 else d, "small")
    rooftop(t, False, t.rng.choice(["round", "box"]) if t.area > 90 else None)
    return "simple"


def build_hostel(t, layout):
    t.wall, t.frame, t.accent, t.glass = "white", "blue", "white", "glass"
    shell(t, style_hostel, "slab", gallery_edges(t, 2))
    rooftop(t, t.area > 200, "box", 0)
    if t.area > 800:
        parts.water_tank(t.b, t.space, t.roof, "box")
    return "hostel"


def build_shed(t, layout):
    """Bus shed: open sides, posts, flat roof, back wall with a bench."""
    b, p = t.b, geom.offset(t.poly, -.6)
    back = max((k for k in range(len(p)) if k not in t.doors), key=lambda k: campus.edge_length(p, k))
    for i, w in enumerate(edges(p)):
        n = max(1, round(w.L / 5))
        parts.columns(b, "concrete", w, [w.L * k / n for k in range(n)], 0, 0, t.H - .5, .4)
        if i == back:
            b.box("cream", w, .2, w.L - .2, -.12, .12, 0, 2.4, "b")
            b.box("concrete", w, 1, w.L - 1, -.7, -.12, .38, .48, "f")
            for k in range(n + 1):
                s = 1.2 + (w.L - 2.4) * k / n
                b.box("concrete", w, s - .1, s + .1, -.6, -.12, 0, .38, "tb")
        b.box("concrete", w, 0, w.L, -.2, .2, t.H - .9, t.H - .5, "t")
    b.prism("mustard", t.poly, t.H - .5, t.H - .2, "roof", True)
    return "open shed"


def build_store(t, layout):
    t.wall, t.frame, t.accent, t.glass = "sand", "concrete", "dark-concrete", "glass"
    shell(t, style_workshop, "slab", bands=False)
    monitors(t, 3)
    return "workshop"


def build_food(t, layout):
    """Dark glazed front. The students' cafeteria gets the mustard scalloped canopy."""
    scallop = t.id == "students-cafeteria"
    t.wall, t.frame, t.accent, t.glass = "cream", "mustard" if scallop else "brown-grey", "concrete", "glass"

    def front(t, w, i, doors):
        if not doors:
            return style_ribbon(t, w, i, doors)
        m, ops = t.margins(i), list(doors)
        for a, c in split(m[0], w.L - m[1], [(doors[0]["s0"] - .5, doors[0]["s1"] + .5)]):
            n = max(1, round((c - a) / 3))
            for j in range(n):
                ops.append(dict(s0=a + (c - a) * j / n + .15, s1=a + (c - a) * (j + 1) / n - .15, z0=PLINTH + .3,
                                z1=2.9, cols=2, fill="glass", reveal=t.frame, depth=.3))
        return ops

    shell(t, front, "scallop" if scallop else "posts", bands=False)
    if scallop:
        raised_hall(t, .5, 1.8)
    rooftop(t, False, "round", 4)
    return "scalloped canopy" if scallop else "glazed front"


def build_medical(t, layout):
    t.wall, t.frame, t.accent, t.glass = "cream", "beige-brown", "beige-brown", "glass"
    shell(t, style_pairs, "wide", bands=False)
    t.b.ring("beige-brown", t.poly, 0, .1, 3.2, 3.2 + .45)
    rooftop(t, False, "round", 3)
    return "medical"


def build_chemical(t, layout):
    """Two storeys with a taller three-storey bay in the middle of the front."""
    t.wall, t.frame, t.accent, t.glass = "cream", "beige-brown", "beige-brown", "glass-green"
    b, i = t.b, t.front
    w = edges(t.poly)[i]
    s, half, top = t.doors[i][0], 6.0, t.H + 3.0
    s = max(half + 1, min(w.L - half - 1, s))

    def fn(t, wall, k, doors):
        if k != i:
            return style_frame(t, wall, k, doors)
        ops = []
        for part in ((0, s - half), (s + half, wall.L)):  # plain frame on both sides of the bay
            sub = Wall(wall.xy(part[0]), wall.xy(part[1]))
            n = max(1, round((sub.L - 1.4) / 4.4 / t.scale))
            for j in range(n):
                c, hw = part[0] + .7 + (sub.L - 1.4) * (j + .5) / n, 1.5
                for z in t.floors:
                    ops.append(dict(s0=c - hw, s1=c + hw, z0=z + .9, z1=z + 2.5, cols=3, fill=t.glass, reveal=t.wall))
                    parts.shade(b, t.frame, wall, c - hw - .2, c + hw + .2, z + 2.62, .7)
                e = part[0] + .7 + (sub.L - 1.4) * j / n
                if .3 < e:
                    b.box(t.frame, wall, e - .18, e + .18, 0, .3, 0, t.roof, "kb")
        return ops

    saved, t.doors = t.doors, {}
    shell(t, fn)
    t.doors = saved
    # the bay: a slim taller block standing 1.2 m in front of the wall
    out, back = 1.2, 7.0
    q = [w.xy(s - half, out), w.xy(s + half, out), w.xy(s + half, -back), w.xy(s - half, -back)]
    t.space.used.append((w.xy(s, -back / 2), 9))
    for k, f in enumerate(edges(q)):
        ops = []
        if k == 0:
            ops.append(parts.door(f.L / 2, 2.6, 2.6, PLINTH, "glass", .4, 2, reveal=t.frame))
            for c in (f.L / 2 - 3.9, f.L / 2, f.L / 2 + 3.9):
                for r, (z0, z1) in enumerate(((1.1, 2.9), (4.7, 6.5), (7.9, 9.7))):
                    if r or c != f.L / 2:
                        ops.append(dict(s0=c - 1.3, s1=c + 1.3, z0=z0, z1=z1, cols=2, fill=t.glass, reveal=t.frame, depth=.35))
            for c in (.25, f.L / 2 - 1.95, f.L / 2 + 1.95, f.L - .25):
                b.box(t.frame, f, c - .25, c + .25, 0, .3, 3.8 if 1 < c < f.L - 1 else 0, top - .3, "kb")
            b.box(t.frame, f, 0, f.L, 0, .3, top - .3, top, "kb")
            parts.steps(b, "concrete", f, f.L / 2 - 2.6, f.L / 2 + 2.6, 1.3, PLINTH)
            parts.canopy(b, t.frame, f, f.L / 2 - 2.6, f.L / 2 + 2.6, t.limit_out(f, f.L / 2, 1.8), 3.2, .6)
        b.wall(t.wall, f, 0 if k == 0 else 0, top, ops)
    parts.roof(b, t.wall, q, top - .6, top, t.frame)
    monitors(t, 4)
    rooftop(t, True, "round", 5)
    parts.water_tank(b, t.space, t.roof, "box")
    return "chemical"


def build_cis(t, layout):
    """Brown-grey bay with six deep square windows between cream wings with mustard strips."""
    t.wall, t.frame, t.accent, t.glass = "cream", "brown-grey", "mustard", "glass"
    b, i = t.b, t.front
    w = edges(t.poly)[i]
    half, out, top = 6.6, 1.3, t.H + 1.4
    s = max(half + 1, min(w.L - half - 1, t.doors[i][0]))

    def fn(t, wall, k, doors):
        if k != i:
            return style_pairs(t, wall, k, doors)
        ops, m = [], t.margins(k)
        for a, c in ((m[0], s - half - .3), (s + half + .3, wall.L - m[1])):
            n = max(1, round((c - a) / 3.4))
            for j in range(n):
                x = a + (c - a) * (j + .5) / n
                for z in t.floors:
                    ops.append(dict(s0=x - .75, s1=x + .75, z0=z + .9, z1=z + 2.5, cols=2, fill=t.glass, reveal=t.wall))
                    parts.shade(b, "cream", wall, x - .9, x + .9, z + 2.62, .5)
                if j:
                    e = a + (c - a) * j / n
                    b.box("mustard", wall, e - .3, e + .3, 0, .22, PLINTH, t.roof + .2, "kb")
        return ops

    saved, t.doors = t.doors, {}
    shell(t, fn, bands=False)
    t.doors = saved
    q = [w.xy(s - half, out), w.xy(s + half, out), w.xy(s + half, -5), w.xy(s - half, -5)]
    t.space.used.append((w.xy(s, -2), 8))
    size, z1, z2 = 2.3, 3.75, top - .75 - 2.3
    for k, f in enumerate(edges(q)):
        ops = []
        if k == 0:
            for c in (f.L / 2 - 4, f.L / 2, f.L / 2 + 4):
                for z in (z1, z2):
                    ops.append(dict(s0=c - size / 2, s1=c + size / 2, z0=z, z1=z + size, cols=2, rows=2,
                                    fill="glass", reveal=t.frame, depth=.9))
            ops.append(parts.door(f.L / 2, 4.2, 2.6, PLINTH, "glass", .8, 4, reveal=t.frame))
            parts.steps(b, "concrete", f, f.L / 2 - 3, f.L / 2 + 3, 1.2, PLINTH)
        b.wall(t.frame, f, 0, top, ops)
    parts.roof(b, t.frame, q, top - .6, top, "dark-concrete")
    rooftop(t, True, "round", 6)
    monitors(t, 1)
    return "cis"


def build_mechanical_south(t, layout):
    t.wall, t.frame, t.accent, t.glass = "white", "concrete", "concrete", "glass"
    shell(t, style_fins, "wood", bands=False)
    rooftop(t, True, "box", 4)
    return "fins"


def build_screen(t, layout):
    t.wall, t.frame, t.accent, t.glass = "pale-grey", "brown-grey", "concrete", "glass"
    shell(t, style_screen, "portal")
    rooftop(t, True, "round", 4)
    return "screen"


SPECIAL = {"cis-labs": build_cis, "chemical": build_chemical, "medical": build_medical, "bus-shed": build_shed,
           "mechanical-south": build_mechanical_south, "cis-electrical-block": build_screen,
           "central-store": build_store}
BY_KIND = {"department": build_department, "lecture": build_low, "service": build_low, "food": build_food,
           "hostel": build_hostel, "other": build_simple}


def budget(b):
    if b["kind"] == "other" or abs(geom.area(b["footprint"])) < 110:
        return 1450
    if b["id"] == "hostel-mbq":  # 60 edges
        return 5900
    if b["kind"] in ("department", "hostel"):
        return 5600 if abs(geom.area(b["footprint"])) > 1500 else 4400
    return 2600


def build(layout, b):
    """Build one building, widening its bays until it fits the triangle budget."""
    for k in range(9):
        t = Site(layout, b, 1.18 ** k)
        style = SPECIAL.get(b["id"], BY_KIND[b["kind"]])(t, layout)
        if t.b.tris <= budget(b):
            break
    return t.b, style


def write_looks(done, known):
    """Merge this run into looks.json, and drop buildings that left the layout together with their models."""
    looks = {}
    if os.path.exists(LOOKS):
        with open(LOOKS, encoding="utf-8") as f:
            looks = json.load(f)
    for old in set(looks) - known:
        del looks[old]
        path = os.path.join(campus.MODELS, old + ".glb")
        if os.path.exists(path):
            os.remove(path)
    looks.update(done)
    with open(LOOKS, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(looks[k])}" for k in sorted(looks)) + "\n}\n")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--all", action="store_true")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    layout = campus.load()
    ids = set(filter(None, a.only.split(",")))
    todo = [b for b in layout["buildings"] if b["id"] not in campus.LANDMARKS and (a.all or b["id"] in ids)]
    missing = ids - {b["id"] for b in todo}
    if missing or not todo:
        sys.exit(f"Nothing to build for: {', '.join(sorted(missing)) or 'no buildings chosen, use --only or --all'}")
    done, size, tris, start = {}, 0, 0, time.time()
    for b in todo:
        campus.reset()
        m, style = build(layout, b)
        n = campus.export(m.object())
        size, tris = size + n, tris + m.tris
        look = dict(look="sourced" if b["id"] in SOURCED else "assumed", style=style)
        note = SOURCED.get(b["id"]) or BASED_ON.get(b["id"]) or (HOSTEL_NOTE if b["kind"] == "hostel" else None)
        done[b["id"]] = look | ({"note": note} if note else {})
        print(f"BUILT {b['id']} {style} tris={m.tris} parts={len(m.mats)} kB={n // 1024}")
    write_looks(done, {b["id"] for b in layout["buildings"]})
    print(f"TOTAL {len(todo)} buildings, {tris} triangles, {size / 1e6:.2f} MB, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
