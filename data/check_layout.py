#!/usr/bin/env python3
"""Check data/layout.json against docs/DATA.md. Run: python3 -I data/check_layout.py [layout.json]"""
import json, math, os, re, sys

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.json')
d = json.load(open(path, encoding='utf-8'))
errors, passed = [], []
KINDS = {'landmark', 'department', 'lecture', 'food', 'mosque', 'service', 'hostel', 'other'}
CONF = {'confirmed', 'likely', 'approximate'}


def ring(r): return list(zip(r, r[1:] + r[:1]))
def area(r): return sum(a[0] * b[1] - b[0] * a[1] for a, b in ring(r)) / 2
def side(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def meet(a, b, c, e):
    s, t, u, v = side(a, b, c), side(a, b, e), side(c, e, a), side(c, e, b)
    return (s > 0) != (t > 0) and (u > 0) != (v > 0)


def inside(p, r):
    c = False
    for a, b in ring(r):
        if (b[1] > p[1]) != (a[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c


def off(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def gap(a, b, r):
    """clearance between a segment and a polygon"""
    if inside(a, r) or inside(b, r) or any(meet(a, b, c, e) for c, e in ring(r)): return 0
    return min([off(p, a, b) for p in r] + [off(q, c, e) for q in (a, b) for c, e in ring(r)])


def check(name, bad):
    bad = list(bad)
    if bad: errors.append((name, bad))
    else: passed.append(name)


B, R, G, A = d['buildings'], d['roads'], d['gates'], d['areas']
ent = [(b, e) for b in B for e in b['entrances']]
pos = {n['id']: (n['x'], n['y']) for n in d['graph']['nodes']}
E = d['graph']['edges']
check('top-level keys', {'meta', 'boundary', 'buildings', 'roads', 'gates', 'areas', 'graph'} ^ set(d))
check('building fields', [b.get('id') for b in B if set(b) != {'id', 'name', 'kind', 'footprint', 'levels', 'height', 'entrances', 'confidence', 'sources', 'note'}
      or b['kind'] not in KINDS or set(b['confidence']) != {'position', 'look'} or not set(b['confidence'].values()) <= CONF
      or not b['name'] or not b['sources'] or not 1 <= b['levels'] <= 10 or not 2 <= b['height'] <= 40])
check('road, gate and area fields', [r['id'] for r in R if set(r) != {'id', 'kind', 'width', 'points'} or r['kind'] not in ('road', 'path') or r['width'] < .5 or len(r['points']) < 2]
      + [g['id'] for g in G if set(g) != {'id', 'name', 'x', 'y', 'node', 'confidence'} or g['confidence'] not in CONF]
      + [a['id'] for a in A if a['kind'] not in ('grass', 'sports', 'parking', 'plaza')])
ids = [o['id'] for o in B + R + G + A] + [e['id'] for _, e in ent] + list(pos)
check('IDs valid', [i for i in ids if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', i)])
check('IDs unique', {i for i in ids if ids.count(i) > 1} | ({'graph nodes'} if len(pos) != len(d['graph']['nodes']) else set()))
check('footprints simple and counter-clockwise', [b['id'] for b in B if len(b['footprint']) < 3 or b['footprint'][0] == b['footprint'][-1] or area(b['footprint']) <= 5
      or any(meet(*x, *y) for i, x in enumerate(ring(b['footprint'])) for j, y in enumerate(ring(b['footprint'])) if j > i + 1 and (i, j) != (0, len(b['footprint']) - 1))])
check('buildings centred inside the boundary', [b['id'] for b in B if not inside([sum(p[i] for p in b['footprint']) / len(b['footprint']) for i in (0, 1)], d['boundary'])])
check('buildings do not overlap', [(a['id'], b['id']) for i, a in enumerate(B) for b in B[i + 1:]
      if any(gap(p, q, b['footprint']) == 0 for p, q in ring(a['footprint'])) or inside(b['footprint'][0], a['footprint'])])
check('roads and paths clear buildings by half their width', [(r['id'], b['id']) for r in R for b in B if any(gap(p, q, b['footprint']) < r['width'] / 2 - .01 for p, q in zip(r['points'], r['points'][1:]))])
check('graph edges use known nodes', [e for e in E if e[0] not in pos or e[1] not in pos or e[0] == e[1]])
check('graph edges clear buildings', [(e, b['id']) for e in E for b in B if gap(pos[e[0]], pos[e[1]], b['footprint']) < .3])
check('every building has an entrance', [b['id'] for b in B if not b['entrances']])
check('entrances and gates are on their node', [o['id'] for o in [e for _, e in ent] + G if math.dist(pos.get(o['node'], (1e9, 0)), (o['x'], o['y'])) > .01])
check('entrances are at their own building', [e['id'] for b, e in ent if min(off((e['x'], e['y']), p, q) for p, q in ring(b['footprint'])) > 1])
near = {i: [] for i in pos}
for a, b in E: near[a].append(b); near[b].append(a)
seen, todo = set(), [G[0]['node']]
while todo:
    i = todo.pop()
    if i not in seen: seen.add(i); todo += near[i]
check('whole graph connected', set(pos) - seen)
check('campus roads and paths lie on the graph', [r['id'] for r in R if inside(r['points'][len(r['points']) // 2], d['boundary'])
      for p in r['points'] if min(off(p, pos[a], pos[b]) for a, b in E) > .3][:10])
text = json.dumps(d)
check('no local paths', [w for w in ('/Users/', '/private/', '/home/') if w in text])

for n in passed: print('ok   ', n)
for n, b in errors: print('FAIL ', n, len(b), b[:8])
unnamed = sum('not confirmed' in b['name'] for b in B)
print('\n%d buildings (%d named, %d not), %d roads, %d paths, %d gates, %d areas, %d nodes, %d edges' % (
    len(B), len(B) - unnamed, unnamed, sum(r['kind'] == 'road' for r in R), sum(r['kind'] == 'path' for r in R), len(G), len(A), len(pos), len(E)))
for c in ('confirmed', 'likely', 'approximate'): print(c, sum(b['confidence']['position'] == c for b in B if 'not confirmed' not in b['name']), 'named')
sys.exit(bool(errors))
