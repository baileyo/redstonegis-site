"""Build the web files for usa_lands/water.html from Combined/Western_Water_Rights.gpkg, the same way as
the parcels page (scripts/build_tiles.py, coarse_grid.py, years_json3.py in the GLO Parcels folder).

  python build_web.py json            water_coarse.json + water_years.json   (-> repo usa_lands/)
  python build_web.py tiles [ST ...]  water_tiles/<ST>[_n].pmtiles, layer 'rights', zoom 10-13 (-> uploaded by hand)
  python build_web.py manifest        water_tiles/manifest.json

Tiles are written on local disk first (GDAL's temporary SQLite fails on the mounted share), then copied.
Resumable: a state whose file is already in water_tiles/ is skipped. Stops after LIMIT seconds (default 100).
Usage on Claude's shell: CPL_TMPDIR=/tmp/tl python3 build_web.py tiles

Codes used in the tiles and JSON (the page has the same lists):
  k  kind of right: 0 Decreed, 1 Permit or certificate, 2 Claim, 3 Reserved (tribal or federal),
     4 Instream or reservation, 5 Registration, 6 Other
  s  status: 0 Active, 1 Pending, 2 Inactive, 3 Unknown
  w  source: 0 Surface, 1 Groundwater, 2 Spring, 3 Storage, 4 Other, 5 Unknown
"""
import os, sys, json, time, shutil, sqlite3
from datetime import date

T0 = time.time()
LIMIT = float(os.environ.get('LIMIT', 100))
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(HERE)                                   # D:\Water_Ownership\Web
GPKG = os.environ.get('GPKG', '/tmp/Western_Water_Rights.gpkg')
TILES = os.path.join(WEB, 'water_tiles')
TL = os.environ.get('TL', '/tmp/tl')                     # local scratch for GDAL (not the mounted share)

KINDS = ['Decreed', 'Permit or certificate', 'Claim', 'Reserved (tribal or federal)', 'Instream or reservation', 'Registration', 'Other']
STATUS = ['Active', 'Pending', 'Inactive', 'Unknown']
SOURCES = ['Surface', 'Groundwater', 'Spring', 'Storage', 'Other', 'Unknown']
Y0, Y1 = 1800, 2026             # bar graph and coarse grid: earlier dates count in 1800, later ones in 2026
STATES = ['AK', 'AZ', 'CA', 'CO', 'ID', 'MT', 'NM', 'NV', 'OR', 'UT', 'WA', 'WY']
SPLIT = {'MT': 3, 'UT': 2, 'AZ': 2, 'ID': 2, 'NM': 2, 'WY': 2}         # big states in west-to-east parts, so each fits in one call


def case(col, values, default):
    return 'CASE ' + col + ' ' + ' '.join(f"WHEN '{v}' THEN {i}" for i, v in enumerate(values)) + f' ELSE {default} END'


SEL = f"""SELECT fid, state, right_id, owner, priority_year, priority_date,
  {case('right_kind', KINDS, 6)} AS k, {case('status_class', STATUS, 3)} AS s, {case('water_source_type', SOURCES, 5)} AS w,
  right_type, use, source_name, flow_cfs, volume_af, record_url, lon, lat FROM water_rights"""


def db():
    con = sqlite3.connect(f'file:{GPKG}?mode=ro', uri=True)
    con.execute('PRAGMA temp_store = MEMORY')     # the shell's temp disk is too small for the GROUP BY
    return con


def yclamp(y):
    return 0 if not y else min(max(int(y), Y0), Y1)


def build_json():
    con = db()
    coarse = {}                  # (x, y, k, act) -> {year: n}
    years = {st: {'a': [[0] * (Y1 - Y0 + 1) for _ in KINDS], 'o': [[0] * (Y1 - Y0 + 1) for _ in KINDS],
                  'ua': [0] * len(KINDS), 'uo': [0] * len(KINDS)} for st in STATES}
    q = f"""SELECT state, CAST(floor(lon*10) AS INT), CAST(floor(lat*10) AS INT), {case('right_kind', KINDS, 6)},
            status_class = 'Active', priority_year, COUNT(*) FROM water_rights GROUP BY 1,2,3,4,5,6"""
    for st, x, y, k, act, yr, n in con.execute(q):
        yc = yclamp(yr)
        key = (x, y, k, act)
        d = coarse.setdefault(key, {})
        d[yc] = d.get(yc, 0) + n
        s = years[st]
        if yc:
            s['a' if act else 'o'][k][yc - Y0] += n
        else:
            s['ua' if act else 'uo'][k] += n
    # rows: [x, y, kind, active(1/0), undated, year0, n0, year1-year0, n1, ...]  (x, y in tenths of a degree)
    rows = []
    for (x, y, k, act), v in coarse.items():
        row = [x, y, k, act, v.pop(0, 0)]
        prev = 0
        for yr in sorted(v):
            row += [yr - prev, v[yr]]
            prev = yr
        rows.append(row)
    rows.sort(key=lambda r: (r[1], r[0], r[2], r[3]))
    with open(os.path.join(WEB, 'water_coarse.json'), 'w') as f:
        json.dump({'v': 1, 'cell': 0.1, 'kinds': KINDS, 'rows': rows}, f, separators=(',', ':'))
    with open(os.path.join(WEB, 'water_years.json'), 'w') as f:
        json.dump({'y0': Y0, 'y1': Y1, 'kinds': KINDS, 'built': str(date.today()), 'states': years}, f, separators=(',', ':'))
    tot = sum(sum(r[6::2]) + r[4] for r in rows)
    print('coarse', len(rows), 'rows', tot, 'points', os.path.getsize(os.path.join(WEB, 'water_coarse.json')), 'bytes')
    print('years', os.path.getsize(os.path.join(WEB, 'water_years.json')), 'bytes')


