"""Finds steps, porches, terraces and small gardens that the finished building and gate models have outside their footprints, and writes
them to porches.json as points one metre apart. build.py keeps plants and props off them.

python3 blender/environment/porches.py      (needs numpy, but not Blender; run it after the building models change)
"""
import json
import os

import numpy as np

import check
import geom


MORE = ("civil-walk",)  # models that are not buildings of the layout


def main():
    with open(os.path.join(check.ROOT, "data", "layout.json"), encoding="utf-8") as f:
        layout = json.load(f)
    out = set()
    for b in layout["buildings"] + layout["gates"] + [{"id": i} for i in MORE]:
        if not os.path.exists(os.path.join(check.ROOT, "web", "public", "models", b["id"] + ".glb")):
            continue
        tris = check.gate(b["id"])[0][1]
        low, p = tris[tris[:, :, 2].min(1) < 2], geom.clean(b["footprint"]) if "footprint" in b else None
        for x, y in {(round(x * 2) / 2, round(y * 2) / 2) for q in check.points(low) for x, y, _ in q}:
            if not p or not geom.inside(p, (x, y)) and geom.edge_dist(p, (x, y)) > .3:
                out.add((round(x), round(y)))
    with open(os.path.join(check.HERE, "porches.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(sorted(out), separators=(",", ":")) + "\n")
    print(len(out), "points")


main()
