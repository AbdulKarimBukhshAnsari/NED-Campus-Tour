"""Buildings first identified by the newer vlogs (research/vlogs/). research/looks.json has no entry for them yet, so their
colours are here. Evidence and confidence come from the vlog files."""
import glob
import json
import math
import os

import campus
import geom
import parts
from block import PLINTH, shell
from builder import Wall
from facade import edges
from specials import chair
from specs import spec


# Entries of the vlog files that had no ID yet, by the start of their id or problem text.
NAMES = {"electrical (row A, rear": "classrooms-a2", "mechanical (row B, rear": "classrooms-b2", "mechanical (row C, front": "classrooms-c1",
         "mechanical (row C, rear": "classrooms-c2", "no-id: row C octagon": "lecture-hall-1", "no-id: west octagon": "lecture-hall-2",
         "Missing: Habib Metro ATM kiosk": "atm-habib-metro", "Missing: ruin beside central-store": "central-store-ruin"}


# Wings that are described under a neighbour's id, by the start of the problem text.
PART_OF = {"The three Electronic outlines": "electronic-west", "Middle spine": "electronic-spine", "The north range of the large court": "electronic-north",
           "Modelled 2 storeys and alone": "textile-west", "Missing parts: this is only": "textile-east", "The south wing that joins": "automotive-south"}


def evidence(ids):
    """id -> confidence and evidence, for the buildings in ids."""
    found = {}
    for path in sorted(glob.glob(os.path.join(campus.ROOT, "research", "vlogs", "*.json"))):
        with open(path, encoding="utf-8") as f:
            for x in json.load(f):
                own = x.get("id")
                own = next((v for k, v in NAMES.items() if (own or x.get("problem", "")).startswith(k)), own)
                wing = next((v for k, v in PART_OF.items() if x.get("problem", "").startswith(k)), None)
                for k in {own, wing} & ids if x["evidence"] else ():
                    if x["confidence"] in ("confirmed", "likely"):
                        old = found.get(k, dict(confidence="likely", evidence=[]))
                        sure = "confirmed" if "confirmed" in (x["confidence"], old["confidence"]) else "likely"
                        found[k] = dict(confidence=sure, evidence=[*old["evidence"], *(e for e in x["evidence"] if e not in old["evidence"])])
    return found


def library_colours():
    with open(os.path.join(campus.ROOT, "research", "looks.json"), encoding="utf-8") as f:
        k = json.load(f)["library"]
    return {"plaster-wall": k["wall"], "concrete-trim": k["trim"], "glass-window": k["window"]}


def middle(poly):
    return tuple(sum(q[k] for q in poly) / len(poly) for k in (0, 1))


def stationery(t):
    """Small cream shop under two stacked thick pale slabs, a dark glass door with a sign board, a serving counter."""
    b = t.start(("#ddd2ae", "#d8d3c4", "#a8392f", "#3a3f42"), 3.7)
    r = t.roof = 3.0
    for i, w in enumerate(edges(t.poly)):
        c, ops = w.L / 2, []
        if i == t.front:
            c = min(max(t.doors[i][0], 2), w.L - 2)
            ops = [dict(s0=c - .9, s1=c + .9, z0=PLINTH, z1=2.45, kind="door", fill="glass-window", cols=2, depth=.2, frame="metal-dark")]
            parts.steps(b, "paving-steps", w, c - 1.5, c + 1.5, 1.0, PLINTH)
            b.box("paint-accent", w, c - 1.6, c, 0, .1, 2.5, 2.95, "k")
            b.box("paint-blue", w, c, c + 1.6, 0, .1, 2.5, 2.95, "k")
            for x in (c - 1.9, c + 1.45):
                if .2 < x < w.L - .7:
                    b.box("paint-white", w, x, x + .42, 0, .02, 1.3, 1.9, "k")
        elif w.L > 8:
            ops = [dict(s0=c - 1.5, s1=c + 1.5, z0=1.05, z1=2.3, kind="plain", depth=.5, fill="concrete-dark", reveal="plaster-wall")]
            b.box("concrete-trim", w, c - 1.6, c + 1.6, 0, .35, .97, 1.05, "k")  # canteen counter
        else:
            ops = [dict(s0=c - .6, s1=c + .6, z0=1.1, z1=2.2, depth=.18, grille="bars")]
            b.ac(w, c + 1.4, .4)
        b.wall("plaster-wall", w, 0, r, ops)
        b.box("concrete-dark", w, 0, w.L, 0, .04, 0, .28, "kb")
    b.prism("concrete-trim", geom.offset(t.poly, .7), r, r + .3, bottom=True)
    b.prism("concrete-trim", geom.offset(t.poly, .35), r + .3, r + .68, "roof-flat")
    b.lying_tank(middle(t.poly), edges(t.poly)[0].u, r + .68)
    return "small shop under two stacked slabs"


