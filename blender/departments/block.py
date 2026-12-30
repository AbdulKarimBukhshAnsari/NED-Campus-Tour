"""One building while it is being made: footprint, storeys, colours, free sides, doors, and the shared construction."""
import json
import math
import os
import random

import campus
import facade
import geom
import joined
import parts
from builder import Wall, edges
from house import House

PLINTH = .4
# Storeys and height come from the layout: the newer vlogs corrected what research/looks.json says about these.
NEWER = {"textile", "hostel-mbq", "electronic-2", "electronic-1", "mechanical"}
HEIGHT = {1: 4.5, 2: 8.0, 3: 11.4, 4: 14.8}  # by storeys, parapet included
with open(os.path.join(campus.ROOT, "research", "looks.json"), encoding="utf-8") as _f:
    SEEN = json.load(_f)

# Colours that are common on this campus, for buildings nobody has filmed: wall, trim, accent, window.
OLD = [("#d9cda6", "#a59c8d", "#a59c8d", "#4a4b46"), ("#d3c69f", "#b0a694", "#b0a694", "#4a4d4a"),
       ("#dccfa4", "#9f9688", "#9f9688", "#4b4a45"), ("#cfc39f", "#a79f92", "#a79f92", "#3f403c")]
NEW = [("#e4e0d3", "#c9c2b4", "#c8b68f", "#3a3f42"), ("#e6e0d2", "#c4bba8", "#c8b68f", "#4c5352")]


class Site:
    def __init__(self, layout, b, scale, lod):
        self.id, self.kind = b["id"], b["kind"]
        self.rng = random.Random("ned-" + b["id"])
        self.poly = geom.clean(b["footprint"])
        self.area = abs(geom.area(self.poly))
        self.around = campus.Surroundings(layout, b["id"]).near(self.poly)
        self.look = SEEN.get(self.id)
        sure = self.look and self.id not in NEWER and self.look["confidence"] in ("confirmed", "likely") and self.look["storeys"]
        self.levels = max(1, (self.look["storeys"] if sure else b["levels"]))
        self.H = HEIGHT[self.levels] if sure else b["height"]
        self.scale, self.lod = scale, lod
        self.at = [(e["x"], e["y"]) for e in b["entrances"]]
        self.cut, self.taken = (0, 0), []
        self.reshape(self.poly)
        joined.prepare(self, layout)

    def reshape(self, poly):
        """Use another outline, such as one with a court cut out, and find the doors on it."""
        self.poly, self.doors = poly, {}
        for q in self.at:
            i, s = geom.nearest_edge(poly, q)
            self.doors.setdefault(i, []).append(s)
        self.front = next(iter(self.doors), 0)

    def start(self, colours, H=None, parapet=None):
        """colours: wall, trim, accent, window (hex)."""
        wall, trim, accent, window = colours
        self.b = House(self.id, {"plaster-wall": wall, "concrete-trim": trim, "paint-accent": accent, "glass-window": window})
        self.b.lod = self.lod
        self.H = H or self.H
        self.roof = self.H - (parapet or (.75 if self.H > 4.2 else .5))
        self.fh = (self.roof - PLINTH) / self.levels
        self.floors = [PLINTH + k * self.fh for k in range(self.levels)]
        return self.b

    def seen_colours(self):
        k = self.look
        return k["wall"], k["trim"], k["accent"], k["window"]

    def margins(self, i, out=.6):
        n = len(self.poly)
        return geom.corner_margin(self.poly, i, out=out), geom.corner_margin(self.poly, (i + 1) % n, out=out)

    def blocked(self, w, s0, s1, out=1.5):
        return not all(self.around.clear(w, s, out) for s in (s0, (s0 + s1) / 2, s1))

    def limit_out(self, w, s, out):
        """Keep porches off the road."""
        return max(.9, min(out, self.around.road_gap(w.xy(s)) - .4))


def gallery_edges(t, want):
    """Edges that can carry an open corridor: long, unobstructed, between two outward corners."""
    p, n, r = t.poly, len(t.poly), []
    for i in sorted(range(n), key=lambda i: (i != t.front, -campus.edge_length(p, i))):
        w = Wall(p[i], p[(i + 1) % n])
        ok = w.L > 11 and all(geom.interior_angle(p, k % n) < 2.3 for k in (i, i + 1)) \
            and campus.edge_length(p, i - 1) > 5.5 and campus.edge_length(p, (i + 1) % n) > 5.5 \
            and not t.blocked(w, 1, w.L - 1) and not any(abs(i - k) in (1, n - 1) for k in r)
        if ok:
            r.append(i)
        if len(r) == want:
            break
    return r


