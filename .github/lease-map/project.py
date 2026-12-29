#!/usr/bin/env python3
"""Copy the lease-map-source files with their shapes in the projections the maps use, for build.py and timeline.py.

    python project.py SOURCE OUT      needs numpy

OUT/albers gets every shape in North America Albers Equal Area Conic (ESRI:102008), for the continental view. OUT/z<zone> gets the shapes in and
around the states that are drawn in that UTM zone (NAD83), for the state views. Shapes that are only there to fill the edges of a state view
are marked to stop at zoom EDGE_ZOOM: closer in, a map that has moved that far into the next state has changed to that state's zone.

The map library and tippecanoe only know Web Mercator's square world, so each projection's plane is laid on that square: its origin (96 W, 40 N
for Albers; the zone's central meridian at 4,400,000 m north for UTM) goes to the middle, and meters are multiplied by SCALE, which gives each
zoom level the ground scale it has on a Mercator map at 40 N. The coordinates written here are meters on that square.
public_lands/leasing/projection.js does the same to everything else on the map, so the two must agree, on the zones as well.
"""
import collections, concurrent.futures, gzip, json, math, os, shutil, sys

import numpy as np

A, F = 6378137.0, 1 / 298.257222101  # GRS 1980
LAT0, LON0, LAT1, LAT2 = 40, -96, 20, 60
NORTH0 = 4400000
SCALE = 1 / math.cos(math.radians(40))
STEP = 0.1  # degrees: longer edges are split first, because a straight line between two far points is not straight on the map
EDGE_ZOOM = 8
E2 = F * (2 - F)
E = math.sqrt(E2)

# the UTM zone that covers most of each state (Alaska: the middle one), and the states' west, south, east, north
ZONES = {
    5: ['AK', 'HI'], 10: ['OR', 'WA'], 11: ['CA', 'ID', 'NV'], 12: ['AZ', 'MT', 'UT'], 13: ['CO', 'NM', 'WY'], 14: ['KS', 'ND', 'NE', 'OK', 'SD', 'TX'],
    15: ['AR', 'IA', 'LA', 'MN', 'MO', 'WI'], 16: ['AL', 'IL', 'IN', 'KY', 'MI', 'MS', 'TN'], 17: ['FL', 'GA', 'NC', 'OH', 'SC', 'VA', 'WV'],
    18: ['CT', 'DC', 'DE', 'MD', 'NJ', 'NY', 'PA', 'VT'], 19: ['MA', 'ME', 'NH', 'RI']}
NEAR = 0.8          # degrees around a state that are kept at every zoom
WIDE = (10, 5)      # degrees of longitude and latitude around it that are kept up to EDGE_ZOOM


def _q(phi):
    s = np.sin(phi)
    return (1 - E2) * (s / (1 - E2 * s * s) - np.log((1 - E * s) / (1 + E * s)) / (2 * E))


def _m2(phi):
    return np.cos(phi) ** 2 / (1 - E2 * np.sin(phi) ** 2)


_P0, _P1, _P2 = (math.radians(v) for v in (LAT0, LAT1, LAT2))
_N = (_m2(_P1) - _m2(_P2)) / (_q(_P2) - _q(_P1))
_C = _m2(_P1) + _N * _q(_P1)
_RHO0 = A * math.sqrt(_C - _N * _q(_P0)) / _N

# transverse Mercator, Krueger's series
_T = F / (2 - F)
_R = 0.9996 * A / (1 + _T) * (1 + _T ** 2 / 4 + _T ** 4 / 64)
_ALPHA = [_T / 2 - 2 * _T ** 2 / 3 + 5 * _T ** 3 / 16 + 41 * _T ** 4 / 180, 13 * _T ** 2 / 48 - 3 * _T ** 3 / 5 + 557 * _T ** 4 / 1440,
          61 * _T ** 3 / 240 - 103 * _T ** 4 / 140, 49561 * _T ** 4 / 161280]


def forward(lon, lat, zone=0):
    """Degrees (arrays) to meters on the map square, in Albers (0) or a UTM zone."""
    if not zone:
        rho = A * np.sqrt(_C - _N * _q(np.radians(lat))) / _N
        theta = _N * np.radians((lon - LON0 + 540) % 360 - 180)  # the far Aleutians are at 172 E
        return SCALE * rho * np.sin(theta), SCALE * (_RHO0 - rho * np.cos(theta))
    d, s = np.radians((lon - (6 * zone - 183) + 540) % 360 - 180), np.sin(np.radians(lat))
    t = np.sinh(np.arctanh(s) - E * np.arctanh(E * s))
    xi, eta = np.arctan2(t, np.cos(d)), np.arcsinh(np.sin(d) / np.hypot(t, np.cos(d)))
    x, y = eta, xi
    for j, a in enumerate(_ALPHA, 1):
        x = x + a * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
        y = y + a * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
    return SCALE * _R * x, SCALE * (_R * y - NORTH0)


