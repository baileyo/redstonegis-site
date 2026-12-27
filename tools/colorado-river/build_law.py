"""Shares and use of the river for the "law" section of redstonegis.com/coloradoriver (law.json and two CSVs).

    python build_law.py <repo>/coloradoriver/data [folder for the raw downloads]

Needs flow.json from build_data.py. Needs: pip install pandas openpyxl
Sources: Reclamation Consumptive Uses and Losses data for the Lower Basin and Mexico (1971 on) and the Upper Basin,
the shares in the compacts and the Supreme Court decree, and USGS daily flow for the Paria River.
The timeline text is written by hand in events.json.
"""
import io, json, os, sys, time, urllib.request
import pandas as pd

out = sys.argv[1]; raw = sys.argv[2] if len(sys.argv) > 2 else None
LOWER = 'https://www.usbr.gov/lc/region/g4000/4200Rpts/CULReport/v25.2_CUL_LC_1971_2025_Data.xlsx'
PARIA = ('https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily/items?f=json&parameter_code=00060&statistic_id=00003'
         '&limit=50000&skipGeometry=true&properties=time,value&monitoring_location_id=USGS-09382000')
UPPER = 'https://bor.colorado.edu/public_web/DataTransfer/CUL/2025UCRSCUL/uppersystemCUL_1971-2025_v25.6_MajorTribSummary.xlsx'

def get(url, name):
    if raw and os.path.exists(os.path.join(raw, name)): return open(os.path.join(raw, name), 'rb').read()
    for n in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python'}), timeout=180).read(); break
        except Exception:
            if n == 3: raise
            time.sleep(5 * (n + 1))
    if raw: os.makedirs(raw, exist_ok=True); open(os.path.join(raw, name), 'wb').write(b)
    return b
series = lambda s: dict(y0=int(s.index[0]), v=[None if pd.isna(v) else round(float(v), 3) for v in s])

# ---- Lower Basin: use of the main river only, which is what the 4.4, 2.8 and 0.3 are measured on ----
x = pd.ExcelFile(io.BytesIO(get(LOWER, 'lower_cul.xlsx')), engine='openpyxl', engine_kwargs={'read_only': True})
t = x.parse('Total_Lower_System'); t['YEAR'] = t['YEAR'].astype(int)
main = t[t['SOURCE'] == 'MAINSTREAM_SOURCE'].groupby(['STATE_NAME', 'YEAR'])['TOTAL'].sum() / 1e6
use = {k: main[n] for k, n in (('CA', 'California'), ('AZ', 'Arizona'), ('NV', 'Nevada'))}
assert abs(use['AZ'][2025] - 1.910524) < 1e-4 and abs(use['CA'][2025] - 3.646992) < 1e-4, 'should match the 2025 Water Accounting Report'
trib = t[t['SOURCE'] == 'TRIBUTARY_SOURCE'].groupby('YEAR')['TOTAL'].sum() / 1e6
evapL = main['System Water']
m = x.parse('Mexico'); m = m.set_index(['DELIVERY_TYPE', 'YEAR'])['Total'] / 1e6
use['MX'] = m['DELIVERIES_TO_MEXICO_IN_SATISFACTION_OF_TREATY']
mxAll = m['TOTAL']

# ---- Upper Basin ----
# State totals leave out evaporation from Lake Powell, Flaming Gorge and the Aspinall Unit, which no state is charged for.
r = pd.read_excel(io.BytesIO(get(UPPER, 'upper_cul.xlsx')), sheet_name='Summary', header=None, engine='openpyxl')
hdr = next(i for i in range(12) if r.iloc[i, 0] == 'USE TYPE'); yc = [c for c in r.columns if isinstance(r.iloc[hdr, c], (int, float)) and 1971 <= r.iloc[hdr, c] <= 2100]
line = lambda i: pd.Series([float(r.iloc[i, c]) / 1e6 for c in yc], index=[int(r.iloc[hdr, c]) for c in yc])
end = next(i for i in range(hdr, len(r)) if str(r.iloc[i, 5]).startswith('Grand Total')); state, up = None, {}
for i in range(hdr + 2, end):                                               # a state's rows, one for each tributary, then its total
    if isinstance(r.iloc[i, 3], str): state = r.iloc[i, 3]
    if state and isinstance(r.iloc[i, 5], str): up[state] = line(i)          # the last row wins, which is the total where there is one
