#!/usr/bin/env python3
"""Lay Colorado's federal oil, gas and geothermal leases over CPW's species habitat, for public_lands/leasing/colorado/.

    python build.py LEASES CPW SITE OUT      needs shapely, numpy, and tippecanoe on the PATH

LEASES  the lease-map-source files (mlrs_map.py on Aurelius1)
CPW     what cpw.py wrote
SITE    public_lands/leasing: lease_data/ and sale_data/
OUT     gets assess.json, one file of records per page, and tiles/

Acres are measured in North America Albers Equal Area Conic. Ground under several leases, or in several layers of a species, counts once.
Map tiles are in UTM zone 13, the zone of the site's Colorado views, laid on the map library's square as in .github/lease-map/project.py.
"""
import collections, concurrent.futures, glob, gzip, json, math, os, subprocess, sys, time

import numpy as np
import shapely
from shapely.geometry import shape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lease-map'))
import project
import species as sam

ACRE = 4046.8564224
CELL = 10000          # meters: shapes are cut into squares this size, so each piece meets only its neighbors
ZONE = 13
STATE_ACRES = 66620160  # Colorado, land and water (Census Bureau, 104,094 square miles)
TOUCH = (1.0, 0.01)   # a lease is in a habitat if at least this many acres or this share of it are; less is the edges of two maps not lining up
DECADES = list(range(1920, 2030, 10))


def albers(geoms):
    def go(xy):
        x, y = project.forward(xy[:, 0], xy[:, 1])
        return np.column_stack((x / project.SCALE, y / project.SCALE))
    return shapely.transform(shapely.force_2d(geoms), go)


def polygons(geoms):
    """valid polygons in Albers, without the stray lines that mending can leave"""
    g = shapely.make_valid(albers(np.array(geoms, dtype=object)))
    out = []
    for one in g:
        if one is None or one.is_empty:
            out.append(shapely.Polygon())
        elif one.geom_type in ('Polygon', 'MultiPolygon'):
            out.append(one)
        else:
            out.append(shapely.union_all([p for p in shapely.get_parts(one) if p.geom_type in ('Polygon', 'MultiPolygon')] or [shapely.Polygon()]))
    return np.array(out, dtype=object)


def areas_only(g):
    if g.geom_type == 'GeometryCollection':
        return shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type in ('Polygon', 'MultiPolygon')] or [shapely.Polygon()])
    return g if g.geom_type in ('Polygon', 'MultiPolygon') else shapely.Polygon()


def cells(geoms):
    """{square: the shapes joined into one}"""
    got = collections.defaultdict(list)
    for g in geoms:
        cut(g, got)
    return {c: areas_only(shapely.union_all(v)) if len(v) > 1 else v[0] for c, v in got.items()}


def cut(g, got):
    """Add a shape's piece in each square to got. It is halved again and again, which is quick for very detailed shapes."""
    stack = [g]
    while stack:
        g = stack.pop()
        if g.is_empty or g.area <= 0.01:
            continue
        x0, y0, x1, y1 = g.bounds
        # a millimeter in, so a piece that ends on a line belongs to one square only
        i0, j0 = math.floor((x0 + 1e-3) / CELL), math.floor((y0 + 1e-3) / CELL)
        i1, j1 = max(i0, math.floor((x1 - 1e-3) / CELL)), max(j0, math.floor((y1 - 1e-3) / CELL))
        if i0 == i1 and j0 == j1:
            got[i0, j0].append(g)
            continue
        if i1 - i0 >= j1 - j0:
            m = (i0 + i1 + 1) // 2 * CELL
            halves = (x0 - 1, y0 - 1, m, y1 + 1), (m, y0 - 1, x1 + 1, y1 + 1)
        else:
            m = (j0 + j1 + 1) // 2 * CELL
            halves = (x0 - 1, y0 - 1, x1 + 1, m), (x0 - 1, m, x1 + 1, y1 + 1)
        stack += [areas_only(shapely.intersection(g, shapely.box(*h))) for h in halves]


def acres(c):
    return sum(g.area for g in c.values()) / ACRE


def both(a, b):
    """acres that two sets of squares have in common"""
    k = [c for c in a if c in b]
    return float(shapely.area(shapely.intersection([a[c] for c in k], [b[c] for c in k])).sum()) / ACRE if k else 0.0


def join(*sets):
    out = collections.defaultdict(list)
    for s in sets:
        for c, g in s.items():
            out[c].append(g)
    return {c: areas_only(shapely.union_all(v)) if len(v) > 1 else v[0] for c, v in out.items()}


