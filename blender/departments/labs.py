"""The laboratories south of the Civil Engineering walk, after the department tour (OJ0Vxj4-234 at 394, 416, 430 to 445 and 646 s):
painted block walls, a high band of steel grid windows with pale glass, a covered walk with a raised floor, slim grey posts and
a low parapet, brown double doors with a small blue sign above. Which filmed laboratory is which building is not proven, so all
of them share this construction; the roofs are those seen from the avenue. CSIT Labs: Pt_EgNgqbJM at 85 to 89 s.
build.py takes these after feedback.py."""
import facade
from block import PLINTH, shell
from builder import edges
from specs import spec

WALLS = ("#ddd2b0", "#9b9484", "#9b9484", "#a3b3ba")
MORE = {"metal-frame": "#5f625e", "concrete-joint": "#c6ba98", "roof-old": "#9a917f", "plaster-side": "#d8cdae", "paint-blue": "#2b4f9e", "wood-door": "#6d4f3a"}


def courses(b, w, z1, z0=0, free=()):
    """Joints of the block wall up to z1, left out where a door stands (free: from, to)."""
    if b.lod < 2:
        for k in range(1, int((z1 - z0) / .4) + 1):
            z = z0 + .4 * k
            for a, c in facade.cut(.02, w.L - .02, list(free)):
                b.box("concrete-joint", w, a, c, 0, .003, z - .018, z, "kblr")


def grid(b, s0, s1, z0=2.1, z1=3.2, ajar=.25):
    """Wide steel window of panes about 60 cm wide in two or three rows."""
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, depth=.16, cols=max(2, round((s1 - s0) / .62)), rows=3 if z1 - z0 > 1.15 else 2, ajar=b.rng.random() < ajar)


def door_with_sign(b, w, s, z, h=2.15, half=.95):
    b.box("concrete-trim", w, s - half - .1, s + half + .1, 0, .05, z + h, z + h + .1, "k")
    b.box("paint-blue", w, s - .42, s + .42, .03, .07, z + h + .16, z + h + .4, "")
    b.box("paint-white", w, s - .34, s + .34, .07, .072, z + h + .25, z + h + .28, "k")  # a plain line: the words were not readable
    return dict(s0=s - half, s1=s + half, z0=z, z1=z + h, kind="door", fill="wood-door", depth=.16, cols=2, top=0)


