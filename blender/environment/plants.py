"""Street furniture, fountain and sports equipment, with the origin on the ground. Trees and shrubs are in foliage.py."""
import math

from builder import Builder
from foliage import Shape, rgb
from mathutils import Vector

COLOURS = {  # sRGB
    "steel": "4C5155", "lamp": "F6EDCF", "wood": "8A5A38", "concrete": "A9A498", "wall": "D8C7A6", "coping": "9A8B74",
    "stone": "D9CFBA", "water": "4F9DB0", "spray": "D8EEF2", "white": "F2F0EA", "paper": "E8DFA8", "cork": "3E5C48", "pitch": "C9B27E", "red": "B9432F",
}
UNIT = (1, 0)
PAINT = {k: rgb(v) for k, v in COLOURS.items()}


def limb(b, mat, p, q, r0, r1, n=5):
    if isinstance(b, Shape):
        return b.tube([p, q], [r0, r1], n, PAINT[mat], cap=r0 > .05)
    p, q = Vector(p), Vector(q)
    t = (q - p).normalized()
    side = t.cross(Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))).normalized()
    up = t.cross(side)
    ring = [math.cos(2 * math.pi * k / n) * side + math.sin(2 * math.pi * k / n) * up for k in range(n)]
    for k in range(n):
        a, c = ring[k], ring[(k + 1) % n]
        b.face(mat, tuple(p + a * r0), tuple(p + c * r0), tuple(q + c * r1), tuple(q + a * r1))


def lamp(glow=False):
    """Street lamp; the arm reaches towards +y. glow=True returns only the light under the head."""
    b = Builder("lamp")
    if glow:
        b.face("lamp", (-.1, 1.17, 6.04), (-.1, 1.71, 6.04), (.1, 1.71, 6.04), (.1, 1.17, 6.04))
        s = Shape().flat(b, PAINT)
        s.vert((0, 1.44, 5.8), (0, 0, -1), PAINT["lamp"])  # not drawn: the app lights the top 8% of the height, here all of the lens
        return s
    s, steel, pale = Shape(), rgb("8B9092"), rgb(COLOURS["concrete"])
    b.free_box("concrete", (0, 0), UNIT, .21, .21, 0, .22)
    b.free_box("steel", (0, 0), UNIT, .13, .13, .22, .25)
    b.free_box("steel", (0, .075), UNIT, .045, .02, .75, 1.15, "")  # service door
    head = [(-.13, 1.12), (.13, 1.12), (.15, 1.5), (.09, 1.8), (-.09, 1.8), (-.15, 1.5)]
    b.prism("steel", head, 6.055, 6.11, bottom=True)
    b.prism("steel", [(x * .6, 1.45 + (y - 1.45) * .7) for x, y in head], 6.11, 6.16)
    s.flat(b, PAINT)
    s.tube([(0, 0, .24), (0, 0, 1.3), (0, 0, 1.34), (0, 0, 5.3)], [.085, .08, .06, .045], 6, steel)
    s.tube([(0, 0, 5.3), (0, .06, 5.62), (0, .3, 5.9), (0, .7, 6.04), (0, 1.16, 6.08)], [.045, .042, .038, .034, .032], 5, steel)
    s.tube([(0, 0, 5.2), (0, 0, 5.27)], [.062, .062], 6, pale * .8)
    return s


def bench():
    """Bench 1.7 m long with a sloping back; people sit facing +y."""
    b, s = Builder("bench"), Shape()
    for x in (-.65, .65):
        b.free_box("concrete", (x, .02), UNIT, .05, .21, 0, .06)
        b.free_box("concrete", (x, -.02), UNIT, .04, .1, .06, .36)
        b.free_box("concrete", (x, .02), UNIT, .045, .23, .36, .42)
    for y in (-.16, -.04, .08, .2):
        b.free_box("wood", (0, y), UNIT, .85, .05, .42, .455, "")
    for k in range(3):
        b.free_box("wood", (0, -.235 - .035 * k), UNIT, .85, .016, .54 + .13 * k, .64 + .13 * k, "")
    s.flat(b, PAINT)
    for x in (-.65, .65):
        s.tube([(x, -.19, .4), (x, -.335, .92)], [.024, .02], 5, rgb(COLOURS["steel"]))
    return s


def litter_bin():
    """Round bin on a post with a lid."""
    s, green, steel = Shape(), rgb("3E6B4A"), rgb(COLOURS["steel"])
    s.tube([(0, 0, .12), (0, 0, .14), (0, 0, .78), (0, 0, .82)], [.17, .19, .235, .235], 10, [green * .6, green * .8, green, green * 1.2])
    s.tube([(0, 0, .77), (0, 0, .78)], [.2, .0], 10, rgb("20241F"))
    for x in (-.255, .255):
        s.tube([(x, 0, 0), (x, 0, 1.08)], [.02, .02], 5, steel)
    s.tube([(0, 0, 1.02), (0, 0, 1.1), (0, 0, 1.14)], [.28, .2, .0], 10, [green, green * 1.1, green * 1.2])
    return s


def bicycle_stand():
    """Five steel hoops on a rail, 3 m long; bicycles stand along y."""
    s, steel = Shape(), rgb("8C9296")
    for k in range(5):
        x = -1.3 + .65 * k
        s.tube([(x, -.33, 0), (x, -.33, .62), (x, -.22, .77), (x, .22, .77), (x, .33, .62), (x, .33, 0)], [.024] * 6, 6, steel)
    for y in (-.33, .33):
        s.tube([(-1.45, y, .03), (1.45, y, .03)], [.025, .025], 4, steel * .8, cap=True)
    return s


