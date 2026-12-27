"""Canals, aqueducts and tunnels for the "moving water" section of redstonegis.com/coloradoriver (moving.json and four CSVs).

    python build_moving.py <repo>/coloradoriver/data <folder for the raw downloads>

Needs map.json from build_map.py and law.json from build_law.py. Needs: pip install geopandas pandas openpyxl
Sources: lines from the USGS National Hydrography Dataset; canal flow from USGS gages; the Metropolitan and Imperial
figures from Reclamation's yearly Lower Basin accounting; water sent out of the Upper Basin from its Consumptive Uses and
Losses workbook; tunnels from the sources named beside each one in TUNNELS.
"""
import hashlib, io, json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import geopandas as gpd, numpy as np, pandas as pd, shapely
from shapely.geometry import Point, mapping, shape
from shapely.ops import linemerge, nearest_points, unary_union

out, raw = sys.argv[1], sys.argv[2]; os.makedirs(raw, exist_ok=True)
NHD = 'https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer'
UPPER = 'https://bor.colorado.edu/public_web/DataTransfer/CUL/2025UCRSCUL/uppersystemCUL_1971-2025_v25.6_MajorTribSummary.xlsx'
land = json.load(open(f'{out}/map.json')); CRS = land['crs']
YEARS = range(2021, 2026)                                                    # the years averaged on the page

def get(url, name):
    f = os.path.join(raw, name)
    if not os.path.exists(f):
        for wait in (3, 10, 30, None):
            try: b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python'}), timeout=120).read(); break
            except Exception:
                if wait is None: raise
                time.sleep(wait)
        open(f, 'wb').write(b)
    return open(f, 'rb').read()
def nhd(layer, where, fields, bbox=None):
    p = dict(where=where, outFields=fields, outSR=4326, f='geojson', resultRecordCount=2000)
    if bbox: p |= dict(geometry=bbox, geometryType='esriGeometryEnvelope', inSR=4326, spatialRel='esriSpatialRelIntersects')
    u = f'{NHD}/{layer}/query?' + urllib.parse.urlencode(p)
    r = json.loads(get(u, 'nhd_' + hashlib.md5(u.encode()).hexdigest()[:12] + '.json'))['features']
    assert len(r) < 2000, 'more than one page: ' + where
    return gpd.GeoDataFrame.from_features(r, crs=4326).to_crs(CRS) if r else None
xy = lambda lon, lat: gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(CRS)[0]
def merged(gs):
    u = unary_union(shapely.force_2d(np.array(list(gs)))); return linemerge(u) if u.geom_type == 'MultiLineString' else u
water = unary_union([shape(f['geometry']).buffer(0) if k == 'lakes' else shape(f['geometry']) for k in ('rivers', 'lakes') for f in land[k]['features']])

# ---------- canals ----------
CANALS = {'aac': ("gnis_name IN ('All American Canal')", '-116.2,32.5,-114.3,33.0'), 'coach': ("gnis_name='Coachella Canal'", '-116.6,32.6,-114.6,34.0'),
          'cap': ("gnis_name='Central Arizona Project Aqueduct'", '-114.5,31.8,-110.8,34.5'), 'cra': ("gnis_name='Colorado River Aqueduct'", '-117.8,33.4,-114.0,34.5'),
          'sd': ("gnis_name='San Diego Aqueduct'", '-117.6,32.6,-116.7,34.0')}
def whole_line(g, most=12000):                                                # close the gaps where a canal runs in a pipe or tunnel the source leaves out
    while True:
        b = g.buffer(1); parts = [g.intersection(q) for q in b.geoms] if b.geom_type == 'MultiPolygon' else [g]
        if len(parts) == 1: return g
        parts.sort(key=lambda q: q.length); rest = unary_union(parts[1:]); a, c = nearest_points(parts[0], rest); d = a.distance(c); assert d < most, d
        print('  closed a gap of', round(d), 'm'); g = unary_union([g, shapely.LineString([a, c])])
lines = {}
for k, (w, b) in CANALS.items():
    g = merged(nhd(6, w, 'gnis_name,ftype', b).geometry)
    lines[k] = whole_line(shapely.simplify(g, 60)); print(k, round(g.length / 1609.344), 'miles')