def blue_bands(t):
    """White, with deep blue bands at the foot and the roof edge, and a shaded front on posts."""
    b = t.start(("#e6e6df", "#2f4f8c", "#2f4f8c", "#3b4044"))
    shell(t, spec(bay=3.4, ww=1.5, wh=1.25, sill=1.1, hood="flat", hood_out=.4, band=False, porch="small", gallery=1, ac=.12, vents=3, tanks=("lying",)))
    for w in edges(t.poly):
        b.box("paint-accent", w, 0, w.L, 0, .05, t.roof, t.roof + .35, "k")
    return "white with deep blue bands"


def admission(t):
    """Two storeys round a small court open to the avenue: pale blue-grey, small square windows, skylight boxes on the roof."""
    t.levels = 2
    b = t.start(("#b9c0cc", "#9aa3b3", "#9aa3b3", "#4a4f57"), 7.5, .5)
    shell(t, spec(bay=3.0, ww=1.0, wh=1.0, sill=1.2, hood=None, depth=.28, band=True, porch="slab", ac=.2, vents=3, roof_ac=3, stairs=0, tanks=("lying",)))
    pts, u = [q for q in geom.grid(t.poly, 2.0) if geom.edge_dist(t.poly, q) > 2.2], edges(t.poly)[0].u
    done = []
    for q in pts:
        if len(done) < 6 and all(math.dist(q, o) > 5.5 for o in done):
            done.append(q)
            b.free_box("plaster-wall", q, u, 1.0, .8, t.roof, t.roof + .7)
            b.free_box("glass-window", q, u, .85, .65, t.roof + .7, t.roof + .74)
    return "pale blue-grey court block with skylights"


def long_block(t):
    """One of three parts of the long cream block behind Humanities: white parapet, flat pale roof."""
    b = t.start(("#ddd1ab", "#e8e6dd", "#e8e6dd", "#454a4a"))
    shell(t, spec(bay=3.3, ww=1.5, wh=1.2, sill=1.1, hood="flat", hood_out=.45, band="roof", porch="slab" if t.id == "building-21" else "small", ac=.14, vents=3, tanks=("lying",) if t.id != "building-28" else ()))
    return "cream with a white parapet"