def entrance(t, w, s, kind, i, spec):
    """Steps, porch and a light over the door. Returns the door opening."""
    b, m = t.b, t.margins(i)
    width = spec.get("door", 1.2 if kind == "small" else 2.0)
    s = max(m[0] + width / 2 - .3, min(w.L - m[1] - width / 2 + .3, s))
    h = min(2.75 if t.fh > 3.4 else 2.3, t.roof - PLINTH - .5)
    fill = spec.get("leaf", "wood-door" if kind in ("small", "posts") else "glass-window")
    door = dict(s0=s - width / 2, s1=s + width / 2, z0=PLINTH, z1=PLINTH + h, kind="door", fill=fill, depth=.3,
                reveal=spec.get("wall", "plaster-wall"), cols=max(1, round(width / .95)))
    out = t.limit_out(w, s, {"small": 1.1, "slab": 1.9, "posts": 3.0, "portal": 1.3, "wide": 2.2}[kind])
    side = min(width / 2 + (.45 if kind == "small" else 1.1), s - .05, w.L - s - .05)
    top, trim = PLINTH + h + .14, "concrete-trim"
    if kind == "portal":
        frame = spec.get("portal", trim)
        for x in (s - side, s + side - .3):
            b.box(frame, w, x, x + .3, 0, out, 0, top + .55, "kb")
        b.box(frame, w, s - side + .3, s + side - .3, 0, out, top, top + .55, "klr")
        parts.steps(b, "paving-steps", w, s - side + .35, s + side - .35, out - .3, PLINTH)
    else:
        if spec.get("board"):  # plain name board; the app writes on it
            b.box(spec["board"], w, s - side, s + side, 0, .1, top + .62, top + 1.2, "k")
        parts.steps(b, "paving-steps", w, s - side, s + side, out - .1 if kind == "posts" else out * .6, PLINTH)
        t0 = .12 if kind == "small" else .16
        b.box(trim, w, s - side - .1, s + side + .1, 0, out, top, top + t0, "k")
        if kind != "small":  # upstand along the edge of the slab
            b.box(trim, w, s - side - .1, s + side + .1, out - .12, out, top + t0, top + .5, "b")
            for x in (s - side - .1, s + side):
                b.box(trim, w, x, x + .1, 0, out - .12, top + t0, top + .5, "bk")
        if kind == "posts":
            for x in (s - side + .1, s + side - .1):
                b.box(trim, w, x - .14, x + .14, out - .4, out - .12, PLINTH if out - .1 > out - .4 else 0, top, "tb")
    if t.lod < 2:
        b.box("metal-white", w, s - .3, s + .3, .02, .08, top - .1, top - .05, "k")  # tube light
    t.cut = (s - side - .3, s + side + .3)
    return door


def windows(t, w, i, spec, doors):
    """Ordinary wall of one building: evenly spaced windows, with everything spec asks for (see specs.py)."""
    b, m, bay = t.b, t.margins(i), spec["bay"] * t.scale
    mat = spec.get("wall", "plaster-wall")
    ww, wh = spec["ww"], min(spec["wh"], t.fh - spec["sill"] - .45)
    if w.L < 2.6 or w.L < ww + 1.2:
        b.wall(mat, w, 0, t.H, doors)
        return
    if spec.get("ends") and w.L < spec["ends"] and not doors:  # blank end wall
        b.wall(mat, w, 0, t.H, [])
        return
    at = parts.bays(w, *m, min(bay, max(ww + .3, w.L - sum(m))))
    at = [s for s in at if s - ww / 2 > .35 and s + ww / 2 < w.L - .35 and not t.blocked(w, s - ww / 2, s + ww / 2)]
    step = at[1] - at[0] if len(at) > 1 else bay
    grille, open_side = spec.get("grille", ()), bool(at)
    near = [s + o * (ww / 2 + .09) for s in at for o in (-1, 1)] if spec.get("pair") else at
    facade.window_wall(b, w, mat, 0, t.H, t.floors, near, ww, spec["sill"], wh, doors, spec["hood"], spec.get("sills", True),
                       ac=spec["ac"] if t.lod < 2 else spec["ac"] * .5, ajar=spec["ajar"], grille=grille, hood_out=spec.get("hood_out", .55),
                       trim=spec.get("hood_mat", "concrete-trim"), depth=spec.get("depth", .18),
                       skip=lambda s, k: k == 0 and doors and t.cut[0] < s + ww / 2 and s - ww / 2 < t.cut[1])
    joints = [at[0] - step / 2] + [s + step / 2 for s in at] if at else []
    joints = [s for s in joints if .15 < s < w.L - .15]
    clear = [s for s in joints if not (doors and t.cut[0] < s < t.cut[1])]
    if spec.get("piers"):
        wide, out = spec["piers"]
        wide = wide if wide > 0 else step + wide  # negative: what the pair of windows takes away from the bay
        for s in joints:
            b.box(spec.get("pier", "concrete-trim"), w, s - wide / 2, s + wide / 2, 0, out, 0 if s in clear else PLINTH + 3.3, t.roof + .1, "kb")
    if spec.get("strips"):  # flat painted strips between the bays
        for s in joints[::spec["strips"]]:
            b.box("paint-accent", w, s - .32, s + .32, 0, .05, 0 if s in clear else PLINTH + 3.3, t.H - .2, "kb")
    if spec.get("fins"):
        gap = spec["fins"] * t.scale
        n = max(2, round((w.L - sum(m)) / gap))
        for j in range(n + 1):
            s = m[0] + (w.L - sum(m)) * j / n
            low = PLINTH + 3.3 if doors and t.cut[0] < s < t.cut[1] else .45
            b.box("concrete-trim", w, s - .06, s + .06, 0, .5, low, t.roof + .1, "kb")
    if open_side and w.L > 6:
        down = [clear[0] if spec.get("piers") is None and clear else .3]
        if w.L > 12 and len(clear) > 2:
            down += clear[4::5] if t.lod < 1 else [clear[-1]]
        for s in down:
            b.downpipe(w, max(.25, s - (.45 if spec.get("strips") or spec.get("fins") else 0)), t.roof, d=.16 if not spec.get("piers") else spec["piers"][1])
    if t.lod < 1 and open_side and w.L > 9 and spec["ac"] and t.levels > 1:  # a loose cable along the band
        b.conduit(w, at[0], at[-1], t.floors[1] - .4, .15 if spec.get("band") else 0)


