"""Close-up pieces for the landmarks, on top of kit.Kit: raised letters, shop-front glazing, bronze windows with a
diamond mesh, cladding joints, trays, pots and clipped shrubs. Wall coordinates as in lib/builder.py.
Letters may only spell what was read in a video (looks.json, "signs").
"""
import math

import kit  # noqa: F401  (adds blender/lib to the path and the landmark materials to the palette)
import house
import materials

house.SMOOTH |= {"leaf", "leaf-lime", "leaf-dark"}

materials.PALETTE.update({
    "metal-letter": ("8E9294", .45, .5), "metal-letter-dark": ("4B5250", .5, .4), "metal-bronze": ("5E5145", .5, .3),
    "metal-alu": ("D2D5D3", .4, .3), "metal-gate": ("33413F", .5, .3), "metal-cream": ("E6E3D6", .6, .1),
    "paint-terracotta": ("8E3B2C", .8, 0), "paint-hole": ("2A2926", .9, 0), "tile-slate": ("4D5A6E", .6, 0), "tile-slate-dark": ("434F62", .6, 0), "tile-slate-soft": ("5B697D", .6, 0), "tile-slate-pale": ("93A0B0", .6, 0), "metal-letter-gold": ("A8743F", .55, 0), "metal-bars": ("8F9A98", .55, 0), "plaster-gatepost": ("E6E4E0", .9, 0), "paint-sign-green": ("1F4A40", .9, 0), "paint-kerb-yellow": ("C9A243", .9, 0), "paint-kerb-black": ("33322F", .9, 0), 
    "paint-sign-blue": ("1F3F73", .6, 0),
    "leaf-lime": ("8C9A3C", 1, 0), "leaf-dark": ("35552B", 1, 0), "roof-bed": ("6E5B45", 1, 0),
    "glass-dark": ("1E2424", .15, .1), "concrete-seam": ("6F6A60", .95, 0), "concrete-booth": ("948D83", .95, 0),
    "plaster-panel": ("E3E0D4", .8, 0), "roof-sheet-pale": ("CFCDC4", .7, 0),
    "metal-louvre": ("9A978E", .6, .2), "wood-plain": ("B48A58", .7, 0),
})


# --- Letters ---------------------------------------------------------------------------------------
def _arc(cx, cy, rx, ry, a0, a1, n):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


T = .17  # stroke width; the letters are 1 high
_O = _arc(.41, .5, .325, .415, 90, 450, 12)
GLYPHS = {  # width, and the middle lines of the strokes
    "A": (.78, [[(.06, 0), (.39, .93), (.72, 0)], [(.2, .3), (.58, .3)]]),
    "B": (.72, [[(.09, .085), (.09, .915), *_arc(.4, .71, .19, .205, 90, -90, 4), (.09, .505)], [(.4, .505), *_arc(.42, .295, .2, .21, 90, -90, 4), (.09, .085)]]),
    "C": (.78, [_arc(.42, .5, .33, .415, 45, 315, 9)]),
    "D": (.78, [[(.09, .085), (.09, .915), (.32, .915), *_arc(.36, .5, .33, .415, 80, -80, 6), (.32, .085), (.09, .085)]]),
    "E": (.66, [[(.62, .915), (.09, .915), (.09, .085), (.63, .085)], [(.09, .515), (.57, .515)]]),
    "F": (.62, [[(.6, .915), (.09, .915), (.09, 0)], [(.09, .5), (.54, .5)]]),
    "G": (.82, [[*_arc(.42, .5, .33, .415, 45, 320, 9), (.72, .43), (.44, .43)]]),
    "H": (.76, [[(.09, 0), (.09, 1)], [(.67, 0), (.67, 1)], [(.09, .52), (.67, .52)]]),
    "I": (.26, [[(.13, 0), (.13, 1)]]),
    "K": (.76, [[(.09, 0), (.09, 1)], [(.68, 1), (.13, .42)], [(.3, .58), (.7, 0)]]),
    "L": (.62, [[(.09, 1), (.09, .085), (.6, .085)]]),
    "M": (.9, [[(.09, 0), (.09, .92), (.45, .12), (.81, .92), (.81, 0)]]),
    "N": (.78, [[(.09, 0), (.09, .9), (.69, .1), (.69, 1)]]),
    "O": (.82, [_O]),
    "R": (.76, [[(.09, 0), (.09, .915), (.42, .915), *_arc(.43, .69, .2, .225, 80, -80, 4), (.42, .465), (.09, .465)], [(.4, .465), (.68, 0)]]),
    "S": (.7, [[*_arc(.36, .71, .25, .205, 25, 260, 6), *_arc(.35, .29, .26, .205, 80, -155, 6)]]),
    "T": (.68, [[(.02, .915), (.66, .915)], [(.34, .915), (.34, 0)]]),
    "U": (.76, [[(.09, 1), (.09, .34), *_arc(.38, .34, .29, .255, 200, 340, 5), (.67, .34), (.67, 1)]]),
    "V": (.76, [[(.06, 1), (.38, .06), (.7, 1)]]),
    "Y": (.74, [[(.06, 1), (.37, .46), (.68, 1)], [(.37, .46), (.37, 0)]]),
    "&": (.8, [[(.74, .02), (.24, .66), *_arc(.36, .79, .14, .13, 200, -30, 5), (.2, .42), *_arc(.32, .25, .23, .175, 160, 330, 5), (.7, .45)]]),
    ".": (.24, [[(.04, .09), (.21, .09)]]),
    "^": (.6, [[(.3, 0), (.3, .95)], [(.08, .62), (.3, .93), (.52, .62)]]),
}


