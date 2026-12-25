"""Flow and storage series for redstonegis.com/coloradoriver (coloradoriver/data/*.json and *.csv).

    python build_data.py <repo>/coloradoriver/data [folder for the raw downloads]

Downloads everything fresh, so running it again refreshes the pages. Needs: pip install pandas openpyxl
Sources: Reclamation natural flow (official 1906-2020 workbook, and the monthly estimate file that carries it on),
Reclamation reservoir storage and elevation (hydrodata), USGS daily flow, TreeFlow (Meko and others, 2007).
"""
import io, json, os, sys, time, urllib.request
from datetime import date
import pandas as pd

out = sys.argv[1]; raw = sys.argv[2] if len(sys.argv) > 2 else None
USBR = 'https://www.usbr.gov'
NF_OFFICIAL = USBR + '/lc/region/g4000/NaturalFlow/NaturalFlows1906-2020_20221215.xlsx'
NF_ESTIMATE = USBR + '/lc/region/g4000/NaturalFlow/natural_flow_estimate_latest.xlsx'
TREE = 'https://www.treeflow.info/sites/default/files/coloradoleesmeko_0.txt'
CFS_DAY = 86400 / 43560      # acre-feet in one cfs for one day

def get(url, name):
    for n in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python'}), timeout=180).read(); break
        except Exception:
            if n == 3: raise
            time.sleep(5 * (n + 1))
    if raw:
        os.makedirs(raw, exist_ok=True); open(os.path.join(raw, name), 'wb').write(b)
    return b
def save(name, d):
    json.dump(d, open(f'{out}/{name}.json', 'w'), separators=(',', ':'), allow_nan=False)
def book(b): return pd.ExcelFile(io.BytesIO(b), engine='openpyxl', engine_kwargs={'read_only': True})
r3 = lambda s: [None if pd.isna(v) else round(float(v), 3) for v in s]
os.makedirs(out, exist_ok=True)
today = date.today()

# ---- Natural flow at Lees Ferry, water years ----
est = book(get(NF_ESTIMATE, 'natural_flow_estimate_latest.xlsx')).parse('WY_Natural_Flow_Full')
est = est[est['WY'] < (today.year + (today.month >= 10))]          # drop the forecast year
natural = est.set_index('WY')['Natural Flow'] / 1e6
last_official = int(est[est['NF Source'] == 'Official']['WY'].max())
updated = str(est['Last_Updated'].iloc[-1])[:10]

# ---- Where it starts: gains between gages, by subbasin ----
GROUP = {'1401': ['09072500', '09095500'], '1402': ['09109000', '09124700', '09127800', '09152500'],
 '1403': ['09180000', '09180500'], '1404': ['09211200', '09217000', '09234500'], '1405': ['09251000', '09260000', '09306500'],
 '1406': ['09302000', '09315000', '09328500'], '1407': ['09380000'], '1408': ['09355500', '09379500'], '1502': ['09402000'],
 '1501': ['09382000', '09402500', '09415000', '09421500'], '1503': ['09423000', '09426000', '09427520', '09429490']}
iv = book(get(NF_OFFICIAL, 'natural_flows_1906_2020.xlsx')).parse('InterveningNaturalFlow', header=None)
hdr = next(i for i in range(12) if '09380000' in [str(v) for v in iv.iloc[i]])
cols = [str(v) for v in iv.iloc[hdr]]
dcol = [i for i in range(3) if str(iv.iloc[hdr + 4, i])[:2] in ('19', '20')][0]
m = iv[pd.to_datetime(iv.iloc[:, dcol], errors='coerce', format='mixed').notna()].copy()
m.index = pd.to_datetime(m.iloc[:, dcol])
m = pd.DataFrame({c: pd.to_numeric(m.iloc[:, i]) for i, c in enumerate(cols) if c.startswith('09')})
wy = m.groupby(m.index.year + (m.index.month >= 10)).sum().loc[:2020] / 1e6    # the file ends partway into 2021
norm = wy.loc[1991:2020].mean()
origin = {k: round(float(norm[v].sum()), 3) for k, v in GROUP.items()}
upper = [k for k in GROUP if k < '1500']
chk = wy[[g for k in upper for g in GROUP[k]]].sum(axis=1)
assert abs(chk - natural.loc[chk.index]).max() < 0.02, 'gains above Lees Ferry should add up to its natural flow'

