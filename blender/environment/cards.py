"""Leaf outlines for the leaf cards, written to leaf-cards.json.

python3 blender/environment/cards.py
A leaf card is a quad that shows a whole twig. Its material is "leaf-card". TEXCOORD_0 runs from 0 to 1 over the card:
u across, v along the twig, with v = 0 at the stalk. TEXCOORD_1.x says which picture belongs on it:
floor(x * 8) is the tile, see TILES. Tile 7 is solid: trunks and branches use the same material, so that a tree stays one
draw call. TEXCOORD_1.y is a random number per card.
Each picture is a list of shapes [u, v, angle, length, width, bend, shade]. A shape starts at u, v and points along +v,
turned by angle degrees towards +u. Its outline is width * sin(pi * t ** .8) for t from 0 to 1 along it, moved
sideways by bend * length * t * t. A width below .008 is a stalk. shade (0 to 1) is a brightness, painted in this order.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "leaf-cards.json")
TILES = ("compound", "hanging", "feather", "oval", "bracts", "rosette", "frond", "solid")
TILE = {n: k for k, n in enumerate(TILES)}
STALK = .42


def along(u, v, angle, d):
    return u + math.sin(math.radians(angle)) * d, v + math.cos(math.radians(angle)) * d


def inside(shapes):
    """Leaves out what would be cut off by the edge of the card."""
    def fits(s):
        u, v = along(s[0], s[1], s[2], s[3])
        return .01 < u < .99 and .0 <= v < .985
    return [[round(x, 4) for x in s] for s in shapes if fits(s)]


def compound(r):
    """Neem: a twig with long feathered leaves, each with 11 to 15 pointed leaflets."""
    out = [[.5, 0, 0, .6, .007, 0, STALK]]
    for k in range(13):
        t = k / 12
        a = (-1 if k % 2 else 1) * (100 - 88 * t) + r.uniform(-10, 10)
        u, v = .5, .16 + .4 * t
        l, n = r.uniform(.36, .43), r.randint(6, 7)
        out.append([u, v, a, l * .95, .005, 0, STALK])
        tone = r.uniform(.62, .95)
        for i in range(n):
            q = along(u, v, a, l * (.2 + .74 * i / n))
            for s in (-1, 1):
                out.append([*q, a + s * r.uniform(48, 62), r.uniform(.1, .13), r.uniform(.034, .042), s * -.18, min(1, tone * r.uniform(.85, 1.15))])
        out.append([*along(u, v, a, l * .92), a, .12, .038, 0, min(1, tone * 1.1)])
    return out


def hanging(r):
    """Mast tree and eucalyptus: long narrow leaves that hang from a thin twig."""
    out = [[.5, 0, a, .5, .007, .05, STALK] for a in (-48, -22, 0, 22, 48)]
    for k in range(44):
        a = r.uniform(-50, 50)
        q = along(.5, 0, a, .03 + .5 * (k / 44))
        out.append([*q, a * .25 + r.uniform(-14, 14), r.uniform(.34, .45), r.uniform(.046, .06), r.uniform(-.22, .22), r.uniform(.5, .78) + .22 * k / 44])
    return out


def feather(r):
    """Gulmohar: fern-like leaves with rows of tiny leaflets."""
    out = [[.5, 0, 0, .4, .009, 0, STALK]]
    for k in range(9):
        a = (-1 if k % 2 else 1) * (98 - 92 * k / 8) + r.uniform(-8, 8)
        u, v, l = .5, .1 + .3 * k / 8, r.uniform(.46, .54)
        out.append([u, v, a, l * .97, .006, 0, STALK])
        tone = r.uniform(.65, .95)
        for i in range(13):
            t = (i + 1) / 13.5
            q = along(u, v, a, l * (.1 + .88 * t))
            for s in (-1, 1):
                out.append([*q, a + s * 62, .13 * math.sin(math.pi * (.2 + .72 * t)), .024, 0, min(1, tone * r.uniform(.88, 1.12))])
    return out


def oval(r):
    """Garden shrubs and hedges: broad leaves, close together."""
    out = [[.5, 0, a, .62, .007, 0, STALK] for a in (-42, -20, 0, 20, 42)]
    for k in range(66):
        a = -60 + 120 * (k * .618 % 1)
        d = .1 + .72 * (k / 66) ** .7
        out.append([*along(.5, .02, a * (1 - .25 * d), d), a + r.uniform(-65, 65), r.uniform(.15, .19), r.uniform(.075, .1), r.uniform(-.2, .2), r.uniform(.5, .8) + .2 * d])
    return out


def bracts(r):
    """Flowers with three rounded papery petals in loose bunches."""
    out = [[.5, 0, a, .6, .006, 0, STALK] for a in (-35, 0, 35)]
    for k in range(34):
        a, d = r.uniform(-52, 52), r.uniform(.22, .82)
        q, turn, tone = along(.5, .02, a, d), r.uniform(0, 360), r.uniform(.68, 1)
        for i in range(3):
            out.append([*q, turn + 120 * i, r.uniform(.075, .092), r.uniform(.072, .086), 0, tone * (.88 + .06 * i)])
    return out


def rosette(r):
    """Champa: long blunt leaves round the end of a branch, in the middle of the card."""
    return [[.5, .5, 360 * k / 9 * 2.0 + r.uniform(-9, 9), r.uniform(.4, .48), r.uniform(.125, .15), r.uniform(-.08, .08), r.uniform(.6, 1)] for k in range(17)]


def frond(r):
    """Half a palm frond on each side of u = .5: narrow leaflets that point forward."""
    out, n = [], 44
    for k in range(n):
        t = k / (n - 1)
        l = .49 * min(1, .5 + 2.2 * t) * (1 - .62 * max(0, t - .45) / .55)
        for s in (-1, 1):
            out.append([.5, .06 + .86 * t + r.uniform(-.004, .004), s * (76 - 30 * t + r.uniform(-4, 4)), l * r.uniform(.9, 1.0), .0155, s * r.uniform(-.02, .1), r.uniform(.6, 1)])
    return out + [[.5, 0, 0, .97, .012, 0, .8]]


def paint(shapes, size=512):
    """RGBA picture as a numpy array, row 0 at v = 0. Used by preview.py; the app paints its own from the same list."""
    import numpy as np
    pic = np.zeros((size, size, 4), np.float32)
    for u, v, angle, l, w, bend, shade in shapes:
        a, m = math.radians(angle), int((l + w) * size) + 3
        x0, y0 = max(0, int(u * size) - m), max(0, int(v * size) - m)
        x1, y1 = min(size, int(u * size) + m), min(size, int(v * size) + m)
        y, x = np.mgrid[y0:y1, x0:x1]
        x, y = (x + .5) / size - u, (y + .5) / size - v
        t = (x * math.sin(a) + y * math.cos(a)) / l
        side = x * math.cos(a) - y * math.sin(a) - bend * l * np.clip(t, 0, 1) ** 2
        half = w / 2 * (np.sin(np.pi * np.clip(t, 0, 1) ** .8) if w > .0125 else 1)
        cover = np.clip((half - abs(side)) * size + .5, 0, 1) * (t > 0) * (t < 1)
        tone = shade * (1 + .16 * (abs(side) < w * .06) - .1 * (side > 0))
        part = pic[y0:y1, x0:x1]
        part[..., :3] += (np.clip(tone, 0, 1)[..., None] - part[..., :3]) * cover[..., None]
        part[..., 3] = np.maximum(part[..., 3], cover)
    return pic


def main():
    makers = (compound, hanging, feather, oval, bracts, rosette, frond)
    tiles = {n: inside(f(random.Random(k + 3))) for k, (n, f) in enumerate(zip(TILES, makers))} | {"solid": []}
    with open(FILE, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f'"{n}": {json.dumps(s, separators=(",", ":"))}' for n, s in tiles.items()) + "\n}\n")
    print({n: len(s) for n, s in tiles.items()}, os.path.getsize(FILE), "bytes")


if __name__ == "__main__":
    main()
