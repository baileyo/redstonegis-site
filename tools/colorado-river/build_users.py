"""Who uses the river, for the "users" section of redstonegis.com/coloradoriver (users.json and two CSVs).

    python build_users.py <repo>/coloradoriver/data <folder for the raw downloads>

Needs moving.json from build_moving.py. Needs: pip install pandas openpyxl, and pdftotext (poppler-utils) on the path.
Sources:
- use by state and kind of use: Reclamation's Consumptive Uses and Losses workbooks, Lower Basin (main river only, the same
  figures as the "law" section) and Upper Basin (the whole upper system, tributaries and wells included);
- each Lower Basin user: Reclamation's yearly Colorado River Accounting and Water Use Reports (the "decree reports"),
  read from their PDF tables; every state's users are checked to add up to the state total printed in the report;
- the four largest exports from the Upper Basin: the tunnel volumes worked out in build_moving.py.
All figures are yearly averages of YEARS. The tunnels are averages of their own years (moving.json says which).
"""
import io, json, os, re, subprocess, sys, time, urllib.request
import pandas as pd

out, raw = sys.argv[1], sys.argv[2]; os.makedirs(raw, exist_ok=True)
YEARS = range(2021, 2026)
LOWER = 'https://www.usbr.gov/lc/region/g4000/4200Rpts/CULReport/v25.2_CUL_LC_1971_2025_Data.xlsx'
UPPER = 'https://bor.colorado.edu/public_web/DataTransfer/CUL/2025UCRSCUL/uppersystemCUL_1971-2025_v25.6_MajorTribSummary.xlsx'
DECREE = 'https://www.usbr.gov/lc/region/g4000/4200Rpts/DecreeRpt/{y}/{y}.pdf'

def get(url, name):
    f = os.path.join(raw, name)
    if not os.path.exists(f):
        for wait in (3, 10, 30, None):
            try: b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python'}), timeout=300).read(); break
            except Exception:
                if wait is None: raise
                time.sleep(wait)
        open(f, 'wb').write(b)
    return f

# ---------- each Lower Basin user, from the decree reports ----------
# A user's block: its name on one or more lines at the left margin, then rows of twelve months and a total. The use is the
# "Total Consumptive Use" row where there is one, else the sum of its "Consumptive Use" rows. A user with diversions but no
# use row (the Las Vegas intake, whose return flow is credited on its own) is given what is left of the state's total.
ROW = re.compile(r'\s(Total Consumptive Use|Consumptive Use|Diversion|Measured Returns|Unmeasured Returns)(?: \d{1,2})?\s+(\(?-?[\d,]+\)?(?:\s+\(?-?[\d,]+\)?){12})\s*$')
num = lambda s: -int(s[1:-1].replace(',', '')) if s.startswith('(') else int(s.replace(',', ''))
def decree(y):
    text = subprocess.run(['pdftotext', '-layout', get(DECREE.format(y=y), f'decree_{y}.pdf'), '-'], capture_output=True, text=True, check=True).stdout
    found, state, cur, name = {}, None, None, []
    def close():
        nonlocal cur
        if cur: found.setdefault(state, []).append(cur)
        cur = None
    for l in text.splitlines():
        m = re.match(r'\s*Table \d+\. State of (\w+)', l)
        if m:
            if state != m.group(1): close(); state = m.group(1); name = []
            continue
        if re.match(r'\s*Table \d+\.', l): close(); state = None; continue
        if state is None or not l.strip() or l.startswith('WATER USER'): continue
        if l.startswith('Footnotes'): close(); name = []; continue
        r = ROW.search(l)
        if r:
            if cur is None: cur = dict(name=' / '.join(name), cu=None, total=None, div=0); name = []
            v = num(r.group(2).split()[-1])
            if r.group(1) == 'Total Consumptive Use': cur['total'] = v
            elif r.group(1) == 'Consumptive Use': cur['cu'] = v + (cur['cu'] or 0)
            elif r.group(1) == 'Diversion': cur['div'] += v
            continue
        if not l[0].isspace(): close(); name.append(l.strip())
    close()
    res = {}
    for s, us in found.items():
        tot = [u for u in us if u['name'].endswith('Totals')]; assert len(tot) == 1, (y, s)
        rest = [u for u in us if not u['name'].endswith('Totals')]
        for u in rest: u['v'] = u['total'] if u['total'] is not None else u['cu']
        left = [u for u in rest if u['v'] is None]; assert len(left) <= 1, (y, s, [u['name'] for u in left])
        for u in left: u['v'] = tot[0]['cu'] - sum(u['v'] for u in rest if u['v'] is not None)
        assert sum(u['v'] for u in rest) == tot[0]['cu'], (y, s, 'users do not add up to the state total')
        res[s] = (tot[0]['cu'], rest)
    return res
