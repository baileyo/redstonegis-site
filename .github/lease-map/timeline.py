#!/usr/bin/env python3
"""Lease coverage by year of issue, for the time slider map on public_lands/leasing/history.html.

    python timeline.py ALBERS OUT      after build.py; ALBERS is what albers.py wrote; needs numpy

Zoomed out, map tiles merge neighbouring leases and lose their dates, so the page paints this file instead: a grid of cells about a
mile and a half across, listing for every type, year of issue and year of closing the cells its leases cover. Zoomed in, the page
uses the tiles from build.py.
Writes lease-time-3-<as_of>.bin and adds "timeline" to OUT/index.json.

File layout: a 4-byte little-endian length, that many bytes of JSON, then the cells. Each run in the JSON is
[region, series, open, year, leases, cells, end], where end is the year the leases closed, or 0 when they still exist (open = 1) or BLM's
data has no closing date for them (open = 0). Its cells are ascending numbers (row * width + column) stored as differences,
7 bits to a byte, high bit set when more follow. A lease is counted in the region that holds it.
"""
import collections, concurrent.futures, gzip, json, math, os, struct, sys

import numpy as np

import albers

N = 16384  # cells across the map square, which is SIDE meters wide (albers.py)
SIDE = 2 * math.pi * 6378137
FIRST = 1920
SERIES = ['og_comp', 'og_noncomp', 'og_sim', 'og_other', 'geothermal', 'coal', 'nonenergy']


def region(west, south, east, north):
    """The part of the grid that holds a box of longitudes and latitudes."""
    lon, lat = np.meshgrid(np.linspace(west, east, 200), np.linspace(south, north, 200))
    x, y = albers.forward(lon, lat)
    x, y = (x / SIDE + 0.5) * N, (0.5 - y / SIDE) * N
    left, top = int(x.min()), int(y.min())
    return {'x': left, 'y': top, 'w': int(x.max()) + 1 - left, 'h': int(y.max()) + 1 - top}


REGIONS = [region(-125, 24.4, -66.8, 49.5), region(-170, 51, -129.9, 71.5)]  # lower 48, Alaska


def series(group, product):
    """The same split as mlrs_types.series on Aurelius1 and isType in leasetime.js. None: a permit or license, not a lease."""
    p = product.lower()
    if group == 'oil_gas':
        if 'simultaneous' in p:
            return 'og_sim'
        if 'noncomp' in p:
            return 'og_noncomp'
        return 'og_comp' if 'comp' in p and 'compensatory' not in p else 'og_other'
    if group == 'geothermal':
        return group
    return group if ('lease' in p or 'lse' in p) and 'lease/land' not in p else None


def cover(polygons):
    """Cells whose centre is inside the shape, or the one cell at its middle when it holds no centre."""
    cells = set()
    for poly in polygons:
        a, b = [], []
        for ring in poly:
            p = np.array(ring)
            q = np.column_stack(((p[:, 0] / SIDE + 0.5) * N, (0.5 - p[:, 1] / SIDE) * N))
            a.append(q[:-1])
            b.append(q[1:])
        outer, a, b = a[0], np.concatenate(a), np.concatenate(b)
        found = False
        for row in range(math.ceil(outer[:, 1].min() - 0.5), math.floor(outer[:, 1].max() - 0.5) + 1):
            c = row + 0.5
            hit = (a[:, 1] <= c) != (b[:, 1] <= c)
            s, e = a[hit], b[hit]
            xs = np.sort(s[:, 0] + (c - s[:, 1]) / (e[:, 1] - s[:, 1]) * (e[:, 0] - s[:, 0]))
            for x0, x1 in zip(xs[::2], xs[1::2]):
                for col in range(math.ceil(x0 - 0.5), math.floor(x1 - 0.5) + 1):
                    cells.add((col, row))
                    found = True
        if not found:
            mid = (outer.min(0) + outer.max(0)) / 2
            cells.add((int(mid[0]), int(mid[1])))
    return cells


def read(job):
    path, group, is_open, last = job
    cells, leases = collections.defaultdict(set), collections.Counter()
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        for line in fh:
            f = json.loads(line)
            p = f['properties']
            k, year, end = series(group, p.get('t', '')), int(p.get('e', '0')[:4]), int(p.get('c', '0')[:4])
            if not k or not FIRST <= year <= last:
                continue
            seen = set()
            for col, row in cover(f['geometry']['coordinates']):
                for i, r in enumerate(REGIONS):
                    if 0 <= col - r['x'] < r['w'] and 0 <= row - r['y'] < r['h']:
                        cells[i, k, is_open, year, end].add((row - r['y']) * r['w'] + col - r['x'])
                        seen.add(i)
                        break
            if seen:
                leases[min(seen), k, is_open, year, end] += 1
    return cells, leases


def main():
    src, out = sys.argv[1:3]
    with open(os.path.join(out, 'index.json'), encoding='utf-8') as fh:
        index = json.load(fh)
    with open(os.path.join(src, 'index.json'), encoding='utf-8') as fh:
        layers = json.load(fh)['layers']
    last = int(index['as_of'][:4])
    jobs = [(os.path.join(src, f), g, int(st == 'open'), last) for g in ('oil_gas', 'geothermal', 'coal', 'nonenergy')
            for st in ('closed', 'open') for f in layers['%s-%s' % (g, st)]['files']]
    cells, leases = collections.defaultdict(set), collections.Counter()
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for c, n in pool.map(read, jobs):
            for k, v in c.items():
                cells[k] |= v
            leases.update(n)
    total = sum(leases.values())
    if total < 200000:
        sys.exit('Only %d dated leases, no timeline written.' % total)
    runs, body = [], bytearray()
    for key in sorted(cells, key=lambda k: (k[0], SERIES.index(k[1]), k[2:])):
        prev = 0
        for c in sorted(cells[key]):
            d, prev = c - prev, c
            while d > 127:
                body.append(d & 127 | 128)
                d >>= 7
            body.append(d)
        runs.append([key[0], SERIES.index(key[1]), key[2], key[3], leases[key], len(cells[key]), key[4]])
    # the 3 in the name marks this layout: browsers keep a file they have already read under the same name
    head = json.dumps({'as_of': index['as_of'], 'n': N, 'first': FIRST, 'last': last, 'regions': REGIONS, 'series': SERIES, 'runs': runs}, separators=(',', ':')).encode()
    name = 'lease-time-3-%s.bin' % index['as_of']
    with open(os.path.join(out, name), 'wb') as fh:
        fh.write(struct.pack('<I', len(head)) + head + body)
    index['timeline'] = {'file': name, 'bytes': 4 + len(head) + len(body), 'leases': total}
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh, separators=(',', ':'))
    print('%s: %s leases, %s cells, %.1f MB' % (name, f'{total:,}', f'{sum(r[5] for r in runs):,}', index['timeline']['bytes'] / 1e6))


if __name__ == '__main__':
    main()
