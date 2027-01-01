"""Rights history for the "First rights" section: every dated water right still on a state's books inside the basin.

    python build_rights.py <repo>/coloradoriver/data <folder with the inputs>

Inputs (CSV or CSV.gz, UTF-8):
  rights*.csv(.gz)  written by export_rights.py: rows of Combined/Western_Water_Rights.gpkg in and around the basin, with its own column names
  ut_raw.csv(.gz)   Utah's points of diversion as downloaded. Utah gives many old rights a year or a year and month
                    and no day, and the combined file loses those dates, so Utah is read from here.
  nm_priority_dates*.csv  optional: New Mexico's priority dates by right, read from the state's own page for each right,
                    because its map files have none. Needs right_id and earliest_priority.

Writes rights.bin (one five-byte record per point, oldest first), rights.json (counts by year and what the page says
about them) and rights_by_year.csv. For the explorer page (explore.html) it writes explore.json, explore_points.bin and
explore_text.bin: every point with its number, name, stream, date, use and amount. Needs numpy, pandas, pyproj and shapely.
"""
import glob, gzip, json, os, re, sys
import numpy as np, pandas as pd, pyproj, shapely
from shapely.geometry import shape

OUT, RAW = sys.argv[1], sys.argv[2]
Y0, Y1 = 1850, 2026                 # the slider's ends; the few older dates are counted in the first year
KINDS = ['stream', 'well', 'claim']  # stream, spring or pond, granted or decreed; well, granted or decreed; claimed, not proved
geo = json.load(open(os.path.join(OUT, 'map.json')))
read = lambda pat: pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(os.path.join(RAW, pat)))]).reset_index(drop=True)

def in_basin(d):
    d = d.copy()
    lon, lat = pd.to_numeric(d.lon, errors='coerce'), pd.to_numeric(d.lat, errors='coerce')
    d['x'], d['y'] = pyproj.Transformer.from_crs(4326, geo['crs'], always_xy=True).transform(lon.values, lat.values)
    p, d['basin'] = shapely.points(d.x, d.y), ''
    for f in geo['subbasins']['features']:
        s = shape(f['geometry']).buffer(0); shapely.prepare(s)
        d.loc[shapely.contains(s, p), 'basin'] = f['properties']['basin']
    return d[d.basin != '']

a = read('rights*.csv*').dropna(subset=['state'])
a = in_basin(a[a.state.isin(['AZ', 'CO', 'NV', 'NM', 'CA', 'WY'])])
if glob.glob(os.path.join(RAW, 'nm_priority_dates*.csv*')):
    dates = read('nm_priority_dates*.csv*').dropna(subset=['earliest_priority']).drop_duplicates('right_id').set_index('right_id').earliest_priority
    inNM = a.state.eq('NM')
    a.loc[inNM, 'priority_date'] = a.right_id[inNM].map(dates)
blank = a.state.isin(['NM', 'CA']) & a.priority_date.isna()
a0 = a[blank & a.status_class.eq('Active')].copy()      # no dates: the explorer can show them in grey
missing = {s: int(a[blank & (a.state == s)].right_id.nunique()) for s in ('NM', 'CA')}
num = lambda c: pd.to_numeric(a[c], errors='coerce').fillna(0)
kind, rtype, rid = a.right_kind.fillna(''), a.right_type.fillna(''), a.right_id.fillna('')
well = a.water_source_type.eq('Groundwater')
keep = a.status_class.eq('Active')
az, co, nv, wy, nm = (a.state == s for s in ('AZ', 'CO', 'NV', 'WY', 'NM'))
keep &= ~(az & rtype.str.startswith('Well registry'))                        # Arizona wells hold no place in line
keep &= ~(co & (num('flow_cfs') + num('volume_af') <= 0))                    # nothing left under that decree
keep &= ~(co & rtype.str.contains('Exchange Plan|Augmentation'))
keep &= ~(wy & rid.str.startswith('OR '))                                    # orders that repeat a certificate
keep &= a.state.isin(['AZ', 'CO', 'NV', 'WY']) | (nm & ~blank)
a['year'] = pd.to_numeric(a.priority_date.str[:4], errors='coerce')
# Arizona: 33, 4A and 3R are permits and certificates (ADWR); BB, T, 45 and 46 are not explained anywhere, so they count as claims
granted = (az & (rtype.str.contains(r'\(33\)') | rtype.isin(['Program 4A', 'Program 3R']))) | co | (nv & rtype.isin(['PER', 'CER', 'DEC'])) | (wy & ~kind.eq('Claim')) | (nm & rtype.isin(['ADJ', 'LIC', 'PMT']))   # New Mexico's declarations are claims
a['kind'] = np.where(~granted, 2, np.where(well, 1, 0))
a = a[keep]

