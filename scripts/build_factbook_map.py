"""Basemap for the Factbook's place plot: land, lakes and rivers of the Mediterranean and the Near East.

Source: Natural Earth 1:10m vectors (public domain, https://www.naturalearthdata.com/about/terms-of-use/), the GeoJSON
copies in https://github.com/nvkelso/natural-earth-vector (geojson/ne_10m_land, ne_10m_lakes,
ne_10m_rivers_lake_centerlines). The page draws them itself with the same projection as the dots, so there is no tile
server, no key and no request to anyone.

Usage: python3 scripts/build_factbook_map.py <folder with the three .geojson files>
Writes frontends/factbook-map.json: {"land": [...], "lakes": [...], "rivers": [...]}, each a list of flat rings
[lon0, lat0, lon1, lat1, ...] in hundredths of a degree. Two levels of detail: the whole region simplified to about
5 km, and the land of Israel and its neighbours (where most New Testament places sit close together) to about 0.7 km,
so the Galilee and Judea view keeps the Sea of Galilee, the Dead Sea and the coast.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIDE = (-16.0, 0.0, 64.0, 51.0)       # lon0, lat0, lon1, lat1: past Spain and Media, Sheba and Illyricum, so every view is filled
NEAR = (31.0, 28.0, 39.5, 37.0)       # the land of Israel and its neighbours: Egypt's delta to Antioch and Damascus
TOL_WIDE, TOL_NEAR = 0.05, 0.006
RIVERS = {'Nile', 'Jordan', 'Euphrates', 'Tigris', 'Orontes', 'Tiber'}


def clip(ring, box):
    """Sutherland and Hodgman: a polygon ring cut to a rectangle."""
    x0, y0, x1, y1 = box
    edges = [(lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
             (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
             (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
             (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1))]
    out = ring
    for inside, cut in edges:
        if not out:
            break
        src, out = out, []
        for k, b in enumerate(src):
            a = src[k - 1]
            if inside(b):
                if not inside(a):
                    out.append(cut(a, b))
                out.append(b)
            elif inside(a):
                out.append(cut(a, b))
    return out


def simplify(pts, tol):
    """Douglas and Peucker, iterative."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (ax, ay), (bx, by) = pts[i], pts[j]
        dx, dy = bx - ax, by - ay
        n = (dx * dx + dy * dy) ** .5 or 1e-12
        far, at = 0, -1
        for k in range(i + 1, j):
            d = abs(dy * pts[k][0] - dx * pts[k][1] + bx * ay - by * ax) / n
            if d > far:
                far, at = d, k
        if far > tol:
            keep[at] = True
            stack += [(i, at), (at, j)]
    return [p for p, k in zip(pts, keep) if k]


def simplify_ring(r, tol):
    """A closed ring: split at the point farthest from the first, so the two halves have distinct ends."""
    if len(r) > 1 and r[0] == r[-1]:
        r = r[:-1]
    if len(r) < 4:
        return r
    x0, y0 = r[0]
    m = max(range(len(r)), key=lambda k: (r[k][0] - x0) ** 2 + (r[k][1] - y0) ** 2)
    return simplify(r[:m + 1], tol) + simplify(r[m:] + [r[0]], tol)[1:-1]


def area(r):
    return abs(sum(r[k - 1][0] * r[k][1] - r[k][0] * r[k - 1][1] for k in range(len(r)))) / 2


def flat(r):
    out = []
    for x, y in r:
        p = [round(x * 100), round(y * 100)]
        if len(out) < 2 or out[-2:] != p:
            out += p
    return out


def rings(geom):
    t, c = geom['type'], geom['coordinates']
    polys = [c] if t == 'Polygon' else c if t == 'MultiPolygon' else []
    for poly in polys:
        yield from poly


def lines(geom):
    t, c = geom['type'], geom['coordinates']
    return [c] if t == 'LineString' else c if t == 'MultiLineString' else []


def polys(feats, box, tol, min_area):
    out = []
    for f in feats:
        for r in rings(f['geometry']):
            c = clip([tuple(p[:2]) for p in r], box)
            if len(c) < 3:
                continue
            s = simplify_ring(c, tol)
            if len(s) >= 3 and area(s) >= min_area:
                out.append(flat(s))
    return out


def main(src):
    load = lambda n: json.load(open(os.path.join(src, n + '.geojson'), encoding='utf8'))['features']
    land, lakes, rivers = load('ne_10m_land'), load('ne_10m_lakes'), load('ne_10m_rivers_lake_centerlines')
    lakes = [f for f in lakes if (f['properties'].get('scalerank') or 9) <= 6 or 'Galilee' in str(f['properties'].get('name')) or 'Dead' in str(f['properties'].get('name')) or 'Tiberias' in str(f['properties'].get('name'))]
    out = {
        'land': polys(land, WIDE, TOL_WIDE, 0.02),
        'nearLand': polys(land, NEAR, TOL_NEAR, 0.0005),
        'lakes': polys(lakes, WIDE, TOL_NEAR, 0.004),
        'rivers': [],
    }
    for f in rivers:
        if f['properties'].get('name') not in RIVERS:
            continue
        for ln in lines(f['geometry']):
            pts = [tuple(p[:2]) for p in ln if WIDE[0] <= p[0] <= WIDE[2] and WIDE[1] <= p[1] <= WIDE[3]]
            if len(pts) > 1:
                out['rivers'].append(flat(simplify(pts, TOL_NEAR)))
    dst = os.path.join(ROOT, 'frontends', 'factbook-map.json')
    with open(dst, 'w', encoding='utf8') as f:
        json.dump(out, f, separators=(',', ':'))
    print(dst, os.path.getsize(dst), {k: len(v) for k, v in out.items()})


if __name__ == '__main__':
    main(sys.argv[1])