def build_tiles(only):
    import pandas as pd, geopandas as gpd, pyogrio
    os.makedirs(TILES, exist_ok=True)
    os.makedirs(TL, exist_ok=True)
    con = db()
    for st in STATES:
        if only and st not in only:
            continue
        k = SPLIT.get(st, 1)
        names = [f'{st}.pmtiles'] if k == 1 else [f'{st}_{i + 1}.pmtiles' for i in range(k)]
        if all(os.path.isfile(os.path.join(TILES, n)) for n in names):
            continue
        if time.time() - T0 > LIMIT:
            print('stopping; re-run', flush=True)
            sys.exit(0)
        df = pd.read_sql_query(SEL + ' WHERE state = ?', con, params=(st,))
        cut = [df.lon.quantile(i / k) for i in range(k + 1)]
        cut[0] -= 1
        cut[-1] += 1
        for i, name in enumerate(names):
            tgt = os.path.join(TILES, name)
            if os.path.isfile(tgt):
                continue
            if time.time() - T0 > LIMIT + 60:
                print('stopping inside state; re-run', flush=True)
                sys.exit(0)
            d = df[(df.lon > cut[i]) & (df.lon <= cut[i + 1])].copy()
            out = pd.DataFrame({
                'fid': d.fid.astype('int32'), 'st': d.state, 'id': d.right_id.fillna(''), 'o': d.owner.fillna('').str[:60],
                'y': d.priority_year.fillna(0).astype('int16'), 'd': d.priority_date.fillna(''),
                'k': d.k.astype('int16'), 's': d.s.astype('int16'), 'w': d.w.astype('int16'),
                't': d.right_type.fillna('').str[:40], 'u': d.use.fillna('').str[:60], 'n': d.source_name.fillna('').str[:50],
                'q': pd.to_numeric(d.flow_cfs).astype('float64').round(3), 'v': pd.to_numeric(d.volume_af).astype('float64').round(2), 'r': d.record_url.fillna('')})
            g = gpd.GeoDataFrame(out, geometry=gpd.points_from_xy(d.lon, d.lat), crs=4326).to_crs(3857)
            loc = os.path.join(TL, name)
            if os.path.exists(loc):
                os.remove(loc)
            pyogrio.write_dataframe(g, loc, driver='PMTiles', layer='rights', MINZOOM=10, MAXZOOM=13,
                                    MAX_SIZE=3000000, MAX_FEATURES=1000000)
            shutil.copyfile(loc, tgt + '.part')
            os.replace(tgt + '.part', tgt)
            os.remove(loc)
            print(st, name, len(g), round(os.path.getsize(tgt) / 1e6, 1), 'MB', round(time.time() - T0), 's', flush=True)
    print('ALL TILES DONE', flush=True)


def build_manifest():
    man = {'built': str(date.today()), 'layer': 'rights',
           'fields': ['fid', 'st', 'id', 'o', 'y', 'd', 'k', 's', 'w', 't', 'u', 'n', 'q', 'v', 'r'], 'states': {}}
    for f in sorted(os.listdir(TILES)):
        if f.endswith('.pmtiles'):
            st = f[:2]
            man['states'].setdefault(st, []).append({'file': f, 'minzoom': 10, 'maxzoom': 13,
                                                      'mb': round(os.path.getsize(os.path.join(TILES, f)) / 1e6, 1)})
    with open(os.path.join(TILES, 'manifest.json'), 'w') as f:
        json.dump(man, f)
    print('manifest', {k: len(v) for k, v in man['states'].items()}, round(sum(e['mb'] for v in man['states'].values() for e in v)), 'MB')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'json':
        build_json()
    elif cmd == 'tiles':
        build_tiles(sys.argv[2:])
    elif cmd == 'manifest':
        build_manifest()
    else:
        print(__doc__)