def gallery(t, line, w, i, spec, setback):
    """Open corridor: slabs, square columns and solid rails on the wall line, rooms behind."""
    b, trim, wall = t.b, "concrete-trim", spec.get("wall", "plaster-wall")
    at0 = (t.doors.get(i) or [line.L / 2])[0]
    at0 = max(2.2, min(line.L - 2.2, at0))
    bay = spec.get("room", 3.7) * t.scale
    cols = [at0 + (k + .5) * bay for k in range(-60, 60)]
    cols = [.2] + [c for c in cols if 1.4 < c < line.L - 1.4] + [line.L - .2]
    size = .34
    b.box("paving-steps", line, 0, line.L, -setback, 0, 0, PLINTH, "kb")
    for z in t.floors[1:]:
        b.box(trim, line, 0, line.L, -setback, .06, z - .38, z, "k")
        if spec.get("rails"):  # two horizontal rails instead of a solid one
            for h in (.5, .92):
                b.box(trim, line, 0, line.L, -.16, -.04, z + h, z + h + .1, "lr")
        else:
            b.box(spec.get("rail", wall), line, 0, line.L, -.14, 0, z, z + .92, "b")
            b.box(trim, line, -.02, line.L + .02, -.19, .05, z + .92, z + 1.0, "")
        if t.lod < 1:
            for c in cols[1:-1:2]:  # drain spouts
                b.box("metal-pipe", line, c - .4, c - .33, 0, .28, z + .02, z + .08, "k")
        if spec.get("jali") and t.lod < 2:  # patterned blocks between some of the columns
            for c0, c1 in list(zip(cols, cols[1:]))[1::3]:
                parts.screen(b, trim, line, c0 + size / 2, c1 - size / 2, z + 1.0, z + t.fh - .38, .2, .62)
    for c in cols:
        if spec.get("round"):
            b.cylinder(spec["round"], line.xy(c, -.2), .17, PLINTH, t.roof - .3, 8, top=False)
            continue
        b.box(spec.get("post", trim), line, c - size / 2, c + size / 2, -size - .02, -.02, PLINTH, t.roof - .3, "tb")
    off = (line.a[0] - w.a[0]) * w.u[0] + (line.a[1] - w.a[1]) * w.u[1]
    ops, c0 = [], at0 + off
    for k, z in enumerate(t.floors):
        for s in parts.bays(w, .4, .4, bay, c0):
            j = round((s - c0) / bay)
            if j == 0 and k == 0:
                ops.append(dict(s0=s - 1, s1=s + 1, z0=z, z1=z + min(2.75, t.fh - .45), kind="door", fill="wood-door", depth=.2, cols=2))
            elif j % 2:
                ops.append(dict(s0=s - 1.2, s1=s - .2, z0=z + .01, z1=z + min(2.7, t.fh - .45), kind="door", fill="wood-door", depth=.16, cols=1))
                ops.append(dict(s0=s + .2, s1=s + 1.35, z0=z + 1.0, z1=z + 2.3, depth=.16, grille="bars" if t.lod < 1 and k == 0 else None))
            else:
                ops.append(dict(s0=s - 1.25, s1=s + 1.25, z0=z + 1.0, z1=z + 2.4, depth=.16, ajar=b.rng.random() < .14))
            if t.lod < 1 and k == 0 and j % 4 == 3 and bay > 3.4:
                b.box("wood-door", w, s + 1.42, s + 1.52 + .0, 0, .03, z + 1.2, z + 2.1, "k")
    b.wall("plaster-inside" if spec.get("inside", True) else wall, w, 0, t.roof, ops)
    b.box(trim, line, 0, line.L, -setback, 0, t.roof - .3, t.roof - .001, "kt")
    b.box(wall, line, 0, line.L, -.2, 0, t.roof - .35, t.H, "tkb")
    for s, side in ((0, "r"), (line.L, "l")):  # close the ends above the last slab
        b.box(wall, line, s, s + .001, -setback, -.2, t.roof - .35, t.H, "fktb" + side)
    if t.id not in ("urban",):
        parts.steps(b, "paving-steps", line, at0 - 1.4, at0 + 1.4, .35, PLINTH)
    ends = [cols[1] - .3, cols[-2] - .3] if len(cols) > 3 else []
    for s in ends:
        b.downpipe(line, s, t.roof, d=.07)