def less(a, b):
    out = {c: areas_only(shapely.difference(g, b[c])) if c in b else g for c, g in a.items()}
    return {c: g for c, g in out.items() if not g.is_empty}


# ---------- what is leased, was leased, and may be
def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def leases(src, status):
    out = []
    for name in sorted(glob.glob(os.path.join(src, '*-%s*.geojsonl.gz' % status))):
        if not os.path.basename(name).startswith(('oil_gas-', 'geothermal-')):
            continue
        with gzip.open(name, 'rt', encoding='utf-8') as fh:
            for line in fh:
                if '"st":"CO"' in line:
                    out.append(json.loads(line))
    return out


class Stage:
    """the records of one stage: shapes in longitude and latitude, properties, and the ground they cover"""
    def __init__(self, records):
        self.rows = [p for g, p in records]
        self.lonlat = [shape(g) for g, p in records]
        self.shapes = polygons(self.lonlat) if records else np.array([], dtype=object)
        self.ground = cells(self.shapes)


def stages(src, site):
    today = time.strftime('%Y-%m-%d', time.gmtime())
    current = leases(src, 'open')
    closed = leases(src, 'closed')
    for f in closed:
        # BLM writes the closing date over the effective date of some leases when it closes them, so the year of issue is lost
        if f['properties'].get('e') and f['properties'].get('e') == f['properties'].get('c'):
            del f['properties']['e']
    issued = {f['properties']['s'] for f in current} | {f['properties']['s'] for f in closed}
    sales = {r['id']: r for r in load(os.path.join(site, 'sale_data/sales.json'))['rows'] if r['state'] == 'CO'}
    results = [r for r in load(os.path.join(site, 'sale_data/results.json'))['rows'] if r['state'] == 'CO']
    drawn = load(os.path.join(site, 'sale_data/sale_shapes/index.json'))['sales']
    held = load(os.path.join(site, 'sale_data/review_shapes/index.json'))['sales']

    proposed, scheduled = [], set()
    for sid, sale in sales.items():
        path = os.path.join(site, 'sale_data/sale_shapes/%s.geojson' % sid)
        if drawn.get(sid) and os.path.exists(path) and sale['date'] and sale['date'] >= today and sid not in held:
            scheduled.add(sid)
            by = collections.defaultdict(list)
            for f in load(path)['features']:
                by[f['properties']['parcel']].append(shape(f['geometry']))
            for parcel, gs in by.items():
                proposed.append((shapely.union_all(shapely.make_valid(gs)).__geo_interface__, {'s': parcel, 'sale': sid, 'date': sale['date'], 'why': 'On a scheduled sale'}))
    review = []
    # sales with no results file are listed by lease serial, without a parcel number
    by_parcel = {(r['sale'], n): r for r in results for n in (r.get('parcel'), r.get('serial')) if n}
    for sid, h in held.items():
        if h['state'] != 'CO':
            continue
        by = collections.defaultdict(list)
        for f in load(os.path.join(site, 'sale_data/review_shapes/%s.geojson' % sid))['features']:
            by[f['properties']['parcel']].append((shape(f['geometry']), f['properties']))
        for parcel, gs in by.items():
            geom, p = shapely.union_all(shapely.make_valid([g for g, _ in gs])).__geo_interface__, gs[0][1]
            r = by_parcel.get((sid, parcel)) or by_parcel.get((sid, p.get('serial'))) or {}
            serial = p.get('serial') or r.get('serial') or ''
            review.append((geom, {'s': parcel, 'serial': serial, 'sale': sid, 'date': h['date'], 'sold': bool(p.get('sold')), 'n': r.get('lessee') or '',
                                  'a': r.get('acres'), 'total': r.get('total'), 'bid': r.get('bid_per_acre')}))
            if p.get('sold') and serial and serial not in issued:
                proposed.append((geom, {'s': parcel, 'serial': serial, 'sale': sid, 'date': h['date'], 'why': 'Sold, lease not in MLRS yet'}))

    table = load(os.path.join(site, 'sale_data/nominations/CO.json'))
    lands = {r[0]: dict(zip(table['columns'], r)) for r in table['rows']}
    # still open, and not on a scheduled sale: lands on one are in proposed
    waiting = lambda n: n['status'] in ('Pending', 'Submitted', 'Filed') and n['sale'] not in scheduled
    nominated = []
    for f in load(os.path.join(site, 'sale_data/nomination_shapes/CO.geojson'))['features']:
        n = lands.get(f['properties']['land'])
        if n and waiting(n):
            nominated.append((f['geometry'], {'s': n['land'], 'lld': n['lld'], 'county': n['county'], 'office': n['office'], 'a': n['acres'], 'filed': n['filed'],
                                              'status': n['status'], 'parcel': n['parcel'] or '', 'approx': f['properties']['approx']}))
    names = {'scheduled': [dict(id=s, date=sales[s]['date'], type=sales[s]['type'], parcels=sales[s]['parcels'], acres=sales[s]['acres'], stage=sales[s]['reason'] or sales[s]['status'],
                                notice=sales[s]['notice'], protest_end=sales[s]['protest_end']) for s in scheduled]}
    lr = lambda fs: [(f['geometry'], f['properties']) for f in fs]
    counts = {'nominated': len([1 for n in lands.values() if waiting(n)])}
    return {'historical': Stage(lr(closed)), 'current': Stage(lr(current)), 'proposed': Stage(proposed), 'nominated': Stage(nominated), 'review': Stage(review)}, names, counts


