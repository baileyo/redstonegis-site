"""Progress over time for the progress pages.

python tools/progress/history.py REPO      rebuild history.json from the git history of usa_lands/index.html
                                           (needs the full history: git fetch --unshallow)
refresh.py calls add_point() each night, which appends today's figures only when they changed.

history.json:
  points: [{date, commit, approx?, s: {state: [records_on_map, area_pct]}}]  one per day the map changed
  notes:  {date: {ab: n}}  project notes created that day (from docs_by_day.txt)
"""
import base64, json, os, re, struct, subprocess, sys
import numpy as np
from shapely.geometry import Polygon
from shapely import contains_xy
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
HFILE = os.path.join(HERE, "history.json")          # seed, committed by hand
WFILE = "/home/claude/work/history.json"             # merged copy the build reads; never in the repo
START = "2026-07-28"

def jobj(s, key):
    i = s.index(key) + len(key)
    return json.JSONDecoder().raw_decode(s[i:])[0]

def patents(page):
    return {k: sum(c for y, t, c in v["years"] if t != 7) for k, v in jobj(page, "SDATA = ").items()}

def grid_cells(page, readfile):
    m = re.search(r"fetch\('(glo_[a-z_]*grid_v[\d_]+\.txt)'\)", page)
    files = [m.group(1)] if m else []
    pm = re.search(r"PARTS=\[(.*?)\];", page)   # progressive load: the grid split into year parts
    if pm: files = re.findall(r"'(glo_[a-z_]*grid_v[\d_]+\.txt)'", pm.group(1))
    names = jobj(page, "META = ")["states"]; out = {}
    for f in files:
        for k, v in grid_one(readfile(f), names).items(): out.setdefault(k, set()).update(v)
    return out

def grid_one(txt, names):
    b = base64.b64decode(txt.strip())
    if b[:4] != b"GLO3": return {}
    E = struct.unpack_from("<I", b, 4)[0]
    ent = np.frombuffer(b, dtype=np.dtype([("la", "<u2"), ("lo", "<u2"), ("st", "u1"), ("n", "<u4")]), count=E, offset=8)
    out = {}
    for i, n in enumerate(names):
        m = ent["st"] == i
        if m.any(): out[n] = set(zip(ent["la"][m].tolist(), ent["lo"][m].tolist()))
    return out

_MASK = {}
def masks(page):
    """0.1-degree cells whose centre is inside each state outline of this page's topology."""
    topo = jobj(page, "STATES = ")
    key = json.dumps(topo["transform"]) + str(len(topo["arcs"]))
    if key in _MASK: return _MASK[key]
    sc, tr = topo["transform"]["scale"], topo["transform"]["translate"]; arcs = []
    for a in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in a: x += dx; y += dy; pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
        arcs.append(pts)
    def ring(idx):
        pts = []
        for k in idx:
            p = arcs[k] if k >= 0 else arcs[~k][::-1]; pts.extend(p if not pts else p[1:])
        return pts
    out = {}
    for g in topo["objects"]["states"]["geometries"]:
        n = g["properties"]["name"]; polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        geo = unary_union([Polygon(ring(p[0]), [ring(h) for h in p[1:]]).buffer(0) for p in polys])
        minx, miny, maxx, maxy = geo.bounds
        la = np.arange(int(np.floor((miny + 90) * 10)), int(np.ceil((maxy + 90) * 10)) + 1)
        lo = np.arange(int(np.floor((minx + 180) * 10)), int(np.ceil((maxx + 180) * 10)) + 1)
        LA, LO = np.meshgrid(la, lo, indexing="ij")
        ins = contains_xy(geo, (LO / 10 - 180 + .05).ravel(), (LA / 10 - 90 + .05).ravel())
        out[n] = set(zip(LA.ravel()[ins].tolist(), LO.ravel()[ins].tolist()))
    _MASK[key] = out
    return out

