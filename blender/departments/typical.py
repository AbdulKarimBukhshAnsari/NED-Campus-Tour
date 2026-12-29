"""Buildings nobody has filmed yet. They get construction that the videos show elsewhere on this campus, in several
kinds, and no building looks like a neighbour within NEAR metres."""
import math
import random

import geom
from block import shell
from specs import spec

NEAR = 70
# name: (wall, trim, accent, window), settings, where it is used: small, low, tall
KINDS = {
    "cream, sloping hoods": (("#d9cda6", "#a59c8d", "#a59c8d", "#4a4b46"), dict(bay=3.6, ww=1.7, hood="slope", grille=("bars",)), "small low tall"),
    "cream piers, wide windows": (("#d3c69f", "#b0a694", "#b0a694", "#4a4d4a"), dict(bay=4.2, ww=2.4, sill=1.2, wh=1.3, hood="flat", band=False, piers=(.32, .22)), "low tall"),
    "white with beige strips": (("#e4e0d3", "#c9c2b4", "#c8b68f", "#3a3f42"), dict(bay=3.4, ww=1.5, hood=None, band=False, strips=2), "small low tall"),
    "yellow with grey bands": (("#e3d38e", "#9b9183", "#9b9183", "#4b4a45"), dict(bay=3.5, ww=1.8, hood="cheeks", band=True), "low tall"),
    "open corridor": (("#dccfa4", "#b3a994", "#9f9688", "#4b4a45"), dict(bay=3.7, ww=1.8, hood="flat", gallery=1, jali=True, porch="posts"), "tall"),
    "boxed windows": (("#d8d4c6", "#a7a094", "#a7a094", "#3f4549"), dict(bay=3.8, ww=1.5, hood="box", hood_out=.3, band=False), "small low tall"),
    "grey-beige, fins": (("#c4b9a4", "#e0dccf", "#a0968a", "#454a4c"), dict(bay=3.0, ww=1.3, wh=1.7, hood=None, fins=1.5, band=False), "low tall"),
    "high small windows": (("#cfc39f", "#9f9688", "#9f9688", "#3f403c"), dict(bay=3.0, ww=1.1, sill=1.8, wh=.65, hood=None, band=False, piers=(.28, .15)), "low"),
    "paired windows": (("#dfd5b6", "#bdb3a0", "#8d8579", "#4c5150"), dict(bay=3.4, ww=.8, wh=1.4, pair=True, hood="flat", hood_out=.4, band=True), "low tall"),
    "pale with a blue door band": (("#dcdcd4", "#8d8c8a", "#5f87a3", "#41484b"), dict(bay=3.9, ww=1.4, wh=1.2, sill=1.1, hood="slope", band="roof"), "small low"),
}
# Looked for in every video and never seen: a plain neutral block, nothing invented.
NEUTRAL = {"building-06", "building-30", "building-38", "building-43", "building-46", "building-47", "building-51"}
PLAIN = (("#d6ccb0", "#b5ab97", "#b5ab97", "#4a4d4a"), dict(bay=3.6, ww=1.5, hood="flat", band=False), "")
_chosen = {}


def choose(layout, known):
    """One kind for every unseen building: a fixed order, the least used kind that no neighbour has."""
    used = dict.fromkeys(KINDS, 0)
    middle = {b["id"]: tuple(sum(q[k] for q in b["footprint"]) / len(b["footprint"]) for k in (0, 1)) for b in layout["buildings"]}
    for b in sorted(layout["buildings"], key=lambda b: b["id"]):
        if b["id"] in known:
            continue
        size = "tall" if b["levels"] > 1 else "small" if abs(geom.area(b["footprint"])) < 130 else "low"
        near = {v for k, v in _chosen.items() if math.dist(middle[k], middle[b["id"]]) < NEAR}
        able = [k for k in KINDS if size in KINDS[k][2].split()]
        free = [k for k in able if k not in near] or able
        r = random.Random("kind-" + b["id"])
        _chosen[b["id"]] = min(free, key=lambda k: (used[k], r.random()))
        used[_chosen[b["id"]]] += 1


def typical(t, layout, known=()):
    if not _chosen:
        choose(layout, known)
    name = _chosen[t.id]
    name = "plain, not found in any video" if t.id in NEUTRAL else name
    colours, own, _ = PLAIN if t.id in NEUTRAL else KINDS[name]
    r = random.Random("look-" + t.id)
    k = r.uniform(.97, 1.03)  # no two walls have quite the same paint
    wall = "#" + "".join(f"{min(255, round(int(colours[0][i:i + 2], 16) * k)):02x}" for i in (1, 3, 5))
    t.start((wall, *colours[1:]))
    big = t.area > 300
    s = dict(porch=r.choice(("posts", "slab", "portal")) if big else "slab" if t.area > 110 else "small",
             stairs=int(t.levels > 1 and t.area > 150), tanks=r.choice((("lying",), ("box",), ("pair",), ("lying", "lying"))) if t.area > 90 else (),
             vents=min(8, int(t.area / 90)), roof_ac=min(3, int(t.area / 250)), ac=r.uniform(.08, .2), solar=int(big and r.random() < .3))
    shell(t, spec(**s | own))
    return name