def corridor_corners(t, galleries, walls, lines, setback):
    """Floors where two open corridors meet in an inner corner."""
    n = len(t.poly)
    for i in galleries:
        j = (i + 1) % n
        if j in galleries and geom.interior_angle(t.poly, j) > math.pi:
            q = [t.poly[j], lines[j].xy(0, -setback), walls[j].a, lines[i].xy(lines[i].L, -setback)]
            t.b.prism("paving-steps", q, 0, PLINTH)
            for z in t.floors[1:]:
                t.b.prism("concrete-trim", q, z - .38, z, bottom=True)


def shell(t, spec, roof=True):
    """The whole footprint with one spec. Returns the edges that became open corridors."""
    b, body, setback = t.b, t.poly, 2.3
    want = spec.get("gallery", 0)
    galleries = want if isinstance(want, (list, tuple)) else gallery_edges(t, want) if want else []
    for i in galleries:
        body = geom.shift_edge(body, i, -setback)
    lines, walls = edges(t.poly), edges(body)
    if t.tags:
        walls, extra = joined.body_walls(t.poly, dict.fromkeys(galleries, setback))
        for w in extra:
            b.wall("plaster-inside", w, 0, t.roof)
        corridor_corners(t, galleries, walls, lines, setback)
    for i, w in enumerate(walls):
        t.cut = (0, 0)
        if i in galleries:
            gallery(t, lines[i], w, i, spec, setback)
            continue
        doors = [] if i in spec.get("no_porch", ()) else [entrance(t, w, s, spec["porch"], i, spec) for s in t.doors.get(i, [])[:1]]
        own = spec.get("walls", {}).get(i)
        if i in t.tags:  # another wing stands here
            b.wall(spec.get("wall", "plaster-wall"), w, 0, t.roof if t.tags[i] == "same" else t.H, doors)
            continue
        if own:
            own(t, w, i, doors)
        else:
            windows(t, w, i, spec, doors)
        if spec.get("band"):
            for z in t.floors[1:]:
                b.box(spec.get("band_mat", "concrete-trim"), w, 0, w.L, 0, spec.get("band_out", .13), z - spec.get("band_h", .32) - .04, z - .04, "k")
            if spec["band"] == "roof":
                b.box("concrete-trim", w, 0, w.L, 0, .13, t.roof - .15, t.H - .14, "ktb")
        if spec.get("corners") and w.L > 3.5:  # painted upright edges
            for s in (0, w.L - .3):
                b.box("paint-accent", w, s, s + .3, 0, .05, PLINTH, t.H - .1, "kb")
        b.box("concrete-dark", w, 0, w.L, 0, .045, 0, PLINTH - .05, "kb")
    if roof:
        if t.tags:
            joined.roof(t, spec.get("wall", "plaster-wall"), spec.get("rooftop", "roof-flat"), spec.get("cap", "concrete-trim"))
            joined.bridges(t, spec.get("wall", "plaster-wall"), spec.get("rooftop", "roof-flat"))
        else:
            facade.flat_roof(b, spec.get("wall", "plaster-wall"), t.poly, t.roof, t.H, spec.get("cap", "concrete-trim"), spec.get("rooftop", "roof-flat"))
        less = 1 if t.lod < 1 else .5
        facade.clutter(b, t.poly, t.roof, spec["stairs"], spec["tanks"], round(spec["vents"] * less), round(spec["roof_ac"] * less),
                       spec["solar"], spec.get("wall", "plaster-wall"), taken=t.taken)
    return galleries