def _stroke(b, mat, at, line, t, d0, d1, sides):
    """One stroke with mitred bends: front, and its edges back to the wall."""
    pts = [line[0]] + [q for p, q in zip(line, line[1:]) if math.dist(p, q) > .02]
    closed = len(pts) > 3 and math.dist(pts[0], pts[-1]) < .02
    if closed:
        pts = pts[:-1]
    n, h, left, right = len(pts), t / 2, [], []
    for i in range(n):
        dirs = []
        for a, c in ((i - 1, i), (i, i + 1)):
            if closed or (a >= 0 and c < n):
                p, q = pts[a % n], pts[c % n]
                l = math.dist(p, q)
                dirs.append(((q[0] - p[0]) / l, (q[1] - p[1]) / l))
        nx, ny = -sum(u[1] for u in dirs), sum(u[0] for u in dirs)
        l = math.hypot(nx, ny)
        nx, ny = nx / l, ny / l
        k = min(1.9, 1 / max(.2, nx * -dirs[0][1] + ny * dirs[0][0])) * h
        left.append((pts[i][0] + nx * k, pts[i][1] + ny * k))
        right.append((pts[i][0] - nx * k, pts[i][1] - ny * k))
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        b.face(mat, at(right[i], d1), at(right[j], d1), at(left[j], d1), at(left[i], d1))
        if sides:
            b.face(mat, at(right[i], d0), at(right[j], d0), at(right[j], d1), at(right[i], d1))
            b.face(mat, at(left[j], d0), at(left[i], d0), at(left[i], d1), at(left[j], d1))
    if sides and not closed:
        for k, flip in ((0, False), (n - 1, True)):
            q = [at(left[k], d0), at(right[k], d0), at(right[k], d1), at(left[k], d1)]
            b.face(mat, *(q[::-1] if flip else q))


def letters(b, mat, w, text, s, z, big, d=0, out=.06, small=.74, gap=.13, stroke=T, space=.42, fit=None, sides=True, low=.45):
    """Raised capitals from s to the right, standing on z. Lower case makes small capitals (small x big), and a word in
    <angles> is lower still (low x big). fit: total width; the spaces between letters take up the difference. Returns the width."""
    if fit:
        n = len([c for c in text if c not in "<> "])
        gap += (fit - letters(None, mat, w, text, s, z, big, small=small, gap=gap, space=space, low=low)) / max(1, n - 1) / (big * .85)
    x, tiny = 0.0, False
    for c in text:
        if c in "<>":
            tiny = c == "<"
            continue
        h = big * (low if tiny else small if c.islower() else 1)
        if c == " ":
            x += space * big
            continue
        wide, lines = GLYPHS[c.upper()]
        if b:
            for line in lines:
                _stroke(b, mat, lambda q, dd, x=x, h=h: w.p(s + x + q[0] * h, dd, z + q[1] * h), line, stroke, d, d + out, sides)
        x += wide * h + gap * h
    return x