def join(g, to, most):                                                       # carry a line on to the water or canal it starts from
    a, b = nearest_points(g, to); d = a.distance(b); assert d < most, d
    print('  joined over', round(d), 'm'); return unary_union([g, shapely.LineString([a, b])]) if d > 1 else g
for k, to in (('aac', water), ('cap', water), ('cra', water), ('coach', lines['aac']), ('sd', lines['cra'])): print(k, end=''); lines[k] = join(lines[k], to, 9000)

# ---------- tunnels ----------
T = nhd(6, "gnis_name IN ('Charles H Boustead Tunnel','Homestake Tunnel','Twin Lakes Reservoir and Canal Company Tunnel Number 1','Hoosier Pass Tunnel','Azotea Tunnel','Oso Tunnel','Blanco Tunnel')",
        'gnis_name', '-107.2,36.6,-105.4,40.5')
named = lambda *n: merged(T[T.gnis_name.isin(n)].geometry)
straight = lambda a, b: shapely.LineString([xy(*a), xy(*b)])
syar = xy(-111.3146, 40.118); lake = next(shape(f['geometry']) for f in land['lakes']['features'] if f['properties']['name'] == 'Strawberry Reservoir')
# id: line, west (intake) end where a stream has to be traced to the Colorado, outlet
TUN = {'adams': (straight((-105.8085, 40.2395), (-105.5784, 40.3276)), [(-105.808, 40.239)], (-105.5784, 40.3276)),
       'moffat': (straight((-105.7613, 39.8874), (-105.6461, 39.9023)), [(-105.7613, 39.8874)], (-105.6461, 39.9023)),
       'roberts': (straight((-106.0464, 39.6169), (-105.6758, 39.4603)), [], (-105.6758, 39.4603)),
       'homestake': (named('Homestake Tunnel'), [(-106.456, 39.357)], (-106.44, 39.287)),
       'boustead': (named('Charles H Boustead Tunnel'), [(-106.531, 39.245)], (-106.435, 39.278)),
       'twin': (named('Twin Lakes Reservoir and Canal Company Tunnel Number 1'), [(-106.615, 39.079)], (-106.54, 39.082)),
       'hoosier': (named('Hoosier Pass Tunnel'), [(-106.079, 39.381)], (-106.0778, 39.3603)),
       'sjc': (named('Azotea Tunnel', 'Oso Tunnel', 'Blanco Tunnel'), [(-106.811, 37.204), (-106.812, 37.077), (-106.737, 37.031)], (-106.6723, 36.8533)),
       'strawberry': (shapely.LineString([nearest_points(lake, syar)[0], syar]), [], (-111.3146, 40.118)),
       'duchesne': (None, [(-110.89, 40.6)], (-111.0027, 40.5924))}
FIELDS = 'GNIS_NAME,FTYPE,Hydroseq,DnHydroseq,LevelPathI'
def trace(p):
    """The stream from an intake down to water already on the map."""
    lon, lat = p; q = xy(lon, lat); d = .04
    f = nhd(4, "FTYPE<>'Pipeline'", FIELDS, f'{lon-d:.4f},{lat-d:.4f},{lon+d:.4f},{lat+d:.4f}')
    f = f[f.DnHydroseq > 0]; f = f.assign(d=f.distance(q)).sort_values('d').iloc[0]; print('  intake', p, f.GNIS_NAME, round(f.d), 'm off')
    start = nearest_points(f.geometry, q)[0]; net = {}; way = []; h = f.Hydroseq
    def load(w):
        g = nhd(4, w, FIELDS)
        if g is not None: net.update({r.Hydroseq: r for r in g.itertuples()})
    load(f'LevelPathI={int(f.LevelPathI)}')
    for _ in range(4000):
        if h not in net:
            r = nhd(4, f'Hydroseq={int(h)}', FIELDS); load(f'LevelPathI={int(r.LevelPathI.iloc[0])}')
        g = shapely.force_2d(net[h].geometry)
        if not way:                                                          # from the intake on, not the whole first reach
            m = linemerge(g) if g.geom_type != 'LineString' else g; g = shapely.ops.substring(m, m.project(start), m.length)
        way.append(g)
        if g.distance(water) < 90: break
        h = net[h].DnHydroseq
    else: raise SystemExit('never reached the river')
    return start, shapely.simplify(merged(way), 60)
