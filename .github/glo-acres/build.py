"""Builds the GLO main map's acreage files from the live patent tiles.

  glo_acres.json       acres by state x year x entry type, for the bar graph (Patents / Acres switch)
  glo_acres_grid.txt   acres for every record of the main grid file, in the grid's own order,
                       so the map can shade cells by acres

Run by .github/workflows/glo-acres-refresh.yml after every deploy (and by hand):
  python build.py <GLO dir> <tiles dir> <out dir> [--force]
An empty or missing GLO dir means: take index.html and its grid file from the live site.
The tiles dir is filled from https://redstonegis.com/usa_lands/d/ (the repo holds only some tiles).
Exits 0 without writing anything when the live files already match the grid and the tiles (fingerprinted from
their HTTP headers, so an edit inside a tile is noticed).

Counting rules (same as the States tab where it has an acreage total):
- each patent once per (state, id); undated records left out; acres as given on the record (tile field p[4]);
- left out: records of 1,000,000 acres or more in AK, AZ, NM, ND, OR, SD, UT, WA (statehood grants to the
  state, two ANCSA conveyances, the Maxwell grant) and South Carolina entries of 10,000 acres or more;
- a patent with no acreage but a plain PLSS aliquot description on every row gets the nominal acres of that
  description (section = 640; not mineral or townsite patents); the share of such acres goes into 'desc';
- a record's tile field p[11] says where an acreage came from when it is not on the record (Maine: A township land
  area, AB area less a lottery share, G/L Greenleaf 1829); the share of A/AB acres goes into 'est';
- left out: resales by a private seller (New York: Holland Land Company and Phelps and Gorham deeds; the tracts sold
  inside Macomb's Purchase after its Great Tracts were patented; Ohio: the Ohio Company's division and Donation Tract
  lots and Symmes's deeds, inside the U.S. patents of 1792 and 1794), whose land was
  already counted when the state granted it; the acres left out go into 'resale';
- left out: a New Jersey proprietors' resurvey with the same holder and place as an earlier survey (the land was
  counted then), and Maine townships assigned to Massachusetts or Maine in the divisions of 1822-27 (public, not
  sold); the latter go into 'public';
- on the map a patent's acres are shared equally among its location rows, so a tract that spans many
  cells is not counted in full in each of them.
"""
import base64, collections, gzip, hashlib, json, os, re, struct, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

SITE = 'https://redstonegis.com/usa_lands/'
RESALE = re.compile(r'^(Holland Land Company|Phelps and Gorham|Private conveyance'
                    r'|Ohio Company of Associates, division|Ohio Company, Donation Tract lot'   # inside the 1792 U.S. patents
                    r"|(Deed|Quitclaim|Forfeiture deed) from John Cleves Symmes|Sheriff's sale of John Cleves Symmes)", re.I)   # inside the 1794 patent   # a private seller: land already out of public hands
PUBLIC = re.compile(r'^Division of the public lands between', re.I)   # Maine: townships assigned to Massachusetts or Maine, not sold
CAPS = {'Oregon': 1e6, 'Alaska': 1e6, 'Washington': 1e6, 'Arizona': 1e6, 'Utah': 1e6, 'New Mexico': 1e6,
        'North Dakota': 1e6, 'South Dakota': 1e6, 'South Carolina': 1e4}


def get(url, tries=4):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'redstonegis-acres-build'}), timeout=120) as r:
                return r.read()
        except Exception as e:
            if t == tries - 1: raise
            wait = 30 * 2 ** t   # 30 s, 60 s, 120 s: give a busy server time to recover (run 49359056823 timed out retrying at once)
            print(f'get {url}: {e}; retrying in {wait} s', file=sys.stderr, flush=True)
            time.sleep(wait)


QUART = ('NE', 'NW', 'SE', 'SW')


def aliquot_acres(desc):
    """Nominal acres of a PLSS aliquot description ('SWNE' 40, 'W 1/2SW' 80, 'NE' 160, 'S 1/2SE; S 1/2SW' 160),
    taking a section as 640 acres. None when any part is not a plain aliquot (lots, metes and bounds, town lots...).
    The page has the same rule (aliquotAcres) for the cell list."""
    if not desc: return None
    tot = 0.0
    for part in str(desc).split(';'):
        t = re.sub(r'\s+', '', part.upper().replace('½', '1/2'))
        if not t: continue
        f = 1.0; i = 0
        while i < len(t):
            if t[i] in 'NSEW' and t[i + 1:i + 4] == '1/2': f *= 0.5; i += 4
            elif t[i:i + 2] in QUART: f *= 0.25; i += 2
            else: return None
        if f == 1.0: return None
        tot += 640 * f
    return tot or None