# --- Surfaces --------------------------------------------------------------------------------------
def seams(b, w, s0, s1, z0, z1, at_s=(), at_z=(), d=0, t=.022, mat="concrete-seam"):
    """Open joints between cladding panels: thin dark lines just in front of the wall."""
    P, e = w.p, d + .006
    for s in at_s:
        b.face(mat, P(s - t / 2, e, z0), P(s + t / 2, e, z0), P(s + t / 2, e, z1), P(s - t / 2, e, z1))
    for z in at_z:
        b.face(mat, P(s0, e, z - t / 2), P(s1, e, z - t / 2), P(s1, e, z + t / 2), P(s0, e, z + t / 2))


def louvre(b, w, s0, s1, z0, z1, d, n=4, mat="metal-louvre"):
    P = w.p
    b.face("paint-hole", P(s0, d, z0), P(s1, d, z0), P(s1, d, z1), P(s0, d, z1))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + .3) / n
        h = (z1 - z0) / n * .55
        b.face(mat, P(s0, d + .05, z), P(s1, d + .05, z), P(s1, d + .01, z + h), P(s0, d + .01, z + h))


def bronze(b, w, s0, s1, z0, z1, depth=.16, mesh=.17, panes=2, frame="metal-bronze", fill="glass-window", grille="metal-bronze"):
    """Opening for Kit.wall plus its frame, and a fine diamond mesh in front of the glass. Returns the opening."""
    t, r = .045, -depth
    for a, c, e, g in ((s0, s0 + t, z0, z1), (s1 - t, s1, z0, z1), (s0 + t, s1 - t, z0, z0 + t), (s0 + t, s1 - t, z1 - t, z1)):
        b.box(frame, w, a, c, r, r + .07, e, g, "kb")
    for k in range(1, panes):
        s = s0 + (s1 - s0) * k / panes
        b.box(frame, w, s - .03, s + .03, r, r + .06, z0 + t, z1 - t, "ktb")
    if mesh:
        b.lattice(w, s0 + .02, s1 - .02, z0 + .02, z1 - .02, r + .1, mesh * 2, grille, .008)
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, depth=depth, kind="plain", fill=fill)


def tray(b, w, s0, s1, z0, z1, out, mat="concrete-trim", inside="roof-old", t=.09):
    """Concrete sun shade with a raised rim, as over the library's lower windows."""
    b.box(mat, w, s0, s1, out - t, out, z0, z1, "")
    for a, c in ((s0, s0 + t), (s1 - t, s1)):
        b.box(mat, w, a, c, 0, out - t, z0, z1, "kfb")
    b.box(mat, w, s0 + t, s1 - t, 0, out - t, z0, z0 + .08, "kflrt")
    b.box(inside, w, s0 + t, s1 - t, 0, out - t, z0, z0 + .08, "kflrb")


def shopfront(b, w, s, panels, floor, sill, head, light, top, d, frame="metal-alu", low="plaster-white", pier="plaster-side",
              glass="glass-window", vents=True, pier_out=.22):
    """Metal-framed glazing on a low wall, from s to the right at depth d. panels: (kind, width) with kind pane, door
    (two leaves with push plates), open (a doorway standing open) or pier. Above the door head runs one row of lights and, up to top, louvres."""
    P, t = w.p, .035
    for kind, wide in panels:
        a, c = s, s + wide
        s = c
        if kind == "pier":
            b.box(pier, w, a, c, d - .1, d + pier_out, floor, top, "ktb")
            continue
        for z0, z1 in ((head, light), (light, top)):
            if z1 - z0 < .05:
                continue
            if vents and z1 == top:
                louvre(b, w, a, c, z0, z1, d - .04)
            else:
                b.face(glass, P(a, d - .05, z0), P(c, d - .05, z0), P(c, d - .05, z1), P(a, d - .05, z1))
            b.box(frame, w, a, c, d - .05, d + .02, z0 - .025, z0 + .025, "klr")
        for x in (a, c):
            b.box(frame, w, x - t, x + t, d - .05, d + .03, floor if kind != "pane" else sill, top, "ktb")
        if kind == "pane":
            b.box(low, w, a, c, d - .06, d + .05, floor, sill, "kblr")
            b.box(frame, w, a, c, d - .05, d + .03, sill, sill + .05, "klr")
            b.face(glass, P(a, d - .05, sill), P(c, d - .05, sill), P(c, d - .05, head), P(a, d - .05, head))
            continue
        m = (a + c) / 2
        b.face("glass-dark", P(a, d - .05, floor), P(c, d - .05, floor), P(c, d - .05, head), P(a, d - .05, head))
        if kind == "open":
            continue
        for x0, x1 in ((a + t, m - .01), (m + .01, c - t)):
            for e, f, g, h in ((x0, x0 + .07, floor + .02, head - .03), (x1 - .07, x1, floor + .02, head - .03),
                               (x0 + .07, x1 - .07, floor + .02, floor + .16), (x0 + .07, x1 - .07, head - .1, head - .03)):
                b.box(frame, w, e, f, d - .05, d + .01, g, h, "ktb" if f - e < .1 else "kb")
        for x in (m - .12, m + .05):
            b.box("metal-pipe", w, x, x + .07, d + .01, d + .035, floor + .95, floor + 1.17, "k")
    return s


