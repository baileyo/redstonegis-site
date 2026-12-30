"""Year-end summary numbers for the Cost of Fire page, built from the files the live page uses plus a land-ownership overlay.

Ownership: each fire's final perimeter is laid over BLM's Surface Management Agency map tiles and its acres are split by the
share of the perimeter in each owner class. Fires under 50 acres, and fires with no mapped perimeter, are assigned whole to
the owner at their point of origin. Land with no SMA color is private or unclassified.

Writes summary.json into the folder given on the command line.
"""
import io, json, math, os, sys, time, urllib.request, concurrent.futures as cf
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

SITE = 'https://redstonegis.com/FireCost/'
SMA = 'https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_Cached_without_PriUnk/MapServer/tile/'
OUT = sys.argv[1]
T0 = 1767225600000; DAY = 864e5
# BLM's legend colors and the group each joins
LEG = [((137, 90, 68), 'Alaska Native allotment', 'Tribal and Alaska Native'), ((207, 140, 75), 'Alaska Native lands', 'Tribal and Alaska Native'),
       ((251, 180, 206), 'Department of Defense', 'Federal'), ((254, 230, 121), 'Bureau of Land Management', 'Federal'),
       ((202, 189, 220), 'National Park Service', 'Federal'), ((204, 235, 197), 'US Forest Service', 'Federal'),
       ((127, 204, 167), 'US Fish and Wildlife Service', 'Federal'), ((255, 255, 179), 'Bureau of Reclamation', 'Federal'),
       ((253, 180, 108), 'Bureau of Indian Affairs (tribal)', 'Tribal and Alaska Native'), ((228, 196, 159), 'Other federal', 'Federal'),
       ((179, 227, 238), 'State', 'State'), ((143, 181, 190), 'Local government', 'Local government')]
COL = np.array([c for c, _, _ in LEG], dtype=np.int32)
PRIV = len(LEG)  # index for private or unclassified


def get(url, tries=4, binary=False):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'redstonegis-firecost-summary'})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            return b if binary else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
        except Exception:  # noqa: BLE001
            if k == tries - 1:
                raise
        time.sleep(2 + 3 * k)


TILES = {}


def tile(z, x, y):
    """Class index per pixel for one SMA tile (256 x 256), private where the tile is clear or missing."""
    key = (z, x, y)
    if key in TILES:
        return TILES[key]
    try:
        b = get(f'{SMA}{z}/{y}/{x}', binary=True)
    except Exception as e:  # noqa: BLE001
        print('   tile failed', key, str(e)[:80], flush=True)
        b = None
        FAILED.append(key)
    if not b:
        a = np.full((256, 256), PRIV, dtype=np.uint8)
    else:
        im = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA').resize((256, 256), Image.NEAREST), dtype=np.int32)
        d = ((im[:, :, None, :3] - COL[None, None, :, :]) ** 2).sum(axis=3)
        a = d.argmin(axis=2).astype(np.uint8)
        a[im[:, :, 3] < 24] = PRIV
    TILES[key] = a
    return a


FAILED = []


