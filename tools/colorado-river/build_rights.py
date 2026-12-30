"""Rights history for the "First rights" section: every dated water right still on a state's books inside the basin.

    python build_rights.py <repo>/coloradoriver/data <folder with the inputs>

Inputs (CSV or CSV.gz, UTF-8):
  rights*.csv(.gz)  written by export_rights.py: rows of Combined/Western_Water_Rights.gpkg in and around the basin, with its own column names
  ut_raw.csv(.gz)   Utah's points of diversion as downloaded. Utah gives many old rights a year or a year and month
                    and no day, and the combined file loses those dates, so Utah is read from here.

Writes rights.bin (one five-byte record per point, oldest first), rights.json (counts by year and what the page says
about them) and rights_by_year.csv. Needs numpy, pandas, pyproj and shapely.
"""
import glob, json, os, sys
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
missing = {s: int(a[a.state == s].right_id.nunique()) for s in ('NM', 'CA')}   # these two states publish no dates here
num = lambda c: pd.to_numeric(a[c], errors='coerce').fillna(0)
kind, rtype, rid = a.right_kind.fillna(''), a.right_type.fillna(''), a.right_id.fillna('')
well = a.water_source_type.eq('Groundwater')
keep = a.status_class.eq('Active')
az, co, nv, wy = (a.state == s for s in ('AZ', 'CO', 'NV', 'WY'))
keep &= ~(az & rtype.str.startswith('Well registry'))                        # Arizona wells hold no place in line
keep &= ~(co & (num('flow_cfs') + num('volume_af') <= 0))                    # nothing left under that decree
keep &= ~(co & rtype.str.contains('Exchange Plan|Augmentation'))
keep &= ~(wy & rid.str.startswith('OR '))                                    # orders that repeat a certificate
keep &= a.state.isin(['AZ', 'CO', 'NV', 'WY'])
a['year'] = pd.to_numeric(a.priority_date.str[:4], errors='coerce')
# Arizona: 33, 4A and 3R are permits and certificates (ADWR); BB, T, 45 and 46 are not explained anywhere, so they count as claims
granted = (az & (rtype.str.contains(r'\(33\)') | rtype.isin(['Program 4A', 'Program 3R']))) | co | (nv & rtype.isin(['PER', 'CER', 'DEC'])) | (wy & ~kind.eq('Claim'))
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
d = pd.concat([a[cols], u[cols]])
undated = d[d.year.isna()].groupby('state').right_id.nunique().to_dict()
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
