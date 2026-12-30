#!/usr/bin/env python3
"""Build data/layout.json (see docs/DATA.md) from the raw map extract. Standard library only.

  python3 -I data/build_layout.py data/raw                       rebuild layout.json and docs/layout.svg
  python3 -I data/build_layout.py --extract OSM.json OVERTURE.geojson data/raw
                                                                make the small raw copy from full downloads

Raw data
  OpenStreetMap via Overpass "out geom"            (c) OpenStreetMap contributors, ODbL 1.0
  Overture Maps buildings, release 2026-12-16.0    ODbL 1.0, includes Google Open Buildings (CC BY 4.0)
Names come from data/building_names.json. Walkways between buildings are not in the open data: they are
routed here through open ground and get IDs starting with "approx-path". Entrances sit 0.6 m outside the wall.
"""
import datetime, heapq, json, math, os, sys

# How sure we are that the filmed building is this one. Buildings nobody has filmed keep a typical look: approximate.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'research', 'looks.json'), encoding='utf-8') as f:
    LOOK = {i: {'unsure': 'approximate'}.get(v['confidence'], v['confidence']) for i, v in json.load(f).items() if 'confidence' in v}

LAT0, LON0 = 24.9327211, 67.1134025
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574
CAMPUS = 288310364
HERE = os.path.dirname(os.path.abspath(__file__))
ATTRIBUTION = ("Map data (c) OpenStreetMap contributors, ODbL 1.0. Building footprints: Overture Maps Foundation, "
               "ODbL 1.0, including Google Open Buildings (CC BY 4.0). Building names matched using the campus map on "
               "neduet.edu.pk. Walkways and entrances are approximate.")
ROAD_WIDTH = {'residential': 6, 'service': 4, 'primary': 11}
HEIGHT = {'hostel': (3, 10.5), 'landmark': (2, 9), 'department': (2, 8), 'lecture': (1, 4.5), 'food': (1, 4.5),
          'mosque': (1, 6), 'service': (1, 4.5), 'other': (1, 4)}


# ---------- geometry ----------
def xy(lon, lat): return ((lon - LON0) * KX, (lat - LAT0) * KY)
def area(r): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) / 2
def edges(r): return list(zip(r, r[1:] + r[:1]))
def rnd(p, n=2): return (round(p[0], n), round(p[1], n))
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def centroid(r):
    a = area(r)
    return (sum((p[0] + q[0]) * (p[0] * q[1] - q[0] * p[1]) for p, q in edges(r)) / 6 / a,
            sum((p[1] + q[1]) * (p[0] * q[1] - q[0] * p[1]) for p, q in edges(r)) / 6 / a)


def inside(p, r):
    c = False
    for (a, b), (e, f) in edges(r):
        if (b > p[1]) != (f > p[1]) and p[0] < (e - a) * (p[1] - b) / (f - b) + a: c = not c
    return c


