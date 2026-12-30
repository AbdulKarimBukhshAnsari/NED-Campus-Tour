"""Buildings redone after the owner's feedback of 30 December: CSIT, the way to Civil Engineering, the civil laboratories and the
Students' Facilities Centre. What is seen where is noted in blender/STATUS.md.

blender/run.sh blender/departments/feedback.py      builds civil-walk.glb, which is not a building of the layout
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import facade  # noqa: E402
import geom  # noqa: E402
import parts  # noqa: E402
from block import PLINTH, shell  # noqa: E402
from builder import Wall, edges  # noqa: E402
from names import sign  # noqa: E402
from specs import spec  # noqa: E402


def facing(t, x, y):
    """The long edge that looks most in this direction."""
    e = edges(t.poly)
    return max(range(len(e)), key=lambda i: (e[i].n[0] * x + e[i].n[1] * y) * min(e[i].L, 8))


def centred(b, mat, w, text, c, z, big, fit=None, **k):
    """A sign whose middle is at c. Without `fit` the letters keep their natural spacing."""
    from names import _width
    if fit is None:
        wide, n = _width(text, big, k.get("gap", .13), k.get("space", .55), k.get("low", .72))
        fit = wide + (n - 1) * k.get("gap", .13) * big
    return sign(b, mat, w, text, c - fit / 2, z, big, fit=fit, **k)


# --- CSIT ---------------------------------------------------------------------------------------------
def hooded(b, w, s0, s1, z0, z1, mat="concrete-trim"):
    """Window in its own projecting surround that opens a little towards the top: sloping cheeks, flat hood, small sill."""
    P, t, lo, hi = w.p, .1, .22, .5
    for a, c, flip in ((s0 - t, s0, 0), (s1, s1 + t, 0)):
        b.face(mat, P(a, lo, z0 - t), P(c, lo, z0 - t), P(c, hi, z1 + t), P(a, hi, z1 + t))
        b.face(mat, P(a, 0, z0 - t), P(a, lo, z0 - t), P(a, hi, z1 + t), P(a, 0, z1 + t))
        b.face(mat, P(c, lo, z0 - t), P(c, 0, z0 - t), P(c, 0, z1 + t), P(c, hi, z1 + t))
    b.box(mat, w, s0, s1, 0, hi, z1, z1 + t, "klr")
    b.face(mat, P(s0 - t, 0, z1 + t), P(s0 - t, hi, z1 + t), P(s1 + t, hi, z1 + t), P(s1 + t, 0, z1 + t))
    b.face(mat, P(s0 - t, 0, z1 + t), P(s1 + t, 0, z1 + t), P(s1 + t, hi, z1 + t), P(s0 - t, hi, z1 + t))
    b.box(mat, w, s0, s1, 0, lo, z0 - t, z0, "klr")
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, depth=.2, cols=2, frame="metal-dark")


def csit(t):
    """White, four storeys. Plain end wall with four pairs of hooded windows in the top storey only and the big name below them;
    open corridors with solid white rails along the south-west side, seen end-on beside that wall."""
    b = t.start(("#eceae4", "#8d857b", "#8d857b", "#5d7078"))
    b.colours |= {"paint-letters": "#141517", "plaster-white": "#eeece6"}
    a = facing(t, -.84, -.54)
    south = facing(t, .54, -.84)
    n = len(t.poly)

    def end(t, w, i, doors):
        L, z = w.L, t.floors[3] + .95
        ops = list(doors)
        for q0, q1 in ((.03, .22), (.265, .455), (.505, .695), (.745, .935)):
            m, half = (q0 + q1) / 2 * L, (q1 - q0) * L / 4 - .11
            for c in (m - half - .11, m + half + .11):
                ops.append(hooded(b, w, c - half, c + half, z, z + 1.3))
        b.wall("plaster-wall", w, 0, t.H, ops)
        if i == south:  # the name was filmed on this wall
            zt = z - 2.7
            sign(b, "paint-letters", w, "CSIT", .04 * L, zt, 1.1, fit=.265 * L, stroke=.27, out=.07)
            b.box("paint-letters", w, .325 * L - .02, .325 * L + .02, 0, .05, zt - .02, zt + 1.17, "k")
            sign(b, "paint-letters", w, "Department of", .355 * L, zt + .66, .38, stroke=.115)
            sign(b, "paint-letters", w, "Computer Science & IT", .355 * L, zt + .06, .38, stroke=.115)
        b.downpipe(w, L - .25, t.roof)

    ends = {i: end for i in range(n) if edges(t.poly)[i].L < 15}
    shell(t, spec(bay=3.6, ww=1.8, hood="flat", band=False, gallery=[a], walls=ends, porch="small", tanks=("lying", "lying"), vents=6, stairs=1, ac=.2))
    # The open ends of the corridors: rails, and the slab edges between them.
    line = edges(t.poly)[a]
    for s, side in ((0, 1), (line.L, -1)):
        q = [line.xy(s, 0), line.xy(s, -2.3)]
        w = Wall(q[1], q[0]) if side > 0 else Wall(q[0], q[1])
        for z in t.floors[1:]:
            b.box("plaster-wall", w, 0, w.L, -.14, 0, z - .38, z + .95, "")
        b.box("plaster-wall", w, 0, w.L, -.14, 0, t.roof - .4, t.H, "")
        b.box("concrete-trim", w, 0, .3, -.3, 0, PLINTH, t.roof - .3, "tb")
    return "white with paired windows, corridors and the name"


# --- the way to Civil ---------------------------------------------------------------------------------
def urban(t):
    """Four storeys. The side that faces whoever comes along the entrance walk has a porch on square cream posts, and on its grey
    beam the name, beginning at the corner beside the walk."""
    b = t.start(t.seen_colours())
    b.colours |= {"plaster-post": "#ddd3b8", "concrete-beam": "#a7a298", "paint-letters": "#35332f"}
    k = facing(t, -.85, -.53)

    def porch(t, w, i, doors):
        r, L = 2.2, min(w.L - 1, 15.4)
        ops = [dict(s0=.3, s1=L - .3, z0=0, z1=3.2, kind="plain", depth=r, fill="plaster-inside", reveal="plaster-inside")]
        at = parts.bays(w, .8, .8, 3.3 * t.scale)
        for z in t.floors:
            ops += [dict(s0=s - .8, s1=s + .8, z0=z + .95, z1=z + 2.4, depth=.2) for s in at if z > 1 or s > L + 1]
        b.wall("plaster-wall", w, 0, t.H, ops)
        for z in t.floors[1:]:
            for s in at:
                b.hood(w, s - .95, s + .95, z + 2.6, .5, .25)
        b.box("paving-steps", w, .3, L - .3, -r, .35, 0, PLINTH, "kb")
        g = w.out(-r)
        for s in (1.8, 5.0, 8.2):
            b.box("glass-window", g, s - .9, s + .9, 0, .04, 1.35, 2.75, "k")
            for x in (-.9, 0, .9):
                b.box("metal-dark", g, s + x - .03, s + x + .03, .04, .08, 1.35, 2.75, "k")
        b.box("wood-door", g, 11.5, 13.3, 0, .06, PLINTH, 2.75, "kb")
        for j in range(6):
            s = .5 + (L - 1) * j / 5
            b.box("plaster-post", w, s - .17, s + .17, -.36, -.02, PLINTH, 3.2, "tb")
        b.box("concrete-beam", w, 0, L, 0, .22, 3.12, 3.92, "k")
        centred(b, "paint-letters", w, "DEPARTMENT OF URBAN & INFRASTRUCTURE ENGINEERING", L / 2, 3.33, .38, fit=L - 1, d=.22, stroke=.075)
        parts.steps(b, "paving-steps", w, 11, 13.8, .4, PLINTH)

    from block import gallery_edges
    shell(t, spec(bay=3.3, ww=1.6, hood="flat", gallery=[i for i in gallery_edges(t, 3) if i != k][:2], porch="slab", ends=9, tanks=("lying", "lying"), stairs=2, vents=8, ac=.18, walls={k: porch}, no_porch=(k,)))
    return "four storeys with corridors and a named porch"


A, B = (-81.0, -156.8), (-21.5, -119.6)
FLOOR, DECK, HALF = .64, .4, 1.8


def civil_walk():
    """The way to Civil Engineering: four low steps, a paved platform, two more steps and a long flat-roofed walk on slim posts.
    Along the classrooms a cream wall with notice boards and dark grilles. d is positive towards the plaza."""
    from house import House
    b = House("civil-walk", {"concrete-trim": "#8f8674", "concrete-beam": "#a8a49a", "plaster-wall": "#e3d9bd", "paint-dado": "#b7a988", "paint-letters": "#2b4f9c",
                             "roof-flat": "#b9b2a6", "tile-white": "#d6d2c7", "paving-pavers": "#c3bdb0", "paving-steps": "#b9b3a7", "concrete-raw": "#b4ada0"})
    v = Wall(B, A)  # its outer side is the plaza side, so s runs from the far end back to the entrance
    L = v.L

    def box(mat, x0, x1, d0, d1, z0, z1, skip="b"):
        """x: metres along the walk from the entrance."""
        b.box(mat, v, L - x1, L - x0, d0, d1, z0, z1, skip)

    # Way up from the avenue: four low steps, full width. The right part ends at the wall of Urban.
    left, right = 5.1, -1.15
    for k in range(4):
        box("paving-steps", -17.9 + .4 * k, -16.3, right - .2, 4.4, 0, .1 * (k + 1))
    box("tile-white", -16.3, -.9, right, left, 0, DECK)
    for x in range(-15, 0, 2):  # joints of the slabs
        box("concrete-joint", x - .015, x + .015, right, left, DECK, DECK + .002, "bfklr")
    for d in (.9, 3.0):
        box("concrete-joint", -16.3, -.9, d - .015, d + .015, DECK, DECK + .002, "bfklr")
    # Kerbed bed with shrubs and a tree on the left.
    box("concrete-raw", -14.2, -4.6, 3.5, 3.65, DECK, .8)
    box("concrete-raw", -14.2, -4.6, 4.95, 5.1, DECK, .8)
    box("concrete-raw", -14.2, -14.05, 3.65, 4.95, DECK, .8)
    box("concrete-raw", -4.75, -4.6, 3.65, 4.95, DECK, .8)
    box("roof-soil", -14.05, -4.75, 3.65, 4.95, DECK, .7)
    # Entrance bay with the name beam, and two steps into the walk.
    box("paving-steps", -.9, -.45, right, 4.2, 0, DECK + .12)
    box("tile-white", -.45, 0, right, 4.2, 0, FLOOR)
    # Floor of the walk, pale and smooth, with a slightly darker edge.
    box("tile-white", 0, L, -HALF, HALF, 0, FLOOR)
    box("tile-white", 0, 2.4, HALF, 4.2, 0, FLOOR)
    for x in range(2, int(L), 2):
        box("concrete-joint", x - .012, x + .012, -HALF + .2, HALF - .2, FLOOR, FLOOR + .002, "bfklr")
    top = 3.45
    box("concrete-beam", -.7, L + .5, -HALF - .1, HALF + .45, top, top + .5, "")
    box("concrete-beam", -.7, 2.6, HALF + .45, 4.5, top, top + .5, "")
    box("roof-flat", -.6, L + .4, -HALF, HALF + .35, top + .5, top + .501)
    # Posts every 3.3 m. On the right only where no wall stands.
    wall0, wall1 = 9.3, 20.4
    n = round(L / 3.3)
    for k in range(n + 1):
        x = .12 + (L - .24) * k / n
        box("concrete-trim", x - .1, x + .1, HALF - .32, HALF - .12, FLOOR, top, "tb")
        if not wall0 - .4 < x < wall1 + .3:
            box("concrete-trim", x - .1, x + .1, -HALF + .12, -HALF + .32, FLOOR, top, "tb")
    for x in (-.35, 2.2):
        box("concrete-trim", x - .1, x + .1, 3.95, 4.15, FLOOR if x > 0 else FLOOR, top, "tb")
    # Side steps down to the plaza (between the shrubs) and to the courts.
    for x, side, half in ((22.4, 1, 1.15), (42.4, 1, 1.15), (62.4, 1, 1.15), (5.0, -1, 1.9), (24.6, -1, 2.0), (44.0, -1, 1.3), (62.0, -1, 2.2)):
        for k in range(3):
            d0, d1 = HALF, HALF + .32 * (3 - k)
            box("paving-steps", x - half, x + half, *((d0, d1) if side > 0 else (-d1, -d0)), 0, .16 * (k + 1))
    for k in range(3):  # far end
        box("paving-steps", L, L + .34 * (3 - k), -HALF, HALF, 0, .16 * (k + 1))
    # Low cream parapets on the court side between the steps.
    for x0, x1 in ((27.2, 42.2), (45.8, 59.4)):
        box("plaster-wall", x0, x1, -HALF + .02, -HALF + .16, FLOOR, FLOOR + .55)
        box("concrete-trim", x0 - .03, x1 + .03, -HALF - .02, -HALF + .2, FLOOR + .55, FLOOR + .61, "")
    # Wall along the classrooms, seen from the walk (its outer side is towards the plaza).
    w = Wall(v.xy(L - wall1, -HALF + .12), v.xy(L - wall0, -HALF + .12))
    m, W = w.L * .58, w.L
    grilles = [dict(s0=.35 + (m - .5) * k / 2, s1=.2 + (m - .5) * (k + 1) / 2, z0=1.72, z1=2.72, kind="plain", depth=.12, fill="paint-slat", reveal="concrete-trim") for k in range(2)]
    b.wall("plaster-wall", w, FLOOR, top, grilles)
    b.box("paint-dado", w, 0, W, 0, .012, FLOOR, 1.5, "kb")
    for g in grilles:
        for k in range(1, 16):
            s = g["s0"] + (g["s1"] - g["s0"]) * k / 16
            b.box("metal-dark", w, s - .015, s + .015, -.05, -.02, 1.72, 2.72, "ktb")
    P = w.p  # slanted concrete beam over the grilles, with a pierced strip above
    b.face("concrete-beam", P(.1, .1, 2.74), P(m, .1, 2.74), P(m, .34, 3.1), P(.1, .34, 3.1))
    b.box("concrete-beam", w, .1, m, 0, .34, 3.1, 3.2, "k")
    for k in range(12):
        s = .4 + (m - .8) * k / 11
        b.box("paint-slat", w, s - .1, s + .1, 0, .01, 3.25, 3.4, "k")
    for k in range(2):  # notice boards behind glass in light metal frames
        s0 = m + .35 + k * 2.15
        b.box("metal-frame", w, s0, s0 + 1.9, 0, .1, 1.4, 2.6, "k")
        b.box("glass-blue", w, s0 + .06, s0 + 1.84, .1, .104, 1.46, 2.54, "k")
        b.box("metal-frame", w, s0 + .93, s0 + .97, .1, .12, 1.46, 2.54, "k")
        for q in range(6):
            x, z = s0 + .2 + .29 * q, 1.6 + .42 * (q % 2)
            b.box("tile-white", w, x, x + .2, .104, .108, z, z + .3, "k")
    # Names: over the entrance, and on the beam at the far end.
    near, far = Wall(v.xy(L + .7, 4.5), v.xy(L + .7, -HALF - .1)), Wall(v.xy(-.5, -HALF - .1), v.xy(-.5, HALF + .45))
    for f, big, room in ((near, .27, .3), (far, .2, .15)):
        b.box("concrete-beam", f, 0, f.L, 0, .08, top - .12, top + .62, "k")
        b.box("tile-panel", f, room - .1, f.L - room + .1, .08, .14, top + .05, top + .45, "k")  # a grey board with blue letters
        centred(b, "paint-letters", f, "DEPARTMENT OF CIVIL ENGINEERING", f.L / 2, top + .25 - big / 2, big, fit=f.L - 2 * room, d=.14, stroke=big * .2)
    # Dark upright grille at the right of the far end.
    b.box("paint-slat", far, .1, .16, -2.6, -.3, FLOOR + .1, top - .15, "")
    return b


# --- civil laboratories -------------------------------------------------------------------------------
def lab_row(t):
    """Low vaulted laboratories: cream block walls with a high band of steel-framed grid windows in pale blue-grey glass. Along the
    side with the doors runs a covered walk on slim posts with a low cream parapet; brown double doors with small blue signs."""
    b = t.start(("#ddd2b2", "#a39a88", "#a39a88", "#8fa2ab"), 4.6)
    b.colours |= {"metal-frame": "#6a6d68", "concrete-joint": "#c9bd9c", "roof-old": "#9a917f", "plaster-side": "#d8cdae", "paint-blue": "#2f56a0"}
    e = edges(t.poly)
    i = max((k for k in range(4) if e[k].L > 15), key=lambda k: (k in t.doors, e[k].n[1]))
    w, D, c = e[i], e[(i + 1) % 4].L, 2.7
    L, n = w.L, max(3, round(w.L / (7.4 * t.scale)))
    bw, spring = L / n, 3.65
    body = [w.xy(0, -c), w.xy(L, -c), w.xy(L, .35 - D), w.xy(0, .35 - D)]
    f = edges(body)
    for k in range(n):
        arch = b.vault(f[0], k * bw + .2, (k + 1) * bw - .2, c + .35 - D, 0, spring + .2, bw * .22, "roof-old", ribs=0, over=.35, seg=10 if t.lod < 2 else 8)
        b.gable("plaster-side", f[0], 0, arch, spring + .2, True)
        b.gable("plaster-side", f[0], c + .35 - D, arch, spring + .2, False)
    for k in range(n + 1):  # gutters in the valleys
        s = max(.2, min(L - .2, k * bw))
        b.box("concrete-trim", f[0], s - .2, s + .2, c - .05 - D, .3, spring, spring + .3, "")

    def courses(g, z1):  # joints of the block walls
        if t.lod < 2:
            for z in range(1, int(z1 / .4)):
                b.box("concrete-joint", g, .02, g.L - .02, 0, .003, PLINTH + .4 * z, PLINTH + .4 * z + .018, "kblr")

    doors = [(k + .5) * bw - bw * .22 for k in range(n) if k % 2 == 0 or n < 4]
    ops = []
    for k in range(n):
        s = next((d for d in doors if k * bw < d < (k + 1) * bw), None)
        a = k * bw + .4
        if s:
            ops.append(dict(s0=s - .95, s1=s + .95, z0=PLINTH, z1=2.75, kind="door", fill="wood-door", depth=.16, cols=2, top=0))
            b.box("paint-blue", f[0], s + 1.12, s + 1.62, 0, .03, 1.95, 2.2, "k")
            a = s + 1.75
        ops.append(dict(s0=a, s1=(k + 1) * bw - .4, z0=1.95, z1=2.95, depth=.16, cols=max(3, round(((k + 1) * bw - .4 - a) / .75)), rows=3))
    b.wall("plaster-wall", f[0], 0, spring + .2, ops)
    for k in (1, 2, 3):
        g, m = f[k], n if k == 2 else max(2, round(f[k].L / (7 * t.scale)))
        q = g.L / m
        free = [j for j in range(m) if not t.blocked(g, j * q + .5, (j + 1) * q - .5, 1)]
        b.wall("plaster-wall", g, 0, spring + .2, [dict(s0=j * q + .45, s1=(j + 1) * q - .45, z0=2.0, z1=3.3, depth=.18, cols=max(3, round(q / .8)), rows=3, ajar=b.rng.random() < .3) for j in free])
        courses(g, 2.0)
        for j in range(m + 1):
            s = max(.16, min(g.L - .16, j * q))
            b.box("concrete-trim", g, s - .15, s + .15, 0, .16, 0, spring + .1, "kb")
        b.box("concrete-dark", g, 0, g.L, 0, .04, 0, .3, "kb")
    # The covered walk.
    b.box("paving-steps", w, 0, L, -c, -.12, 0, PLINTH, "kb")
    b.box("concrete-trim", w, -.1, L + .1, -c, .2, 3.1, 3.36, "k")
    m = round(L / 3.2)
    at = [.15 + (L - .3) * k / m for k in range(m + 1)]
    for s in at:
        b.box("concrete-trim", w, s - .09, s + .09, -.42, -.24, PLINTH, 3.1, "tb")
    for a, z in zip(at, at[1:]):
        if any(a - .7 < d < z + .7 for d in doors) or t.blocked(w, a, z, .8):
            if any(a <= d < z for d in doors):
                parts.steps(b, "paving-steps", w, a + .2, z - .2, .45, PLINTH)
            continue
        b.box("plaster-wall", w, a + .09, z - .09, -.4, -.26, PLINTH, PLINTH + .72, "blr")
        b.box("concrete-trim", w, a + .09, z - .09, -.44, -.22, PLINTH + .72, PLINTH + .79, "lr")
    return "vaulted laboratories with grid windows and a covered walk"


def small_labs(t):
    """Small low block with three square roof boxes, in the same block walls and grid windows."""
    t.levels = 1
    b = t.start(("#ddd2b2", "#c3b99f", "#a39a88", "#8fa2ab"), 4.4)
    b.colours |= {"metal-frame": "#6a6d68", "concrete-joint": "#c9bd9c"}

    def band(t, w, i, doors):
        n = max(1, round((w.L - .8) / 3.6))
        q = (w.L - .8) / n
        ops = [dict(s0=.4 + q * k + .25, s1=.4 + q * (k + 1) - .25, z0=1.95, z1=3.1, depth=.18, cols=4, rows=3) for k in range(n)]
        ops = [o for o in ops if not (doors and t.cut[0] < o["s1"] and o["s0"] < t.cut[1])]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        for z in range(1, 4):
            for a, c in facade.cut(.02, w.L - .02, [t.cut] if doors else []):
                b.box("concrete-joint", w, a, c, 0, .003, .4 + .4 * z, .418 + .4 * z, "kblr")

    shell(t, spec(porch="slab", band="roof", stairs=0, vents=0, tanks=(), walls={i: band for i in range(len(t.poly))}))
    e = max(edges(t.poly), key=lambda w: w.L)
    c = [sum(p[k] for p in t.poly) / len(t.poly) for k in (0, 1)]
    for x in (-3, 0, 3):
        q = (c[0] + e.u[0] * x, c[1] + e.u[1] * x)
        b.free_box("plaster-wall", q, e.u, .7, .7, t.roof, t.roof + .8)
        b.free_box("concrete-trim", q, e.u, .8, .8, t.roof + .8, t.roof + .9, "")
    return "low block with grid windows and three roof boxes"


# --- Students' Facilities Centre ----------------------------------------------------------------------
COURT = .6


def facilities_centre(t):
    """Two storeys round a curved, raised court that opens to the yard. Four broad steps between the middle columns, low walls beside
    them; a thin curved beam with the name on six thick round columns; two solid stairs climb from the sides to a gallery."""
    p = t.poly
    k = min(range(len(p)), key=lambda j: (lambda f: (f.n[1] - f.n[0]) if f.L > 15 else 9)(Wall(p[j], p[(j + 1) % len(p)])))
    f0 = Wall(p[k], p[(k + 1) % len(p)])
    c, r, seg = f0.L / 2, min(9.6, f0.L / 2 - 2.6), 16
    arc = [(c - r * math.cos(math.pi * j / seg), r * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    t.reshape(p[:k + 1] + [f0.xy(s, -d) for s, d in arc] + p[k + 1:])
    b = t.start(t.seen_colours())
    b.colours |= {"plaster-wall": "#cfc8bb", "concrete-curved": "#cdc6b8", "plaster-round": "#d3ccbf", "plaster-white": "#dbd5c8", "paint-letters": "#3b3a37",
                  "paving-pavers": "#cdb9a2", "paint-blue": "#4a6fae", "paint-yellow": "#dfc23f"}
    w, P, fl, H = f0, f0.p, t.floors[1], t.H
    first = k + 1

    def curve(t, f, i, doors):
        j = i - first
        mid, end = abs(j - (seg - 1) / 2) < 2.1, min(j, seg - 1 - j)
        if mid:
            ops = [dict(s0=.12, s1=f.L - .12, z0=COURT, z1=3.0, kind="door", fill="glass-window", cols=2, depth=.2, frame="metal-white" if j % 2 else "metal-dark")]
        elif end in (1, 4):
            ops = [dict(s0=.3, s1=f.L - .3, z0=COURT, z1=2.8, kind="plain", depth=.5, fill="concrete-dark")]
        elif end:
            ops = [dict(s0=.3, s1=f.L - .3, z0=COURT + .9, z1=2.7, depth=.2, frame="metal-dark")]
        else:
            ops = []
        b.wall("plaster-wall", f, 0, fl, ops)
        door = end in (2, 5)
        b.wall("plaster-wall", f, fl, H, [dict(s0=.3, s1=f.L - .3, z0=fl + (.01 if door else .9), z1=fl + 2.3, kind="door" if door else "window",
                                              fill="wood-door" if door else "glass-window", cols=2, depth=.18)])

    def end_wall(t, f, i, doors):
        """Beside the court: rough grey lower panel, small framed windows in two rows."""
        ops = []
        if f.L > 6 and not t.blocked(f, 1, f.L - 1):
            n = max(1, round((f.L - 1.6) / 2.4))
            for z in (2.0, 5.4):
                for j in range(n):
                    s = .8 + (f.L - 1.6) * (j + .5) / n
                    ops.append(dict(s0=s - .4, s1=s + .4, z0=z, z1=z + .8, depth=.2, cols=1))
                    parts.surround(b, "concrete-trim", f, s - .4, s + .4, z, z + .8, .22, .1)
        b.wall("plaster-wall", f, 0, H, ops)
        if f.L > 6:
            b.box("concrete-raw", f, .3, f.L - .3, 0, .06, 0, 1.75, "k")
            b.downpipe(f, .5, t.roof)
            b.ac(f, f.L - 1.3, 3.2)

    def lane(t, f, i, doors):
        ops = [*doors]
        for s in parts.bays(f, 1, 1, 2.7 * t.scale):
            if doors and t.cut[0] < s + .6 and s - .6 < t.cut[1]:
                continue
            ops.append(dict(s0=s - .45, s1=s + .45, z0=.5, z1=3.0, depth=.35, cols=1, rows=3))
            parts.surround(b, "plaster-white", f, s - .45, s + .45, .5, 3.0, .12, .1)
        for z in (fl + .7, fl + 1.9):
            ops += [dict(s0=s - .3, s1=s + .3, z0=z, z1=z + .6, kind="plain", depth=.2, fill="concrete-dark") for s in parts.bays(f, .8, .8, 1.5 * t.scale)]
        b.wall("plaster-wall", f, 0, H, ops)
        for s in (.4, f.L - .4):
            b.downpipe(f, s, t.roof)

    def balcony(t, f, i, doors):
        at = parts.bays(f, 1.4, 1.4, 3.4 * t.scale)
        ops = [dict(s0=s - .8, s1=s + .8, z0=PLINTH + .9, z1=PLINTH + 2.4, depth=.2) for s in at if not (doors and t.cut[0] < s + .9 and s - .9 < t.cut[1])]
        ops += [dict(s0=s - .85, s1=s + .85, z0=fl + .02, z1=fl + 2.5, kind="door", fill="glass-window", cols=2, depth=.2, top=0) for s in at]
        b.wall("plaster-wall", f, 0, H, [*doors, *ops])
        b.box("plaster-white", f, .3, f.L - .3, 0, 1.3, fl - .3, fl - .02, "k")
        b.box("plaster-white", f, .3, f.L - .3, 1.18, 1.3, fl - .02, fl + .95, "b")
        for s in (.3, f.L - .42):
            b.box("plaster-white", f, s, s + .12, 0, 1.18, fl - .02, fl + .95, "bk")

    n, e, rear = len(t.poly), edges(t.poly), {}
    for x, fn in (((-.85, -.53), lane), ((-.53, .85), balcony)):
        rear[max(range(n), key=lambda i: e[i].L * (e[i].n[0] * x[0] + e[i].n[1] * x[1] > .93))] = fn
    shell(t, spec(bay=3.4, ww=1.9, hood="flat", band=True, porch="slab", vents=8, roof_ac=7, tanks=("lying", "lying"), ac=.25,
                  walls={first + j: curve for j in range(seg)} | {(k - 1) % n: end_wall} | rear))

    # The raised court reaches out to the beam; its edge follows the curve.
    R, bulge = r + .3, 1.5
    out = lambda s: bulge * (1 - ((s - c) / R) ** 2)  # noqa: E731
    b.polygon("paving-pavers", [w.xy(s, -d) for s, d in arc], COURT)
    m, wide = 16, .5 * r  # the steps lie between the second and the fifth column
    cuts = sorted({c - R + 2 * R * j / m for j in range(m + 1)} | {c - wide, c + wide})
    for a, z in zip(cuts, cuts[1:]):
        da, dz = out(a), out(z)
        b.face("paving-pavers", P(a, 0, COURT), P(a, da, COURT), P(z, dz, COURT), P(z, 0, COURT))
        steps = c - wide - .01 <= a and z <= c + wide + .01

        def edge(mat, o0, o1, z0, z1, back=False, a=a, z=z, da=da, dz=dz):
            b.face(mat, P(a, da + o1, z0), P(z, dz + o1, z0), P(z, dz + o1, z1), P(a, da + o1, z1))
            b.face(mat, P(a, da + o0, z1), P(a, da + o1, z1), P(z, dz + o1, z1), P(z, dz + o0, z1))
            if back:
                b.face(mat, P(z, dz + o0, z0), P(a, da + o0, z0), P(a, da + o0, z1), P(z, dz + o0, z1))
        if steps:
            for q in range(4):
                edge("concrete-raw", -.02 if q == 0 else .36 * (q - 1), .36 * q, 0, COURT - .15 * q) if q else edge("concrete-raw", -.3, 0, 0, COURT)
        else:
            edge("plaster-white", -.22, 0, 0, COURT + .32, True)
            edge("concrete-raw", 0, .5, 0, .28)
    for s, sgn in ((c - wide, 1), (c + wide, -1)):  # ends of the low walls and of the steps
        d = out(s)
        for d0, d1, z1 in ((d - .22, d, COURT + .32), (d, d + .36, COURT - .15), (d + .36, d + .72, COURT - .3), (d + .72, d + 1.08, COURT - .45), (d, d + .5, .28)):
            for flip in (0, 1):
                q = [P(s, d0, 0), P(s, d1, 0), P(s, d1, z1), P(s, d0, z1)]
                b.face("concrete-raw", *(q[::-1] if flip else q))
    # Pale slab path that leads up to the steps.
    d = out(c) + 1.08
    room = t.limit_out(w, c, d + 7)
    if room > d + 1.5:
        for q in range(int((room - d) / 1.2)):
            b.box("tile-white", w, c - 1.1 + .06 * (q % 2), c + 1.1 + .06 * (q % 2), d + 1.2 * q, d + 1.2 * q + 1.17, 0, .035, "bk")

    # Gallery along the curve.
    inner = [(c - (r - 1.6) * math.cos(math.pi * j / seg), (r - 1.6) * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    for j in range(seg):
        a0, a1, i0, i1 = arc[j], arc[j + 1], inner[j], inner[j + 1]
        q = [w.xy(s, -d) for s, d in (i0, i1, a1, a0)]
        b.prism("concrete-trim", q if geom.area(q) > 0 else q[::-1], fl - .2, fl, bottom=True)
        f = Wall(w.xy(i0[0], -i0[1]), w.xy(i1[0], -i1[1]))
        if abs((i0[0] + i1[0]) / 2 - c) > 2.3:  # solid pale rail, open where the landing joins
            b.box("plaster-white", f, 0, f.L, -.1, 0, fl - .25, fl + .95, "")
    y0, y1, back = 4.3, 5.9, r - 1.75
    for g in (-1, 1):  # two solid stairs climb towards the middle
        lo, hi = c + g * 7.1, c + g * 2.0
        b.flight(w, lo, hi, -y1, -y0, COURT, fl, "plaster-white", rail=False)
        for y in (-y1, -y0 - .1):
            q = [(lo, COURT), (hi, fl), (hi, fl + .85), (lo, COURT + .85)]
            for d, front in ((y + .1, 1), (y, 0)):
                pts = [P(s, d, z) for s, z in (q if g < 0 else [q[1], q[0], q[3], q[2]])]
                b.face("plaster-white", *(pts if front else pts[::-1]))
            top = [P(lo, y + .1, COURT + .85), P(hi, y + .1, fl + .85), P(hi, y, fl + .85), P(lo, y, COURT + .85)]
            b.face("plaster-white", *(top if g < 0 else top[::-1]))
            foot = [P(lo, y, COURT), P(lo, y + .1, COURT), P(lo, y + .1, COURT + .85), P(lo, y, COURT + .85)]
            b.face("plaster-white", *(foot[::-1] if g > 0 else foot[::-1]))
            b.face("plaster-white", *foot)
    b.box("concrete-trim", w, c - 2.0, c + 2.0, -back, -y0, fl - .22, fl, "")
    b.box("plaster-white", w, c - 2.0, c + 2.0, -y0 - .1, -y0, fl - .22, fl + .95, "")
    for s in (c - 2.0, c + 1.9):  # sides of the landing behind the stairs
        b.box("plaster-white", w, s, s + .1, -back, -y1 - .02, fl, fl + .95, "")
    for g in (-1.75, 1.75):
        b.cylinder("plaster-round", w.xy(c + g, -y0 - .3), .17, COURT, fl - .22, 10, top=False)
    b.box("paint-yellow", w, c + 5.4, c + 6.2, -y1 - 1.0, -y1 - .2, COURT, COURT + 1.85, "b")  # drinks machine under the right stair
    b.box("paint-slat", w, c + 5.48, c + 6.02, -y1 - .2, -y1 - .19, COURT + .75, COURT + 1.7, "k")
    # Blue board over the glass doors, and the yellow banner of the directorate on the upper floor.
    b.box("paint-blue", w, c - 1.7, c + 1.2, -back - .02, -back + .04, fl - .75, fl - .24, "")
    centred(b, "paint-white", w, "CANTEEN", c - .25, fl - .6, .24, d=-back + .04, stroke=.045, out=.02)
    q0, q1 = arc[2], arc[5]
    f = Wall(w.xy(q0[0], -q0[1]), w.xy(q1[0], -q1[1])).out(.75)
    b.box("paint-yellow", f, .5, f.L - .5, 0, .04, fl + 2.42, fl + 2.95, "")
    centred(b, "paint-letters", f, "DIRECTORATE OF INDUSTRIAL LIAISON", f.L / 2, fl + 2.6, .19, fit=f.L - 1.3, d=.04, stroke=.035, out=.012)
    # Thin curved beam with the name on six thick round columns.
    z0, z1, th = 5.0, 5.95, .4
    for j in range(m):
        a, e_ = c - R + 2 * R * j / m, c - R + 2 * R * (j + 1) / m
        da, de, q = out(a), out(e_), "concrete-curved"
        b.face(q, P(a, da, z0), P(e_, de, z0), P(e_, de, z1), P(a, da, z1))
        b.face(q, P(e_, de - th, z0), P(a, da - th, z0), P(a, da - th, z1), P(e_, de - th, z1))
        b.face(q, P(a, da, z1), P(e_, de, z1), P(e_, de - th, z1), P(a, da - th, z1))
        b.face(q, P(a, da - th, z0), P(e_, de - th, z0), P(e_, de, z0), P(a, da, z0))
    sign(b, "paint-letters", w, "ENGR.WAHAB SHAIKH STUDENTS' FACILITIES CENTRE", c - R + .17 * 2 * R, z0 + .27, .42, fit=.6 * 2 * R, stroke=.075, out=.05,
         at=lambda s, d, z: P(s, out(s) + d, z))
    for x in (-.94, -.56, -.19, .19, .56, .94):
        s = c + x * r
        b.cylinder("plaster-round", w.xy(s, out(s) - th / 2 - .06), .24, 0, z0, 16, top=False)
    from specials import chair
    for j in range(8):
        s, y = c + (2.7 + .85 * (j // 2) + b.rng.uniform(-.1, .1)) * (1 if j % 2 else -1), b.rng.uniform(3.45, 3.7)
        chair(b, w, s, -y, ("paint-orange", "paint-yellow")[j % 2], COURT)
    return "curved round a raised court with the name on a curved beam, two stairs and a gallery"


# --- Girls' Common Room and Canteen -------------------------------------------------------------------
def common_room(t):
    """Low block. Towards the plaza a long pale wall of patterned blocks between plain strips under a deep plain roof edge with the raised
    name at its right end, a dark doorway right of the middle, five slanted roof lights and a sloping wall at the left end."""
    b = t.start(("#d8cfb8", "#c3bba9", "#a79c86", "#4c4a42"), 4.2)
    b.colours |= {"concrete-screen": "#d9d0bb", "concrete-back": "#a59c88", "paint-letters": "#4a453b"}
    t.reshape(geom.offset(t.poly, -.4))
    e = edges(t.poly)
    k = min(range(len(e)), key=lambda i: e[i].n[0] * .85 + e[i].n[1] * .53 if e[i].L > 8 else 9)

    def screens(b, w, a, c, z0, z1):
        """Precast blocks with a diagonal pattern, set a little back; one large face behind them."""
        step = .34 * t.scale + .1 * t.lod
        b.lattice(w, a, c, z0, z1, -.03, step, "concrete-screen", .045)

    def side(t, w, i, doors):
        plaza = i == k
        door = (w.L * .6 - .75, w.L * .6 + .75) if plaza else None
        taken = [door] if door else [t.cut] if doors else []
        spans = []
        for a, c in facade.cut(.4, w.L - .4, taken, 1.6):
            n = max(1, round((c - a) / 3.4))
            spans += [(a + (c - a) * q / n + .14, a + (c - a) * (q + 1) / n - .14) for q in range(n)]
        if t.blocked(w, .5, w.L - .5, 1):
            spans = []
        ops = [*doors, *(dict(s0=a, s1=c, z0=.75, z1=3.05, kind="plain", depth=.12, fill="concrete-back") for a, c in spans)]
        if door:
            ops.append(dict(s0=door[0], s1=door[1], z0=.15, z1=2.6, kind="plain", depth=.5, fill="paint-slat"))
            b.box("paving-steps", w, door[0] - .3, door[1] + .3, 0, .5, 0, .15, "kb")
        b.wall("plaster-wall", w, 0, t.H, ops)
        for a, c in spans:
            screens(b, w, a, c, .75, 3.05)

    shell(t, spec(porch="small", band=False, stairs=0, vents=3, roof_ac=1, tanks=(), walls={i: side for i in range(len(t.poly))}, no_porch=(k,)))
    b.ring("concrete-trim", t.poly, -.05, .6, 3.2, 3.36, "k")
    w = e[k]
    L, P, z = w.L, w.p, t.roof
    b.box("concrete-trim", w, 0, L, 0, .14, 3.36, 4.2, "k")
    centred(b, "paint-letters", w, "GIRLS COMMON ROOM & CANTEEN", L * .73, 3.6, .36, fit=L * .48, d=.14, stroke=.07)
    for q in range(5):  # roof lights: glass towards the plaza, solid behind
        s = L * .3 + (L * .64) * q / 4
        x0, x1 = s - .55, s + .55
        b.face("glass-window", P(x0, -1.0, z + .2), P(x1, -1.0, z + .2), P(x1, -2.2, z + 1.35), P(x0, -2.2, z + 1.35))
        b.face("concrete-trim", P(x1, -2.2, z), P(x0, -2.2, z), P(x0, -2.2, z + 1.35), P(x1, -2.2, z + 1.35))
        b.face("concrete-trim", P(x1, -1.0, z), P(x1, -2.2, z), P(x1, -2.2, z + 1.35), P(x1, -1.0, z + .2))
        b.face("concrete-trim", P(x0, -2.2, z), P(x0, -1.0, z), P(x0, -1.0, z + .2), P(x0, -2.2, z + 1.35))
        b.face("concrete-trim", P(x0, -1.0, z), P(x1, -1.0, z), P(x1, -1.0, z + .2), P(x0, -1.0, z + .2))
    q = [(.1, 4.1), (3.6, 4.1), (.1, 5.7)]  # sloping wall at the left end
    b.face("plaster-wall", *(P(s, -.1, zz) for s, zz in q))
    b.face("plaster-wall", *(P(s, -.35, zz) for s, zz in q[::-1]))
    b.face("concrete-trim", P(3.6, -.1, 4.1), P(3.6, -.35, 4.1), P(.1, -.35, 5.7), P(.1, -.1, 5.7))
    b.face("plaster-wall", P(.1, -.35, 4.1), P(.1, -.1, 4.1), P(.1, -.1, 5.7), P(.1, -.35, 5.7))
    return "wall of patterned blocks with the raised name and slanted roof lights"


FEEDBACK = {"girls-common-room-1": common_room, "csit": csit, "urban": urban, "civil-labs-row": lab_row, "survey-lab": lab_row, "civil-labs-1": small_labs, "food-centre": facilities_centre}

if __name__ == "__main__":
    import campus
    campus.reset()
    walk = civil_walk()
    print("BUILT civil-walk", walk.tris, "triangles,", campus.export(walk.object()) // 1024, "kB")