# ---------- habitat
def features(path, part):
    return [shape(f['geometry']) for f in load(path)['features'] if f.get('geometry') and sam.keep(part['layer'], part, f['properties'])]


def one_layer(args):
    path, part = args
    feats = features(path, part)
    return part['id'], cells(polygons(feats)) if feats else {}


def measure(hab, g):
    """acres of a habitat, and of it the acres in each stage's ground"""
    return dict({'habitat': acres(hab)}, **{k: both(hab, v) for k, v in g.items()})


def one_species(args):
    name, layers, ground, g, decades = args
    now = [l for l in layers if l['use'] != sam.PAST]
    key = join(*[ground[l['id']] for l in layers if l['use'] == sam.KEY])
    everywhere = join(*[ground[l['id']] for l in now or layers])
    basis = key or everywhere
    return {'name': name, 'group': sam.group(name), 'past': not now, 'key': rounded(measure(key, g)) if key else None, 'range': rounded(measure(everywhere, g)),
            'decades': [round(both(basis, d)) for d in decades],
            'layers': [{'id': l['id'], 'activity': l['activity'] or l['layer'], 'use': l['use'], 'm': rounded(measure(ground[l['id']], g))} for l in sorted(layers, key=lambda l: [sam.KEY, sam.RANGE, sam.PAST].index(l['use']))]}, key, everywhere


def rounded(m):
    return {k: round(v, 1) if v < 100 else round(v) for k, v in m.items()}


def hits(stage, habitats):
    """for each record, the numbers of the habitats it is in. habitats: a list of {square: shape}"""
    out = [[] for _ in stage.rows]
    if not len(stage.shapes):
        return out
    pieces, owner = [], []
    for n, h in enumerate(habitats):
        pieces += h.values()
        owner += [n] * len(h)
    owner = np.array(owner)
    tree = shapely.STRtree(pieces)
    pieces = np.array(pieces, dtype=object)
    shapely.prepare(pieces)
    size = shapely.area(stage.shapes) / ACRE
    for start in range(0, len(stage.shapes), 500):
        part = stage.shapes[start:start + 500]
        rec, pc = tree.query(part, predicate='intersects')
        if not len(rec):
            continue
        ac = shapely.area(shapely.intersection(part[rec], pieces[pc])) / ACRE
        total = collections.defaultdict(float)
        for r, n, a in zip(rec, owner[pc], ac):
            total[int(r) + start, int(n)] += a
        for (r, n), a in total.items():
            if a >= TOUCH[0] or a >= TOUCH[1] * size[r] > 0:
                out[r].append((n, a))
    return [[n for n, a in sorted(v)] for v in out]


# ---------- tiles
def tile(job):
    """One PMTiles file. layers: {name in the file: [(lon/lat shape, properties)]}"""
    path, layers, maxzoom, keep = job
    args, tmp = [], []
    for name, features in layers.items():
        t = '%s.%s.geojsonl' % (path, name)
        tmp.append(t)
        with open(t, 'w', encoding='utf-8') as fh:
            for g, p in features:
                if g is None or g.is_empty:
                    continue
                g = shapely.transform(shapely.force_2d(shapely.segmentize(g, project.STEP)), lambda xy: np.round(np.column_stack(project.forward(xy[:, 0], xy[:, 1], ZONE)), 1))
                fh.write(json.dumps({'type': 'Feature', 'properties': p, 'geometry': shapely.geometry.mapping(g)}, separators=(',', ':')) + '\n')
        args += ['-L', '%s:%s' % (name, t)]
    subprocess.run(['tippecanoe', '-q', '-f', '-P', '-o', path, '-s', 'EPSG:3857', '-Z4', '-z%d' % maxzoom, '--maximum-tile-bytes=700000', '-A', 'BLM MLRS and NFLSS; Colorado Parks and Wildlife']
                   + (['--coalesce-densest-as-needed', '--extend-zooms-if-still-dropping'] if keep else ['--coalesce-densest-as-needed', '--simplification=4']) + args, check=True)
    for t in tmp:
        os.remove(t)
    return os.path.getsize(path)


