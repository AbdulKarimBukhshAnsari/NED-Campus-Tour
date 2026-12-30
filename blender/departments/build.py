"""Builds every building except the hand-made landmarks and exports web/public/models/<id>.glb.

blender/run.sh blender/departments/build.py --only cis-labs,building-04
blender/run.sh blender/departments/build.py --all
How a building looks: specs.py (settings) and specials.py (own shape). Shared construction: block.py.
"""
import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import campus  # noqa: E402
import geom  # noqa: E402
from block import SEEN, Site, shell  # noqa: E402
from filmed import FILMED  # noqa: E402
from specials import SPECIAL  # noqa: E402
from specs import SPECS  # noqa: E402
from typical import typical  # noqa: E402
from vlogs import VLOGS, evidence  # noqa: E402
from wings import WINGS  # noqa: E402
from closer import CLOSER  # noqa: E402
from feedback import FEEDBACK  # noqa: E402
from labs import LABS  # noqa: E402

SPECIAL |= FILMED | VLOGS | WINGS | CLOSER | FEEDBACK | LABS
LOOKS = os.path.join(HERE, "looks.json")
SEEN_LIMIT, WING_LIMIT, OTHER_LIMIT = 12000, 7000, 4000


def budget(b):
    """Triangles. Small buildings get less, so that all models together stay under 20 MB."""
    size = abs(geom.area(b["footprint"]))
    if b["id"] in WINGS:
        return SEEN_LIMIT if size > 850 and b["id"] in SEEN else min(WING_LIMIT, 3000 + size * 12)
    if b["id"] in SEEN:
        return SEEN_LIMIT if b["id"] in SPECIAL else min(SEEN_LIMIT, 4500 + size * 5)
    if b["id"] in VLOGS:
        return OTHER_LIMIT
    return min(OTHER_LIMIT, 1300 + size * 4)


def build(layout, b):
    """Build one building, leaving out small parts and then widening its bays until it fits the budget."""
    for scale, lod in [(1, 0), (1, 1), (1, 2), *((1.12 ** k, 2) for k in range(1, 9))]:
        t = Site(layout, b, scale, lod)
        if b["id"] in SPECIAL:
            style = SPECIAL[b["id"]](t)
        elif b["id"] in SPECS:
            t.start(t.seen_colours())
            shell(t, SPECS[b["id"]])
            style = "filmed"
        else:
            style = typical(t, layout, set(SEEN) | set(SPECIAL) | set(campus.LANDMARKS))
        if t.b.tris <= budget(b):
            break
    return t, style


def write_looks(done, known):
    """Merge this run into looks.json, and drop buildings that left the layout. Their models are kept."""
    looks = {}
    if os.path.exists(LOOKS):
        with open(LOOKS, encoding="utf-8") as f:
            looks = json.load(f)
    for old in set(looks) - known:
        del looks[old]
        print(f"NOT NEEDED {old}.glb: no longer in the layout. The file stays; list it in blender/STATUS.md")
    looks.update(done)
    with open(LOOKS, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(looks[k])}" for k in sorted(looks)) + "\n}\n")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--all", action="store_true")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    layout = campus.load()
    ids = set(filter(None, a.only.split(",")))
    todo = [b for b in layout["buildings"] if b["id"] not in campus.LANDMARKS and (a.all or b["id"] in ids)]
    missing = ids - {b["id"] for b in todo}
    if missing or not todo:
        sys.exit(f"Nothing to build for: {', '.join(sorted(missing)) or 'no buildings chosen, use --only or --all'}")
    known = evidence(set(VLOGS) | set(WINGS) | set(CLOSER) | {"food-centre", "petroleum-2", "building-04", "humanities", "boys-hostel-1"})
    done, size, tris, start = {}, 0, 0, time.time()
    for b in todo:
        campus.reset()
        t, style = build(layout, b)
        n = campus.export(t.b.object())
        size, tris = size + n, tris + t.b.tris
        old, new = SEEN.get(b["id"]), known.get(b["id"])
        k = old or new
        if old and new:  # the newer notes decide, the older evidence stays listed
            k = dict(confidence=new["confidence"], evidence=[*new["evidence"], *(e for e in old["evidence"] if e not in new["evidence"])])
        done[b["id"]] = dict(look="seen", confidence=k["confidence"], evidence=k["evidence"], style=style) if k else dict(look="typical", style=style)
        done[b["id"]]["storeys"] = t.levels
        print(f"BUILT {b['id']} {style} tris={t.b.tris} lod={t.lod} x{t.scale:.2f} parts={len(t.b.mats)} kB={n // 1024}", flush=True)
    write_looks(done, {b["id"] for b in layout["buildings"]})
    print(f"TOTAL {len(todo)} buildings, {tris} triangles, {size / 1e6:.2f} MB, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