D = {y: decree(y) for y in YEARS}
for y in YEARS: print(y, {s: t for s, (t, _) in D[y].items()})

# id, name, kind, state, how the report names it, where it uses the water (lon, lat), what for
LOW = [('iid', 'Imperial Irrigation District', 'Irrigation district', 'California', r'^Imperial Irrigation District$', (-115.55, 32.85), 'Farms of the Imperial Valley'),
       ('cap', 'Central Arizona Project', 'Canal district', 'Arizona', r'^Central Arizona Water Conservation District$', (-112.07, 33.45), 'Phoenix, Tucson, central Arizona farms and tribes'),
       ('mwd', 'Metropolitan Water District of Southern California', 'City water wholesaler', 'California', r'Metropolitan Water District', (-118.1, 34.0), 'Los Angeles, San Diego and 24 other agencies'),
       ('cvwd', 'Coachella Valley Water District', 'Irrigation and water district', 'California', r'^Coachella Valley Water District$', (-116.2, 33.6), 'Farms and towns of the Coachella Valley'),
       ('pvid', 'Palo Verde Irrigation District', 'Irrigation district', 'California', r'^Palo Verde Irrigation District$', (-114.65, 33.55), 'Farms around Blythe'),
       ('crit', 'Colorado River Indian Tribes', 'Tribe', 'Arizona', r'(^| / )Colorado River Indian Reservation$', (-114.35, 34.0), 'Farms on the reservation at Parker'),
       ('wm', 'Wellton-Mohawk Irrigation and Drainage District', 'Irrigation district', 'Arizona', r'Wellton-Mohawk', (-113.95, 32.7), 'Farms along the lower Gila'),
       ('ycwua', "Yuma County Water Users' Association", 'Irrigation district', 'Arizona', r"Yuma County Water Users", (-114.68, 32.6), 'Farms of the Yuma Valley'),
       ('snwa', 'Southern Nevada Water Authority', 'City water wholesaler', 'Nevada', r'Robert B\. Griffith Water Project$|(^| / )City of Henderson$|Basic Water Company', (-115.15, 36.17), 'Las Vegas, Henderson and North Las Vegas'),
       ('ymidd', 'Yuma Mesa Irrigation and Drainage District', 'Irrigation district', 'Arizona', r'Yuma Mesa I\.D\.D\.$', (-114.55, 32.6), 'Farms on the Yuma Mesa'),
       ('fmit', 'Fort Mojave Indian Tribe', 'Tribe', 'Arizona', r'(^| / )Fort Mojave Indian Reservation$', (-114.58, 34.93), 'Farms and homes near Needles'),
       ('yid', 'Yuma Irrigation District', 'Irrigation district', 'Arizona', r'(^| / )Yuma Irrigation District$', (-114.35, 32.7), 'Farms of the Gila Valley east of Yuma')]
def pick(y, state, pat):
    m = [u['v'] for u in D[y][state][1] if re.search(pat, u['name'])]
    assert m and (len(m) == 1 or pat.count('|')), (y, state, pat, m)
    return sum(m)
lowUse = {k: {y: pick(y, s, p) for y in YEARS} for k, _, _, s, p, _, _ in LOW}
tribes = {y: sum(u['v'] for s in D[y] for u in D[y][s][1] if re.search(r'Indian Reservation|Indian Tribe', u['name'])) for y in YEARS}   # every tribe, all three states
avg = lambda d: sum(d[y] for y in YEARS) / len(YEARS)

