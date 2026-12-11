#!/usr/bin/env python3
"""Rebuild the data behind redstonegis.com/FireCost from the live WFIGS services.

Writes fires.json, lite.json, timeline.json, asof.json and data/*.json into the output folder given on the command line.
Fires: every 2026 wildfire in WFIGS. Those with a reported cost above zero or 500 acres or more go to fires.json with
their full record; the rest go to lite.json as compact columns. Any fire with a mapped perimeter gets its time series.
Stops with an error, writing nothing useful, if the services return too little to trust.
"""
import json, math, os, shutil, sys, time, urllib.parse, urllib.request
import shapely
from shapely.geometry import mapping, shape

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
BASE = 'https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/'
INCID = BASE + 'WFIGS_Incident_Locations/FeatureServer/0/query'
PERIM = BASE + 'WFIGS_Daily_Perimeters_Public/FeatureServer/0/query'
YEAR = 2026
DAY = 864e5
I_FIELDS = ('IncidentName,UniqueFireIdentifier,FireDiscoveryDateTime,ContainmentDateTime,FireOutDateTime,IncidentSize,DiscoveryAcres,'
            'EstimatedCostToDate,EstimatedFinalCost,POOState,POOCounty,POOLandownerCategory,POOLandownerKind,POOJurisdictionalAgency,'
            'FireCause,FireCauseGeneral,FireCauseSpecific,TotalIncidentPersonnel,IncidentManagementOrganization,IncidentComplexityLevel,'
            'IncidentShortDescription,CpxName,ModifiedOnDateTime_dt,PercentContained')
P_FIELDS = ('OBJECTID,attr_UniqueFireIdentifier,poly_FeatureCategory,poly_GISAcres,attr_ModifiedOnDateTime_dt,attr_EstimatedCostToDate,'
            'attr_PercentContained,attr_TotalIncidentPersonnel,attr_Fatalities')