evapU = line(next(i for i in range(end, end + 6) if 'undistributed reservoir evaporation' in str(r.iloc[i, 2])))
assert abs(sum(up.values()) - line(end)).max() < 1e-6 and abs(line(end) + evapU - line(hdr + 2)).max() < 1e-6, 'Upper Basin states should add up'
for k, n in (('CO', 'Colorado'), ('UT', 'Utah'), ('WY', 'Wyoming'), ('NM', 'New Mexico'), ('AZU', 'Arizona')): use[k] = up[n]
print('Upper Basin states, most in a year', line(end).idxmax(), round(line(end).max(), 2))

# ---- Shares on paper, million acre-feet a year ----
pct = {'CO': .5175, 'UT': .23, 'WY': .14, 'NM': .1125}                      # 1948 compact, after Arizona's 50,000
paper = {'CA': 4.4, 'AZ': 2.8, 'NV': .3, 'MX': 1.5, 'AZU': .05, **{k: 7.45 * v for k, v in pct.items()}}
assert abs(sum(paper.values()) - 16.5) < 1e-9
NAME = {'CO': ('Colorado', 'upper'), 'UT': ('Utah', 'upper'), 'WY': ('Wyoming', 'upper'), 'NM': ('New Mexico', 'upper'), 'AZU': ('Arizona, upper part', 'upper'),
        'CA': ('California', 'lower'), 'AZ': ('Arizona', 'lower'), 'NV': ('Nevada', 'lower'), 'MX': ('Mexico', 'mexico')}
AT = {'CO': (-107.3, 39.05), 'UT': (-110.5, 39.3), 'WY': (-109.7, 42.0), 'NM': (-107.9, 36.5), 'CA': (-115.9, 33.75), 'AZ': (-112.2, 34.1), 'NV': (-115.0, 36.6), 'MX': (-115.2, 32.25)}
parties = []
for k in ('CA', 'AZ', 'NV', 'CO', 'UT', 'WY', 'NM', 'AZU', 'MX'):
    s = use[k].reindex(range(int(use[k].index.min()), int(use[k].index.max()) + 1)); recent = s.loc[2021:]
    parties.append(dict(id=k, name=NAME[k][0], basin=NAME[k][1], paper=round(paper[k], 4), recent=round(float(recent.mean()), 3),
                        years=[int(recent.index[0]), int(recent.index[-1])], use=series(s), **(dict(lon=AT[k][0], lat=AT[k][1]) if k in AT else {})))

# ---- What passes Lee Ferry, the Compact's measuring point: the Lees Ferry gage plus the Paria River just below it ----
flow = json.load(open(f'{out}/flow.json'))['measured']
lees = pd.Series(flow['v'], index=range(flow['y0'], flow['y0'] + len(flow['v'])), dtype=float)
f = json.loads(get(PARIA, 'usgs_09382000.json')); assert not any(l['rel'] == 'next' for l in f['links'])
s = pd.Series({q['properties']['time']: q['properties']['value'] for q in f['features']}, dtype='object')
s = pd.to_numeric(s, errors='coerce').dropna(); s.index = pd.to_datetime(s.index); y = s.index.year + (s.index.month >= 10)
n, v = s.groupby(y).size(), s.groupby(y).sum() * 86400 / 43560 / 1e6
paria = v[n >= 360].reindex(lees.index)
filled = [int(i) for i in lees.index if pd.isna(paria[i])]                  # years without a whole Paria record get its average
ferry = lees + paria.fillna(paria.mean()); ten = ferry.rolling(10).sum().dropna()
print('Paria mean', round(paria.mean(), 4), 'filled', filled, '| ten years to', ten.index[-1], round(ten.iloc[-1], 2), 'low', ten.idxmin(), round(ten.min(), 2))

json.dump(dict(parties=parties, evapLower=series(evapL), evapUpper=series(evapU), tribLower=series(trib), mexicoAll=series(mxAll),
               ferry=series(ferry), ten=series(ten)), open(f'{out}/law.json', 'w'), separators=(',', ':'), allow_nan=False)
rows = pd.concat([pd.DataFrame({'year': use[p['id']].index, 'party': p['name'], 'basin': p['basin'], 'share_on_paper_maf': p['paper'],
                                'use_maf': use[p['id']].round(4).values}) for p in parties])
rows.to_csv(f'{out}/use_by_state.csv', index=False)
pd.DataFrame({'water_year': ferry.index, 'flow_at_lee_ferry_maf': ferry.round(3).values, 'ten_year_total_maf': ferry.rolling(10).sum().round(3).values}).to_csv(f'{out}/lee_ferry_ten_year.csv', index=False)
for p in parties: print(p['name'], p['paper'], p['recent'], p['years'])
print('Lower mainstream evaporation', evapL.loc[2021:].mean(), 'tributary', trib.loc[2021:].mean())