def notice_board():
    """Covered notice board facing +y, with blank sheets and no words."""
    b, s, steel = Builder("board"), Shape(), rgb(COLOURS["steel"])
    b.free_box("wood", (0, 0), UNIT, .85, .035, .92, 1.98, "")
    b.free_box("cork", (0, .038), UNIT, .78, .004, .99, 1.91, "bflrt")
    for x, z, w, h in ((-.52, 1.5, .15, .21), (-.12, 1.56, .15, .21), (.36, 1.52, .21, .15), (-.44, 1.16, .21, .13), (.08, 1.15, .13, .18), (.5, 1.18, .13, .18)):
        b.free_box("white" if z > 1.4 else "paper", (x, .044), UNIT, w, .003, z - h, z + h, "bflrt")
    for sg in (1, -1):  # small pitched roof
        q = [(-.98, 0, 2.2), (.98, 0, 2.2), (.98, sg * .3, 2.08), (-.98, sg * .3, 2.08)]
        b.face("steel", *(q if sg < 0 else q[::-1]))
        b.face("steel", *(q[::-1] if sg < 0 else q))
    s.flat(b, PAINT)
    for x in (-.88, .88):
        s.tube([(x, 0, 0), (x, 0, 2.14)], [.035, .035], 6, steel)
    return s


def fountain():
    """Eight-sided tiered fountain with a rim wide enough to sit on."""
    b = Builder("fountain")

    def tier(mat, prof, n=8):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(n):
                a, c = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                p = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(c), r0 * math.sin(c), z0),
                     (r1 * math.cos(c), r1 * math.sin(c), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
                b.face(mat, *(p if r0 > 1e-6 and r1 > 1e-6 else p[:3] if r1 <= 1e-6 else (p[0], p[2], p[3])))
    tier("stone", [(5.0, 0), (5.0, .1), (4.1, .1)])
    tier("concrete", [(4.1, .1), (4.1, .5)])
    tier("stone", [(4.2, .5), (4.2, .62), (3.55, .62), (3.55, .3)])
    tier("water", [(3.55, .46), (0, .46)])
    tier("stone", [(.75, .3), (.45, .7), (.4, 1.35), (1.55, 1.7), (1.6, 1.85), (1.42, 1.85), (1.35, 1.75)], 12)
    tier("water", [(1.42, 1.78), (0, 1.78)], 12)
    tier("stone", [(.3, 1.75), (.2, 2.3), (.75, 2.55), (.78, 2.65), (.65, 2.65)], 10)
    tier("water", [(.66, 2.62), (0, 2.62)], 10)
    tier("spray", [(.05, 2.6), (.1, 3.3), (0, 3.6)], 6)
    for k in range(12):  # thin arcs of water falling from the upper bowl
        a = 2 * math.pi * k / 12
        p = [Vector((math.cos(a) * q, math.sin(a) * q, z)) for q, z in ((1.55, 1.84), (1.95, 1.75), (2.25, 1.2), (2.4, .47))]
        for u, v in zip(p, p[1:]):
            limb(b, "spray", u, v, .03, .035, 3)
    return b


def goal():
    """Football goal 7.32 m wide, opening towards +y."""
    b = Shape()
    for x in (-3.72, 3.72):
        limb(b, "white", (x, 0, 0), (x, 0, 2.5), .06, .06, 6)
        limb(b, "white", (x, 0, 2.46), (x, -1.0, 2.3), .035, .035, 4)
        limb(b, "white", (x, -1.0, 2.3), (x, -2.0, 0), .035, .035, 4)
    limb(b, "white", (-3.78, 0, 2.5), (3.78, 0, 2.5), .06, .06, 6)
    limb(b, "white", (-3.72, -2.0, .04), (3.72, -2.0, .04), .035, .035, 4)
    limb(b, "white", (-3.72, -1.0, 2.3), (3.72, -1.0, 2.3), .03, .03, 4)
    for k in range(1, 12):  # net
        x = -3.72 + 7.44 * k / 12
        limb(b, "white", (x, -1.0, 2.3), (x, -2.0, 0), .008, .008, 3)
    for k in range(1, 5):
        t = k / 5
        limb(b, "white", (-3.72, -1 - t, 2.3 - 2.3 * t), (3.72, -1 - t, 2.3 - 2.3 * t), .008, .008, 3)
    return b


def cricket_pitch():
    """Pitch 20.12 m between the stumps, along y, with creases and stumps."""
    b = Builder("cricket-pitch")
    b.free_box("pitch", (0, 0), UNIT, 1.52, 11.3, 0, .03)
    for s in (-1, 1):
        for y, half in ((10.06, 1.32), (8.84, 1.5)):
            b.free_box("white", (0, s * y), UNIT, half, .03, .03, .036)
        for x in (-1.32, 1.32):
            b.free_box("white", (x, s * 9.9), UNIT, .03, 1.1, .03, .036)
        for x in (-.1, 0, .1):
            limb(b, "wood", (x, s * 10.06, .03), (x, s * 10.06, .74), .02, .02, 5)
        b.free_box("wood", (0, s * 10.06), UNIT, .12, .015, .74, .765, "")
    return b
