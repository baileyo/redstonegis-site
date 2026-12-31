# Builds public_lands/leasing/state_shapes.json, the outlines that the leasing Home page resizes by acres leased.
# Every outline is projected to an equal area projection and scaled so that its drawn area is exactly 1, so a page
# that multiplies it by sqrt(acres) gets areas proportional to acres. Run from the repo root; only needed when the
# outlines change. No packages needed.
import json, math

SRC, OUT = 'FireCost/states.json', 'public_lands/leasing/state_shapes.json'
CODES = dict(line.split('=') for line in '''Alabama=AL|Alaska=AK|Arizona=AZ|Arkansas=AR|California=CA|Colorado=CO|Connecticut=CT|Delaware=DE
Florida=FL|Georgia=GA|Hawaii=HI|Idaho=ID|Illinois=IL|Indiana=IN|Iowa=IA|Kansas=KS|Kentucky=KY|Louisiana=LA|Maine=ME|Maryland=MD
Massachusetts=MA|Michigan=MI|Minnesota=MN|Mississippi=MS|Missouri=MO|Montana=MT|Nebraska=NE|Nevada=NV|New Hampshire=NH|New Jersey=NJ
New Mexico=NM|New York=NY|North Carolina=NC|North Dakota=ND|Ohio=OH|Oklahoma=OK|Oregon=OR|Pennsylvania=PA|Rhode Island=RI
South Carolina=SC|South Dakota=SD|Tennessee=TN|Texas=TX|Utah=UT|Vermont=VT|Virginia=VA|Washington=WA|West Virginia=WV|Wisconsin=WI
Wyoming=WY'''.replace('\n', '|').split('|'))


def albers(lon0, lat0, p1, p2):
    r = math.radians
    n = (math.sin(r(p1)) + math.sin(r(p2))) / 2
    c = math.cos(r(p1)) ** 2 + 2 * n * math.sin(r(p1))
    rho0 = math.sqrt(c - 2 * n * math.sin(r(lat0))) / n

    def f(p):
        lon = p[0] - 360 if p[0] > 0 else p[0]
        rho, t = math.sqrt(c - 2 * n * math.sin(r(p[1]))) / n, n * r(lon - lon0)
        return rho * math.sin(t), -(rho0 - rho * math.cos(t))
    return f


def area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])) / 2


def centroid(ring):
    a = area(ring)
    return [sum((p[i] + q[i]) * (p[0] * q[1] - q[0] * p[1]) for p, q in zip(ring, ring[1:])) / (6 * a) for i in (0, 1)]


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    L = math.hypot(x1 - x0, y1 - y0)
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L else math.hypot(x - x0, y - y0) for x, y in pts]
    i = max(range(len(pts)), key=d.__getitem__)
    return simplify(pts[:i + 1], tol)[:-1] + simplify(pts[i:], tol) if d[i] > tol else [pts[0], pts[-1]]


def inside(rings, x, y):
    hit = False
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                hit = not hit
    return hit


def label_box(rings):
    """Centre and half width of the largest upright box (1.3 wide to 1 high) inside the outline: where its label goes."""
    ring = max(rings, key=lambda r: abs(area(r)))
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    cx, cy = centroid(ring)
    best = (0, 0, cx, cy)
    for i in range(1, 30):
        for j in range(1, 30):
            x, y = min(xs) + (max(xs) - min(xs)) * i / 30, min(ys) + (max(ys) - min(ys)) * j / 30
            w = 0
            while all(inside([ring], x + sx * (w + .02), y + sy * (w + .02) / 1.3) for sx in (-1, -.5, 0, .5, 1) for sy in (-1, -.5, 0, .5, 1)):
                w += .02
            # a box of nearly the same size nearer the middle looks better
            score = w - .12 * math.hypot(x - cx, y - cy)
            if w and score > best[0]:
                best = (score, w, x, y)
    return best[2], best[3], best[1]


us, alaska, hawaii = albers(-96, 37.5, 29.5, 45.5), albers(-154, 50, 55, 65), albers(-157, 13, 8, 18)
out = {}
for f in json.load(open(SRC))['features']:
    name = f['properties']['name']
    if name not in CODES:
        continue
    st, g = CODES[name], f['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    proj = {'AK': alaska, 'HI': hawaii}.get(st, us)
    rings = [[proj(p) for p in poly[0]] for poly in polys]
    big = max(abs(area(r)) for r in rings)
    # small islands would only be specks, and Alaska's island chain would double its width
    rings = [r for r in rings if abs(area(r)) > big * (.05 if st != 'HI' else .02)]
    size = math.sqrt(sum(abs(area(r)) for r in rings))
    small = []
    for r in rings:
        h = len(r) // 2
        small.append(simplify(r[:h + 1], size * .008)[:-1] + simplify(r[h:], size * .008))
    k = math.sqrt(sum(abs(area(r)) for r in small))
    xs, ys = [p[0] for r in small for p in r], [p[1] for r in small for p in r]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    unit = [[((x - mx) / k, (y - my) / k) for x, y in r] for r in small]
    assert abs(sum(abs(area(r)) for r in unit) - 1) < 1e-6
    lx, ly, lw = label_box(unit)
    out[st] = {'name': name, 'at': [round(mx, 3), round(my, 3)], 'w': round((max(xs) - min(xs)) / k, 3), 'h': round((max(ys) - min(ys)) / k, 3),
               'label': [round(lx, 3), round(ly, 3), round(lw, 3)],
               'd': ''.join('M' + 'L'.join('%.3f,%.3f' % p for p in r[:-1]) + 'Z' for r in unit)}
json.dump(out, open(OUT, 'w'), separators=(',', ':'), sort_keys=True)
print(len(out), 'states')
