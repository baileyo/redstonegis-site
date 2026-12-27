#!/usr/bin/env python3
"""Copy the lease-map-source files with their shapes in North America Albers Equal Area Conic (ESRI:102008), for build.py and timeline.py.

    python albers.py SOURCE OUT      needs numpy

The map library and tippecanoe only know Web Mercator's square world, so the Albers plane is laid on that square: 0,0 (96 W, 40 N) goes to
its middle, and Albers meters are multiplied by SCALE, which gives each zoom level the ground scale it has on a Mercator map at 40 N.
The coordinates written here are meters on that square. public_lands/leasing/albers.js does the same to everything else on the map, so
the two must agree.
"""
import concurrent.futures, gzip, json, math, os, shutil, sys

import numpy as np

A, F = 6378137.0, 1 / 298.257222101  # GRS 1980
LAT0, LON0, LAT1, LAT2 = 40, -96, 20, 60
SCALE = 1 / math.cos(math.radians(40))
STEP = 0.1  # degrees: longer edges are split first, because a straight line between two far points is not straight in Albers
E2 = F * (2 - F)
E = math.sqrt(E2)


def _q(phi):
    s = np.sin(phi)
    return (1 - E2) * (s / (1 - E2 * s * s) - np.log((1 - E * s) / (1 + E * s)) / (2 * E))


def _m2(phi):
    return np.cos(phi) ** 2 / (1 - E2 * np.sin(phi) ** 2)


_P0, _P1, _P2 = (math.radians(v) for v in (LAT0, LAT1, LAT2))
_N = (_m2(_P1) - _m2(_P2)) / (_q(_P2) - _q(_P1))
_C = _m2(_P1) + _N * _q(_P1)
_RHO0 = A * math.sqrt(_C - _N * _q(_P0)) / _N


def forward(lon, lat):
    """Degrees (arrays) to meters on the map square."""
    rho = A * np.sqrt(_C - _N * _q(np.radians(lat))) / _N
    theta = _N * np.radians((lon - LON0 + 540) % 360 - 180)  # the far Aleutians are at 172 E
    return SCALE * rho * np.sin(theta), SCALE * (_RHO0 - rho * np.cos(theta))


def split(ring):
    p = np.asarray(ring, dtype=float)
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, math.ceil(np.abs(b - a).max() / STEP))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out).tolist()


def convert(lines):
    features = [json.loads(line) for line in lines]
    rings = [(poly, i) for f in features for poly in f['geometry']['coordinates'] for i in range(len(poly))]
    flat = np.array([c for poly, i in rings for c in poly[i]], dtype=float)
    ends = np.cumsum([len(poly[i]) for poly, i in rings])
    long = np.abs(np.diff(flat, axis=0)).max(1) > STEP
    long[ends[:-1] - 1] = False  # from one ring to the next
    if long.any():
        for r in np.unique(np.searchsorted(ends, np.flatnonzero(long), side='right')):
            poly, i = rings[r]
            poly[i] = split(poly[i])
        flat = np.array([c for poly, i in rings for c in poly[i]], dtype=float)
    xy = np.round(np.column_stack(forward(flat[:, 0], flat[:, 1])), 1).tolist()
    at = 0
    for poly, i in rings:
        n = len(poly[i])
        poly[i] = xy[at:at + n]
        at += n
    return gzip.compress(''.join(json.dumps(f, ensure_ascii=False, separators=(',', ':')) + '\n' for f in features).encode(), 1)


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


def main():
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(src, 'index.json'), encoding='utf-8') as fh:
        layers = json.load(fh)['layers']
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for name in [f for v in layers.values() for f in v['files']]:
            # gzip files may be joined end to end
            with open(os.path.join(out, name), 'wb') as fh:
                waiting = []
                for lines in chunks(os.path.join(src, name)):
                    waiting.append(pool.submit(convert, lines))
                    if len(waiting) > 16:
                        fh.write(waiting.pop(0).result())
                for w in waiting:
                    fh.write(w.result())
    shutil.copy(os.path.join(src, 'index.json'), out)


if __name__ == '__main__':
    main()