def corner_canteen(t):
    """Mech Corner: a cream kiosk with dark serving openings, and dark blue-grey posts that carry flat canopies and shade net."""
    b = t.start(("#d9cda8", "#cfc9ba", "#2f8f9c", "#33383a"), 3.4)
    b.colours |= {"metal-post": "#45525e", "roof-net": "#4d7a55", "roof-sheet-blue": "#2f8fa8"}
    i = max(range(len(t.poly)), key=lambda k: edges(t.poly)[k].L)
    w = edges(t.poly)[i]
    n = len(t.poly)
    deep = min(edges(t.poly)[(i + 1) % n].L, 3.2)
    rect = [w.xy(.1, -.05), w.xy(w.L * .45, -.05), w.xy(w.L * .45, -deep), w.xy(.1, -deep)]
    for k, f in enumerate(edges(rect)):  # kiosk
        m = max(1, round(f.L / 2.4))
        ops = [dict(s0=f.L * (j + .5) / m - .85, s1=f.L * (j + .5) / m + .85, z0=1.0, z1=2.2, kind="plain", depth=.6, fill="concrete-dark", reveal="plaster-wall") for j in range(m)] if k in (0, 2) else []
        b.wall("plaster-wall", f, 0, 2.9, ops)
        for o in ops:
            b.box("concrete-trim", f, o["s0"] - .1, o["s1"] + .1, 0, .3, .93, 1.0, "k")
    b.prism("concrete-trim", geom.offset(rect, .35), 2.9, 3.1, "roof-flat", bottom=True)
    s0, s1, zs = w.L * .45 + .3, w.L - .1, 2.75
    b.box("roof-sheet-blue", w, s0, s1, -deep, 0, zs, zs + .05, "")
    for a in (s0 + .1, (s0 + s1) / 2, s1 - .1):
        for d in (-.12, -deep + .12):
            b.box("metal-post", w, a - .06, a + .06, d - .06, d + .06, 0, zs, "tb")
    for a in (s0, s1 - .08):
        b.box("metal-post", w, a, a + .08, -deep, 0, zs - .14, zs, "t")
    # A second canopy with shade net over the short arm of the plan.
    j = max((k for k in range(n) if k != i and abs(edges(t.poly)[k].u[0] * w.u[0] + edges(t.poly)[k].u[1] * w.u[1]) < .4), key=lambda k: edges(t.poly)[k].L)
    g = edges(t.poly)[j]
    b.box("roof-net", g, .1, g.L - .1, -3.4, -.1, 2.5, 2.53, "")
    for a in (.2, g.L - .2):
        for d in (-.25, -3.3):
            b.box("metal-post", g, a - .05, a + .05, d - .05, d + .05, 0, 2.5, "tb")
    for a in (.3, .5, .7):
        for d in (-1.2, -2.3):
            chair(b, g, g.L * a, d, "paint-yellow", .0)
    return "canteen kiosk with canopies"


def twin_blocks(t):
    """Two small cream blocks side by side with flat roofs and grey metal double doors."""
    b = t.start(("#ddd2ad", "#cfc8b6", "#8d9296", "#3e4242"), 3.5)
    i = t.front
    w = edges(t.poly)[i]
    D = min(e.L for e in edges(t.poly))
    r = 3.0
    for q0, q1, h in ((.0, w.L * .49, r), (w.L * .56, w.L, r - .25)):
        rect = [w.xy(q0, 0), w.xy(q1, 0), w.xy(q1, -D), w.xy(q0, -D)]
        for k, f in enumerate(edges(rect)):
            c, ops = f.L / 2, []
            if k == 0:
                ops = [dict(s0=c - .8, s1=c + .8, z0=.12, z1=2.3, kind="door", fill="metal-white", cols=2, depth=.12)]
                b.box("concrete-trim", f, c - 1.1, c + 1.1, 0, .6, 2.45, 2.55, "k")
            elif k == 2 and f.L > 3:
                ops = [dict(s0=c - .6, s1=c + .6, z0=1.4, z1=2.2, depth=.16, grille="bars")]
            b.wall("plaster-wall", f, 0, h, ops)
            b.box("concrete-dark", f, 0, f.L, 0, .04, 0, .25, "kb")
        b.prism("concrete-trim", geom.offset(rect, .18), h, h + .28, "roof-flat", bottom=True)
        b.vent(middle(rect), w.u, h + .28, .4)
    return "two small blocks side by side"


def pavilion(t):
    """Free-standing eight-sided lecture hall: high small windows, a deep roof edge. Square data footprints lose their corners."""
    b = t.start(("#cfc8b6", "#b4ac9c", "#b4ac9c", "#4b5257"))
    if len(t.poly) == 4:
        p, cut = t.poly, []
        for k in range(4):
            e, a = Wall(p[k], p[(k + 1) % 4]), .293
            cut += [e.xy(e.L * a), e.xy(e.L * (1 - a))]
        t.reshape(cut)
    shell(t, spec(bay=2.6, ww=1.2, sill=2.0, wh=.8, hood="flat", hood_out=.35, band="roof", porch="slab", ac=.15, vents=2, roof_ac=2, stairs=0, tanks=()))
    return "eight-sided pavilion"