feeders = {}
for k, (g, ins, o) in TUN.items():
    print(k); got = [trace(p) for p in ins]
    if g is None: g = shapely.LineString([got[0][0], xy(*o)])
    for s, w in got: g = unary_union([g, shapely.LineString([s, nearest_points(g, s)[0]])]) if g.distance(s) > 1 else g
    if not got: g = join(g, water, 1500)
    lines[k] = shapely.simplify(merged([g]) if g.geom_type == 'MultiLineString' else g, 30)
    print('  ', round(g.length / 1609.344, 1), 'miles of tunnel'); feeders[k] = [w for _, w in got]
# the check: every canal and tunnel is joined to the river, through the streams drawn with it
whole = unary_union([water.buffer(100), *[g.buffer(100) for g in lines.values()], *[w.buffer(100) for ws in feeders.values() for w in ws]])
big = max(whole.geoms, key=lambda q: q.area) if whole.geom_type == 'MultiPolygon' else whole
loose = [k for k, g in lines.items() if g.distance(big) > 1]; print('not joined to the Colorado:', loose); assert not loose

# ---------- canal flow by calendar year, acre-feet ----------
GAGES = {'aac': '09527500', 'cap': '09426650', 'cra': '09424150', 'pvid': '09429000', 'gila': '09522500', 'crit': '09428500'}
def gage(i):
    t = get(f'https://waterservices.usgs.gov/nwis/dv/?format=rdb&sites={i}&parameterCd=00060&statCd=00003&startDT=1900-01-01&endDT=2025-12-31', f'dv_{i}.rdb').decode()
    rows = [l.split('\t') for l in t.splitlines() if l and l[0] != '#']; c = next(j for j, n in enumerate(rows[0]) if n.endswith('00060_00003'))
    s = pd.Series({r[2]: r[c] for r in rows[2:]}); s = pd.to_numeric(s, errors='coerce').dropna(); y = s.index.str[:4].astype(int)
    n, v = s.groupby(y).size(), s.groupby(y).sum() * 86400 / 43560
    return v[n >= 360].round(-2)
with ThreadPoolExecutor(6) as ex: flow = dict(zip(GAGES, ex.map(gage, GAGES.values())))
# Reclamation's Colorado River Accounting and Water Use Reports, diversions; the aqueduct's gage stopped in September 2022
MWD = {2016: None, 2017: 679767, 2018: 891844, 2019: 540208, 2020: 818220, 2021: 1078121, 2022: 1129540, 2023: 663943, 2024: 960608, 2025: 812927}
CAP = {2021: 1357868, 2022: 957248, 2023: 818265, 2024: 883684, 2025: 906711}
IID = {2021: 2557242, 2022: 2577164, 2023: 2417024, 2024: 2311905, 2025: 2187165}   # consumptive use, Imperial Irrigation District
CVWD = {2021: 351904, 2022: 330387, 2023: 286590, 2024: 318380, 2025: 317762}       # consumptive use, Coachella Valley Water District
SNWA = {2021: 452993, 2022: 449273, 2023: 427734, 2024: 449333, 2025: 434422}       # diversions, Robert B. Griffith Water Project
for y, v in CAP.items(): assert abs(flow['cap'][y] - v) < 4000, ('CAP gage and account differ', y)
for y in range(2017, 2022): assert abs(flow['cra'][y] - MWD[y]) < 4000, ('Aqueduct gage and account differ', y)
for y in range(2022, 2026): flow['cra'][y] = round(MWD[y], -2)
flow['snwa'] = pd.Series(SNWA); law = json.load(open(f'{out}/law.json'))
m = next(p for p in law['parties'] if p['id'] == 'MX')['use']; flow['mex'] = pd.Series({m['y0'] + i: v * 1e6 for i, v in enumerate(m['v']) if v is not None})   # what counts toward the treaty
avg = lambda s: float(pd.Series(s).loc[list(YEARS)].mean())