def pt_seg(p, a, b):
    """distance to the segment and position along it"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy), t


def seg_x(a, b, c, d):
    """parameter along ab where it crosses cd, or None"""
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    k = r[0] * s[1] - r[1] * s[0]
    if abs(k) < 1e-12: return None
    q = (c[0] - a[0], c[1] - a[1])
    t, u = (q[0] * s[1] - q[1] * s[0]) / k, (q[0] * r[1] - q[1] * r[0]) / k
    return t if 0 <= t <= 1 and 0 <= u <= 1 else None


def seg_poly(a, b, r):
    """clearance between a segment and a polygon, 0 if they touch"""
    if inside(a, r) or inside(b, r) or any(seg_x(a, b, c, d) is not None for c, d in edges(r)): return 0
    return min([pt_seg(p, a, b)[0] for p in r] + [min(pt_seg(q, c, d)[0] for c, d in edges(r)) for q in (a, b)])


def simplify(line, tol):
    if len(line) < 3: return line
    i, m = max(((i, pt_seg(p, line[0], line[-1])[0]) for i, p in enumerate(line[1:-1], 1)), key=lambda t: t[1])
    return [line[0], line[-1]] if m <= tol else simplify(line[:i + 1], tol)[:-1] + simplify(line[i:], tol)


def tidy(r, tol):
    """drop the closing point, simplify, counter-clockwise"""
    if r[0] == r[-1]: r = r[:-1]
    i = max(range(len(r)), key=lambda i: dist(r[i], r[0]))
    s = simplify(r[:i + 1], tol)[:-1] + simplify(r[i:] + r[:1], tol)[:-1]
    s = s if len(s) >= 3 and len({rnd(p) for p in s}) == len(s) else r
    return s if area(s) > 0 else s[::-1]


def hull(pts):
    pts = sorted(set(pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def min_rect(pts):
    best = None
    for a, b in edges(hull(pts)):
        L = dist(a, b); u = ((b[0]-a[0])/L, (b[1]-a[1])/L)
        s = [p[0]*u[0] + p[1]*u[1] for p in pts]; t = [-p[0]*u[1] + p[1]*u[0] for p in pts]
        A = (max(s)-min(s)) * (max(t)-min(t))
        if best is None or A < best[0]:
            best = (A, [(i*u[0]-j*u[1], i*u[1]+j*u[0]) for i, j in
                        ((min(s), min(t)), (max(s), min(t)), (max(s), max(t)), (min(s), max(t)))])
    return best[1]


def clip(r, a, b, gap=0.0):
    """part of polygon r lying at least gap to the right of the line a->b"""
    L = dist(a, b); n = ((b[1]-a[1])/L, -(b[0]-a[0])/L)
    f = lambda p: (p[0]-a[0])*n[0] + (p[1]-a[1])*n[1] - gap
    out = []
    for p, q in edges(r):
        if f(p) >= 0: out.append(p)
        if (f(p) >= 0) != (f(q) >= 0): out.append(lerp(p, q, f(p) / (f(p) - f(q))))
    return out


def polys_touch(r, s):
    return any(inside(p, s) for p in r) or any(inside(p, r) for p in s) or \
        any(seg_x(a, b, c, d) is not None for a, b in edges(r) for c, d in edges(s))


def separate(r, big):
    """trim r so that it no longer overlaps big: one or two straight cuts along edges of big, keeping the most area"""
    def cuts(q):
        c = [clip(q, a, b, .15) for a, b in edges(big) + edges(hull(big))]
        return [c for c in c if len(c) > 2 and abs(area(c)) > 5]
    one = cuts(r)
    best = max((q for q in one if not polys_touch(q, big)), key=lambda q: abs(area(q)), default=[])
    if not best or abs(area(best)) < .85 * abs(area(r)):
        two = [q for c in one for q in cuts(c) if not polys_touch(q, big)]
        best = max(two + [best], key=lambda q: abs(area(q)) if q else 0)
    return best


# ---------- raw data ----------
def ring_of(g): return g['coordinates'][0] if g['type'] == 'Polygon' else max((p[0] for p in g['coordinates']), key=len)


def extract(osm_path, ov_path, out):
    osm = json.load(open(osm_path, encoding='utf-8'))
    campus = next(e for e in osm['elements'] if e['type'] == 'way' and e['id'] == CAMPUS)
    ring = [xy(p['lon'], p['lat']) for p in campus['geometry']][:-1]
    near = lambda p, m: inside(p, ring) or min(pt_seg(p, a, b)[0] for a, b in edges(ring)) < m
    keep = {'highway', 'building', 'building:levels', 'name', 'name:en', 'oneway', 'leisure', 'sport', 'surface', 'landuse',
            'amenity', 'entrance', 'bridge', 'addr:housename', 'type'}
    els = []
    for e in osm['elements']:
        t = {k: v for k, v in e.get('tags', {}).items() if k in keep}
        g = e.get('geometry') or ([{'lat': e['lat'], 'lon': e['lon']}] if 'lat' in e else
                                  [p for m in e.get('members', []) for p in m.get('geometry', [])])
        if t.get('amenity') in ('table', 'chair', 'toilets') or not g: continue
        if e['type'] == 'node' and not near(xy(g[0]['lon'], g[0]['lat']), 5): continue
        if e['type'] != 'node' and not any(near(xy(p['lon'], p['lat']), 60) for p in g): continue
        if e['type'] == 'way' and e['id'] != CAMPUS and t.get('amenity') == 'university' and 'NED' not in t.get('name', ''): continue
        r = {'type': e['type'], 'id': e['id'], 'tags': t}
        for k in ('lat', 'lon', 'geometry', 'members'):
            if k in e: r[k] = e[k]
        els.append(r)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'osm_campus.json'), 'w', encoding='utf-8') as f:
        json.dump({'license': 'ODbL 1.0, (c) OpenStreetMap contributors', 'osm3s': osm.get('osm3s'), 'elements': els},
                  f, ensure_ascii=False, separators=(',', ':'))
    feats = []
    for f in json.load(open(ov_path, encoding='utf-8'))['features']:
        r = ring_of(f['geometry'])
        if not near(centroid([xy(*q[:2]) for q in r[:-1]]), 25): continue
        s = f['properties']['sources'][0]
        feats.append({'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [r]},
                      'properties': {k: s.get(k) for k in ('dataset', 'record_id', 'confidence', 'license')}})
    with open(os.path.join(out, 'overture_buildings_campus.geojson'), 'w', encoding='utf-8') as f:
        json.dump({'type': 'FeatureCollection', 'license': 'Overture Maps release 2026-12-16.0, ODbL 1.0; Google Open Buildings CC BY 4.0',
                   'features': feats}, f, ensure_ascii=False, separators=(',', ':'))


# ---------- buildings ----------
# Missing from the footprint data. Outlines were measured in aerial video against neighbours with real footprints, to
# about 3 m: see research/vlogs/plaza.md. (id, name, kind, outline, levels, height)
MEASURED = [
    ('auditorium', 'Main Auditorium', 'landmark', [(-93.5, -92.4), (-79.9, -89.1), (-76.5, -86.9), (-68.0, -75.9), (-71.2, -70.9), (-86.7, -56.6), (-103.5, -67.5), (-96.7, -87.5)], 2, 11.5),
    ('electrical', 'Department of Electrical Engineering', 'department', [(-107.6, -97.4), (-97.7, -91.1), (-112.5, -66.2), (-123.7, -68.2)], 2, 8),
    ('classrooms-a2', 'Classroom row A, rear (name not confirmed)', 'lecture', [(-114.7, -67.6), (-105.1, -63.3), (-120.8, -35.9), (-130.9, -42.6)], 2, 8),
    ('mechanical', 'Department of Mechanical Engineering', 'department', [(-124.5, -107.7), (-114.8, -101), (-129.5, -76.7), (-140.5, -83.1)], 1, 5),
    ('classrooms-b2', 'Classroom row B, rear (name not confirmed)', 'lecture', [(-132.7, -76.8), (-122.3, -71), (-139.1, -46.8), (-148.1, -52.4)], 1, 5),
    ('classrooms-c1', 'Classroom row C, front (name not confirmed)', 'lecture', [(-141.4, -118.4), (-131, -111.9), (-145.3, -88.3), (-157.2, -91)], 1, 5),
    ('classrooms-c2', 'Classroom row C, rear (name not confirmed)', 'lecture', [(-147.3, -89), (-138.1, -83.2), (-152.3, -59.8), (-162, -66.1)], 1, 5),
    ('lecture-hall-1', 'Eight-sided hall 1 (name not confirmed)', 'lecture', [(-167.5, -84.9), (-157.6, -86.7), (-153.5, -82.7), (-156.8, -74.8), (-166.3, -73.4), (-170.4, -79.4)], 1, 6),
    ('lecture-hall-2', 'Eight-sided hall 2 (name not confirmed)', 'lecture', [(-182.3, -61), (-168.1, -56.1), (-174.7, -45.7), (-185.9, -50.2)], 1, 6),
    ('atm-habib-metro', 'Habib Metro ATM', 'service', [(-261.5, 34), (-258.5, 34), (-258.5, 38), (-261.5, 38)], 1, 3),
    ('electronic-west', 'Department of Electronic Engineering, west link', 'department', [(-38.8, 152.5), (-23.3, 126.3), (-15.6, 131.1), (-31.0, 157.4)], 3, 11.4),
    ('electronic-spine', 'Department of Electronic Engineering, middle link', 'department', [(-19.5, 171.3), (-11.7, 173.4), (10.0, 132.8), (9.3, 124.6)], 2, 7),
    ('electronic-north', 'Department of Electronic Engineering, north range', 'department', [(-13.1, 174.2), (14.4, 191.5), (20.0, 182.5), (-7.7, 164.7)], 2, 8),
    ('textile-west', 'Department of Textile Engineering, west link', 'department', [(14.4, 112.1), (20.7, 115.7), (29.4, 101.7), (24.8, 95.7)], 3, 11.4),
    ('textile-east', 'Department of Textile Engineering, east wing', 'department', [(35.8, 127.4), (41.3, 131.3), (66.6, 87.0), (60.7, 81.6)], 3, 11.4),
    ('automotive-south', 'Department of Automotive and Marine Engineering, south wing', 'department', [(17.0, 60.0), (28.5, 67.5), (44.0, 37.5), (34.0, 30.5)], 2, 8),
    ('central-store-ruin', 'Roofless frame beside the Central Store', 'other', [(62, 7), (88, 27), (85, 36), (59, 20)], 1, 4),
    ('library-kiosk', 'Library car park kiosk', 'service', [(-248.5, 99.5), (-243.5, 99.5), (-243.5, 104.5), (-248.5, 104.5)], 1, 3.5),
]
# The ones not measured for plaza.md: west.md, avenue.md and departments.md, placed by eye against their neighbours.
MEASURED_FROM = {
    "atm-habib-metro": [
        "https://www.youtube.com/watch?v=tzpDhLtVKkI&t=386s",
        "https://www.youtube.com/watch?v=-PHchS8sGPg&t=393s"
    ],
    "library-kiosk": [
        "https://www.youtube.com/watch?v=tzpDhLtVKkI&t=370s",
        "https://www.youtube.com/watch?v=0m3t1RFEv78&t=314s"
    ],
    "central-store-ruin": [
        "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=5s",
        "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=14s"
    ],
    "electronic-west": ["https://www.youtube.com/watch?v=6c4yF5992KE&t=263s", "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=29s"],
    "electronic-spine": ["https://www.youtube.com/watch?v=6c4yF5992KE&t=263s", "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=38s"],
    "electronic-north": ["https://www.youtube.com/watch?v=6c4yF5992KE&t=263s", "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=38s"],
    "textile-west": ["https://www.youtube.com/watch?v=iaAcPn-oGZE&t=558s", "https://www.youtube.com/watch?v=iaAcPn-oGZE&t=550s"],
    "textile-east": ["https://www.youtube.com/watch?v=6c4yF5992KE&t=263s", "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=23s"],
    "automotive-south": ["https://www.youtube.com/watch?v=6c4yF5992KE&t=263s", "https://www.youtube.com/watch?v=eAmoM-ba8C4&t=29s"]}
# Footprints that the same videos show to have another shape: eight-sided halls about 14 m across, and labs drawn too long.
EIGHT_SIDED = {'cis-lecture-hall': 7.5, 'electrical-lecture-hall': 7}
ROUND = {'building-09': ((-66, -253), 9.5)}      # drum of the unfinished block
RESHAPED = {'environmental-2': [(-88.6, 187.6), (-72.5, 161.0), (-64.8, 165.7), (-75.8, 183.8), (-64.8, 190.6), (-43.8, 156.6), (-36.1, 161.3), (-62.2, 203.9)], 'telecom-labs': [(-89.7, 23.5), (-72.5, 35.3), (-84.9, 53.8), (-102.2, 43.2)], 'building-21': [(-258, -92), (-249, -105), (-242, -119), (-232, -131), (-220, -131), (-213, -124), (-225, -117), (-228, -112), (-229, -106), (-239, -97), (-250, -86)], 'humanities': [(-233, -93), (-230, -100), (-223, -109), (-214, -112), (-205, -108), (-212, -92), (-218, -86), (-227, -86)]}
# In the footprint data, but not buildings: the plaza fountain, two covered walks, a clipped hedge and the cricket nets (20).
# 17 is the open car shade beside CIS, 19 is part of the Electronic north range, and 35 and 49 are bare ground in every aerial.
# 27 and 28 are parts of the long block that is now building-21.
NOT_BUILDINGS = {'building-17', 'building-19', 'building-35', 'building-49', 'building-20', 'building-27', 'building-28', 'building-22', 'building-31', 'building-36', 'building-41'}
EXTRA_AREAS = [('dms-garden', 'grass', [(80, 2), (70, -5), (64, -13), (63, -21), (66, -28), (71, -36), (82, -30), (90, -13)]), ('admin-lawn', 'grass', [(-275, 21), (-267, -6), (-253, -26), (-243, -19), (-262, 22)]), ('stem-lawn', 'grass', [(-235, -13), (-225, -29), (-212, -18), (-223, 0)]), ('west-car-park', 'parking', [(-376, 67), (-353, 30), (-320, 51), (-308, 93), (-320, 112)])]
# Main doors seen in videos: (point near the door, where it is seen).
VIDEO_DOORS = {'sports-cafeteria': ((83, -31), 'https://www.youtube.com/watch?v=eAmoM-ba8C4&t=5s'), 'library': ((-242, 52), 'https://www.youtube.com/watch?v=tzpDhLtVKkI&t=388s'), 'auditorium': ((-78.2, -88), 'https://www.youtube.com/watch?v=6c4yF5992KE&t=73s'),
               'chemical': ((-249.2, 276.5), 'https://www.youtube.com/watch?v=tEjBowjRrPo&t=18s'), 'building-02': ((-304.3, 258.7), 'https://www.youtube.com/watch?v=_EkB0lgH8Lg&t=14s'),
               'petroleum-3': ((66.8, 74.6), 'https://www.youtube.com/watch?v=GtykR6xqPTk&t=22s'),
               'textile': ((25.4, 94.7), 'https://www.youtube.com/watch?v=iaAcPn-oGZE&t=552s'),
               'food-centre': ((-131, -246), 'https://www.youtube.com/watch?v=tzpDhLtVKkI&t=504s')}
# The yard road is mapped through the Automotive south wing, but the aerials show no gap there, so it ends on both sides of it.
STOPS_AT = {1342260051: 'automotive-south'}
# Mapped as a road, but filmed as wide low steps under a covered walk: the signed Mechanical entrance on the west avenue (tzpDhLtVKkI, 460 s).
FOOT_ONLY = {996232818: 3}
# Ways walked in a video that are not mapped: past the Civil walk, between a hedge and a mesh fence, into the car park (tzpDhLtVKkI, 574 to 594 s).
EXTRA_PATHS = [[(-10, -112), (30, -88)]]
# The north-west gate stands along the wall, so walkways must leave the road further in to miss its posts.
GATE_POSTS = [(-343.1, 287.6)]
# Heights that do not follow from the number of storeys.
SEEN_HEIGHT = {'textile-labs-1': 8, 'textile-labs-2': 8, 'building-53': 37, 'gymnasium': 7.5}
# Road widths in metres, scaled from the HPCC footprint in aerial video: the avenue north-west of the roundabout and the road behind HPCC.
SEEN_WIDTH = {182032258: 11, 996232821: 7}
PLAZA = [(-91, -97), (-55, -73), (-22, -119), (-60, -141)]
GRID = (0.532, -0.847)      # direction of the building rows, along the main circular road


def make_buildings(raw, names, osm_levels):
    feats = {f['properties']['record_id']: f for f in raw['features']}
    out = []
    for n in names['buildings']:
        rings = [[xy(*q[:2]) for q in ring_of(feats[r]['geometry'])] for r in n['records']]
        fp = min_rect([p for r in rings for p in r]) if n['merge'] else tidy(rings[0], 1.0 if len(rings[0]) > 40 else 0.5)
        osm = [r for r in n['records'] if r[:1] in 'wr' and r[1:2].isdigit()]
        src = [('osm:%s/%s' % ({'w': 'way', 'r': 'relation'}[r[0]], r[1:].split('@')[0])) if r in osm
               else 'google-open-buildings:' + r for r in n['records']]
        lv, h = HEIGHT[n['kind']]
        note = n['note']
        known = n['levels'] or next((osm_levels[i] for i in (int(r[1:].split('@')[0]) for r in osm) if i in osm_levels), None)
        if known:
            lv, h = known, max(known * 3.8, HEIGHT[n['kind']][1] if HEIGHT[n['kind']][0] == known else 0)
            note += (' Floor count is from %s.' % (n.get('levelsFrom', 'the student handbook') if n['levels'] else 'OpenStreetMap')) + ' Height is assumed.'
        else: note += ' Floors and height are assumed.'
        if n['merge']: fp = fp if area(fp) > 0 else fp[::-1]
        out.append({'id': n['id'], 'name': n['name'], 'kind': n['kind'], 'footprint': fp, 'levels': lv, 'height': SEEN_HEIGHT.get(n['id'], round(h, 1)),
                    'entrances': [], 'confidence': {'position': n['position'], 'look': LOOK.get(n['id'], 'approximate')},
                    'sources': src + n['sources'], 'note': note + ' Entrance is assumed.'})
    out = [b for b in out if b['id'] not in NOT_BUILDINGS]
    for b in out:
        if b['id'] in EIGHT_SIDED:
            x, y = (sum(p[k] for p in b['footprint']) / len(b['footprint']) for k in (0, 1))
            r, t0 = EIGHT_SIDED[b['id']] / math.cos(math.pi / 8), math.atan2(GRID[1], GRID[0]) + math.pi / 8
            b['footprint'] = [(x + r * math.cos(t0 + k * math.pi / 4), y + r * math.sin(t0 + k * math.pi / 4)) for k in range(8)]
        elif b['id'] in ROUND:
            (x, y), r = ROUND[b['id']]
            b['footprint'] = [(x + r * math.cos(k * math.pi / 8), y + r * math.sin(k * math.pi / 8)) for k in range(16)]
        elif b['id'] in RESHAPED: b['footprint'] = list(RESHAPED[b['id']])
        else: continue
        if area(b['footprint']) < 0: b['footprint'].reverse()
        b['note'] += ' The outline was corrected from aerial video.'
    for i, name, kind, fp, lv, h in MEASURED:
        out.append({'id': i, 'name': name, 'kind': kind, 'footprint': list(fp) if area(fp) > 0 else list(fp)[::-1], 'levels': lv, 'height': h,
                    'entrances': [], 'confidence': {'position': 'likely', 'look': LOOK.get(i, 'approximate')},
                    'sources': MEASURED_FROM.get(i) or ['https://www.neduet.edu.pk/campus-map', 'https://www.youtube.com/watch?v=6c4yF5992KE&t=260s',
                                                        'https://www.youtube.com/watch?v=V6_uXQGVT2Q&t=262s'],
                    'note': ('Placed from video against its neighbours; size and height are estimates.' if i in MEASURED_FROM else
                             'Outline measured in aerial video to about 3 m. Height is an estimate.')
                            + (' Which department uses it is not confirmed.' if kind in ('department', 'lecture') and i not in MEASURED_FROM else '') + ' Entrance is assumed.'})
    # neighbours that overlap slightly: trim the less certain one
    rank = {'confirmed': 0, 'likely': 1, 'approximate': 2}
    out.sort(key=lambda b: (rank[b['confidence']['position']], b['id'].startswith('building-'), -area(b['footprint'])))
    done = []
    for b in out:
        A = area(b['footprint'])
        for o in done:
            if polys_touch(b['footprint'], o['footprint']): b['footprint'] = separate(b['footprint'], o['footprint'])
        b['footprint'] = tidy(b['footprint'], .05) if len(b['footprint']) > 2 else b['footprint']
        lost = 1 - abs(area(b['footprint'])) / A if len(b['footprint']) > 2 else 1
        if lost > .02: print('trimmed %s by %d%% to clear a neighbour' % (b['id'], lost * 100))
        if lost > .5: print('  dropped', b['id']); continue
        done.append(b)
    return done


# ---------- roads and graph ----------
class Graph:
    def __init__(self): self.pts, self.ids, self.edges = [], {}, set()

    def node(self, p):
        k = rnd(p)
        if k not in self.ids: self.ids[k] = len(self.pts); self.pts.append(k)
        return self.ids[k]

    def edge(self, a, b):
        if a != b: self.edges.add((min(a, b), max(a, b)))

    def line(self, pts):
        n = [self.node(p) for p in pts]
        for a, b in zip(n, n[1:]): self.edge(a, b)

    def attach(self, p):
        """node on the network nearest to p, splitting an edge when needed"""
        d, t, e = min((*pt_seg(p, self.pts[a], self.pts[b]), (a, b)) for a, b in self.edges)
        a, b = e
        q = lerp(self.pts[a], self.pts[b], t)
        for i in e:
            if dist(q, self.pts[i]) < 1: return i
        n = self.node(q)
        self.edges.discard(e); self.edge(a, n); self.edge(n, b)
        return n

    def adj(self):
        A = {i: [] for i in range(len(self.pts))}
        for a, b in self.edges:
            d = dist(self.pts[a], self.pts[b]); A[a].append((b, d)); A[b].append((a, d))
        return A

    def dists(self, s):
        A, D, q = self.adj(), {s: 0}, [(0, s)]
        while q:
            d, a = heapq.heappop(q)
            if d > D[a]: continue
            for b, w in A[a]:
                if d + w < D.get(b, 1e9): D[b] = d + w; heapq.heappush(q, (d + w, b))
        return D


def tidy_line(line):
    """the same line without points that lie on a straight part"""
    out = [line[0]]
    for a, b in zip(line[1:], line[2:]):
        if dist(out[-1], a) > .01 and pt_seg(a, out[-1], b)[0] > .02: out.append(a)
    return out + [line[-1]]


def clip_line(line, ring):
    """pieces of a line inside the campus boundary, with the crossing points"""
    out, cur = [], []
    for a, b in zip(line, line[1:]):
        ts = sorted({0, 1} | {t for c, d in edges(ring) for t in [seg_x(a, b, c, d)] if t is not None})
        for s, t in zip(ts, ts[1:]):
            if inside(lerp(a, b, (s + t) / 2), ring):
                if not cur: cur = [lerp(a, b, s)]
                cur.append(lerp(a, b, t))
            elif cur: out.append(cur); cur = []
    return out + ([cur] if cur else [])


CELL, CLEAR = 1.5, 0.9


class Ground:
    """open ground on a grid, used to route walkways around buildings"""
    def __init__(self, ring, blds):
        self.blds = [b['footprint'] for b in blds]
        self.box = [(min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)) for r in self.blds]
        self.x0, self.y0 = min(p[0] for p in ring), min(p[1] for p in ring)
        self.free = {}
        self.ring = ring

    def ok(self, c):
        if c not in self.free:
            p = self.at(c)
            self.free[c] = inside(p, self.ring) and self.clear(p, p, CLEAR + .3) and all(dist(p, g) > 8 for g in GATE_POSTS)
        return self.free[c]

    def at(self, c): return (self.x0 + c[0] * CELL, self.y0 + c[1] * CELL)
    def cell(self, p): return (round((p[0] - self.x0) / CELL), round((p[1] - self.y0) / CELL))

    def clear(self, a, b, gap):
        x0, x1, y0, y1 = min(a[0], b[0]) - gap, max(a[0], b[0]) + gap, min(a[1], b[1]) - gap, max(a[1], b[1]) + gap
        return all(x1 < q[0] or x0 > q[2] or y1 < q[1] or y0 > q[3] or seg_poly(a, b, r) >= gap
                   for r, q in zip(self.blds, self.box))

    def search(self, starts, goals=None, limit=1e9):
        D, prev = {c: 0 for c in starts}, {}
        q = [(0, c) for c in starts]; heapq.heapify(q)
        while q:
            d, c = heapq.heappop(q)
            if d > D[c]: continue
            if goals and c in goals: return D, prev, c
            if d > limit: break
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dy)
                    if n == c or not self.ok(n): continue
                    e = d + math.hypot(dx, dy) * CELL
                    if e < D.get(n, 1e9) - 1e-9: D[n] = e; prev[n] = c; heapq.heappush(q, (e, n))
        return D, prev, None

    def straighten(self, pts):
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            j = min(len(pts) - 1, i + 60)
            while j > i + 1 and not self.clear(pts[i], pts[j], CLEAR): j -= 1
            out.append(pts[j]); i = j
        return out


def net_cells(G, gr):
    out = set()
    for a, b in G.edges:
        a, b = G.pts[a], G.pts[b]
        n = max(1, int(dist(a, b) / CELL * 1.5))
        for i in range(n + 1): out.add(gr.cell(lerp(a, b, i / n)))
    return {c for c in out if gr.ok(c)}


def build(rawdir):
    osm = json.load(open(os.path.join(rawdir, 'osm_campus.json'), encoding='utf-8'))['elements']
    raw = json.load(open(os.path.join(rawdir, 'overture_buildings_campus.geojson'), encoding='utf-8'))
    names = json.load(open(os.path.join(HERE, 'building_names.json'), encoding='utf-8'))
    way = {e['id']: e for e in osm if e['type'] == 'way'}
    line = lambda e: [xy(p['lon'], p['lat']) for p in e['geometry']]
    ring = tidy(line(way[CAMPUS]), 0.5)
    blds = make_buildings(raw, names, {e['id']: int(e['tags']['building:levels']) for e in osm if e['tags'].get('building:levels', '').isdigit()})

    # roads from OpenStreetMap
    roads, G, gates = [], Graph(), []
    for i in sorted(way):
        t = way[i]['tags']
        kind = t.get('highway')
        if kind not in ROAD_WIDTH: continue
        pub = kind == 'primary'
        if pub:       # University Road, for context only; not part of the walking graph
            if 'University' not in t.get('name:en', ''): continue
            pts, runs = line(way[i]), [[]]
            for a, b in zip(pts, pts[1:]):
                if min(pt_seg(lerp(a, b, k / 8), c, d)[0] for k in range(9) for c, d in edges(ring)) < 45:
                    runs[-1] = runs[-1] or [a]; runs[-1].append(b)
                elif runs[-1]: runs.append([])
            pieces = [r for r in runs if r]
        else: pieces = clip_line(line(way[i]), ring)
        if i in STOPS_AT:
            wall, cut = next(b['footprint'] for b in blds if b['id'] == STOPS_AT[i]), []
            for pts in pieces:
                run = []
                for a, b in zip(pts, pts[1:]):
                    n = max(1, math.ceil(dist(a, b) / .5))
                    for k in range(n + 1):
                        q = lerp(a, b, k / n)
                        if seg_poly(q, q, wall) > 3: run.append(q)
                        elif run: cut.append(run); run = []
                cut.append(run)
            pieces = [tidy_line(c) for c in cut if len(c) > 1]
        for n, pts in enumerate(pieces):
            if sum(dist(a, b) for a, b in zip(pts, pts[1:])) < 3: continue
            pts = [rnd(p) for p in pts]
            gap = min(seg_poly(a, b, o['footprint']) for a, b in zip(pts, pts[1:]) for o in blds)
            wide = SEEN_WIDTH.get(i, ROAD_WIDTH[kind])
            w = min(wide, math.floor(max(0, gap - .2) * 20) / 10)
            if w < wide:
                near = min(blds, key=lambda o: min(seg_poly(a, b, o['footprint']) for a, b in zip(pts, pts[1:])))
                print('road', i, kind, 'narrowed to', w, 'by', near['id'], round(gap, 1))
            roads.append({'id': 'osm-%d%s' % (i, '' if len(pieces) == 1 else '-%d' % (n + 1)),
                          'kind': 'path' if i in FOOT_ONLY else 'road', 'width': min(w, FOOT_ONLY.get(i, w)), 'points': pts})
            if not pub: G.line(pts)
    # join road ends that stop on another road, then keep the main network
    for i in range(len(G.pts)):
        for e in list(G.edges):
            if i in e: continue
            d, t = pt_seg(G.pts[i], G.pts[e[0]], G.pts[e[1]])
            if d < .3: G.edges.discard(e); G.edge(e[0], i); G.edge(i, e[1])

    gr = Ground(ring, blds)
    paths = []

    def join(cells, end):
        """walkway from the network to end, along grid cells"""
        s = G.attach(gr.at(cells[0]))
        pts = gr.straighten([G.pts[s]] + [gr.at(c) for c in cells] + [end])
        pts = [rnd(p) for p in pts]
        pts = [p for k, p in enumerate(pts) if k == 0 or p != pts[k - 1]]
        G.line(pts); paths.append(pts)

    def trace(prev, c):
        out = [c]
        while c in prev: c = prev[c]; out.append(c)
        return out[::-1]

    # connect road pieces that OpenStreetMap leaves separate
    while True:
        D = G.dists(G.node(next(r for r in roads if r['id'] == 'osm-182032320')['points'][0]))
        lost = [i for e in G.edges for i in e if i not in D]
        if not lost: break
        start = {gr.cell(lerp(G.pts[a], G.pts[b], k / 20)) for a, b in G.edges if a in D for k in range(21)}
        _, prev, hit = gr.search({c for c in start if gr.ok(c)}, {gr.cell(G.pts[i]) for i in lost})
        assert hit, 'cannot connect a road piece'
        join(trace(prev, hit), G.pts[min(lost, key=lambda i: dist(G.pts[i], gr.at(hit)))])

    # gates: where campus roads meet the boundary
    for gid, name, conf, spots in (
            ('gate-main', 'Main entrance, University Road', 'likely', ((220, -301), (233, -300))),
            ('gate-south', 'South entrance, University Road', 'likely', ((0, -397),)),
            ('gate-ku', 'North-west gate, Abul Hasan Isphahani Road', 'likely', ((-337, 289),))):  # add_lane moves it to the road
        ends = [i for i in range(len(G.pts)) if min(pt_seg(G.pts[i], a, b)[0] for a, b in edges(ring)) < .5]
        i = min(ends, key=lambda i: dist(G.pts[i], spots[0]))
        gates.append({'id': gid, 'name': name, 'x': G.pts[i][0], 'y': G.pts[i][1], 'node': i, 'confidence': conf})

    # entrances: the wall that is easiest to reach, or a mapped entrance
    doors = {}
    for e in osm:
        if e['type'] == 'node' and 'entrance' in e['tags']:
            p = xy(e['lon'], e['lat'])
            d, b = min((min(pt_seg(p, c, q)[0] for c, q in edges(o['footprint'])), o['id']) for o in blds)
            if d < 3: doors.setdefault(b, []).append((p, e['id']))
    D, _, _ = gr.search(net_cells(G, gr))
    todo = []
    for b in blds:
        r, opts = b['footprint'], []
        L = max(dist(a, c) for a, c in edges(r))
        for a, c in edges(r):
            l = dist(a, c)
            if l < 2: continue
            n = ((c[1] - a[1]) / l, -(c[0] - a[0]) / l)      # outward, footprint is counter-clockwise
            m = lerp(a, c, .5)
            cost = 1e6
            at = VIDEO_DOORS[b['id']][0] if b['id'] in VIDEO_DOORS else doors[b['id']][0][0] if b['id'] in doors else None
            if at:
                m = lerp(a, c, pt_seg(at, a, c)[1]); cost = pt_seg(at, a, c)[0] * 100
            door, out = (m[0] + .6 * n[0], m[1] + .6 * n[1]), (m[0] + 2.2 * n[0], m[1] + 2.2 * n[1])
            others = [o['footprint'] for o in blds if o is not b]
            if not gr.clear(door, door, .5) or any(seg_poly(door, out, o) < .5 for o in others): continue
            cells = [(gr.cell(out)[0] + i, gr.cell(out)[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            cells = [c for c in cells if c in D and gr.clear(door, gr.at(c), .45)]
            if not cells: continue
            k = min(cells, key=lambda c: D[c])
            opts.append(((cost if cost < 1e6 else 0) + D[k] + 25 * (1 - l / L), door, k))
        assert opts, 'no reachable wall for ' + b['id']
        todo.append((min(opts), b))
    todo.sort(key=lambda t: (t[0][0], t[1]['id']))
    for (_, door, k), b in todo:
        _, prev, hit = gr.search(net_cells(G, gr), {k})
        assert hit, 'cannot reach ' + b['id']
        door = rnd(door)
        join(trace(prev, hit), door)
        b['entrances'] = [{'id': b['id'] + '-main', 'x': door[0], 'y': door[1], 'node': G.node(door)}]
        if b['id'] in VIDEO_DOORS: b['sources'].append(VIDEO_DOORS[b['id']][1])
        elif b['id'] in doors:
            b['sources'].append('osm:node/%d' % doors[b['id']][0][1])
            b['note'] = b['note'].replace(' Entrance is assumed.', ' Entrance position is from OpenStreetMap.')

    # short cuts between neighbouring entrances, so routes do not make long detours
    E = sorted((dist(a['footprint'][0], a['footprint'][0]), a['id']) for a in blds)
    at = {b['id']: b['entrances'][0]['node'] for b in blds}
    pairs = sorted((dist(G.pts[at[a]], G.pts[at[b]]), a, b) for _, a in E for _, b in E if a < b)
    for d, a, b in pairs:
        if d > 70: break
        if G.dists(at[a]).get(at[b], 1e9) < 2.2 * d + 25: continue
        ca, cb = gr.cell(G.pts[at[a]]), gr.cell(G.pts[at[b]])
        near = lambda c, p: {(c[0] + i, c[1] + j) for i in range(-2, 3) for j in range(-2, 3)
                             if gr.ok((c[0] + i, c[1] + j)) and gr.clear(p, gr.at((c[0] + i, c[1] + j)), .45)}
        A, B = near(ca, G.pts[at[a]]), near(cb, G.pts[at[b]])
        _, prev, hit = gr.search(A, B, 1.7 * d + 15)
        if hit is None: continue
        pts = gr.straighten([G.pts[at[a]]] + [gr.at(c) for c in trace(prev, hit)] + [G.pts[at[b]]])
        pts = [rnd(p) for p in pts]
        G.line(pts); paths.append(pts)

    for a, b in EXTRA_PATHS:
        ends = [G.pts[G.attach(p)] for p in (a, b)]
        cells = [{c for c in ((gr.cell(p)[0] + i, gr.cell(p)[1] + j) for i in range(-3, 4) for j in range(-3, 4))
                  if gr.ok(c) and gr.clear(p, gr.at(c), .45)} for p in ends]
        _, prev, hit = gr.search(*cells, 1.4 * dist(*ends) + 10)
        assert hit, 'no way for a filmed path'
        pts = [rnd(p) for p in gr.straighten([ends[0]] + [gr.at(c) for c in trace(prev, hit)] + [ends[1]])]
        print('filmed path', pts)
        G.line(pts); paths.append(pts)

    # give every crossing a node
    changed = True
    while changed:
        changed = False
        es = sorted(G.edges)
        for x, (a, b) in enumerate(es):
            for c, d in es[x + 1:]:
                if len({a, b, c, d}) < 4: continue
                A, B, C, Q = (G.pts[i] for i in (a, b, c, d))
                if max(A[0], B[0]) < min(C[0], Q[0]) or max(C[0], Q[0]) < min(A[0], B[0]) or \
                   max(A[1], B[1]) < min(C[1], Q[1]) or max(C[1], Q[1]) < min(A[1], B[1]): continue
                t = seg_x(A, B, C, Q)
                if t is None: continue
                n = min((a, b, c, d), key=lambda i: dist(G.pts[i], lerp(A, B, t)))
                if dist(G.pts[n], lerp(A, B, t)) > .05: n = G.node(lerp(A, B, t))
                for e in ((a, b), (c, d)):
                    if n in e: continue
                    G.edges.discard(e); G.edge(e[0], n); G.edge(n, e[1]); changed = True
                if changed: break
            if changed: break

    for n, pts in enumerate(paths, 1):
        gap = min(seg_poly(a, b, o['footprint']) for a, b in zip(pts, pts[1:]) for o in blds)
        roads.append({'id': 'approx-path-%03d' % n, 'kind': 'path', 'width': min(2.0, max(.8, math.floor(gap * 20 - 1) / 10)), 'points': pts})

    # areas
    areas, used = [{'id': 'auditorium-plaza', 'kind': 'plaza', 'polygon': PLAZA if area(PLAZA) > 0 else PLAZA[::-1]}], set()
    areas += [{'id': i, 'kind': k, 'polygon': p if area(p) > 0 else p[::-1]} for i, k, p in EXTRA_AREAS]
    named = {182031656: 'football-ground', 363334341: 'cricket-ground', 182032120: 'sports-court', 383739782: 'ned-ground',
             996232815: 'parking-civil-labs', 996232820: 'parking-library'}
    for i in sorted(way):
        t = way[i]['tags']
        kind = 'sports' if t.get('leisure') == 'pitch' or i == 383739782 else 'grass' if t.get('landuse') == 'grass' else \
            'parking' if t.get('amenity') == 'parking' else None
        p = line(way[i])
        if kind and p[0] == p[-1] and all(inside(q, ring) or min(pt_seg(q, a, b)[0] for a, b in edges(ring)) < 3 for q in p):
            areas.append({'id': named.get(i, '%s-%d' % (kind, i)), 'kind': kind, 'polygon': tidy(p, .4)})

    used = {i for e in G.edges for i in e}
    nid = {i: 'n%d' % (k + 1) for k, i in enumerate(sorted(used))}
    blds.sort(key=lambda b: (b['id'].startswith('building-'), b['id']))
    for o in blds + areas:
        k = 'footprint' if 'footprint' in o else 'polygon'
        o[k] = [list(rnd(p)) for p in o[k]]
        for e in o.get('entrances', []): e['node'] = nid[e['node']]
    for g in gates: g['node'] = nid[g['node']]
    for r in roads: r['points'] = [list(p) for p in r['points']]
    return add_lane({'meta': {'origin': {'lat': LAT0, 'lon': LON0}, 'attribution': ATTRIBUTION,
                     'updated': datetime.date.today().isoformat()},
            'boundary': [list(rnd(p)) for p in ring], 'buildings': blds, 'roads': roads, 'gates': gates, 'areas': areas,
            'graph': {'nodes': [{'id': nid[i], 'x': G.pts[i][0], 'y': G.pts[i][1]} for i in sorted(used)],
                      'edges': [[nid[a], nid[b]] for a, b in sorted(G.edges)]}}, line(way[LANE]))


LANE, LANE_GATE = 182032352, (-727, 132)  # OpenStreetMap: the road that leaves the campus at the north-west, and about where node 1923767984 (barrier=gate) lies on it


def add_lane(d, pts):
    """The walled lane from the campus outline to the gate on Abul Hasan Isphahani Road. It lies outside the outline, which stays
    as it is: lawns, walls and scenery follow the outline, and the lane is a road with an id of its own."""
    gate, road = next(g for g in d['gates'] if g['id'] == 'gate-ku'), next(r for r in d['roads'] if r['id'] == 'osm-%d' % LANE)
    mouth = (gate['x'], gate['y'])
    end = min(range(len(pts)), key=lambda i: dist(pts[i], LANE_GATE))
    assert dist(pts[end], LANE_GATE) < 2 and dist(road['points'][0], mouth) < .02
    k = min(range(len(pts) - 1), key=lambda i: pt_seg(mouth, pts[i], pts[i + 1])[0])
    out = pts[end:k + 1][::-1] if end < k else pts[k + 1:end + 1]
    out = [mouth] + [rnd(p) for p in out if dist(p, mouth) > 1]
    n = max(int(o['id'][1:]) for o in d['graph']['nodes'])
    ids = [gate['node']] + ['n%d' % (n + 1 + i) for i in range(len(out) - 1)]
    d['graph']['nodes'] += [{'id': i, 'x': p[0], 'y': p[1]} for i, p in zip(ids[1:], out[1:])]
    d['graph']['edges'] += [list(e) for e in zip(ids, ids[1:])]
    d['roads'].append({'id': 'osm-%d-lane' % LANE, 'kind': 'road', 'width': 7, 'points': [list(p) for p in out]})
    # The public road outside, for context like University Road: only drawn, not on the walking graph.
    d['roads'].append({'id': 'isphahani-road', 'kind': 'road', 'width': 12, 'points': [[-670, -32], [-752, 132], [-818, 265]]})
    gate.update(x=out[-1][0], y=out[-1][1], node=ids[-1])
    return d


# ---------- picture ----------
def svg(d):
    B = d['boundary']
    B, ring = B + [[g['x'], g['y']] for g in d['gates']], B
    x0, y1 = min(p[0] for p in B) - 30, max(p[1] for p in B) + 30
    W, H = max(p[0] for p in B) + 30 - x0, y1 - min(p[1] for p in B) + 30
    P = lambda ps: ' '.join('%.1f,%.1f' % (p[0] - x0, y1 - p[1]) for p in ps)
    col = {'landmark': '#e0a63c', 'department': '#7fb3d5', 'lecture': '#a99bd6', 'food': '#e58a6b', 'mosque': '#5fae8b',
           'service': '#d9a5c0', 'hostel': '#8fd0cf', 'other': '#c4c4c4'}
    acol = {'grass': '#cfe5bd', 'sports': '#b5d99c', 'parking': '#dcdce6', 'plaza': '#eee'}
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f" width="%.0f" height="%.0f" font-family="sans-serif">'
         % (W, H, W * 2, H * 2), '<rect width="100%" height="100%" fill="#f6f4ee"/>',
         '<polygon points="%s" fill="#fffdf6" stroke="#555" stroke-width="1.2" stroke-dasharray="5 3"/>' % P(ring)]
    for a in d['areas']: o.append('<polygon points="%s" fill="%s"/>' % (P(a['polygon']), acol[a['kind']]))
    for r in d['roads']:
        o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
                 % (P(r['points']), '#bdb8ac' if r['kind'] == 'road' else '#e3cfa4', r['width']))
    pos = {n['id']: (n['x'], n['y']) for n in d['graph']['nodes']}
    for a, b in d['graph']['edges']: o.append('<polyline points="%s" stroke="#c0392b" stroke-width=".3"/>' % P([pos[a], pos[b]]))
    for b in d['buildings']:
        o.append('<polygon points="%s" fill="%s" stroke="#333" stroke-width=".5"%s><title>%s</title></polygon>' % (
            P(b['footprint']), col[b['kind']], ' stroke-dasharray="2 1"' if b['confidence']['position'] == 'approximate' else '',
            b['name'].replace('&', '&amp;')))
        for e in b['entrances']: o.append('<circle cx="%.1f" cy="%.1f" r=".9" fill="#c0392b"/>' % (e['x'] - x0, y1 - e['y']))
    for b in d['buildings']:
        c = centroid([tuple(p) for p in b['footprint']])
        o.append('<text x="%.1f" y="%.1f" font-size="3.4" text-anchor="middle" stroke="#fff" stroke-width=".7" paint-order="stroke">%s</text>'
                 % (c[0] - x0, y1 - c[1] + 1, b['id']))
    for g in d['gates']:
        o.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#111"/><text x="%.1f" y="%.1f" font-size="6">%s</text>'
                 % (g['x'] - x0, y1 - g['y'], g['x'] - x0 + 5, y1 - g['y'] + 2, g['id']))
    o.append('<text x="8" y="12" font-size="7">NED main campus layout. North is up. Dashed building: estimated position.</text>')
    o.append('<text x="8" y="20" font-size="4">%s</text></svg>' % d['meta']['attribution'].split(' Building names')[0])
    return '\n'.join(o)


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == '--extract': extract(*sys.argv[2:])
    elif len(sys.argv) == 2:
        data = build(sys.argv[1])
        with open(os.path.join(HERE, 'layout.json'), 'w', encoding='utf-8') as f:
            f.write('{\n' + ',\n'.join('"%s": %s' % (k, json.dumps(v, ensure_ascii=False) if not isinstance(v, list) else
                    '[\n' + ',\n'.join(json.dumps(i, ensure_ascii=False) for i in v) + '\n]') for k, v in data.items()) + '\n}\n')
        with open(os.path.join(HERE, '..', 'docs', 'layout.svg'), 'w', encoding='utf-8') as f: f.write(svg(data))
        print({k: len(v) for k, v in data.items() if isinstance(v, list)}, len(data['graph']['nodes']), 'nodes', len(data['graph']['edges']), 'edges')
    else: sys.exit(__doc__)