def civil_vaults(t):
    """Two barrel vaults side by side, one tall storey; solid curved gables over grey openings face the car park."""
    b = t.start(("#cfc6ab", "#b3aa92", "#b3aa92", "#6f706c"), 6.2)
    b.colours |= {"roof-old": "#9a917f", "plaster-side": "#cfc6ab"}
    e = edges(t.poly)
    i = max((k for k in range(4) if e[k].L < max(x.L for x in e) - 1), key=lambda k: e[k].n[0] + e[k].n[1])
    w, D, spring = e[i], e[(i + 1) % 4].L, 4.0
    in_, half = w.out(-.4), w.L / 2
    for k in range(2):
        arch = b.vault(in_, k * half + .12, (k + 1) * half - .12, .8 - D, 0, spring, half * .3, "roof-old", ribs=0, over=.38, gable="plaster-side")
        b.gable("plaster-side", in_, 0, arch, spring, True)
        b.gable("plaster-side", in_, .8 - D, arch, spring, False)
    body = [in_.xy(0), in_.xy(w.L), in_.xy(w.L, .8 - D), in_.xy(0, .8 - D)]
    for k, f in enumerate(edges(body)):
        ops = []
        if k == 0:
            for c in (half * .5, half * 1.5):
                ops.append(dict(s0=c - 1.2, s1=c + 1.2, z0=.1, z1=2.9, kind="shutter", fill="metal-dark", depth=.3))
        elif not t.blocked(f, .5, f.L - .5, 1):
            ops = [dict(s0=s - .8, s1=s + .8, z0=1.5, z1=2.7, depth=.2, grille="bars") for s in parts.bays(f, 1, 1, 3.4)]
        b.wall("plaster-wall", f, 0, spring + .02, ops)
        b.box("concrete-dark", f, 0, f.L, 0, .04, 0, .3, "kb")
        for s in (.15, half, f.L - .15) if k in (0, 2) else (.15, f.L - .15):
            b.box("concrete-trim", f, s - .14, s + .14, 0, .2, 0, spring, "kb")
    b.box("concrete-trim", in_, half - .2, half + .2, .4 - D, .4, spring - .05, spring + .28, "")  # gutter between the vaults
    return "two barrel vaults"


def low_block(t):
    """Small low block with a raised roof edge and three square roof boxes in a line."""
    t.levels = 1
    b = t.start(("#cdc6b3", "#d2ccbe", "#a59c8d", "#4a4d4a"), 4.4)
    shell(t, spec(bay=3.6, ww=1.5, hood="flat", band="roof", porch="slab", stairs=0, vents=0, tanks=(), ac=.1))
    e = max(edges(t.poly), key=lambda w: w.L)
    c = middle(t.poly)
    for x in (-3, 0, 3):
        q = (c[0] + e.u[0] * x, c[1] + e.u[1] * x)
        b.free_box("plaster-wall", q, e.u, .7, .7, t.roof, t.roof + .8)
        b.free_box("concrete-trim", q, e.u, .8, .8, t.roof + .8, t.roof + .9, "")
    return "low block with three roof boxes"