def point(pages):
    """pages: list of (page_html, readfile) — main map first, then territories page if any."""
    rec, cells = {}, {}
    for page, rf in pages:
        for k, v in patents(page).items(): rec.setdefault(k, v)
        try:
            for k, v in grid_cells(page, rf).items(): cells.setdefault(k, v)
        except Exception as e: print("grid not read:", e)
    M = masks(pages[0][0])
    s = {}
    for n, r in rec.items():
        if not r: continue
        S = M.get(n)
        if S: a = round(100 * len(cells.get(n, set()) & S) / len(S), 1)
        else: a = None
        if S is not None and a == 0 and len(S) < 100: a = 100.0   # small islands mapped by unit
        s[n] = [r, a]
    return s

def notes():
    d = {}
    for line in open(os.path.join(HERE, "docs_by_day.txt")):
        if line[:2] != "20": continue
        day, *toks = line.split()
        c = {}
        for t in toks: c[t] = c.get(t, 0) + 1
        d[day] = c
    return d

def rebuild(repo):
    git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
    log = git("log", "--format=%H %cI", "origin/main", "--", "usa_lands/index.html", "GLO/index.html").decode().split("\n")
    last = {}
    for l in log:
        if not l: continue
        h, t = l.split()
        day = t[:10]   # commit time in the committer's zone (Denver); the site's day
        last.setdefault(day, h)   # log is newest first: keep the day's last commit
    pts = []
    for day in sorted(last):
        h = last[day]
        # The pages were in GLO/ until 24 Dec 2026, so older commits have them there.
        folder = "usa_lands" if git("ls-tree", "--name-only", h, "usa_lands/index.html").strip() else "GLO"
        rf = lambda f, h=h, folder=folder: git("show", f"{h}:{folder}/{f}").decode()
        pages = [(rf("index.html"), rf)]
        try: pages.append((rf("territories.html"), rf))
        except subprocess.CalledProcessError: pass
        pts.append({"date": day, "commit": h[:7], "s": point(pages)})
        print(day, h[:7], len(pts[-1]["s"]), "states", sum(v[0] for v in pts[-1]["s"].values()))
    # Before the repo: the map was first uploaded by hand in early November with the 30 federal states
    # (exact day not recorded). Approximate it with the first tracked version minus the states added that day.
    first = pts[0]
    fed = {k: v for k, v in first["s"].items() if k not in ("Texas", "North Carolina")}
    pts.insert(0, {"date": "2026-11-08", "commit": "", "approx": True, "s": fed})
    return pts

EMBED = re.compile(r'<script type="application/json" id="progress-history">(.*?)</script>', re.S)

def load(published_page=None):
    """The seed file, or the copy embedded in the published progress.html if that one is newer.
    The nightly refresh commits only the pages, so the embedded copy is what carries the history forward."""
    cands = []
    if os.path.exists(HFILE): cands.append(json.load(open(HFILE)))
    if published_page and os.path.exists(published_page):
        m = EMBED.search(open(published_page, encoding="utf-8").read())
        if m: cands.append(json.loads(m.group(1)))
    if not cands: return {"points": []}
    return max(cands, key=lambda h: (h["points"][-1]["date"] if h.get("points") else "", len(h.get("points", []))))

def add_point(SD, area, today, commit="", published_page=None):
    h = load(published_page)
    s = {n: [v["patents"], area.get(n, {}).get("pct")] for n, v in SD.items() if v["patents"]}
    pts = [p for p in h["points"] if p["date"] != today]
    if not pts or pts[-1]["s"] != s:
        pts.append({"date": today, "commit": commit, "s": s})
    h["points"] = pts; h["notes"] = notes(); h["start"] = START
    os.makedirs(os.path.dirname(WFILE), exist_ok=True)
    json.dump(h, open(WFILE, "w"), separators=(",", ":"))
    return h

if __name__ == "__main__":
    repo = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    pts = rebuild(repo)
    json.dump({"start": START, "points": pts, "notes": notes()}, open(HFILE, "w"), separators=(",", ":"))
    print("wrote", HFILE, len(pts), "points")
