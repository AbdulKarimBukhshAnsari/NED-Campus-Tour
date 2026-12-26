"""Buildings nobody has filmed yet. They get the materials and construction that are common here (research/video-notes.md):
older blocks are cream with grey concrete bands and hooded windows, newer ones white with beige strips."""
import random

from block import NEW, OLD, shell
from specs import spec


def typical(t, layout):
    r = random.Random("look-" + t.id)
    old = t.kind != "other" or r.random() < .75
    t.start(r.choice(OLD if old else NEW))
    big = t.area > 300
    common = dict(bay=r.choice((3.4, 3.8, 4.2)), ww=r.choice((1.5, 1.7, 1.9)), porch="posts" if big and r.random() < .5 else "slab" if t.area > 110 else "small",
                  stairs=int(t.levels > 1 and t.area > 150), tanks=("lying",) if t.area > 90 else (), vents=min(8, int(t.area / 90)),
                  roof_ac=min(3, int(t.area / 250)), ac=.14)
    if old:
        s = spec(**common | dict(hood=r.choice(("slope", "slope", "flat")), band=t.levels > 1, gallery=int(t.levels > 1 and t.area > 350 and r.random() < .6),
                                 grille=("bars",) if r.random() < .4 else ()))
    else:
        s = spec(**common | dict(hood=r.choice(("flat", None)), band=False, strips=2))
    shell(t, s)
    return "older block" if old else "newer block"