# ---- Measured flow, USGS daily means ----
GAGES = [('09095500', 'Colorado River near Cameo, CO', 39.2391, -108.2662), ('09152500', 'Gunnison River near Grand Junction, CO', 38.9833, -108.4506),
 ('09180000', 'Dolores River near Cisco, UT', 38.7972, -109.1951), ('09180500', 'Colorado River near Cisco, UT', 38.8105, -109.2934),
 ('09217000', 'Green River near Green River, WY', 41.5164, -109.4490), ('09251000', 'Yampa River near Maybell, CO', 40.5027, -108.0334),
 ('09302000', 'Duchesne River near Randlett, UT', 40.2103, -109.7814), ('09306500', 'White River near Watson, UT', 39.9789, -109.1787),
 ('09315000', 'Green River at Green River, UT', 38.9861, -110.1512), ('09379500', 'San Juan River near Bluff, UT', 37.1469, -109.8648),
 ('09380000', 'Colorado River at Lees Ferry, AZ', 36.8647, -111.5882), ('09402000', 'Little Colorado River near Cameron, AZ', 35.9264, -111.5674),
 ('09402500', 'Colorado River near Grand Canyon, AZ', 36.1014, -112.0863), ('09415000', 'Virgin River at Littlefield, AZ', 36.8916, -113.9244),
 ('09421500', 'Colorado River below Hoover Dam', 36.0153, -114.7386), ('09427520', 'Colorado River below Parker Dam', 34.2956, -114.1402),
 ('09429490', 'Colorado River above Imperial Dam', 32.8837, -114.4674), ('09520500', 'Gila River near Dome, AZ', 32.7609, -114.4205),
 ('09522000', 'Colorado River at the northerly border with Mexico', 32.7187, -114.7188)]
gages = []
for sid, name, lat, lon in GAGES:
    url = ('https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily/items?f=json&parameter_code=00060&statistic_id=00003'
           f'&limit=50000&skipGeometry=true&properties=time,value&monitoring_location_id=USGS-{sid}')
    f = json.loads(get(url, f'usgs_{sid}.json'))
    assert not any(l['rel'] == 'next' for l in f['links']), f'{sid}: more than one page'
    s = pd.Series({x['properties']['time']: x['properties']['value'] for x in f['features']}, dtype='object')
    s = pd.to_numeric(s, errors='coerce').dropna(); s.index = pd.to_datetime(s.index)
    y = s.index.year + (s.index.month >= 10)
    n, v = s.groupby(y).size(), s.groupby(y).sum() * CFS_DAY / 1e6
    v = v[n >= 360]                                             # whole water years only
    if v.empty: print('no whole years', sid); continue
    v = v.reindex(range(int(v.index.min()), int(v.index.max()) + 1))
    gages.append(dict(id=sid, name=name, lat=lat, lon=lon, y0=int(v.index[0]), v=r3(v)))
    print(sid, name, int(v.index[0]), int(v.index[-1]), 'gaps', int(v.isna().sum()), 'mean', round(v.mean(), 3))
lees = next(g for g in gages if g['id'] == '09380000')
measured = pd.Series(lees['v'], index=range(lees['y0'], lees['y0'] + len(lees['v'])), dtype=float)

# ---- Tree rings ----
t = get(TREE, 'coloradoleesmeko.txt').decode('latin-1').splitlines()
tr = {int(p[0]): float(p[1]) / 1e6 for p in (l.split() for l in t) if len(p) == 3 and p[0].isdigit()}
tree = pd.Series(tr).sort_index(); assert (tree.index[0], tree.index[-1], len(tree)) == (762, 2005, 1244)

save('flow', dict(updated=updated, lastOfficial=last_official, natural=dict(y0=int(natural.index[0]), v=r3(natural)),
     measured=dict(y0=lees['y0'], v=lees['v']), tree=dict(y0=762, v=r3(tree)), origin=origin))
save('gages', gages)
yrs = range(1906, max(natural.index[-1], measured.index[-1]) + 1)
pd.DataFrame({'water_year': yrs, 'natural_flow_maf': natural.reindex(yrs).round(3).values,
  'natural_flow_status': ['official' if y <= last_official else 'preliminary' for y in yrs],
  'measured_flow_maf': measured.reindex(yrs).round(3).values}).to_csv(f'{out}/lees_ferry_flow.csv', index=False)
tree.round(3).rename_axis('water_year').rename('reconstructed_flow_maf').to_csv(f'{out}/lees_ferry_tree_rings.csv')