# ---------- water sent out of the Upper Basin, by state ----------
r = pd.read_excel(io.BytesIO(get(UPPER, 'upper_cul.xlsx')), sheet_name='Summary', header=None, engine='openpyxl')
hdr = next(i for i in range(12) if r.iloc[i, 0] == 'USE TYPE'); yc = [c for c in r.columns if isinstance(r.iloc[hdr, c], (int, float)) and 1971 <= r.iloc[hdr, c] <= 2100]
a = next(i for i in range(len(r)) if str(r.iloc[i, 0]).startswith('Exports - Outside')); end = next(i for i in range(a, a + 20) if 'Grand Total' in ' '.join(map(str, r.iloc[i, :6])))
row = lambda i: pd.Series([float(r.iloc[i, c]) for c in yc], index=[int(r.iloc[hdr, c]) for c in yc])
state, exp = None, {}
for i in range(a + 2, end):
    if isinstance(r.iloc[i, 3], str): state = r.iloc[i, 3]
    if state and isinstance(r.iloc[i, 5], str): exp[state] = row(i)
assert abs(sum(exp.values()) - row(end)).max() < 1, 'states should add up'
E = pd.DataFrame({k: exp[n] for k, n in (('CO', 'Colorado'), ('NM', 'New Mexico'), ('UT', 'Utah'), ('WY', 'Wyoming'))}); E['all'] = row(end)

# ---------- the tunnels' volumes ----------
# Colorado's tunnels: the state's diversion records by structure, averaged over ten water years. "Total" is the state's yearly sum; for Boustead the
# gage's own record is used, because some years of the sum are incomplete.
TEN = range(2016, 2026)
DWR = {'adams': ('5104634', 'Total (Diversion)'), 'roberts': ('8000653', 'Total (Diversion)'), 'moffat': ('5104655', 'Total (Diversion)'), 'homestake': ('3704614', 'Total (Diversion)'),
       'boustead': ('1104615', ' S:X '), 'twin': ('3804617', 'Total (Diversion)'), 'hoosier': ('2304612', 'Total (Diversion)'), 'grand': ('0304601', 'Total (Diversion)')}
def state(k):
    i, kind = DWR[k]; q = f'https://dwr.state.co.us/Rest/GET/api/v2/structures/divrec/divrecyear/?format=json&pageSize=5000&wdid={i}'
    v = {int(r['dataMeasDate'][:4]): r['dataValue'] for r in json.loads(get(q, f'dwr_{i}.json'))['ResultList'] if kind in r['wcIdentifier']}
    return pd.Series([v[y] for y in TEN], index=list(TEN))                    # a missing year stops the script
S = pd.DataFrame({k: state(k) for k in DWR}); kaf = (S.mean() / 1000).round(1)
# id, name, ends at, built, miles, owner, and for tunnels outside the state's records the volume in thousand acre-feet a year and what it averages:
# Reclamation's Azotea Tunnel record (sjc) and Utah State University's fact sheet on Utah's exports (strawberry: Central Utah Project 45,000 and
# Strawberry Valley Project 61,500; duchesne)
T_ = [('adams', 'Adams Tunnel', 'Fort Collins, Loveland, Greeley and Boulder', 1947, 13.1, 'Colorado-Big Thompson Project (Reclamation and Northern Water)'),
      ('strawberry', 'Syar Tunnel, from Strawberry Reservoir', 'Utah Valley and Salt Lake City', 1996, None, 'Central Utah and Strawberry Valley projects', 106.5, 'long-run average'),
      ('sjc', 'San Juan-Chama tunnels', 'Albuquerque, Santa Fe and the middle Rio Grande', 1971, 26.5, 'Reclamation', 87.8, '2016–2025'),
      ('roberts', 'Roberts Tunnel, from Dillon Reservoir', 'Denver', 1962, 23.3, 'Denver Water'),
      ('boustead', 'Boustead Tunnel', 'Pueblo and Arkansas Valley farms', 1972, None, 'Fryingpan-Arkansas Project (Reclamation)'),
      ('moffat', 'Moffat Tunnel', 'Denver', 1936, None, 'Denver Water'),
      ('twin', 'Twin Lakes Tunnel', 'Colorado Springs, Pueblo and Arkansas Valley farms', 1936, 4, 'Twin Lakes Reservoir and Canal Company'),
      ('duchesne', 'Duchesne Tunnel', 'Provo and Salt Lake City', 1954, None, 'Provo River Project (Reclamation)', 28.2, 'long-run average'),
      ('homestake', 'Homestake Tunnel', 'Colorado Springs and Aurora', None, 5, 'Colorado Springs and Aurora'),
      ('grand', 'Grand River Ditch (an open ditch, not on the map)', 'Farms near Fort Collins', '1890–1936', None, 'Water Supply and Storage Company'),
      ('hoosier', 'Hoosier Pass Tunnel', 'Colorado Springs', 1951, 1.5, 'Colorado Springs')]