def lab_row(t):
    """civil-labs-row and survey-lab: a row of barrel vaults with the covered walk along the side with the doors."""
    b = t.start(WALLS, 5.0)
    b.colours |= MORE
    e = edges(t.poly)
    i = max((k for k in range(4) if e[k].L > 20), key=lambda k: (k in t.doors, e[k].n[1]))
    w, D, c, fl = e[i], e[(i + 1) % 4].L, 2.8, .76
    L, n = w.L, max(3, round(w.L / (7.4 * t.scale)))
    bw, spring, soffit = L / n, 4.0, 3.5
    f = edges([w.xy(0, -c), w.xy(L, -c), w.xy(L, .35 - D), w.xy(0, .35 - D)])
    for k in range(n):
        arch = b.vault(f[0], k * bw + .2, (k + 1) * bw - .2, c + .35 - D, 0, spring + .2, bw * .22, "roof-old", ribs=0, over=.35, seg=10 if t.lod < 2 else 8)
        b.gable("plaster-side", f[0], 0, arch, spring + .2, True)
        b.gable("plaster-side", f[0], c + .35 - D, arch, spring + .2, False)
    for k in range(n + 1):  # gutters in the valleys
        s = max(.2, min(L - .2, k * bw))
        b.box("concrete-trim", f[0], s - .2, s + .2, c - .05 - D, .3, spring, spring + .3, "")

    # Posts first: every door opens towards the middle of a gap between two of them.
    m = round(L / 3.3)
    at = [.15 + (L - .3) * k / m for k in range(m + 1)]
    mapped = t.doors.get(i, [L / 2])[0]
    main = min(range(m), key=lambda k: abs((at[k] + at[k + 1]) / 2 - mapped))
    gaps = {k for k in range(m) if (k - main) % 4 == 0 and 0 < k < m - 1} | {main}
    doors = [(at[k] + at[k + 1]) / 2 for k in sorted(gaps)]
    free = [(s - 1.15, s + 1.15) for s in doors]
    ops = [door_with_sign(b, f[0], s, fl) for s in doors]
    piers = [(k * bw - .22, k * bw + .22) for k in range(n + 1)]
    for a, z in facade.cut(.3, L - .3, sorted(free + piers)):
        if z - a > 1.1:
            ops.append(grid(b, a + .1, z - .1, 2.35, 3.4))
    b.wall("plaster-wall", f[0], 0, spring + .2, ops)
    courses(b, f[0], 1.5, fl, free)
    for k in range(1, n):
        if not any(a < k * bw < z for a, z in free):
            b.box("concrete-trim", f[0], k * bw - .16, k * bw + .16, 0, .1, fl, soffit, "tb")
    for k in (1, 2, 3):
        g, q_ = f[k], n if k == 2 else max(2, round(f[k].L / (7 * t.scale)))
        q = g.L / q_
        open_ = [j for j in range(q_) if not t.blocked(g, j * q + .5, (j + 1) * q - .5, 1)]
        b.wall("plaster-wall", g, 0, spring + .2, [grid(b, j * q + .45, (j + 1) * q - .45, 2.35, 3.6, .4) for j in open_])
        courses(b, g, 2.2)
        for j in range(q_ + 1):
            s = max(.16, min(g.L - .16, j * q))
            b.box("concrete-trim", g, s - .15, s + .15, 0, .16, 0, spring + .1, "kb")
        b.box("concrete-dark", g, 0, g.L, 0, .04, 0, .3, "kb")

    # Covered walk: raised floor with a worn yellow edge; four treads of 19 cm are cut into it in front of every door.
    b.box("concrete-trim", w, -.1, L + .1, -c, .2, soffit, soffit + .28, "k")
    b.box("paving-steps", w, 0, L, -c, -1.15, 0, fl, "kb")
    for k, (a, z) in enumerate(zip(at, at[1:])):
        x0, x1 = 0 if k == 0 else a, L if k == m - 1 else z
        if k in gaps:
            for j in range(3):
                b.box("paving-steps", w, x0, x1, -1.15, -.1 - .35 * j, fl * j / 4, fl * (j + 1) / 4, "kblr")
            continue
        b.box("paving-steps", w, x0, x1, -1.15, -.1, 0, fl, "kb")
        b.box("paint-kerb", w, x0, x1, -.1, -.095, fl - .1, fl, "kblr")
        p0, p1 = a + .09, z - .09
        if k % 3 == 1:  # solid cream parapet with a white steel grid on it
            b.box("plaster-wall", w, p0, p1, -.4, -.26, fl, fl + .8, "blr")
            for x in range(8):
                s = p0 + (p1 - p0) * (x + .5) / 8
                b.box("metal-white", w, s - .012, s + .012, -.342, -.318, fl + .8, fl + 1.6, "tb")
            for h in (1.0, 1.3, 1.6):
                b.box("metal-white", w, p0, p1, -.345, -.315, fl + h - .015, fl + h + .015, "lr")
        else:  # pierced concrete blocks between a foot and a coping
            b.box("concrete-trim", w, p0, p1, -.42, -.24, fl, fl + .14, "blr")
            b.box("concrete-trim", w, p0, p1, -.42, -.24, fl + .68, fl + .78, "lr")
            q_ = round((p1 - p0) / .34)
            for x in range(q_ + 1):
                s = p0 + (p1 - p0) * x / q_
                b.box("plaster-wall", w, max(p0, s - .04), min(p1, s + .04), -.4, -.26, fl + .14, fl + .68, "tb")
            b.box("plaster-wall", w, p0, p1, -.4, -.26, fl + .38, fl + .44, "lr")
    for s in at:
        b.box("concrete-trim", w, s - .09, s + .09, -.42, -.24, 0, soffit, "tb")
    return "vaulted laboratories with grid windows and a raised covered walk"


def twin_vaults(t):
    """civil-labs-2 and civil-labs-3: two vaults side by side over grey roller doors at the car park end."""
    b = t.start(WALLS, 6.2)
    b.colours |= MORE
    e = edges(t.poly)
    i = max((k for k in range(4) if e[k].L < max(x.L for x in e) - 1), key=lambda k: e[k].n[0] + e[k].n[1])
    w, D, spring = e[i], e[(i + 1) % 4].L, 4.0
    in_, half = w.out(-.4), w.L / 2
    for k in range(2):
        arch = b.vault(in_, k * half + .12, (k + 1) * half - .12, .8 - D, 0, spring, half * .3, "roof-old", ribs=0, over=.38, gable="plaster-side")
        b.gable("plaster-side", in_, 0, arch, spring, True)
        b.gable("plaster-side", in_, .8 - D, arch, spring, False)
    side = next((k for k in t.doors if k != i), None)
    for k, f in enumerate(edges([in_.xy(0), in_.xy(w.L), in_.xy(w.L, .8 - D), in_.xy(0, .8 - D)])):
        ops, free = [], []
        if k == 0:
            free = [(c - 1.3, c + 1.3) for c in (half * .5, half * 1.5)]
            ops = [dict(s0=a + .1, s1=z - .1, z0=.1, z1=2.9, kind="shutter", fill="metal-dark", depth=.3) for a, z in free]
        elif not t.blocked(f, .5, f.L - .5, 1):
            if side == (i + k) % 4:  # the mapped door is on this side
                s = max(2.2, min(f.L - 2.2, t.doors[side][0]))
                free = [(s - 1.15, s + 1.15)]
                ops = [door_with_sign(b, f, s, .36)]
                for j in range(2):
                    b.box("paving-steps", f, s - 1.3, s + 1.3, 0, 1.1 - .45 * j, .18 * j, .18 * (j + 1), "kb")
            m = max(1, round((f.L - .6) / 3.4))
            q = (f.L - .6) / m
            for j in range(m):
                for a, z in facade.cut(.3 + q * j + .22, .3 + q * (j + 1) - .22, free):
                    if z - a > 1:
                        ops.append(grid(b, a, z, 2.2, 3.4))
        b.wall("plaster-wall", f, 0, spring + .02, ops)
        courses(b, f, 2.0, 0, free)
        b.box("concrete-dark", f, 0, f.L, 0, .04, 0, .3, "kb") if not free else None
        for s in (.15, half, f.L - .15) if k in (0, 2) else (.15, f.L - .15):
            b.box("concrete-trim", f, s - .14, s + .14, 0, .2, 0, spring, "kb")
    b.box("concrete-trim", in_, half - .2, half + .2, .4 - D, .4, spring - .05, spring + .28, "")  # gutter between the vaults
    return "two barrel vaults over block walls with grid windows"


