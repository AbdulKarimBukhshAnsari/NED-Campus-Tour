"""Raised department names, only where the words were read in a video. The strokes come from landmarks/detail.py; this
module adds the letters that the gates do not need, and real lower case. The app must not draw a second name on these
buildings: see LETTERED in web/src/engine/overlays.ts."""
import math
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "landmarks"))
from detail import GLYPHS, T, _arc, _stroke  # noqa: E402

X = .7  # height of small letters
_o = _arc(.33, .35, .245, .265, 90, 450, 10)
MORE = {
    "P": (.72, [[(.09, 0), (.09, .915), (.4, .915), *_arc(.41, .69, .21, .225, 80, -80, 4), (.4, .465), (.09, .465)]]),
    "W": (1.02, [[(.06, 1), (.28, .08), (.51, .9), (.74, .08), (.96, 1)]]),
    "X": (.74, [[(.06, 1), (.68, 0)], [(.68, 1), (.06, 0)]]),
    "'": (.22, [[(.11, 1), (.11, .72)]]),
    "[": (.36, [[(.3, 1.0), (.1, 1.0), (.1, -.05), (.3, -.05)]]),
    "]": (.36, [[(.06, 1.0), (.26, 1.0), (.26, -.05), (.06, -.05)]]),
}
SMALL = {
    "a": (.62, [_o, [(.555, X), (.555, 0)]]),
    "c": (.56, [_arc(.33, .35, .245, .265, 45, 315, 7)]),
    "e": (.62, [[(.09, .36), (.56, .36), *_arc(.33, .35, .245, .265, 20, 315, 8)]]),
    "f": (.4, [[(.38, .915), (.28, .915), (.19, .8), (.19, 0)], [(.03, .62), (.37, .62)]]),
    "i": (.24, [[(.12, 0), (.12, X)], [(.12, .84), (.12, 1)]]),
    "m": (.94, [[(.09, 0), (.09, X)], [(.09, .5), *_arc(.28, .47, .19, .15, 140, 0, 4), (.47, 0)], [(.47, .5), *_arc(.66, .47, .19, .15, 140, 0, 4), (.85, 0)]]),
    "n": (.62, [[(.09, 0), (.09, X)], [(.09, .48), *_arc(.32, .42, .22, .2, 140, 0, 4), (.54, 0)]]),
    "o": (.66, [_o]),
    "p": (.66, [_o, [(.09, X), (.09, -.28)]]),
    "r": (.44, [[(.09, 0), (.09, X)], [(.09, .42), (.2, .58), (.4, .615)]]),
    "s": (.54, [[*_arc(.27, .49, .18, .125, 25, 260, 4), *_arc(.27, .21, .19, .125, 80, -155, 4)]]),
    "t": (.42, [[(.19, .95), (.19, .15), (.26, .085), (.39, .085)], [(.03, .62), (.37, .62)]]),
    "u": (.62, [[(.09, X), (.09, .3), *_arc(.31, .29, .22, .205, 200, 340, 4), (.54, .3), (.54, X)], [(.54, .3), (.54, 0)]]),
}


def _width(text, big, gap, space, low):
    x, small, n = 0.0, False, 0
    for c in text:
        if c in "<>":
            small = c == "<"
            continue
        h = big * (low if small else 1)
        if c == " ":
            x += space * big
            continue
        x += _glyph(c)[0] * h
        n += 1
    return x, n


def _glyph(c):
    return SMALL.get(c) or MORE.get(c) or GLYPHS[c]


def sign(b, mat, w, text, s, z, big, fit=None, d=0, out=.04, gap=.13, space=.55, stroke=T, low=.72, sides=True, at=None):
    """text from s to the right, standing on z. fit: total width, reached by the space between the letters. <...> is a smaller part.
    at: own mapping of (s, d, z) to a point, for a curved wall. Returns the width."""
    wide, n = _width(text, big, gap, space, low)
    step = (fit - wide) / max(1, n - 1) if fit else gap * big
    x, small, P = s, False, at or w.p
    for c in text:
        if c in "<>":
            small = c == "<"
            continue
        if c == " ":
            x += space * big
            continue
        h = big * (low if small else 1)
        g, lines = _glyph(c)
        for line in lines:
            _stroke(b, mat, lambda q, dd, x=x, h=h: P(x + q[0] * h, dd, z + q[1] * h), line, stroke, d, d + out, sides)
        x += g * h + step
    return x - step - s