def habitat_tile(args):
    src, part, out = args
    fs = [(g, {}) for g in features(src, part)]
    return tile((out, {'habitat': fs}, 11, False)) if fs else 0


def main():
    src, cpw, site, out = sys.argv[1:5]
    os.makedirs(os.path.join(out, 'tiles'), exist_ok=True)
    began = time.time()
    say = lambda t: print('%5.0f s  %s' % (time.time() - began, t), flush=True)

    stage, names, counts = stages(src, site)
    say('lease records read')
    g = {k: stage[k].ground for k in ('historical', 'current', 'proposed', 'nominated')}
    g['ever'] = join(g['historical'], g['current'])
    g['past_only'] = less(g['historical'], g['current'])                              # was leased, is not now
    g['added'] = less(join(g['proposed'], g['nominated']), g['current'])              # may be leased, is not now
    g['future'] = join(g['current'], g['added'])                                      # if all of it is leased and nothing ends
    g['first_time'] = less(g['added'], g['historical'])                               # of what may be added, never leased before
    every = list(zip(stage['historical'].rows, stage['historical'].shapes)) + list(zip(stage['current'].rows, stage['current'].shapes))
    year = lambda p: int((p.get('e') or '0')[:4])
    decades = [cells([s for p, s in every if d <= year(p) < d + 10]) for d in DECADES]
    say('ground joined')

    index = load(os.path.join(cpw, 'layers.json'))
    use, skipped = [], []
    for l in index['layers']:
        parts = sam.read(l['name'])
        if parts[0]['use'] == sam.SKIP or l['geometry'] != 'esriGeometryPolygon' or not l['features']:
            skipped.append({'name': l['name'], 'why': 'no shapes' if not l['features'] else 'lines, not areas' if l['geometry'] != 'esriGeometryPolygon' else 'not habitat'})
            continue
        if not parts[0]['activity']:
            print('::warning::The layer name "%s" is new to species.py and was taken as range.' % l['name'])
        for n, p in enumerate(parts):
            use.append(dict(p, id='%d%s' % (l['id'], 'abcdef'[n] if len(parts) > 1 else ''), layer=l['name'], path=os.path.join(cpw, '%d.geojson' % l['id'])))
    with concurrent.futures.ProcessPoolExecutor() as pool:
        ground = dict(pool.map(one_layer, [(l['path'], l) for l in use]))
        say('%d habitat layers cut' % len(use))
        by = collections.defaultdict(list)
        for l in use:
            by[l['species']].append(l)
        species, habitats = [], []
        # a species with nothing but historic range is still shown, marked as such
        jobs = [(name, by[name], {l['id']: ground[l['id']] for l in by[name]}, g, decades) for name in sorted(by)]
        for one, key, everywhere in pool.map(one_species, jobs):
            species.append(one)
            habitats += [key, everywhere]
        say('%d species measured' % len(species))

        stamp = time.strftime('%Y%m%d%H%M', time.gmtime())
        jobs = [(l['path'], l, os.path.join(out, 'tiles', 'h%s-%s.pmtiles' % (l['id'], stamp))) for l in use]
        size = sum(pool.map(habitat_tile, jobs))
    say('habitat tiles, %.0f MB' % (size / 1e6))

    split = {k: [([n // 2 for n in v if n % 2 == 0], [n // 2 for n in v if n % 2]) for v in hits(stage[k], habitats)] for k in stage}
    say('records matched to habitat')
    table = {r['s']: r for r in load(os.path.join(site, 'lease_data/leases/CO.json'))}

    def rows(k, cols):
        """[...the columns, species with key habitat there, species with only range there]"""
        return [[c(p) for c in cols] + [a, [n for n in b if n not in a]] for p, (a, b) in zip(stage[k].rows, split[k])]
    v = lambda name: lambda p: p.get(name) if p.get(name) is not None else ''
    t = lambda name: lambda p: (table.get(p['s']) or {}).get(name) or ''
    files = {
        'current': (['serial', 'legacy', 'county', 'office', 'lessee', 'acres', 'effective', 'expires', 'status', 'key', 'range'],
                    rows('current', [v('s'), v('l'), t('co'), t('fo'), t('n'), v('a'), v('e'), v('x'), lambda p: 'Producing' if p.get('p') else p.get('d') or ''])),
        'historical': (['serial', 'legacy', 'type', 'acres', 'effective', 'closed', 'key', 'range'], rows('historical', [v('s'), v('l'), v('t'), v('a'), v('e'), v('c')])),
        'proposed': (['parcel', 'serial', 'sale', 'date', 'stage', 'acres', 'key', 'range'], []),
        'nominated': (['land', 'legal', 'county', 'office', 'acres', 'filed', 'status', 'parcel', 'approx', 'key', 'range'],
                      rows('nominated', [v('s'), v('lld'), v('county'), v('office'), v('a'), v('filed'), v('status'), v('parcel'), v('approx')])),
        'review': (['parcel', 'serial', 'sale', 'date', 'sold', 'lessee', 'acres', 'bid', 'total', 'key', 'range'],
                   rows('review', [v('s'), v('serial'), v('sale'), v('date'), v('sold'), v('n'), v('a'), v('bid'), v('total')]))}
    drawn = [round(a, 1) for a in shapely.area(stage['proposed'].shapes) / ACRE] if stage['proposed'].rows else []
    files['proposed'] = (files['proposed'][0], [[p['s'], p.get('serial', ''), p['sale'], p['date'], p['why'], a, k, [n for n in b if n not in k]]
                                               for p, a, (k, b) in zip(stage['proposed'].rows, drawn, split['proposed'])])
    for k, (cols, r) in files.items():
        with open(os.path.join(out, k + '.json'), 'w', encoding='utf-8') as fh:
            json.dump({'columns': cols, 'rows': r}, fh, ensure_ascii=False, separators=(',', ':'))

    # u is the record's place in its file, by which the page picks what the map shows; k is the species with key habitat there, for the page that has no file open
    layers = {}
    for k in ('historical', 'current', 'proposed', 'nominated', 'review'):
        layers[k] = [(s, {a: b for a, b in {'u': u, 's': p['s'], 'l': p.get('serial') or p.get('l') or '', 'e': p.get('e') or p.get('date') or p.get('filed') or '', 'c': p.get('c') or '', 'd': p.get('why') or p.get('d') or p.get('status') or '',
                             'sale': p.get('sale') or '', 'a': p.get('a'), 'k': ' '.join(map(str, a_)), 'r': len([n for n in b_ if n not in a_])}.items() if b not in ('', None)})
                     for u, (s, p, (a_, b_)) in enumerate(zip(stage[k].lonlat, stage[k].rows, split[k]))]
    lease_file = 'leases-%s.pmtiles' % stamp
    size = tile((os.path.join(out, 'tiles', lease_file), layers, 12, True))
    say('lease tiles, %.0f MB' % (size / 1e6))

    ix = load(os.path.join(src, 'index.json'))
    total = {k: {'records': len(stage[k].rows), 'acres': round(acres(stage[k].ground))} for k in ('historical', 'current', 'proposed', 'nominated')}
    total['nominated']['listed'] = counts['nominated']
    total['historical']['dated'] = sum(1 for p in stage['historical'].rows if year(p))
    total['historical']['closing_dated'] = sum(1 for p in stage['historical'].rows if p.get('c'))
    for k in ('ever', 'past_only', 'added', 'future', 'first_time'):
        total[k] = {'acres': round(acres(g[k]))}
    with open(os.path.join(out, 'assess.json'), 'w', encoding='utf-8') as fh:
        json.dump({'as_of': {'leases': ix['as_of'], 'sales': load(os.path.join(site, 'sale_data/sales.json'))['as_of'], 'habitat': index['fetched'], 'habitat_edited': max(l['edited'] or '' for l in index['layers'])},
                   'state_acres': STATE_ACRES, 'totals': total, 'decades': DECADES, 'decade_acres': [round(acres(d)) for d in decades], 'species': species, 'skipped': skipped,
                   'sales': names['scheduled'], 'tiles': {'leases': lease_file, 'habitat': {l['id']: 'h%s-%s.pmtiles' % (l['id'], stamp) for l in use}}}, fh, ensure_ascii=False, separators=(',', ':'))
    say('done')


if __name__ == '__main__':
    main()