def long_strips(t):
    """The two CSIT blocks beside the avenue: beige walls, wide low window strips upstairs, a broken row below."""
    front_block = t.id == "csit-labs"
    if not front_block:
        t.levels = 3
    b = t.start(("#c9bfa2" if front_block else "#cbc2a8", "#aba389", "#aba389", "#3b3d3b"), 8.0 if front_block else 10.6)
    e = edges(t.poly)
    face = max(range(len(e)), key=lambda k: e[k].L * (.84 * e[k].n[0] + .55 * e[k].n[1]))
    end = max(range(len(e)), key=lambda k: min(e[k].L, 25) * (.59 * e[k].n[0] - .81 * e[k].n[1]))

    def strips(t, w, i, doors):
        n, ops = 7 if front_block else 9, []
        for k in range(n):
            a, c = w.L * k / n, w.L * (k + 1) / n
            for z in t.floors[1:]:
                ops.append(dict(s0=a + .5, s1=c - .5, z0=z + 1.2, z1=z + 2.3, depth=.25, cols=4))
                b.sill(w, a + .5, c - .5, z + 1.2)
            if b.rng.random() < .7 and not any(d["s0"] < c and d["s1"] > a for d in doors):
                m = (a + c) / 2
                ops.append(dict(s0=m - 1.1, s1=m + 1.1, z0=t.floors[0] + 1.2, z1=t.floors[0] + 2.2, depth=.2))
                if b.rng.random() < .35:
                    b.ac(w, m, .5)
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        b.downpipe(w, .3, t.roof)

    def plain(t, w, i, doors):
        b.wall("plaster-wall", w, 0, t.H, doors)
        b.downpipe(w, w.L - .4, t.roof)
    walls = {face: strips} | ({end: plain} if front_block else {})
    shell(t, spec(bay=4.4, ww=2.2, wh=1.1, sill=1.2, hood=None, band=False, porch="slab", vents=9, roof_ac=4, tanks=("lying", "lying"), ac=.12, walls=walls))
    if front_block:  # raised rib across the roof, a third of the way from the south-east end
        w = e[face]
        s = w.L * (.33 if (w.xy(0)[1] < w.xy(w.L)[1]) else .67)
        depth = min(x.L for x in e if x.L > 15) if any(x.L > 15 for x in e) else 12
        b.box("concrete-trim", w, s - .15, s + .15, -depth + 1.5, -.3, t.roof, t.H + .3, "b")
    return "long beige block with window strips"


def bank_box(t):
    """Tall plain white block with a few small upright slots high up and a dark railing in front."""
    t.levels = 2
    b = t.start(("#dcdcd8", "#c9c9c4", "#8d8c8a", "#4a4d50"), 7.6)

    def blank(t, w, i, doors):
        n = max(1, round(w.L / 3.2))
        ops = [dict(s0=w.L * (k + .5) / n - .22, s1=w.L * (k + .5) / n + .22, z0=5.0, z1=6.1, cols=1, depth=.2) for k in range(n)] if w.L > 4 else []
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        if i == t.front and doors:
            for a, c in ((.3, t.cut[0] - .6), (t.cut[1] + .6, w.L - .3)):
                if c - a > 1:
                    b.rail(w, a, c, 1.2, 0, 1.0, "metal-dark", bars=3)
    shell(t, spec(band=False, porch="slab", stairs=0, vents=3, roof_ac=3, tanks=("lying",), walls={i: blank for i in range(len(t.poly))}))
    return "plain white box with slots"


def cabin(t):
    """building-39: long low white cabin with one wide window group. building-44: blank white box with two small vents."""
    wide = t.id == "building-39"
    b = t.start(("#e4e0dc", "#cfcbc4", "#8d8c8a", "#2f3f55") if wide else ("#ebe6d6", "#d9d3c8", "#8d8c8a", "#3a3a38"), 3.6 if wide else 4.0)
    e = edges(t.poly)
    face = max((k for k in range(len(e)) if k != t.front), key=lambda k: e[k].L * (.55 * e[k].n[0] - .83 * e[k].n[1]))

    def side(t, w, i, doors):
        c, ops = w.L / 2, []
        if i == face and wide:
            ops = [dict(s0=max(.4, c - 2.4), s1=min(w.L - .4, c + 2.4), z0=1.0, z1=2.4, depth=.15, cols=4)]
        elif i == face:
            ops = [dict(s0=x - .25, s1=x + .25, z0=2.9, z1=3.2, depth=.15, kind="plain", fill="concrete-dark") for x in (w.L * .3, w.L * .7)]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        if i == (face + 1) % len(e) and w.L > 2.5:
            b.ac(w, c, .5)
    shell(t, spec(band=False, porch="small", stairs=0, vents=1, tanks=(), walls={i: side for i in range(len(e))}))
    return "plain white cabin" if wide else "blank white box"


