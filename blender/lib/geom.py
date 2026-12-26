"""2D helpers for footprints. Points are (x, y) tuples in campus metres, polygons counter-clockwise."""
import math


def area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def clean(poly):
    """Counter-clockwise copy without repeated or in-line points."""
    p = [tuple(map(float, q)) for q in poly]
    if area(p) < 0:
        p.reverse()
    changed = True
    while changed and len(p) > 3:
        changed = False
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            ab, bc = math.dist(a, b), math.dist(b, c)
            turn = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if ab < 0.05 or abs(turn) < 0.02 * ab * bc and math.dist(a, c) > max(ab, bc):
                p.pop(i)
                changed = True
                break
    return p


def edge_dir(p, i):
    a, b = p[i], p[(i + 1) % len(p)]
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _shift(p, dist):
    """Move every edge i outward by dist[i]; corners are mitred."""
    out = []
    n = len(p)
    for i in range(n):
        u, v = edge_dir(p, i - 1), edge_dir(p, i)
        d0, d1 = dist[i - 1], dist[i]
        cross = u[0] * v[1] - u[1] * v[0]
        n0, n1 = (u[1], -u[0]), (v[1], -v[0])
        if abs(cross) < 0.05:
            x, y = n1[0] * d1, n1[1] * d1
        else:  # solve q.n0 = d0, q.n1 = d1
            x = (d0 * n1[1] - d1 * n0[1]) / cross
            y = (d1 * n0[0] - d0 * n1[0]) / cross
        lim = 3 * max(abs(d0), abs(d1), 1e-9)
        k = min(1, lim / max(math.hypot(x, y), 1e-9))
        out.append((p[i][0] + x * k, p[i][1] + y * k))
    return out


def offset(p, d):
    """Offset outward (d > 0) or inward (d < 0) with mitred corners."""
    return _shift(p, [d] * len(p))


def shift_edge(p, i, d):
    """Move only edge i, outward for d > 0."""
    return _shift(p, [d if k == i else 0 for k in range(len(p))])


def interior_angle(p, i):
    u, v = edge_dir(p, i - 1), edge_dir(p, i)
    return math.pi - math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])


def corner_margin(p, i, recess=0.4, out=0.6, base=0.7):
    """Distance to keep free beside corner i so nothing cuts through the next wall."""
    a = interior_angle(p, i)
    if a < math.pi:
        return base + recess / max(math.tan(a / 2), 0.2)
    return base + out / max(math.tan((2 * math.pi - a) / 2), 0.2)


def inside(p, q):
    x, y = q
    r = False
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i - 1], p[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            r = not r
    return r


def seg_dist(q, a, b):
    """(distance from q to segment ab, distance along ab of the closest point)"""
    l = math.dist(a, b) or 1e-9
    t = ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / l
    t = max(0, min(l, t))
    c = (a[0] + (b[0] - a[0]) * t / l, a[1] + (b[1] - a[1]) * t / l)
    return math.dist(q, c), t


def edge_dist(p, q):
    return min(seg_dist(q, p[i - 1], p[i])[0] for i in range(len(p)))


def nearest_edge(p, q):
    """(edge index, distance along that edge) closest to point q."""
    n = len(p)
    r = [(*seg_dist(q, p[i], p[(i + 1) % n]), i) for i in range(n)]
    d, s, i = min(r)
    return i, s


def rect_fits(p, c, u, hx, hy, margin=0.6):
    """True if a rectangle (half sizes hx along u, hy across) lies inside p with a margin."""
    v = (-u[1], u[0])
    for i in range(-4, 5):
        for j in (-1, 0, 1) if abs(i) < 4 else (-1, -.5, 0, .5, 1):
            q = (c[0] + u[0] * hx * i / 4 + v[0] * hy * j, c[1] + u[1] * hx * i / 4 + v[1] * hy * j)
            if not inside(p, q) or edge_dist(p, q) < margin:
                return False
    return True


def grid(p, step=1.5):
    x0, x1 = min(q[0] for q in p), max(q[0] for q in p)
    y0, y1 = min(q[1] for q in p), max(q[1] for q in p)
    return [q for i in range(int((x1 - x0) / step) + 1) for j in range(int((y1 - y0) / step) + 1)
            if inside(p, q := (x0 + (i + .5) * step, y0 + (j + .5) * step))]


def main_dir(p):
    """Unit direction of the longest edge."""
    n = len(p)
    return edge_dir(p, max(range(n), key=lambda i: math.dist(p[i], p[(i + 1) % n])))
