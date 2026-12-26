"""How each filmed building looks, as settings for block.shell(). The evidence is in research/looks.json.

bay, ww, sill, wh: window spacing, width, sill height and window height      hood: slope, cheeks, flat, box or None
band: True for slab edges at each floor, "roof" for a deep band at the top as well      piers: (width, depth)
strips: a painted strip at every n-th joint      fins: spacing of vertical fins      gallery: how many open corridors
porch: small, slab, posts, portal or wide        ends: walls shorter than this stay blank
walls: {edge: function(t, w, i, doors)} for walls made by hand      no_porch: edges whose entrance is made by hand
pair: two windows in every bay      board: material of a name board over the door      jali: patterned blocks in the corridors
band_mat, hood_mat, wall: other materials      corners: painted upright edges
"""
BASE = dict(bay=3.4, ww=1.7, sill=.95, wh=1.45, hood="slope", band=True, porch="slab", ac=.14, ajar=.08, stairs=1,
            tanks=("lying",), vents=6, roof_ac=2, solar=0)


def spec(**k):
    return BASE | k


SPECS = {
    # Main avenue, from the gate to the north
    "bank-habib-metro": spec(bay=4.2, ww=2.4, hood=None, sill=.5, wh=2.1, porch="wide", band=False, ac=.1, vents=3, stairs=0),
    "building-24": spec(bay=3.4, ww=1.3, wh=1.1, sill=1.2, hood=None, band=True, porch="small", stairs=0, vents=2, roof_ac=1),
    "building-32": spec(bay=2.5, ww=.7, sill=1.5, wh=.7, hood=None, band=False, porch="small", stairs=0, tanks=("pair",), vents=5, roof_ac=0),
    "gymnasium": spec(bay=4.6, ww=2.6, sill=1.6, wh=1.2, hood="flat", band=False, piers=(.5, .4), porch="posts", stairs=0, vents=10, ac=.05),
    "central-store": spec(bay=4.6, ww=2.2, sill=1.3, wh=1.3, hood="flat", band=False, piers=(.35, .22), porch="slab", stairs=0, vents=20, ac=.08),
    "petroleum-labs": spec(bay=3.8, ww=2.0, hood="flat", gallery=1, porch="slab", vents=10, tanks=("lying", "box")),
    "automotive": spec(bay=3.4, ww=1.9, hood="flat", hood_out=.45, porch="slab", solar=5, vents=7, ac=.2),
    "environmental-1": spec(bay=3.4, ww=1.8, hood="cheeks", porch="posts", ac=.2, vents=5),
    "mechanical-block": spec(bay=4.2, ww=2.0, sill=1.1, wh=1.3, hood="flat", band=False, porch="posts", stairs=0, vents=16, solar=8,
                             tanks=("lying",) * 5, rooftop="roof-pink", ac=.1),
    # North and hostels
    "electronic-2": spec(bay=3.4, ww=1.5, sill=1.0, wh=1.5, hood=None, piers=(.3, .2), band=False, gallery=2, room=3.4, porch="slab", vents=5, ac=.08),
    "medical": spec(bay=4.0, ww=1.7, hood="flat", porch="wide", band=False, board="paint-blue", stairs=0, vents=5, ac=.3),
    "hostel-mbq": spec(bay=4.0, ww=1.0, wh=1.35, pair=True, hood="flat", hood_out=.4, band=True, band_mat="paint-accent", corners=True, porch="posts", stairs=2, vents=12,
                       tanks=("lying", "lying", "box"), roof_ac=0, ac=.03),
    # Plaza and teaching blocks named in the same request
    "it-department": spec(bay=3.4, ww=2.4, hood=None, sill=.9, wh=1.7, fins=1.15, band=True, porch="wide", ends=0, vents=8, ac=.1),
    "industrial": spec(bay=3.3, ww=1.7, hood="flat", gallery=2, porch="slab", tanks=("lying", "lying", "box"), stairs=2, vents=10, ac=.18),
    "urban": spec(bay=3.3, ww=1.6, hood="flat", gallery=2, porch="slab", ends=9, tanks=("lying", "lying"), stairs=2, vents=8, ac=.18),
    "civil-classrooms": spec(bay=3.6, ww=2.1, sill=.9, wh=1.6, hood="flat", band=False, gallery=1, porch="posts", grille=("bars",), stairs=0, vents=6),
}
HOSTEL = spec(bay=3.6, ww=1.25, wh=1.35, wall="brick-wall", hood="flat", hood_out=.45, hood_mat="paint-accent", band=True, piers=(.34, .16), porch="posts", gallery=2, jali=True,
              stairs=1, vents=5, tanks=("lying", "box"), roof_ac=0, ac=.03)
SPECS |= {f"boys-hostel-{k}": HOSTEL for k in range(1, 6)}