def store_hall(t):
    """Long flat-roofed hall: cream walls, a row of small high openings on the avenue side, a dish and vent stubs."""
    b = t.start(("#d8cda9", "#aaa79c", "#aaa79c", "#43474a"))
    e = edges(t.poly)
    face = max(range(len(e)), key=lambda k: e[k].L * (.52 * e[k].n[0] - .85 * e[k].n[1]))

    def high(t, w, i, doors):
        at = [s for s in parts.bays(w, 1, 1, 3.0) if not doors or s < t.cut[0] - .8 or s > t.cut[1] + .8 or t.H > 7]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *(dict(s0=s - .6, s1=s + .6, z0=t.H - 2.3, z1=t.H - 1.5, depth=.2) for s in at)])
        for s in (.4, w.L / 3, w.L * 2 / 3, w.L - .4):
            b.downpipe(w, s, t.roof)
    shell(t, spec(bay=4.6, ww=1.4, sill=1.6, wh=.9, hood=None, band=False, porch="slab", stairs=0, vents=20, ac=.05, tanks=("lying",), walls={face: high}))
    c = middle(t.poly)
    b.cylinder("metal-pipe", (c[0] + 4, c[1]), .05, t.roof, t.roof + 1.0, 6)
    b.cylinder("metal-white", (c[0] + 4, c[1]), .1, t.roof + 1.0, t.roof + 1.35, 14, r1=.9, bottom=True, top=False)
    return "long hall with high openings"


def terrace_wing(t):
    """Low entrance wing of the library: the library's cream walls, glazed bays, a flat terrace roof with a rail."""
    b = t.start(("#d8ca9f", "#b8ad98", "#b8ad98", "#4a4640"), 4.0)
    b.colours |= library_colours()
    shell(t, spec(bay=2.8, ww=2.0, sill=.5, wh=2.1, hood=None, band="roof", porch="small", stairs=0, vents=0, tanks=(), ac=0))
    for w in edges(geom.offset(t.poly, -.15)):
        if w.L > 1:
            b.rail(w, .05, w.L - .05, 0, t.H, .8, "metal-pipe", bars=2)
    return "low terrace wing of the library"


def bank_kiosk(t):
    """Small glass and grey box with a dark green band."""
    b = t.start(("#b9bcbc", "#a4a8a8", "#23493a", "#2e3638"), 3.1)
    for i, w in enumerate(edges(t.poly)):
        ops = [dict(s0=.3, s1=w.L - .3, z0=.15, z1=2.35, kind="door" if i == t.front else "window", fill="glass-window", depth=.1, cols=2, frame="metal-frame")] if i == t.front or i == (t.front + 1) % len(t.poly) else []
        b.wall("plaster-wall", w, 0, 3.1, ops)
        b.box("paint-accent", w, -.05, w.L + .05, 0, .08, 2.45, 2.95, "k")
    b.polygon("roof-flat", t.poly, 3.1)
    return "glass bank machine booth"


def small_kiosk(t):
    b = t.start(("#d9cfb0", "#b9b09c", "#8d8579", "#43474a"), 3.2)
    shell(t, spec(bay=2.6, ww=1.2, hood="flat", hood_out=.5, band="roof", porch="small", stairs=0, vents=1, tanks=(), ac=.1))
    return "small cream kiosk"


def ruin(t):
    """Roofless frame: low cream walls and open brown beams in a grid of bays."""
    b = t.start(("#d2c7a4", "#8a7560", "#8a7560", "#4a4d4a"), 4.0)
    p = t.poly
    e = edges(p)
    i = max(range(len(e)), key=lambda k: e[k].L)
    w, D = e[i], min(x.L for x in e if x.L > 3)
    for k, f in enumerate(e):
        n = max(1, round(f.L / 4.5))
        for j in range(n):
            if b.rng.random() < .75:
                b.box("plaster-wall", f, f.L * j / n + .2, f.L * (j + 1) / n - .2, -.3, -.1, 0, b.rng.choice((.9, 1.2, 1.2, 2.0)), "b")
    n, m = max(2, round(w.L / 4.5)), max(1, round(D / 4.5))
    ok = lambda s, d: geom.inside(p, w.xy(s, d))  # noqa: E731
    for j in range(n + 1):
        for k in range(m + 1):
            s, d = .3 + (w.L - .6) * j / n, -.3 - (D - .6) * k / m
            if not ok(s, d):
                continue
            b.box("concrete-trim", w, s - .16, s + .16, d - .16, d + .16, 0, 3.6, "b")
            s2, d2 = .3 + (w.L - .6) * (j + 1) / n, -.3 - (D - .6) * (k + 1) / m
            if j < n and ok(s2, d):
                b.box("concrete-trim", w, s, s2, d - .13, d + .13, 3.2, 3.6, "")
            if k < m and ok(s, d2):
                b.box("concrete-trim", w, s - .13, s + .13, d2, d, 3.2, 3.6, "")
    return "roofless frame"