def small_lab(t):
    """civil-labs-1: small low block under a flat roof with three square boxes."""
    t.levels = 1
    b = t.start((WALLS[0], "#c3b99f", *WALLS[2:]), 4.4)
    b.colours |= MORE

    def band(t, w, i, doors):
        free = [(doors[0]["s0"] - .3, doors[0]["s1"] + .3)] if doors else []
        ops = []
        for a, z in facade.cut(.4, w.L - .4, free):
            n = max(1, round((z - a) / 3.4))
            q = (z - a) / n
            ops += [grid(b, a + q * k + .15, a + q * (k + 1) - .15, 2.0, 3.15, .3) for k in range(n) if q > 1.2]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        courses(b, w, 1.6, .2, free)
        if doors:
            s = (doors[0]["s0"] + doors[0]["s1"]) / 2
            b.box("paint-blue", w, doors[0]["s1"] + .15, doors[0]["s1"] + .75, 0, .04, 1.55, 1.8, "k")
            b.box("metal-white", w, s - .3, s + .3, .02, .07, 3.3, 3.35, "k")

    shell(t, spec(porch="small", door=1.9, leaf="wood-door", band="roof", stairs=0, vents=0, tanks=(), walls=dict.fromkeys(range(len(t.poly)), band)))
    e = max(edges(t.poly), key=lambda w: w.L)
    c = [sum(p[k] for p in t.poly) / len(t.poly) for k in (0, 1)]
    for x in (-3, 0, 3):
        q = (c[0] + e.u[0] * x, c[1] + e.u[1] * x)
        b.free_box("plaster-wall", q, e.u, .7, .7, t.roof, t.roof + .8)
        b.free_box("concrete-trim", q, e.u, .8, .8, t.roof + .8, t.roof + .9, "")
    return "low block with grid windows and three roof boxes"


def csit_labs(t):
    """Long beige wall on the avenue: a high blank strip along the top, under it a row of wide windows set deep into the wall.
    The south-east end is blank. The ground floor is hidden by trees in every video, so its windows stay plain."""
    b = t.start(("#c9bfa2", "#aba389", "#aba389", "#3b3d3b"), 8.0)
    e = edges(t.poly)
    face = max(range(len(e)), key=lambda k: e[k].L * (.84 * e[k].n[0] + .55 * e[k].n[1]))
    end = max(range(len(e)), key=lambda k: min(e[k].L, 25) * (.59 * e[k].n[0] - .81 * e[k].n[1]))

    def avenue(t, w, i, doors):
        n, ops = 9, []
        z = t.floors[1]
        for k in range(n):
            a, c = w.L * k / n + .75, w.L * (k + 1) / n - .75
            ops.append(dict(s0=a, s1=c, z0=z + .75, z1=z + 2.0, depth=.75, cols=4))
            b.sill(w, a, c, z + .75)
            if k % 3 != 1 and not any(d["s0"] < c and d["s1"] > a for d in doors):
                m = (a + c) / 2
                ops.append(dict(s0=m - 1.1, s1=m + 1.1, z0=PLINTH + 1.2, z1=PLINTH + 2.3, depth=.2, grille="bars"))
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        for k in range(1, n):  # cast joints
            b.box("concrete-joint", w, w.L * k / n - .012, w.L * k / n + .012, 0, .004, 0, t.H - .1, "kbt")
        for k in range(1, n, 3):
            b.downpipe(w, w.L * k / n + .3, t.roof)

    def plain(t, w, i, doors):
        b.wall("plaster-wall", w, 0, t.H, doors)
        b.downpipe(w, w.L - .4, t.roof)
        for k in range(1, 5):
            b.box("concrete-joint", w, w.L * k / 5 - .012, w.L * k / 5 + .012, 0, .004, 0, t.H - .1, "kbt")
    shell(t, spec(bay=4.4, ww=2.2, wh=1.1, sill=1.2, hood=None, band=False, porch="slab", leaf="wood-door", vents=9, roof_ac=4, tanks=("lying", "lying"), ac=.12,
                  walls={face: avenue, end: plain}))
    return "long beige block with deep windows under a blank strip"


LABS = {"civil-labs-1": small_lab, "civil-labs-2": twin_vaults, "civil-labs-3": twin_vaults, "civil-labs-row": lab_row, "survey-lab": lab_row, "csit-labs": csit_labs}