# ---- Reservoirs ----
# cap: capacity in acre-feet where Reclamation publishes one for current use (Upper Colorado monthly summaries, June 2026;
# Lower Colorado daily levels page, December 2026). The others are compared with their own highest storage on record.
RES = [(919, 'Lake Powell', 'Glen Canyon Dam', 'Colorado', 36.9365, -111.4840, 23314000), (921, 'Lake Mead', 'Hoover Dam', 'Colorado', 36.0163, -114.7374, 26120000),
 (917, 'Flaming Gorge', 'Flaming Gorge Dam', 'Green', 40.9147, -109.4219, 3671000), (922, 'Lake Mohave', 'Davis Dam', 'Colorado', 35.1979, -114.5694, 1873648),
 (920, 'Navajo', 'Navajo Dam', 'San Juan', 36.8006, -107.6120, 1647940), (913, 'Blue Mesa', 'Blue Mesa Dam', 'Gunnison', 38.4531, -107.3368, 827500),
 (923, 'Lake Havasu', 'Parker Dam', 'Colorado', 34.2964, -114.1385, 570253), (916, 'Fontenelle', 'Fontenelle Dam', 'Green', 42.0262, -110.0682, 333956),
 (914, 'Morrow Point', 'Morrow Point Dam', 'Gunnison', 38.4519, -107.5379, 117025), (912, 'Taylor Park', 'Taylor Park Dam', 'Taylor', 38.8184, -106.6059, 106230),
 (962, 'Strawberry', 'Soldier Creek Dam', 'Strawberry', 40.1356, -111.0266, None), (1999, 'Granby', 'Granby Dam', 'Colorado', 40.1597, -105.8644, None),
 (958, 'McPhee', 'McPhee Dam', 'Dolores', 37.5759, -108.5731, None), (1998, 'Dillon', 'Dillon Dam', 'Blue', 39.6161, -106.0549, None),
 (928, 'Starvation', 'Starvation Dam', 'Strawberry', 40.1932, -110.4472, None), (2000, 'Green Mountain', 'Green Mountain Dam', 'Blue', 39.8796, -106.3059, None),
 (933, 'Vallecito', 'Vallecito Dam', 'Los Pinos', 37.3783, -107.5749, None), (2002, 'Ruedi', 'Ruedi Dam', 'Fryingpan', 39.3656, -106.8042, None),
 (948, 'Ridgway', 'Ridgway Dam', 'Uncompahgre', 38.2364, -107.7591, None)]
BUILT = {919: 1963, 921: 1935, 917: 1963, 922: 1952, 920: 1962, 913: 1965, 923: 1938, 916: 1963, 914: 1967, 912: 1937, 962: 1972,
 1999: 1949, 958: 1983, 1998: 1963, 928: 1970, 2000: 1942, 933: 1940, 2002: 1967}      # year completed, National Inventory of Dams
def hydro(site, kind):
    b = get(f'{USBR}/uc/water/hydrodata/reservoir_data/{site}/csv/{kind}.csv', f'reservoir_{site}_{kind}.csv')
    d = pd.read_csv(io.BytesIO(b)); d.columns = ['d', 'v']
    s = pd.Series(pd.to_numeric(d.v, errors='coerce').values, index=pd.to_datetime(d.d)).dropna().sort_index()
    return s[s > 0]
def monthly(s):   # month-end readings, then the latest day; [first year, first month, values]
    e = s.resample('ME').last()
    return dict(y=int(e.index[0].year), m=int(e.index[0].month), v=r3(e))
res, big, elev = [], {}, {}
for site, name, dam, river, lat, lon, cap in RES:
    s = hydro(site, 17); last = s.index[-1]
    dec = s[s.index.month == 12].groupby(s[s.index.month == 12].index.year).last()
    row = dict(id=site, name=name, dam=dam, river=river, lat=lat, lon=lon, af=round(float(s.iloc[-1])), date=str(last.date()),
               built=BUILT.get(site), cap=cap, top=round(float(s.max())), topDate=str(s.idxmax().date()), start=int(s.index[0].year))
    row['pct'] = round(100 * row['af'] / (cap or row['top']))
    if (today - last.date()).days > 30: print('OLD READING', name, last.date())
    res.append(row); print(name, row['af'], row['pct'], '%', row['date'])
    if site in (919, 921): big[site] = s; elev[site] = hydro(site, 49)
def side(site, filled):
    e = elev[site]; low = e[e.index >= filled]
    return dict(elev=monthly(e), stor=monthly(big[site] / 1e6), now=round(float(e.iloc[-1]), 2), date=str(e.index[-1].date()),
        low=round(float(low.min()), 2), lowDate=str(low.idxmin().date()), high=round(float(e.max()), 2), highDate=str(e.idxmax().date()))
# "filled": once each lake had first risen into its working range, so that the first filling is not called a record low
save('storage', dict(reservoirs=res, powell=side(919, '1980-06-22'), mead=side(921, '1938-01-01')))
for site, n in ((919, 'lake_powell'), (921, 'lake_mead')):
    pd.DataFrame({'elevation_ft': elev[site].round(2), 'storage_af': big[site].round(0)}).rename_axis('date').to_csv(f'{out}/{n}_daily.csv')
pd.DataFrame(res).drop(columns=['id']).rename(columns={'af': 'storage_af', 'cap': 'capacity_af', 'top': 'highest_storage_af', 'topDate': 'highest_date', 'pct': 'percent_of_capacity_or_highest', 'start': 'record_from'}).to_csv(f'{out}/reservoirs_now.csv', index=False)
print('origin', origin, '| updated', updated, 'official to', last_official)
print(natural.loc[2016:].round(2).to_dict())