# Partly seen, mostly from the air: colours (wall, trim, accent, window) and settings.
PART = {
    "mechanical-south": (("#cfc6b2", "#a79d8b", "#a79d8b", "#4a4d4a"), dict(bay=3.8, ww=1.7, hood="flat", band=False, piers=(.28, .16), porch="slab", stairs=1, vents=6, tanks=("lying",))),
    "cis-classrooms": (("#cfc8b6", "#aaa294", "#aaa294", "#4b5257"), dict(bay=3.2, ww=1.9, sill=1.7, wh=.8, hood="flat", hood_out=.4, band=False, porch="slab", stairs=0, vents=5, tanks=("lying",))),
    "staff-centre": (("#d6cbb4", "#b5aa94", "#3f6e96", "#4a4d4a"), dict(bay=3.6, ww=1.6, hood="slope", band="roof", porch="slab", stairs=0, vents=3, tanks=("lying",))),
    "telecom-labs": (("#cdc9bd", "#a9a69d", "#a9a69d", "#3f474c"), dict(bay=3.0, ww=1.9, wh=1.3, hood=None, band=True, porch="slab", stairs=1, vents=8, roof_ac=6, tanks=("lying",))),
    "electrical": (("#d3c9ae", "#a39a88", "#a39a88", "#4a4d4a"), dict(bay=3.0, ww=1.5, sill=1.7, wh=.8, hood=None, band=False, porch="slab", stairs=1, vents=8, tanks=("lying",))),
    "cis-electrical-block": (("#d8cda8", "#a59c8d", "#a59c8d", "#4b4a45"), dict(bay=3.4, ww=1.8, hood="flat", band=True, porch="slab", stairs=1, vents=8, tanks=("lying", "lying"))),
}


ROW = (("#d3c9ae", "#a39a88", "#a39a88", "#4a4d4a"), dict(bay=3.0, ww=1.5, sill=1.7, wh=.8, hood=None, band=False, porch="slab", stairs=0, vents=7, tanks=("lying",)))
PART |= {k: ROW for k in ("mechanical", "classrooms-a2", "classrooms-b2", "classrooms-c1", "classrooms-c2")}
# These two end at the covered walk of the signed west entrance, so their end doors keep a shallow porch.
PART |= {k: (ROW[0], ROW[1] | dict(porch="small", door=2.0, leaf="glass-window")) for k in ("mechanical", "classrooms-c1")}


def part_seen(t):
    colours, own = PART[t.id]
    t.start(colours)
    shell(t, spec(**dict(ac=.14, roof_ac=2) | own))
    return "partly seen"


VLOGS = dict.fromkeys(PART, part_seen) | {
    "civil-labs-1": low_block, "civil-labs-2": civil_vaults, "civil-labs-3": civil_vaults, "csit-labs": long_strips, "csit-offices": long_strips,
    "bank-nbp": bank_box, "building-39": cabin, "building-44": cabin, "central-store": store_hall, "atm-habib-metro": bank_kiosk, "library-kiosk": small_kiosk,
    "central-store-ruin": ruin, "building-26": terrace_wing, "lecture-hall-1": pavilion, "lecture-hall-2": pavilion, "building-34": stationery, "building-12": blue_bands, "admission-centre": admission, "building-21": long_block, "building-27": long_block,
         "building-28": long_block, "building-42": corner_canteen, "building-33": twin_blocks, "electrical-lecture-hall": pavilion, "cis-lecture-hall": pavilion}