u = in_basin(read('ut_raw.csv*'))
st, ty = u.STATUS.fillna(''), u.TYPE_OF_RIGHT.fillna('')
OK = ['', 'Approved', 'Certificated', 'Water Users Claim', 'No Proof Required']
u['state'], u['right_id'] = 'UT', u.WRNUM
u['year'] = pd.to_numeric(u.PRIORITY.str[:4], errors='coerce')
granted = ty.isin(['Decree', 'Adjudication Decree']) | (ty.isin(['Application To Appropriate', 'Fixed-Time Application']) & (st != ''))
u['kind'] = np.where(~granted, 2, np.where(u.TYPE.fillna('').str.contains('Underground|Well'), 1, 0))
u['owner'] = u.OWNER
u = u[st.isin(OK) & ~ty.isin(['Water Company Shares', 'Temporary Application', ''])]

cols = ['state', 'right_id', 'year', 'kind', 'basin', 'owner', 'x', 'y']
more = ['date', 'source', 'use', 'type', 'cfs', 'af', 'lon', 'lat']            # the explorer's columns
for q in (a, a0):
    q['date'], q['source'], q['type'], q['cfs'], q['af'] = q.priority_date.str.replace('-', ''), q.source_name, q.right_type, q.flow_cfs, q.volume_af
u['date'], u['source'], u['use'], u['type'], u['cfs'], u['af'] = u.PRIORITY.str.strip(), u.SOURCE, u.USES, u.TYPE_OF_RIGHT, u.CFS, u.ACFT
a0['year'], a0['kind'] = np.nan, 3
d = pd.concat([a[cols + more], u[cols + more]])
undated = d[d.year.isna()].groupby('state').right_id.nunique().to_dict()
nodate = pd.concat([d[d.year.isna()], a0[cols + more]]).assign(kind=3)
d = d[d.year.between(1500, Y1)].copy()
early = int(d[d.year < Y0].right_id.nunique())
d['yr'] = d.year.clip(lower=Y0).astype(int)

# one right can have several points; it is counted once, at its earliest date
r = d.sort_values(['yr', 'kind']).drop_duplicates(['state', 'right_id'])
n = r.groupby(['yr', 'kind']).size().unstack(fill_value=0).reindex(index=range(Y0, Y1 + 1), columns=[0, 1, 2], fill_value=0)

# points: x and y as steps of a grid over the basin, then the year and kind; oldest first
x0, y0, x1, y1 = d.x.min(), d.y.min(), d.x.max(), d.y.max()
step = max(x1 - x0, y1 - y0) / 65535
d['qx'], d['qy'] = ((d.x - x0) / step).round().astype(int), ((d.y - y0) / step).round().astype(int)
p = d.drop_duplicates(['qx', 'qy', 'yr', 'kind']).sort_values(['yr', 'kind'], kind='stable')
rec = np.zeros(len(p), dtype=[('x', '<u2'), ('y', '<u2'), ('k', 'u1')])
rec['x'], rec['y'], rec['k'] = p.qx, p.qy, p.kind
rec.tofile(os.path.join(OUT, 'rights.bin'))
upto = np.searchsorted(p.yr.values, np.arange(Y0, Y1 + 1), side='right').tolist()   # how many records are dated by the end of each year