TUNNELS = [dict(zip(('id', 'name', 'to', 'built', 'miles', 'owner', 'kaf', 'years'), t if len(t) > 6 else (*t, float(kaf[t[0]]), f'{TEN[0]}–{TEN[-1]}'))) for t in T_]
TUNNELS.sort(key=lambda t: -t['kaf']); print(kaf.to_dict(), 'together', round(kaf.sum(), 1), 'against', round(E.CO.loc[2016:2025].mean() / 1000, 1), 'exported by Colorado')
assert {t['id'] for t in TUNNELS} - {'grand'} == set(TUN)

def rnd(o): return round(o / 10) * 10 if isinstance(o, float) else [rnd(x) for x in o] if isinstance(o, (list, tuple)) else o
ft = lambda p, g: {'type': 'Feature', 'properties': p, 'geometry': {'type': g.geom_type, 'coordinates': rnd(mapping(g)['coordinates'])}}
fc = lambda fs: {'type': 'FeatureCollection', 'features': fs}
ser = lambda s: dict(y0=int(s.index[0]), v=[None if y not in s.index or pd.isna(s[y]) else round(float(s[y]) / 1e6, 4) for y in range(int(s.index[0]), int(s.index[-1]) + 1)])
AT = {'aac': (-114.4655, 32.8835), 'cap': (-114.1111, 34.2889), 'cra': (-114.1572, 34.3161), 'pvid': (-114.5119, 33.7316), 'gila': (-114.4501, 32.8712), 'crit': (-114.2766, 34.1678), 'snwa': (-114.80, 36.06), 'mex': (-114.7288, 32.7053)}
away = {'imperial': avg(IID) + avg(CVWD), 'mwd': avg(flow['cra']), 'upper': avg(E['all'])}
d = dict(years=[YEARS[0], YEARS[-1]], canals=fc([ft({'id': k}, lines[k]) for k in CANALS]), tunnels=fc([ft({'id': k}, lines[k]) for k in TUN]),
         feeders=fc([ft({'id': k}, w) for k, ws in feeders.items() for w in ws]), flow={k: ser(s.sort_index()) for k, s in flow.items()}, at=AT,
         recent={k: round(avg(s) / 1e6, 4) for k, s in flow.items()}, users={k: {'recent': round(avg(v)), 'last': v[2025]} for k, v in (('iid', IID), ('cvwd', CVWD), ('snwa', SNWA))},
         exports={k: ser(E[k]) for k in E}, away={k: round(v / 1e6, 4) for k, v in away.items()}, outlets={k: v[2] for k, v in TUN.items()}, tunnelUse=TUNNELS)
json.dump(d, open(f'{out}/moving.json', 'w'), separators=(',', ':'), allow_nan=False)
E.round().astype(int).rename(columns=dict(CO='colorado_af', NM='new_mexico_af', UT='utah_af', WY='wyoming_af', all='all_af')).rename_axis('year').to_csv(f'{out}/upper_basin_exports.csv')
pd.DataFrame(TUNNELS).assign(af=lambda t: (t.pop('kaf') * 1000).astype(int)).rename(columns=dict(name='tunnel', to='goes_to', af='acre_feet_a_year')).drop(columns='id').to_csv(f'{out}/tunnels.csv', index=False)
S.round().astype(int).add_suffix('_af').rename_axis('water_year').to_csv(f'{out}/colorado_tunnels_by_year.csv')
C = pd.DataFrame(flow).sort_index().round().astype('Int64').rename_axis('year'); C.columns = [{'aac': 'all_american_canal_below_pilot_knob', 'cap': 'central_arizona_project', 'cra': 'colorado_river_aqueduct', 'pvid': 'palo_verde_canal', 'gila': 'gila_gravity_main_canal', 'crit': 'colorado_river_indian_reservation_canal', 'snwa': 'southern_nevada_lake_mead_intake', 'mex': 'delivered_to_mexico'}[c] + '_af' for c in C]
C.to_csv(f'{out}/lower_canals.csv')
print({k: round(v) for k, v in away.items()}, 'all', round(sum(away.values()))); print(d['recent'], os.path.getsize(f'{out}/moving.json'))