# ---------- use by state and kind, Lower Basin main river ----------
x = pd.ExcelFile(get(LOWER, 'lower_cul.xlsx'), engine='openpyxl')
m = x.parse('Mainstream'); m = m[m.YEAR.isin(YEARS)].groupby(['STATE_NAME', 'CALC_TYPE'])['Total'].sum() / len(YEARS) / 1e6
KIND = {'AGRICULTURE': 'farms', 'M_I_OTHER': 'cities', 'TEP': 'cities', 'WITHIN_SYSTEM': 'cap', 'OUTSIDE_SYSTEM': 'out'}
flows = []                                                                  # [party, use, million acre-feet a year]
for s, k in (('California', 'CA'), ('Arizona', 'AZ'), ('Nevada', 'NV')):
    for t, v in m[s].items():
        assert t in KIND or abs(v) < 1e-9, (s, t, v)
        if t in KIND and v: flows.append([k, KIND[t], v])
t = x.parse('Total_Lower_System'); t = t[(t.SOURCE == 'MAINSTREAM_SOURCE') & t.YEAR.isin(YEARS)]
flows.append(['LRES', 'evap', t[t.STATE_NAME == 'System Water'].TOTAL.sum() / len(YEARS) / 1e6])
for s, k in (('California', 'CA'), ('Arizona', 'AZ'), ('Nevada', 'NV')):   # the report and the workbook agree on each state's total
    a, b = sum(f[2] for f in flows if f[0] == k), sum(D[y][s][0] for y in YEARS) / len(YEARS) / 1e6
    print(k, round(a, 3), 'decree', round(b, 3)); assert abs(a - b) < .03, k

# ---------- Upper Basin, whole system ----------
r = pd.read_excel(get(UPPER, 'upper_cul.xlsx'), sheet_name='Summary', header=None, engine='openpyxl')
hdr = next(i for i in range(12) if r.iloc[i, 0] == 'USE TYPE')
yc = [c for c in r.columns if isinstance(r.iloc[hdr, c], (int, float)) and r.iloc[hdr, c] in YEARS]; assert len(yc) == len(YEARS)
val = lambda i: sum(float(r.iloc[i, c]) for c in yc) / len(YEARS) / 1e6
UKIND = {'Irrigated Agriculture': 'farms', 'Livestock': 'farms', 'Stockpond': 'farms', 'Major Reservoir Evap': 'evap', 'Minor Reservoir Evap': 'evap',
         'M & I': 'cities', 'Power': 'cities', 'Minerals': 'cities', 'Exports': 'out', 'Imports': 'out'}   # imports count against exports
starts = [i for i in range(len(r)) if isinstance(r.iloc[i, 0], str) and str(r.iloc[i, 5]).strip() == 'TOTAL']
upper = {}
for n, i in enumerate(starts):
    use = r.iloc[i, 0].strip()
    if use not in UKIND: continue
    end = starts[n + 1] if n + 1 < len(starts) else len(r); state = None; got = {}
    for j in range(i + 1, end):
        if isinstance(r.iloc[j, 3], str): state = r.iloc[j, 3]
        if state and isinstance(r.iloc[j, 5], str) and not str(r.iloc[j, 5]).startswith('Grand'): got[state] = val(j)   # a state's last row is its total
        if str(r.iloc[j, 5]).strip().startswith('Grand Total'): break
    assert abs(sum(got.values()) - val(i)) < 1e-6, use
    for s, v in got.items(): upper[(s, UKIND[use])] = upper.get((s, UKIND[use]), 0) + v
und = val(next(i for i in range(len(r)) if 'undistributed reservoir evaporation' in str(r.iloc[i, 2])))
grand = val(next(i for i in range(len(r)) if str(r.iloc[i, 5]).startswith('Grand Total (excludes')))
assert abs(sum(upper.values()) - grand) < 1e-6, 'Upper Basin kinds of use should add up to the states'
for s, k in (('Colorado', 'CO'), ('Utah', 'UT'), ('Wyoming', 'WY'), ('New Mexico', 'NM'), ('Arizona', 'AZU')):
    for u in ('farms', 'cities', 'out', 'evap'):
        if upper.get((s, u), 0) > 0.0005: flows.append([k, u, upper[(s, u)]])
flows.append(['URES', 'evap', und])
law = json.load(open(f'{out}/law.json')); mx = next(p for p in law['parties'] if p['id'] == 'MX')['use']
flows.append(['MX', 'mexico', sum(mx['v'][y - mx['y0']] for y in YEARS) / len(YEARS)])