# --- Plants and pots -------------------------------------------------------------------------------
def shrub(b, q, r, h, z=0, mat="leaf", n=11, square=False):
    """Clipped shrub with an uneven surface: a ball, or a cushion with a flat top."""
    prof = [(.7, 0), (.97, .16), (1.0, .45), (.99, .74), (.88, .93), (.5, 1.0)] if square else [(.45, 0), (.85, .16), (1.0, .42), (.95, .68), (.7, .88), (.34, .98)]
    turn = b.rng.uniform(0, 3)
    rings = []
    for x, y in prof:
        ring = []
        for k in range(n):
            a, g = turn + 2 * math.pi * k / n, r * x * b.rng.uniform(.9, 1.08)
            ring.append((q[0] + g * math.cos(a), q[1] + g * math.sin(a), z + h * (y + (b.rng.uniform(-.035, .035) if y else 0))))
        rings.append(ring)
    for lo, hi in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            b.face(mat, lo[k], lo[j], hi[j], hi[k])
    tip = (*q, z + h * (1.01 if square else 1.03))
    for k in range(n):
        b.face(mat, rings[-1][k], rings[-1][(k + 1) % n], tip)


def potted(b, q, z, r=.2, plant=.75, kind="bush"):
    """Red clay pot with a bush or a fan of long leaves."""
    b.lathe("paint-terracotta", q, [(r * .68, z), (r * .95, z + r * 1.3), (r * 1.12, z + r * 1.3), (r * 1.12, z + r * 1.6), (r * .9, z + r * 1.6)], 9)
    b.face("roof-bed", *((q[0] + r * .92 * math.cos(k * math.pi / 3), q[1] + r * .92 * math.sin(k * math.pi / 3), z + r * 1.5) for k in range(6)))
    top = z + r * 1.5
    if kind == "bush":
        shrub(b, q, plant * .42, plant, top, b.rng.choice(("leaf", "leaf-dark", "leaf-dark")), 9)
        return
    n = 9
    for k in range(n):
        a, reach, up = 2 * math.pi * k / n + b.rng.uniform(-.2, .2), plant * b.rng.uniform(.45, .7), plant * b.rng.uniform(.6, 1.0)
        c, s = math.cos(a), math.sin(a)

        def at(f, h, side):
            return (q[0] + c * reach * f - s * side, q[1] + s * reach * f + c * side, top + h)
        for side in (1, -1):  # both faces of a leaf bent once
            t = .045 * side
            b.face("leaf", at(0, 0, -t), at(0, 0, t), at(.5, up, t * 1.6), at(.5, up, -t * 1.6))
            b.face("leaf", at(.5, up, -t * 1.6), at(.5, up, t * 1.6), at(1, up * .8, 0))


def bed(b, w, s0, s1, d0, d1, z, kerb="concrete-raw", t=.12, back=False):
    """Planting bed in a low concrete kerb; the soil lies a little below its edge."""
    b.box(kerb, w, s0, s1, d1 - t, d1, 0, z, "kb")
    for a, c in ((s0, s0 + t), (s1 - t, s1)):
        b.box(kerb, w, a, c, d0, d1 - t, 0, z, "kfb")
    if back:
        b.box(kerb, w, s0 + t, s1 - t, d0, d0 + t, 0, z, "blr")
    b.box("roof-bed", w, s0 + t, s1 - t, d0, d1 - t, 0, z - .06, "kfblr")