def px(lon, lat, z):
    n = 256 * 2 ** z
    s = math.sin(math.radians(max(-85, min(85, lat))))
    return (lon + 180) / 360 * n, (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n


def rings(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    return polys


def overlay(geom):
    """Share of a perimeter in each class."""
    xs = [c[0] for p in rings(geom) for r in p for c in r]; ys = [c[1] for p in rings(geom) for r in p for c in r]
    w = max(max(xs) - min(xs), 1e-6); h = max(max(ys) - min(ys), 1e-6)
    z = int(max(7, min(13, math.floor(math.log2(900 * 360 / (256 * max(w, h * 1.4)))))))
    x0, y0 = px(min(xs), max(ys), z); x1, y1 = px(max(xs), min(ys), z)
    ox, oy = int(x0) // 256 * 256, int(y0) // 256 * 256
    W, H = (int(x1) // 256 + 1) * 256 - ox, (int(y1) // 256 + 1) * 256 - oy
    mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask)
    for p in rings(geom):
        for i, r in enumerate(p):
            pts = [(a - ox, b - oy) for a, b in (px(c[0], c[1], z) for c in r)]
            if len(pts) >= 3:
                dr.polygon(pts, fill=0 if i else 1)
    m = np.asarray(mask, dtype=bool)
    cls = np.empty((H, W), dtype=np.uint8)
    for ty in range(H // 256):
        for tx in range(W // 256):
            cls[ty * 256:(ty + 1) * 256, tx * 256:(tx + 1) * 256] = tile(z, ox // 256 + tx, oy // 256 + ty)
    n = m.sum()
    if not n:
        return None
    return np.bincount(cls[m], minlength=PRIV + 1) / n


def at_point(lon, lat, z=10):
    x, y = px(lon, lat, z)
    return int(tile(z, int(x) // 256, int(y) // 256)[int(y) % 256, int(x) % 256])


def main():
    t0 = time.time(); os.makedirs(OUT, exist_ok=True)
    asof = get(SITE + 'asof.json'); big = get(SITE + 'fires.json'); L = get(SITE + 'lite.json'); dmg = get(SITE + 'damage.json') or {}
    CA = {'H': 'Human', 'N': 'Natural', 'U': 'Undetermined'}
    fires = []
    for f in big:
        fires.append(dict(id=f['id'], name=f['name'], st=f['st'], ac=f.get('ac') or 0, cost=f.get('cost') or 0, c1=f.get('c1') or 'Unknown', f=f.get('f'),
                          lat=f['lat'], lon=f['lon'], disc=f['disc'], pers=f.get('pers') or 0, fat=f.get('fat') or 0, cnty=f.get('cnty'), fin=f.get('fin') or 0))
    for i in range(len(L['id'])):
        u = L['id'][i]; u = u[1:] if u.startswith('=') else '2026-' + u
        fires.append(dict(id=u, name=L['name'][i], st=L['st'][i], ac=L['ac'][i] or 0, cost=0, c1=CA.get(L['c1'][i], 'Unknown'), f=None if L['f'][i] == -2 else L['f'][i],
                          lat=L['lat'][i], lon=L['lon'][i], disc=T0 + L['disc'][i] * 60000, pers=0, fat=(L.get('fat') or [0] * len(L['id']))[i] or 0, cnty=L['cnty'][i], fin=0))
    for f in fires:
        if f['c1'] not in ('Human', 'Natural', 'Undetermined'):
            f['c1'] = 'Unknown'
        d = dmg.get(f['id']) or {}
        f['sd'] = d.get('d') or 0; f['sm'] = d.get('m') or 0; f['inj'] = d.get('i') or 0; f['dth'] = max(f['fat'], d.get('k') or 0); f['hasd'] = bool(d)
    print(f'fires {len(fires)}, {round(time.time() - t0)} s', flush=True)

    # perimeter files: final perimeters and personnel readings
    need = sorted({f['f'] for f in fires if f['f'] is not None and f['f'] >= 0})
    single = [f['id'] for f in fires if f['f'] == -1]
    B = {}
    def load(u):
        return u, get(SITE + 'fd/' + u + '.json')
    with cf.ThreadPoolExecutor(8) as ex:
        for u, d in ex.map(load, [f'b{b}' for b in need] + single):
            if d is None:
                print('   missing', u, flush=True); continue
            if u.startswith('b'):
                B.update(d)
            else:
                B[u] = d
    print(f'perimeter records for {len(B)} fires, {round(time.time() - t0)} s', flush=True)

    # ---- ownership ----
    own = np.zeros(PRIV + 1); n_over = n_point = 0; ac_over = 0.0
    todo = [f for f in fires if f['ac'] >= 50 and f['id'] in B and B[f['id']].get('per')]
    # warm the tile cache in parallel, then count
    def work(f):
        try:
            return f, overlay(B[f['id']]['per'][-1]['geometry'])
        except Exception as e:  # noqa: BLE001
            print('   overlay failed', f['id'], str(e)[:100], flush=True)
            return f, None
    done = set()
    with cf.ThreadPoolExecutor(10) as ex:
        for k, (f, sh) in enumerate(ex.map(work, todo)):
            if sh is not None:
                own += sh * f['ac']; f['own'] = sh; n_over += 1; ac_over += f['ac']; done.add(f['id'])
            if k % 300 == 0:
                print(f'overlay {k}/{len(todo)}, tiles {len(TILES)}, {round(time.time() - t0)} s', flush=True)
    rest = [f for f in fires if f['id'] not in done and f['ac'] > 0]
    def pt(f):
        try:
            return f, at_point(f['lon'], f['lat'])
        except Exception:  # noqa: BLE001
            return f, PRIV
    with cf.ThreadPoolExecutor(10) as ex:
        for f, c in ex.map(pt, rest):
            own[c] += f['ac']; n_point += 1
    print(f'ownership: overlay {n_over} fires {ac_over:,.0f} ac, by origin point {n_point} fires, tiles {len(TILES)}, failed {len(FAILED)}, {round(time.time() - t0)} s', flush=True)

    # ---- personnel through the season, from the readings on the perimeter records ----
    nd = int((asof['t'] - T0) // DAY) + 1
    daily = np.zeros(nd); nf = np.zeros(nd, dtype=int)
    for f in fires:
        d = B.get(f['id'])
        if not d:
            continue
        pts = [(int((s['t'] - T0) // DAY), s.get('p') or 0) for s in d['steps'] if s.get('p') is not None]
        if not pts or max(p for _, p in pts) <= 0:
            continue
        byday = {}
        for dd, p in pts:
            byday[dd] = max(byday.get(dd, 0), p)
        days = sorted(byday)
        for i, dd in enumerate(days):
            end = days[i + 1] if i + 1 < len(days) else dd + 1   # a reading holds until the next one, at most 5 days
            end = min(end, dd + 5, nd)
            if byday[dd] > 0 and dd < nd:
                daily[max(dd, 0):end] += byday[dd]; nf[max(dd, 0):end] += 1
    pk = int(daily.argmax())

    # ---- tables ----
    S = lambda fs: dict(n=len(fs), ac=round(sum(f['ac'] for f in fs)), cost=round(sum(f['cost'] for f in fs)), nc=sum(1 for f in fs if f['cost'] > 0),
                        sd=sum(f['sd'] for f in fs), sm=sum(f['sm'] for f in fs), dth=sum(f['dth'] for f in fs), inj=sum(f['inj'] for f in fs))  # noqa: E731
    cause = {c: S([f for f in fires if f['c1'] == c]) for c in ('Human', 'Natural', 'Undetermined', 'Unknown')}
    states = {}
    for st in sorted({f['st'] for f in fires}):
        fs = [f for f in fires if f['st'] == st]; s = S(fs)
        s['human'] = sum(1 for f in fs if f['c1'] == 'Human'); s['natural'] = sum(1 for f in fs if f['c1'] == 'Natural')
        s['human_ac'] = round(sum(f['ac'] for f in fs if f['c1'] == 'Human')); s['natural_ac'] = round(sum(f['ac'] for f in fs if f['c1'] == 'Natural'))
        states[st] = s
    months = []
    for m in range(12):
        a = time.mktime((2026, m + 1, 1, 0, 0, 0, 0, 0, 0)) * 1000 - time.timezone * 1000
        fs = [f for f in fires if time.gmtime(f['disc'] / 1000).tm_mon == m + 1 and time.gmtime(f['disc'] / 1000).tm_year == 2026]
        months.append(S(fs))
    sizes = [('100,000 acres or more', 1e5, 1e12), ('10,000 to 99,999', 1e4, 1e5), ('1,000 to 9,999', 1e3, 1e4), ('100 to 999', 100, 1e3), ('10 to 99', 10, 100), ('Under 10 acres', -1, 10)]
    size = [dict(label=l, **S([f for f in fires if lo <= f['ac'] < hi])) for l, lo, hi in sizes]
    slim = lambda f: {k: f[k] for k in ('id', 'name', 'st', 'cnty', 'ac', 'cost', 'c1', 'pers', 'sd', 'dth', 'inj', 'fin')}  # noqa: E731
    out = dict(
        asof=asof['t'], total=S(fires), mapped=len(B), cause=cause, states=states, months=months, size=size,
        top_acres=[slim(f) for f in sorted(fires, key=lambda f: -f['ac'])[:15]], top_cost=[slim(f) for f in sorted(fires, key=lambda f: -f['cost'])[:15]],
        top_pers=[slim(f) for f in sorted(fires, key=lambda f: -f['pers'])[:10]],
        top_struct=[slim(f) for f in sorted(fires, key=lambda f: -f['sd']) if f['sd'] > 0][:10],
        deaths=[slim(f) for f in sorted(fires, key=lambda f: -f['dth']) if f['dth'] > 0],
        injuries=[slim(f) for f in sorted(fires, key=lambda f: -f['inj']) if f['inj'] > 0],
        loss_fires=sum(1 for f in fires if f['hasd']),
        own=dict(classes=[dict(label=LEG[i][1], group=LEG[i][2], ac=round(float(own[i]))) for i in range(PRIV)] + [dict(label='Private or unclassified', group='Private or unclassified', ac=round(float(own[PRIV])))],
                 overlay_fires=n_over, overlay_ac=round(ac_over), point_fires=n_point, failed_tiles=len(FAILED)),
        pers=dict(peak_day=T0 + pk * DAY, peak=round(float(daily[pk])), peak_fires=int(nf[pk]), sum_peaks=sum(f['pers'] for f in fires), fires_with=sum(1 for f in fires if f['pers'] > 0),
                  weekly=[round(float(daily[i:i + 7].max())) for i in range(0, nd, 7)]),
        final_est=round(sum(max(f['fin'], f['cost']) for f in fires)))
    json.dump(out, open(os.path.join(OUT, 'summary.json'), 'w'), separators=(',', ':'))
    g = defaultdict(float)
    for c in out['own']['classes']:
        g[c['group']] += c['ac']
    print('DONE', out['total'], dict(g), out['pers']['peak'], time.strftime('%b %d', time.gmtime(out['pers']['peak_day'] / 1000)), f'{round(time.time() - t0)} s', flush=True)


main()