def boxes(states_json):
    """zone: [[west, south, east, north], ...] of its states, from base_map/areas.json"""
    with open(states_json, encoding='utf-8') as fh:
        box = {f['properties']['st']: f['properties']['box'] for f in json.load(fh)['features']}
    return {z: [box[s] for s in states] for z, states in ZONES.items()}


def split(ring):
    p = np.asarray(ring, dtype=float)
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, math.ceil(np.abs(b - a).max() / STEP))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out).tolist()


def convert(lines, zones):
    """{zone: gzipped lines}, with Albers as zone 0"""
    features = [json.loads(line) for line in lines]
    for f in features:
        for poly in f['geometry']['coordinates']:
            for i, ring in enumerate(poly):
                p = np.array(ring)
                if np.abs(np.diff(p, axis=0)).max() > STEP:
                    poly[i] = split(ring)
    size = [sum(len(r) for poly in f['geometry']['coordinates'] for r in poly) for f in features]
    ends = np.cumsum(size)
    starts = ends - size
    flat = np.array([c for f in features for poly in f['geometry']['coordinates'] for r in poly for c in r], dtype=float)
    lon = np.where(flat[:, 0] > 0, flat[:, 0] - 360, flat[:, 0])
    west, east = np.minimum.reduceat(lon, starts), np.maximum.reduceat(lon, starts)
    south, north = np.minimum.reduceat(flat[:, 1], starts), np.maximum.reduceat(flat[:, 1], starts)

    def within(box, dx, dy):
        return (east >= box[0] - dx) & (west <= box[2] + dx) & (north >= box[1] - dy) & (south <= box[3] + dy)

    out = {}
    for zone, states in [(0, None)] + list(zones.items()):
        near = np.ones(len(features), bool) if not zone else np.logical_or.reduce([within(b, NEAR, NEAR) for b in states])
        keep = near if not zone else np.logical_or.reduce([within(b, *WIDE) for b in states])
        if not keep.any():
            continue
        x, y = forward(flat[:, 0], flat[:, 1], zone)
        xy = np.round(np.column_stack((x, y)), 1)
        text = []
        for k in np.flatnonzero(keep):
            at, coords = starts[k], []
            for poly in features[k]['geometry']['coordinates']:
                coords.append([])
                for ring in poly:
                    coords[-1].append(xy[at:at + len(ring)].tolist())
                    at += len(ring)
            f = {'type': 'Feature', 'properties': features[k]['properties'], 'geometry': {'type': 'MultiPolygon', 'coordinates': coords}}
            if not near[k]:
                f['tippecanoe'] = {'maxzoom': EDGE_ZOOM}
            text.append(json.dumps(f, ensure_ascii=False, separators=(',', ':')))
        out[zone] = gzip.compress(('\n'.join(text) + '\n').encode(), 1)
    return out


def chunks(path, size=4000):
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        lines = []
        for line in fh:
            lines.append(line)
            if len(lines) == size:
                yield lines
                lines = []
        if lines:
            yield lines


def folder(zone):
    return 'z%d' % zone if zone else 'albers'


def main():
    src, out = sys.argv[1:3]
    zones = boxes(os.path.join(os.path.dirname(__file__), '../../public_lands/leasing/base_map/areas.json'))
    with open(os.path.join(src, 'index.json'), encoding='utf-8') as fh:
        layers = json.load(fh)['layers']
    for zone in [0] + list(zones):
        os.makedirs(os.path.join(out, folder(zone)), exist_ok=True)

    def write(name, done):
        for zone, data in done.items():
            # gzip files may be joined end to end
            with open(os.path.join(out, folder(zone), name), 'ab') as fh:
                fh.write(data)

    with concurrent.futures.ProcessPoolExecutor() as pool:
        waiting = collections.deque()
        for name in [f for v in layers.values() for f in v['files']]:
            for lines in chunks(os.path.join(src, name)):
                waiting.append((name, pool.submit(convert, lines, zones)))
                while len(waiting) > 16:
                    n, job = waiting.popleft()
                    write(n, job.result())
        for n, job in waiting:
            write(n, job.result())
    shutil.copy(os.path.join(src, 'index.json'), out)


if __name__ == '__main__':
    main()