public = r.owner.fillna('').str.upper().str.contains(r'STATE LAND|FOREST SERVICE|NATIONAL FOREST|NATL FOREST|\bNF\b|BUREAU OF LAND|\bBLM\b|UNITED STATES|^USA\b|FISH & WILDLIFE|FISH AND WILDLIFE|PARK SERVICE|TRUST LANDS|WILDLIFE RESOURCES')
old = r[(r.year < 1922) & (r.kind == 2)]
s83 = r[(r.state == 'AZ') & (r.year == 1883)]
by = lambda q: {k: int(v) for k, v in q.items()}
out = {'y0': Y0, 'x': x0, 'y': y0, 'step': step, 'n': n.values.tolist(), 'upto': upto, 'early': early, 'missing': missing, 'undated': by(undated),
       'states': {s: g.groupby('kind').size().reindex([0, 1, 2], fill_value=0).tolist() for s, g in r.groupby('state')},
       'claimsBefore1922': len(old), 'claimsBefore1922Public': int(public.loc[(r.year < 1922) & (r.kind == 2)].sum()),
       'az1883': len(s83), 'az1883State': int(s83.owner.fillna('').str.contains('STATE LAND').sum())}
json.dump(out, open(os.path.join(OUT, 'rights.json'), 'w'), separators=(',', ':'))
c = r.groupby(['yr', 'state', 'kind']).size().unstack(fill_value=0).reindex(columns=[0, 1, 2], fill_value=0)
c.columns = ['stream_granted', 'well_granted', 'claimed']; c.rename_axis(['year', 'state']).to_csv(os.path.join(OUT, 'rights_by_year.csv'))
assert upto[-1] == len(p) and int(n.values.sum()) == len(r)
print({k: v for k, v in out.items() if k not in ('n', 'upto')}); print(len(p), 'points', len(r), 'rights')
print(n.groupby(n.index // 10 * 10).sum().to_string()); print(n.loc[:1921].sum().to_dict(), n.sum().to_dict())

# ---------- the explorer: every point, oldest first, then those with no date ----------
CO = {'0': 'Storage', '1': 'Irrigation', '2': 'Municipal', '3': 'Commercial', '4': 'Industrial', '5': 'Recreation', '6': 'Fish', '7': 'Fire fighting', '8': 'Domestic', '9': 'Livestock',
      'A': 'Augmentation', 'B': 'Export from the basin', 'C': 'Return flow', 'E': 'Evaporation', 'F': 'Federal reserved', 'G': 'Geothermal', 'H': 'Household only', 'K': 'Snowmaking', 'M': 'Minimum streamflow',
      'P': 'Power', 'Q': 'Other', 'R': 'Groundwater recharge', 'S': 'Export from the state', 'T': 'Transmountain export', 'W': 'Wildlife', 'X': 'All beneficial uses'}
UT = {'D': 'Domestic', 'I': 'Irrigation', 'M': 'Municipal', 'S': 'Livestock', 'P': 'Power', 'X': 'Mining', 'O': 'Other'}
WORDS = {'IRR': 'Irrigation', 'STK': 'Livestock', 'DOM': 'Domestic', 'MUN': 'Municipal', 'COM': 'Commercial', 'IND': 'Industrial', 'REC': 'Recreation', 'WLD': 'Wildlife', 'STO': 'Storage', 'FIS': 'Fish', 'FIR': 'Fire fighting',
         'MON': 'Monitoring', 'OTH': 'Other', 'MIN': 'Mining', 'PWR': 'Power', 'POW': 'Power', 'WL': 'Wildlife', 'ACRES': 'Irrigation', 'COWS / HORSES': 'Livestock', 'SHEEP / PIGS': 'Livestock', 'FOWL': 'Livestock', 'WILDLIFE': 'Wildlife', 'OTHER': 'Other', 'UNKNOWN': ''}
def use(state, v):   # plain words for the states' codes; a code with no published meaning stays as it is
    if not isinstance(v, str): return ''
    if state in ('CO', 'UT'): w = [{'CO': CO, 'UT': UT}[state].get(c, c) for c in v.strip()]
    else: w = [WORDS.get(re.sub('_(SW|GW)$', '', t.strip().upper()), t.strip()) for t in v.split(';')]
    return ', '.join(dict.fromkeys(t for t in w if t))
AZ = {'Program 4A': 'Permit (program 4A)', 'Program 3R': 'Permit (program 3R)'}
NV = {'CER': 'Certificate', 'PER': 'Permit', 'DEC': 'Decree', 'VST': 'Claim of vested right', 'RES': 'Reserved right'}
NM = {'DCL': 'Declaration', 'ADJ': 'Adjudicated', 'PMT': 'Permit', 'LIC': 'License'}
WORD = {'AZ': AZ, 'NV': NV, 'NM': NM}
STATES = ['AZ', 'CA', 'CO', 'NM', 'NV', 'UT', 'WY']
e = pd.concat([d.sort_values(['yr', 'kind', 'state', 'right_id'], kind='stable'), nodate.sort_values(['state', 'right_id'])]).reset_index(drop=True)
clean = lambda q: q.fillna('').astype(str).str.replace(r'\s+', ' ', regex=True).str.strip()
e['use'] = [use(s, v) for s, v in zip(e.state, e.use)]
e['type'] = [WORD.get(s, {}).get(t, t) for s, t in zip(e.state, clean(e.type))]
for q in ('owner', 'source', 'right_id'): e[q] = clean(e[q])
e['cfs'], e['af'] = (pd.to_numeric(e[q], errors='coerce').fillna(0).map(lambda v: float(f'{v:.4g}')) for q in ('cfs', 'af'))
date = pd.to_numeric(clean(e.date).str.replace(r'\D.*', '', regex=True).str.ljust(8, '0'), errors='coerce').fillna(0).astype(int).where(e.year.notna(), 0)   # yyyymmdd, 00 where not given
e['date'] = date
e['rx'], e['ry'] = (e.x - e.x.min()).round().astype(int), (e.y - e.y.min()).round().astype(int)    # metres
e = e.drop_duplicates(['state', 'right_id', 'rx', 'ry', 'date', 'kind', 'owner', 'source', 'use']).reset_index(drop=True)
right = pd.factorize(e.state + '|' + e.right_id)[0]
planes = lambda v, k: b''.join(((np.asarray(v) >> 8 * i) & 255).astype('u1').tobytes() for i in range(k))
raw = planes(e.rx, 3) + planes(e.ry, 3) + planes(right, 3) + planes(e.kind, 1) + planes(e.state.map(STATES.index), 1)
def packed(name, b):
    with open(os.path.join(OUT, name), 'wb') as f: f.write(gzip.compress(b, 9, mtime=0))
packed('explore_points.bin', raw)
first = ~pd.Series(right).duplicated()
text = {'id': e.right_id[first].tolist(), 'date': e.date.tolist(), 'cfs': e.cfs.tolist(), 'af': e.af.tolist()}
for q in ('owner', 'source', 'use', 'type'):
    code, names = pd.factorize(e[q], sort=True); text[q], text[q + 's'] = code.tolist(), names.tolist()
packed('explore_text.bin', json.dumps(text, separators=(',', ':'), ensure_ascii=False).replace('.0,', ',').encode())
dated = int(e.year.notna().sum())
json.dump({'n': len(e), 'dated': dated, 'rights': int(first.sum()), 'x': round(e.x.min(), 2), 'y': round(e.y.min(), 2), 'y0': Y0, 'y1': Y1, 'states': STATES,
           'upto': np.searchsorted(e.yr.values[:dated], np.arange(Y0, Y1 + 1), side='right').tolist()}, open(os.path.join(OUT, 'explore.json'), 'w'), separators=(',', ':'))
assert pd.Series(right[:dated]).nunique() == len(r)
print(len(e), 'points for the explorer,', dated, 'dated;', e[dated:].groupby('state').right_id.nunique().to_dict(), 'rights without a date', [(q, os.path.getsize(os.path.join(OUT, q))) for q in ('explore_points.bin', 'explore_text.bin')])