def post(url, params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data, {'User-Agent': 'redstonegis-firecost-refresh'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                out = json.load(r)
            if 'error' in out:
                raise RuntimeError(out['error'])
            return out
        except Exception as e:  # noqa: BLE001
            print('   retry', attempt + 1, str(e)[:160], flush=True)
            time.sleep(6 * (attempt + 1))
    raise SystemExit('WFIGS did not answer after repeated tries; leaving the published data as it is.')


def pages(url, where, fields, size, **extra):
    offset = 0
    while True:
        out = post(url, dict(where=where, outFields=fields, outSR=4326, f='geojson', orderByFields='OBJECTID',
                             returnGeometry='true', resultOffset=offset, resultRecordCount=size, **extra))
        feats = out.get('features', [])
        yield from feats
        more = out.get('exceededTransferLimit') or (out.get('properties') or {}).get('exceededTransferLimit')
        if not feats or not (more or len(feats) == size):
            return
        offset += len(feats)


def ms(v):
    """Epoch milliseconds, or None for missing or impossible dates (the source has a few typos such as year 5202)."""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    return v if 1.7e12 < v < 1.83e12 else None


def s(v):
    if v is None:
        return None
    v = str(v).strip()
    return v or None


def n(v, d=None):
    try:
        v = float(v)
        return d if math.isnan(v) else v
    except (TypeError, ValueError):
        return d


def rnd(c):
    return [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 5), round(c[1], 5)]


def poly(geom):
    """A clean polygon, or None when the source shape cannot be repaired."""
    try:
        return _poly(geom)
    except Exception as e:  # noqa: BLE001
        print('   skipped a bad perimeter shape:', str(e)[:100], flush=True)
        return None


def _poly(geom):
    """A valid polygon geometry, or None."""
    if not geom:
        return None
    g = shape(geom)
    if not g.is_valid:
        g = shapely.make_valid(g)
    if g.geom_type == 'GeometryCollection':
        parts = [x for x in g.geoms if x.geom_type in ('Polygon', 'MultiPolygon')]
        g = shapely.unary_union(parts) if parts else None
    if g is None or g.is_empty or g.geom_type not in ('Polygon', 'MultiPolygon'):
        return None
    return g


def build_fire(f, recs):
    """Time steps, perimeters and active edges for one fire, from its perimeter records."""
    rows = []
    lat0 = math.radians(f['lat'])
    for p, g in recs:
        t = ms(p.get('attr_ModifiedOnDateTime_dt'))
        if t is None or g is None:
            continue
        a = n(p.get('poly_GISAcres'))
        if a is None or a <= 0:
            a = shapely.area(g) * (111320 ** 2) * math.cos(lat0) / 4046.8564
        rows.append((t, a, g, p))
    if not rows:
        return None
    rows.sort(key=lambda r: r[0])
    disc = f['disc'] or rows[0][0] - 3600000
    steps = [dict(t=disc, a=round(f['da'] or 0, 1), c=None, g=-1)]
    geoms, kept_a, cmax, last_t = [], 0, None, disc
    days = {}
    for r in rows:
        days.setdefault(int(r[0] // DAY), []).append(r)
    for day in sorted(days):
        grp = days[day]
        costs = [c for c in (n(r[3].get('attr_EstimatedCostToDate')) for r in grp) if c and c > 0]
        if costs:
            cmax = max(cmax or 0, max(costs))
        t, a, g, p = grp[-1]
        # keep the last perimeter of each UTC day, and only when it grew: shrinking records are remaps or errors
        if (a >= kept_a * 1.0005 or not geoms) and (a >= kept_a or not geoms):
            kept_a = a
            geoms.append(g)
        t = max(t, last_t + 3600000)
        last_t = t
        st = dict(t=t, a=round(kept_a, 1), c=cmax, g=len(geoms) - 1)
        pc, pe = n(p.get('attr_PercentContained')), n(p.get('attr_TotalIncidentPersonnel'))
        if pc is not None:
            st['pc'] = round(pc)
        if pe:
            st['p'] = int(pe)
        prev = steps[-1]
        if len(steps) > 1 and prev['g'] == st['g'] and prev['c'] == st['c'] and prev.get('p') == st.get('p') and prev.get('pc') == st.get('pc'):
            continue
        steps.append(st)
    if f['cost'] and steps[-1]['c'] != f['cost']:
        if f['mod'] and f['mod'] > steps[-1]['t'] + DAY / 2:
            st = dict(steps[-1])
            st.update(t=f['mod'], c=f['cost'], late=1)
            st.pop('p', None)
            if f['pc'] is not None:
                st['pc'] = round(f['pc'])
            steps.append(st)
        else:
            steps[-1]['c'] = f['cost']
    fin_m = math.sqrt(max(kept_a, 1) * 4046.86)
    tol = min(60, max(6, fin_m / 500)) / 111320
    fine = [shapely.simplify(g, tol / 3, preserve_topology=True) for g in geoms]
    dd = max(10 / 111320, tol)
    act = []
    # active edge: the part of each perimeter that is not on the previous perimeter
    for i in range(1, len(geoms)):
        try:
            a = shapely.difference(shapely.boundary(fine[i]), shapely.buffer(shapely.boundary(fine[i - 1]), dd, quad_segs=2))
            parts = [x for x in shapely.get_parts(a) if x.geom_type == 'LineString' and x.length >= 2 * dd]
        except Exception:  # noqa: BLE001
            parts = [x for x in shapely.get_parts(shapely.boundary(fine[i])) if x.geom_type in ('LineString', 'LinearRing')]
        if parts:
            m = mapping(shapely.simplify(shapely.multilinestrings([shapely.LineString(x.coords) for x in parts]), tol))
            act.append(dict(type='Feature', properties=dict(g=i), geometry=dict(type=m['type'], coordinates=rnd(m['coordinates']))))
    per, bb = [], None
    for i, g in enumerate(geoms):
        g2 = shapely.simplify(g, tol, preserve_topology=True)
        if not g2.is_valid:
            g2 = shapely.make_valid(g2)
        if g2.geom_type == 'GeometryCollection':
            g2 = shapely.unary_union([x for x in g2.geoms if x.geom_type in ('Polygon', 'MultiPolygon')])
        if g2.is_empty:
            g2 = g
        b = g.bounds
        bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        m = mapping(g2)
        per.append(dict(type='Feature', properties=dict(g=i), geometry=dict(type=m['type'], coordinates=rnd(m['coordinates']))))
    return dict(steps=steps, per=per, act=act, pt=[f['lon'], f['lat']], bbox=[round(x, 5) for x in bb])


def main():
    t0 = time.time()
    where = (f"IncidentTypeCategory='WF' AND FireDiscoveryDateTime >= TIMESTAMP '{YEAR}-01-01 00:00:00' "
             f"AND FireDiscoveryDateTime < TIMESTAMP '{YEAR + 1}-01-01 00:00:00' ")
    fires, seen = [], set()
    for ft in pages(INCID, where, I_FIELDS, 2000):
        p, g = ft['properties'], ft.get('geometry')
        u = s(p.get('UniqueFireIdentifier'))
        if not u or u in seen or not g or g.get('type') != 'Point':
            continue
        seen.add(u)
        lon, lat = g['coordinates'][:2]
        fires.append(dict(id=u, name=s(p.get('IncidentName')), st=(s(p.get('POOState')) or '')[-2:], disc=ms(p.get('FireDiscoveryDateTime')),
                          lon=round(lon, 5), lat=round(lat, 5), po=1, ac=round(n(p.get('IncidentSize'), 0), 1),
                          cost=n(p.get('EstimatedCostToDate'), 0) or None, fin=n(p.get('EstimatedFinalCost'), 0) or None,
                          cnty=s(p.get('POOCounty')), own=s(p.get('POOLandownerCategory')), kind=s(p.get('POOLandownerKind')),
                          ag=s(p.get('POOJurisdictionalAgency')), c1=s(p.get('FireCause')), c2=s(p.get('FireCauseGeneral')),
                          c3=s(p.get('FireCauseSpecific')), cont=ms(p.get('ContainmentDateTime')), out=ms(p.get('FireOutDateTime')),
                          pers=int(n(p.get('TotalIncidentPersonnel'), 0)) or None, org=s(p.get('IncidentManagementOrganization')),
                          cx=s(p.get('IncidentComplexityLevel')), desc=s(p.get('IncidentShortDescription')), cpx=s(p.get('CpxName')),
                          mod=ms(p.get('ModifiedOnDateTime_dt')), da=n(p.get('DiscoveryAcres')), pc=n(p.get('PercentContained')), fat=None))
    everyone = fires
    total = sum(f['cost'] or 0 for f in everyone)
    fires = [f for f in everyone if f['cost'] or f['ac'] >= 500]
    lite = [f for f in everyone if not (f['cost'] or f['ac'] >= 500)]
    print(f'incidents {len(everyone)}, with a cost or 500 acres {len(fires)}, cost ${total:,.0f}, {round(time.time() - t0)} s', flush=True)
    # December 11, 2026: 40,019 wildfires, 1,825 of them with a cost or 500 acres, $4.30 billion.
    # Far less than that means a bad answer, not a real change.
    if len(everyone) < 25000 or len(fires) < 1500 or total < 3.5e9:
        raise SystemExit('Too few fires or too little cost came back; leaving the published data as it is.')
    fires.sort(key=lambda f: (-(f['cost'] or 0), -f['ac'], f['id']))
    lite.sort(key=lambda f: (-f['ac'], f['id']))

    raw, by_id = {}, {f['id']: f for f in everyone}
    # which of the smaller fires have a mapped perimeter at all
    stats = json.dumps([dict(statisticType='count', onStatisticField='OBJECTID', outStatisticFieldName='n')])
    have, off = set(), 0
    while True:
        out = post(PERIM, dict(where=f"attr_UniqueFireIdentifier LIKE '{YEAR}-%' AND poly_FeatureCategory LIKE 'Wildfire%'", f='json',
                               groupByFieldsForStatistics='attr_UniqueFireIdentifier', outStatistics=stats, resultOffset=off, resultRecordCount=2000))
        feats = out.get('features', [])
        have.update(ft['attributes'].get('attr_UniqueFireIdentifier') for ft in feats)
        off += len(feats)
        if not feats or not out.get('exceededTransferLimit'):
            break
    small_ids = [f['id'] for f in lite if f['id'] in have]
    print(f'fires with a perimeter record {len(have)}, of the smaller fires {len(small_ids)}', flush=True)
    nbig = len(fires)
    ids = [f['id'] for f in fires]
    work = [ids[i:i + 40] for i in range(0, len(ids), 40)] + [small_ids[i:i + 150] for i in range(0, len(small_ids), 150)]
    nrec, ndone = 0, 0
    for chunk in work:
        i = ndone
        ndone += len(chunk)
        inlist = ','.join("'" + u.replace("'", "''") + "'" for u in chunk)
        recs = {}
        for ft in pages(PERIM, f'attr_UniqueFireIdentifier IN ({inlist})', P_FIELDS, 100 if len(chunk) <= 40 else 400, maxAllowableOffset=0.00004, geometryPrecision=6):
            p = ft['properties']
            u = p.get('attr_UniqueFireIdentifier')
            if u not in by_id or not str(p.get('poly_FeatureCategory') or '').startswith('Wildfire'):
                continue
            nrec += 1
            f = by_id[u]
            fat, pe = n(p.get('attr_Fatalities'), 0), n(p.get('attr_TotalIncidentPersonnel'), 0)
            if fat:
                f['fat'] = max(f['fat'] or 0, int(fat))
            if pe:
                f['pers'] = max(f['pers'] or 0, int(pe))
            recs.setdefault(u, []).append((p, poly(ft.get('geometry'))))
        for u, rs in recs.items():
            try:
                d = build_fire(by_id[u], rs)
            except Exception as e:  # noqa: BLE001
                print('   skipped the perimeters of', u, str(e)[:100], flush=True)
                d = None
            if d:
                raw[u] = d
        print(f'perimeters: fires {ndone}/{len(ids) + len(small_ids)}, records {nrec}, mapped {len(raw)}, {round(time.time() - t0)} s', flush=True)
    if sum(1 for u in ids if u in raw) < 800:
        raise SystemExit('Too few fires came back with perimeters; leaving the published data as it is.')

    data_dir = os.path.join(OUT, 'data')
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(data_dir)
    out, cur, size, nb = [], {}, 0, 0
    tl, day0 = {}, 1767225600000  # 2026-01-01 UTC

    def flush():
        nonlocal cur, size, nb
        if cur:
            json.dump(cur, open(os.path.join(data_dir, f'b{nb}.json'), 'w'), separators=(',', ':'))
            nb += 1
            cur, size = {}, 0

    for f in fires + lite:
        d = raw.get(f['id'])
        full = f
        f = {k: v for k, v in f.items() if v is not None}
        full['f'] = None
        if d:
            text = json.dumps(d, separators=(',', ':'))
            f['n'], f['ng'] = len(d['steps']), len(d['per'])
            # season timeline for the overview map: day number, acres, cost at each change, last reading of a day wins
            byday = {}
            for st in d['steps']:
                byday[max(0, int((st['t'] - day0) // DAY))] = (int(round(st['a'] or 0)), int(round(st['c'] or 0)))
            flat, last = [], None
            for dd in sorted(byday):
                if byday[dd] != last:
                    flat += [dd, byday[dd][0], byday[dd][1]]
                    last = byday[dd]
            tl[f['id']] = flat
            if len(text) > 150e3:
                open(os.path.join(data_dir, f['id'] + '.json'), 'w').write(text)
                f['f'] = -1
            else:
                if size + len(text) > 700e3:
                    flush()
                cur[f['id']] = d
                size += len(text)
                f['f'] = nb
            full['f'] = f['f']
        out.append(f)
    flush()
    out, small = out[:nbig], lite
    # the smaller fires as compact columns: id without the year, minutes since January 1, cause as a letter
    m0 = day0 // 60000
    mins = lambda t: None if t is None else int(t // 60000 - m0)  # noqa: E731
    cols = dict(
        id=[f['id'][5:] if f['id'].startswith(f'{YEAR}-') else '=' + f['id'] for f in small],
        name=[f['name'] or '' for f in small], st=[f['st'] for f in small], cnty=[f['cnty'] or '' for f in small],
        lat=[round(f['lat'], 4) for f in small], lon=[round(f['lon'], 4) for f in small],
        disc=[mins(f['disc']) for f in small], end=[mins(f['cont'] or f['out'] or f['mod']) for f in small],
        ac=[f['ac'] for f in small], da=[round(f['da'], 1) if f['da'] else 0 for f in small],
        c1=[(f['c1'] or '?')[0] for f in small], f=[-2 if f['f'] is None else f['f'] for f in small],
        fat=[f['fat'] or 0 for f in small] if any(f['fat'] for f in small) else None)
    json.dump({k: v for k, v in cols.items() if v is not None}, open(os.path.join(OUT, 'lite.json'), 'w'), separators=(',', ':'))
    json.dump(out, open(os.path.join(OUT, 'fires.json'), 'w'), separators=(',', ':'))
    json.dump(dict(t0=day0, f=tl), open(os.path.join(OUT, 'timeline.json'), 'w'), separators=(',', ':'))
    json.dump(dict(t=int(time.time() * 1000), fires=len(out), mapped=len(raw), cost=total, all=len(everyone), acres=round(sum(f['ac'] for f in everyone))), open(os.path.join(OUT, 'asof.json'), 'w'))
    mb = sum(os.path.getsize(os.path.join(data_dir, x)) for x in os.listdir(data_dir)) / 1e6
    top = out[0]
    print(f'DONE all fires {len(everyone)}, lite.json {os.path.getsize(os.path.join(OUT, "lite.json")) / 1e6:.1f} MB, detailed fires {len(out)}, mapped {len(raw)}, bundles {nb}, data files {len(os.listdir(data_dir))}, {mb:.1f} MB, '
          f'costliest {top["name"]} ${top.get("cost", 0):,.0f}, {round(time.time() - t0)} s')
    for u in ('2026-COSJF-000536', '2026-WAOWF-260406'):
        if u in raw:
            d = raw[u]
            print('  check', u, 'steps', len(d['steps']), 'perimeters', len(d['per']), 'active edges', len(d['act']), 'last', d['steps'][-1])


if __name__ == '__main__':
    main()