def grid_hash(recs):
    """Same 32-bit check value the page computes over (count, year, type, state) in file order."""
    h = 0
    for y, k, c, s in recs:
        h = (h * 31 + c + y * 7 + k * 13 + s * 17) & 0xFFFFFFFF
    return h


def main():
    glo, tiles, out = sys.argv[1:4]; force = '--force' in sys.argv
    os.makedirs(glo, exist_ok=True)
    if not os.path.exists(os.path.join(glo, 'index.html')):          # empty dir: use what is live now
        open(os.path.join(glo, 'index.html'), 'wb').write(get(SITE + 'index.html?acres=1'))
    html = open(os.path.join(glo, 'index.html'), encoding='utf-8').read()
    gridname = re.search(r"fetch\('(glo_grid_v\d+\.txt)'\)", html).group(1)
    if not os.path.exists(os.path.join(glo, gridname)):
        open(os.path.join(glo, gridname), 'wb').write(get(SITE + gridname))
    META = json.loads(re.search(r'const META = (\{.*?\});\n', html).group(1))
    SDATA = json.loads(re.search(r'const SDATA = (\{.*?\});\n', html).group(1))
    Y0 = int(re.search(r'Y0 = (\d+)', html).group(1))
    AB = dict(re.findall(r"'([A-Z][A-Za-z ]+)':'([A-Z]{2})'", re.search(r'const ST_AB=\{(.*?)\};', html).group(1)))
    NAME = {v: k for k, v in AB.items()}
    GSTATES = META['states']

    # the main grid, record by record (same layout the page reads)
    b = base64.b64decode(open(os.path.join(glo, gridname)).read().strip())
    assert b[:4] == b'GLO3'
    E = struct.unpack_from('<I', b, 4)[0]; off = 8; ents = []
    for i in range(E): ents.append(struct.unpack_from('<HHBI', b, off)); off += 9
    recs = []  # (year index, type, count, state index) and the cell, in file order
    cells = []
    for la, lo, s, n in ents:
        for j in range(n):
            y, k, c = struct.unpack_from('<HBH', b, off); off += 5
            recs.append((y, k, c, s)); cells.append((la, lo))
    assert off == len(b)
    T = len(recs); H = grid_hash(recs)
    tindex = get(SITE + 'd/index.json')
    names = list(json.loads(tindex)['tiles'])
    # fingerprint of the live tiles from their headers (size, date, ETag), so a change inside a tile is noticed
    def head(n):
        for t in range(4):
            try:
                req = urllib.request.Request(SITE + 'd/' + n + '.json.gz', method='HEAD', headers={'User-Agent': 'redstonegis-acres-build'})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return '%s|%s|%s|%s' % (n, r.headers.get('Content-Length'), r.headers.get('Last-Modified'), r.headers.get('ETag'))
            except Exception:
                if t == 3: raise
    with ThreadPoolExecutor(16) as ex: heads = list(ex.map(head, names))
    src = {'grid': gridname, 't': T, 'h': H, 'tiles': hashlib.md5('\n'.join(heads).encode()).hexdigest(), 'rule': 6}
    print('grid', gridname, 'records', T, 'check', H, flush=True)

    if not force:
        try:
            live = json.loads(get(SITE + 'glo_acres.json?src=1'))
            if live.get('src') == src:
                print('live acreage files are current; nothing to do'); open(os.path.join(out, 'SKIP'), 'w').write('current'); return
        except Exception:
            pass

    # tiles from the live site
    os.makedirs(tiles, exist_ok=True)
    def fetch(n):
        p = os.path.join(tiles, n + '.json.gz')
        open(p, 'wb').write(get(SITE + 'd/' + n + '.json.gz'))
    with ThreadPoolExecutor(8) as ex: list(ex.map(fetch, names))
    print('tiles', len(names), flush=True)

    def tile_iter():
        for n in names:
            d = json.loads(gzip.decompress(open(os.path.join(tiles, n + '.json.gz'), 'rb').read()))
            for key, c in d['c'].items():
                la, lo = map(int, key.split('_'))
                for p in c['p']:
                    ab = c['l'][p[7]][0]
                    if ab in NAME: yield la, lo, NAME[ab], p, (d['a'][p[3]] if isinstance(p[3], int) and p[3] < len(d['a']) else ''), c['l'][p[7]]

    # pass 1: rows per (state, id), so a patent's acres can be shared among its rows
    # and, for patents with no acreage, an estimate from the legal description of each row (None if any row has none)
    rows = collections.Counter(); desc = {}; njret = {}
    njkey = lambda p, loc: (re.sub(r'\W', '', str(p[2]).lower())[:10], str(loc[2] if len(loc) > 2 else '')[:20])
    for la, lo, st, p, au, loc in tile_iter():
        key = (st, p[0]); rows[key] += 1
        if st == 'New Jersey' and 'Proprietors' in au and 'resurvey' not in au and p[1]:   # New Jersey surveys a resurvey may repeat
            k = njkey(p, loc); njret[k] = min(njret.get(k, p[1]), p[1])
        if (p[4] or 0) > 0 or p[8] == 3 or 'townsite' in au.lower(): desc[key] = None; continue
        a = aliquot_acres(p[5]) if len(p) > 5 else None
        desc[key] = None if a is None or (key in desc and desc[key] is None) else desc.get(key, 0) + a
    # pass 2
    seen = set(); bar = collections.defaultdict(float); cellac = collections.defaultdict(float)
    public = collections.Counter(); resale = collections.Counter(); dated = collections.Counter(); withac = collections.Counter(); estac = collections.Counter(); descac = collections.Counter()
    for la, lo, st, p, au, loc in tile_iter():
        key = (st, p[0]); first = key not in seen
        if first: seen.add(key)
        if not p[1]: continue
        y = p[1] // 10000
        if first: dated[st] += 1
        ac = p[4] or 0; fromdesc = False
        if ac <= 0 and desc.get(key): ac = desc[key]; fromdesc = True     # estimated from the legal description
        if ac <= 0 or (st in CAPS and ac >= CAPS[st]): continue
        if PUBLIC.match(au or ''):
            if first: public[st] += ac
            continue
        if (st == 'New Jersey' and 'resurvey' in au and njret.get(njkey(p, loc), 99999999) <= p[1]) or RESALE.match(au or '') or (len(p) > 10 and "part of Macomb's Purchase" in str(p[10] or '')):   # a later sale inside Macomb's Great Tracts, already patented
            if first: resale[st] += ac
            continue
        if first:
            withac[st] += 1; bar[(st, y, p[8])] += ac
            if fromdesc: descac[st] += ac
            if len(p) > 11 and p[11] in ('A', 'AB'): estac[st] += ac   # an area standing in for a missing figure (Maine)
        cellac[(la, lo, st, y - Y0, p[8])] += ac / rows[key]

    # bar graph file
    states = collections.defaultdict(list)
    for (st, y, k), v in sorted(bar.items()): states[st].append([y, k, round(v, 1)])
    ratio = {}; cover = {}
    for st, r in states.items():
        sd = (SDATA.get(st) or {}).get('acres') or 0
        if sd: ratio[st] = round(sum(x[2] for x in r) / sd, 3)
        else: cover[st] = round(withac[st] / max(1, dated[st]), 3)   # no States tab total: share of patents that state acres
    differ = {st: v for st, v in ratio.items() if abs(v - 1) > 0.03}
    est = {st: round(v / sum(x[2] for x in states[st]), 3) for st, v in estac.items() if v > 0 and states.get(st)}
    fromdesc = {st: round(v / sum(x[2] for x in states[st]), 3) for st, v in descac.items() if states.get(st) and v / sum(x[2] for x in states[st]) >= 0.001}
    differ_n = {st: [withac[st], (SDATA.get(st) or {}).get('acres_n') or 0] for st in differ}   # patents with acres on the map vs. on the States tab
    bj = dict(v=3, src=src, note='acres per state, year and entry type, as given on each record; each patent once per state; undated left out',
              caps=CAPS, public={k: round(v) for k, v in public.items()}, resale={k: round(v) for k, v in resale.items()}, differ=differ, differ_n=differ_n, cover=cover, est=est, desc=fromdesc, states=states)

    # map file: acres for each grid record, rounded to whole acres, in grid order
    A = bytearray(b'GLA1' + struct.pack('<II', T, H)); used = 0.0; tot = sum(cellac.values())
    for (y, k, c, s), (la, lo) in zip(recs, cells):
        v = cellac.get((la, lo, GSTATES[s], y, k), 0.0); used += v
        A += struct.pack('<I', int(round(v)))
    os.makedirs(out, exist_ok=True)
    json.dump(bj, open(os.path.join(out, 'glo_acres.json'), 'w'), separators=(',', ':'))
    open(os.path.join(out, 'glo_acres_grid.txt'), 'w').write(base64.b64encode(bytes(A)).decode())
    print('states', len(states), 'differ', differ, 'cover', cover, 'est', est, 'desc', fromdesc)
    print('map acres placed on grid records: %.1f%% of %.0f' % (100 * used / max(1, tot), tot))
    # refuse to publish something clearly broken
    if used < 0.97 * tot or len(states) < 40: sys.exit('acreage did not line up with the grid; nothing written for upload')


if __name__ == '__main__':
    main()