# ---------- named users ----------
mov = json.load(open(f'{out}/moving.json')); tun = {t['id']: t for t in mov['tunnelUse']}
UP = [('cbt', 'Colorado-Big Thompson Project (Northern Water)', 'Water project', 'CO', ['adams'], (-105.0, 40.4), 'Fort Collins, Loveland, Greeley, Boulder and their farms'),
      ('denver', 'Denver Water', 'City water utility', 'CO', ['roberts', 'moffat'], (-104.99, 39.74), 'Denver and its suburbs'),
      ('cup', 'Central Utah and Strawberry Valley projects', 'Water project', 'UT', ['strawberry'], (-111.7, 40.25), 'Utah Valley and Salt Lake City'),
      ('sjc', 'San Juan-Chama Project', 'Water project', 'NM', ['sjc'], (-106.65, 35.08), 'Albuquerque, Santa Fe and middle Rio Grande farms')]
USE = {'iid': 'out', 'mwd': 'out', 'cvwd': 'out', 'cap': 'cap', 'snwa': 'cities'}
PARTY = {'California': 'CA', 'Arizona': 'AZ', 'Nevada': 'NV'}
users = []
for k, name, kind, s, _, at, what in LOW:
    users.append(dict(id=k, name=name, kind=kind, party=PARTY[s], use=USE.get(k, 'farms'), maf=round(avg(lowUse[k]) / 1e6, 4), last=lowUse[k][YEARS[-1]],
                      years=f'{YEARS[0]}–{YEARS[-1]}', lon=at[0], lat=at[1], what=what, tribe=kind == 'Tribe'))
for k, name, kind, p, ids, at, what in UP:
    users.append(dict(id=k, name=name, kind=kind, party=p, use='out', maf=round(sum(tun[i]['kaf'] for i in ids) / 1000, 4), last=None,
                      years=tun[ids[0]]['years'], lon=at[0], lat=at[1], what=what, tribe=False))
users.sort(key=lambda u: -u['maf'])
cell = {}
for f in flows: cell[(f[0], f[1])] = cell.get((f[0], f[1]), 0) + f[2]
for u in users:
    room = cell.get((u['party'], u['use']), 0) - sum(v['maf'] for v in users if (v['party'], v['use']) == (u['party'], u['use']))
    assert room > -0.02, (u['id'], 'more than its state used for that purpose', room)

total = sum(f[2] for f in flows); byUse = {}
for f in flows: byUse[f[1]] = byUse.get(f[1], 0) + f[2]
d = dict(years=[YEARS[0], YEARS[-1]], flows=[[a, b, round(v, 4)] for a, b, v in flows], users=users, total=round(total, 3),
         byUse={k: round(v, 4) for k, v in byUse.items()}, tribesLower=round(avg(tribes) / 1e6, 4))
json.dump(d, open(f'{out}/users.json', 'w'), separators=(',', ':'), allow_nan=False)
rows = [dict(year=y, user=n, state=s, acre_feet=lowUse[k][y]) for k, n, _, s, _, _, _ in LOW for y in YEARS]
pd.DataFrame(rows).to_csv(f'{out}/lower_basin_users.csv', index=False)
NAME = dict(CA='California', AZ='Arizona', NV='Nevada', CO='Colorado', UT='Utah', WY='Wyoming', NM='New Mexico', AZU='Arizona, upper part',
            MX='Mexico', LRES='Lower river reservoirs', URES='Lake Powell, Flaming Gorge and the Aspinall Unit')
UN = dict(farms='farms', cities='cities and industry', cap='Central Arizona Project', out='sent out of the basin', evap='reservoir evaporation', mexico='delivered to Mexico')
pd.DataFrame([dict(party=NAME[a], use=UN[b], million_acre_feet_a_year=round(v, 4)) for a, b, v in flows]).to_csv(f'{out}/use_by_kind.csv', index=False)
print('total', round(total, 2), {k: round(v, 2) for k, v in byUse.items()}, 'tribes on the lower river', d['tribesLower'])
for u in users: print(f"{u['maf']:.3f} {u['name']} ({u['party']}, {u['use']})")
