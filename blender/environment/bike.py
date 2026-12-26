"""Exports web/public/models/bike.glb: an original low-poly bicycle, 1.7 m long.

blender/run.sh blender/environment/bike.py
Faces north (three.js -Z) and stands on the ground, like the simple bike in web/src/engine/player.ts.
Nodes: frame, wheel-front and wheel-rear. The wheels have their origin at the hub, so the app can spin them round X.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import campus  # noqa: E402
import glb  # noqa: E402
from builder import Builder  # noqa: E402
from mathutils import Vector  # noqa: E402

COLOURS = {k: glb.linear(v) for k, v in {
    "paint": "1F7A78", "trim": "E3A33A", "rubber": "26282B", "steel": "B9BDC0", "saddle": "4A2F22", "lamp": "F3E9C8", "red": "B8352C"}.items()}
R, FRONT, REAR = .34, .51, -.51  # wheel radius, and hub positions along y


def tube(b, mat, pts, r, n=8):
    """Round tube through the points, with closed ends."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        up = side.cross(t)
        rings.append([tuple(p + r * (math.cos(2 * math.pi * k / n) * side + math.sin(2 * math.pi * k / n) * up)) for k in range(n)])
    for p, q in zip(rings, rings[1:]):
        for k in range(n):
            b.face(mat, p[k], q[k], q[(k + 1) % n], p[(k + 1) % n])
    b.face(mat, *rings[0])
    b.face(mat, *rings[-1][::-1])


def wheel(name):
    b = Builder(name)

    def torus(mat, r, t, n=28, m=6):
        at = lambda i, k: (t * math.sin(2 * math.pi * k / m), (r + t * math.cos(2 * math.pi * k / m)) * math.cos(2 * math.pi * i / n),  # noqa: E731
                           (r + t * math.cos(2 * math.pi * k / m)) * math.sin(2 * math.pi * i / n))
        for i in range(n):
            for k in range(m):
                b.face(mat, at(i, k), at(i, k + 1), at(i + 1, k + 1), at(i + 1, k))
    torus("rubber", R - .024, .024)
    torus("steel", R - .056, .012, 28, 4)
    for k in range(12):
        a = 2 * math.pi * k / 12
        x = .02 * (-1) ** k
        tube(b, "steel", [(x, .02 * math.cos(a), .02 * math.sin(a)), (0, (R - .06) * math.cos(a), (R - .06) * math.sin(a))], .0035, 3)
    tube(b, "steel", [(-.05, 0, 0), (.05, 0, 0)], .024)
    return b


def frame():
    b = Builder("frame")
    crank, seat, top = (0, -.07, .31), (0, -.24, .80), (0, .335, .80)
    low, bars = (0, .365, .69), (0, .30, 1.0)
    tube(b, "paint", [crank, seat], .018)
    tube(b, "paint", [(0, -.225, .755), top], .016)
    tube(b, "paint", [crank, low], .021)
    tube(b, "paint", [(0, .375, .66), (0, .325, .84)], .023)
    for x in (-.06, .06):
        tube(b, "paint", [(x * .3, -.225, .755), (x, REAR, R)], .010, 6)
        tube(b, "paint", [(x * .4, -.09, .31), (x, REAR, R)], .011, 6)
        tube(b, "paint", [(x * .55, .38, .64), (x, .415, .50), (x, FRONT, R)], .013, 6)
        tube(b, "steel", [(x * 1.5, -.62, .78), (x * 1.1, REAR, R)], .006, 5)
    tube(b, "paint", [(-.045, .38, .645), (.045, .38, .645)], .018, 6)
    # Handlebar, grips, bell, lamp.
    tube(b, "steel", [(0, .325, .84), (0, .30, 1.0)], .014)
    tube(b, "steel", [(-.27, .22, 1.03), (-.17, .29, 1.03), (0, .31, 1.0), (.17, .29, 1.03), (.27, .22, 1.03)], .012)
    for s in (-1, 1):
        tube(b, "saddle", [(s * .29, .20, 1.03), (s * .20, .272, 1.03)], .018)
        tube(b, "steel", [(s * .15, .315, 1.025), (s * .23, .30, 1.0)], .006, 4)
    tube(b, "lamp", [(0, .37, .90), (0, .43, .90)], .035, 8)
    tube(b, "steel", [(0, .33, .88), (0, .375, .90)], .015, 6)
    # Saddle on its post.
    tube(b, "steel", [seat, (0, -.262, .87)], .013)
    outline = [(0, -.05), (.024, -.07), (.03, -.18), (.075, -.29), (.08, -.35), (.045, -.385)]
    ring = [(x, y) for x, y in outline] + [(-x, y) for x, y in outline[:0:-1]]
    b.polygon("saddle", ring[::-1], .935)
    b.prism("saddle", ring[::-1], .885, .93)
    # Cranks, pedals, chain guard and chain.
    tube(b, "steel", [(-.075, *crank[1:]), (.075, *crank[1:])], .018)
    for s in (-1, 1):
        q = (s * .08, crank[1] + s * .12, crank[2] - s * .11)
        tube(b, "steel", [(s * .075, *crank[1:]), q], .010, 6)
        p = Vector(q) + Vector((s * .05, 0, 0))
        b.free_box("rubber", (p.x, p.y), (1, 0), .045, .038, p.z - .012, p.z + .012, "")
    tube(b, "trim", [(.035, *crank[1:]), (.047, *crank[1:])], .088, 18)
    tube(b, "rubber", [(.04, crank[1], crank[2] + .085), (.04, REAR, R + .035)], .005, 4)
    tube(b, "rubber", [(.04, crank[1], crank[2] - .085), (.04, REAR, R - .035)], .005, 4)
    # Mudguards and carrier.
    for hub, a0, a1 in ((FRONT, 35, 150), (REAR, 20, 175)):
        arc = [(hub + (R + .025) * math.cos(math.radians(a0 + (a1 - a0) * k / 9)), R + (R + .025) * math.sin(math.radians(a0 + (a1 - a0) * k / 9))) for k in range(10)]
        for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
            q = [(-.03, y0, z0), (.03, y0, z0), (.03, y1, z1), (-.03, y1, z1)]
            b.face("trim", *q)
            b.face("trim", *q[::-1])
    for x in (-.06, 0, .06):
        tube(b, "steel", [(x, -.33, .775), (x, -.70, .775)], .006, 5)
    for y in (-.34, -.52, -.69):
        tube(b, "steel", [(-.065, y, .775), (.065, y, .775)], .006, 5)
    b.free_box("red", (0, -.705), (1, 0), .03, .012, .70, .75, "")
    return b


def main():
    w = glb.arrays(wheel("wheel"), COLOURS)
    glb.write(os.path.join(campus.MODELS, "bike.glb"), "bike", [
        dict(name="frame", mesh=glb.arrays(frame(), COLOURS)),
        dict(name="wheel-front", mesh=w, at=(0, FRONT, R)), dict(name="wheel-rear", mesh=w, at=(0, REAR, R))])


main()
