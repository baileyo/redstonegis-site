"""Rebuild usa_lands/progress.html and usa_lands/states/*.html from the site's current map files.

Usage (from the repo root):  python tools/progress/refresh.py .
Needs numpy and shapely. Writes its working files to /home/claude/work (the other scripts read them there).

Refreshes automatically: record counts, acreage, area coverage, timelines, year spans, the
federal and territory method text (from the pages' About sections), and source lists.
Does NOT refresh: the per-state judgments in data.py (record-total estimates, parcel shares,
stages, notes, hours left) and the hand-written method text in content.py / content2.py.
"""
import base64, html, json, os, re, shutil, struct, subprocess, sys
import numpy as np
from shapely.geometry import Polygon
from shapely import contains_xy
from shapely.ops import unary_union

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
GLO = os.path.join(REPO, "usa_lands")
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = "/home/claude/work"
os.makedirs(WORK, exist_ok=True)
cl = lambda x: html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", "", x))).strip()

def read(p): return open(os.path.join(GLO, p), encoding="utf-8").read()
def jobj(s, key):
    i = s.index(key) + len(key)
    return json.JSONDecoder().raw_decode(s[i:])[0]

def about(s):
    a = s.index("About this map") if "About this map" in s else 0
    parts = re.split(r"<h[2-4][^>]*>(.*?)</h[2-4]>", s[a:]); secs = {}
    for i in range(1, len(parts), 2):
        h = cl(parts[i])
        secs[h] = {"p": [p for p in (cl(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", parts[i + 1], re.S)) if p]}
        if h == "Sources": break
    return secs

def sources(s):
    a = s.index('<dl class="src">')
    return [[cl(k), cl(v)] for k, v in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", s[a:s.index("</dl>", a)], re.S)]

def sdata(s):
    d = jobj(s, "SDATA = ")
    return {k: dict(records=v["records"], patents=sum(c for y, t, c in v["years"] if t != 7), acres=v.get("acres"),
                    types={t: sum(c for y, tt, c in v["years"] if tt == t) for t in range(8)}, years=v["years"]) for k, v in d.items()}

def decode_grid(page, names):
    gfile = re.search(r"fetch\('(glo_[a-z_]*grid_v\d+\.txt)'\)", page).group(1)
    y0 = int(re.search(r"Y0 = (\d+)", page).group(1))
    b = base64.b64decode(open(os.path.join(GLO, gfile)).read().strip()); assert b[:4] == b"GLO3", gfile
    E = struct.unpack_from("<I", b, 4)[0]
    ent = np.frombuffer(b, dtype=np.dtype([("la", "<u2"), ("lo", "<u2"), ("st", "u1"), ("n", "<u4")]), count=E, offset=8)
    T = int(ent["n"].sum())
    rec = np.frombuffer(b, dtype=np.dtype([("y", "<u2"), ("k", "u1"), ("c", "<u2")]), count=T, offset=8 + 9 * E)
    st = np.repeat(ent["st"], ent["n"].astype(np.int64)); eid = np.repeat(np.arange(E), ent["n"].astype(np.int64))
    out = {}
    for i, n in enumerate(names):
        m = st == i
        if not m.any(): continue
        cs = np.bincount(eid[m], weights=rec["c"][m].astype(int), minlength=E); idx = np.nonzero(cs)[0]
        out[n] = [[int(ent["la"][j]), int(ent["lo"][j]), int(cs[j])] for j in idx]
    return gfile, out

main = read("index.html")
meta = jobj(main, "META = "); json.dump(meta, open(f"{WORK}/meta.json", "w"))
SD = sdata(main); secs = about(main); src = sources(main)
cells = {}
gname, c = decode_grid(main, meta["states"]); cells.update(c)
terr_grid = None
if os.path.exists(os.path.join(GLO, "territories.html")):
    tp = read("territories.html")
    tSD = sdata(tp); SD.update({k: v for k, v in tSD.items() if k not in SD})
    for k, v in about(tp).items():
        if k not in secs: secs[k] = v
    try:
        keys = {k for k, _ in src}; src += [x for x in sources(tp) if x[0] not in keys]
    except ValueError: pass
    try:
        tmeta = jobj(tp, "META = "); terr_grid, tc = decode_grid(tp, tmeta["states"]); cells.update({k: v for k, v in tc.items() if k not in cells})
    except Exception as e: print("territory grid not read:", e)
json.dump(secs, open(f"{WORK}/about_secs.json", "w"), ensure_ascii=False)
json.dump(src, open(f"{WORK}/sources_list.json", "w"), ensure_ascii=False)
json.dump({k: {kk: vv for kk, vv in v.items() if kk != "years"} for k, v in SD.items()}, open(f"{WORK}/sdata.json", "w"))

# area coverage and outlines from the page's state topology
topo = jobj(main, "STATES = ")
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
area, outl = {}, {}
for g in topo["objects"]["states"]["geometries"]:
    n = g["properties"]["name"]; polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
    geo = unary_union([Polygon(ring(p[0]), [ring(h) for h in p[1:]]).buffer(0) for p in polys])
    minx, miny, maxx, maxy = geo.bounds
    la = np.arange(int(np.floor((miny + 90) * 10)), int(np.ceil((maxy + 90) * 10)) + 1); lo = np.arange(int(np.floor((minx + 180) * 10)), int(np.ceil((maxx + 180) * 10)) + 1)
    LA, LO = np.meshgrid(la, lo, indexing="ij"); ins = contains_xy(geo, (LO / 10 - 180 + .05).ravel(), (LA / 10 - 90 + .05).ravel())
    S = set(zip(LA.ravel()[ins].tolist(), LO.ravel()[ins].tolist())); o = {(a, b) for a, b, _ in cells.get(n, [])}
    pct = round(100 * len(o & S) / max(1, len(S)), 1)
    if n in SD and SD[n]["patents"] and not o & S and len(S) < 100: pct = 100.0   # small islands mapped by unit
    area[n] = dict(total=len(S), occ_in=len(o & S), pct=pct)
    sim = geo.simplify(0.01 if n != "Alaska" else 0.05); gs = [sim] if sim.geom_type == "Polygon" else list(sim.geoms)
    big = max(gg.area for gg in gs)
    outl[n] = [[[round(x, 3), round(y, 3)] for x, y in gg.exterior.coords] for gg in gs if gg.area > max(0.002, big * 0.002)]
det, gst = {}, {}
for n, v in SD.items():
    h = {}
    for y, t, c in v["years"]:
        if t != 7: h[y] = h.get(y, 0) + c
    det[n] = {"hist": h, "cells": cells.get(n, [])}
    if h: gst[n] = {"y0": min(h), "y1": max(h)}
json.dump(area, open(f"{WORK}/area_cov.json", "w")); json.dump(outl, open(f"{WORK}/outlines.json", "w"))
json.dump(det, open(f"{WORK}/state_detail.json", "w")); json.dump(gst, open(f"{WORK}/grid_stats.json", "w"))
vt = os.path.join(GLO, "vt-lots.html")
if os.path.exists(vt):
    rows = []
    for r in re.findall(r"<tr>(.*?)</tr>", open(vt, encoding="utf-8").read(), re.S):
        c2 = [cl(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if len(c2) >= 5 and c2[4].endswith("%"): rows.append((c2[0], int(c2[1].replace(",", "")), c2[2], int(c2[4][:-1])))
    json.dump(rows, open(f"{WORK}/vt_cov.json", "w"))
else:  # the Vermont lot pages were retired (Dec 2026); the lots are on parcels.html; keep the town coverage table
    shutil.copy(os.path.join(HERE, "vt_cov.json"), f"{WORK}/vt_cov.json")
shutil.copy(os.path.join(HERE, "docs.txt"), f"{WORK}/docs.txt")
print("main grid", gname, "| territory grid", terr_grid, "| states", len(meta["states"]))
sys.path.insert(0, HERE); import history, datetime, zoneinfo
_today = datetime.datetime.now(zoneinfo.ZoneInfo("America/Denver")).date().isoformat()
_h = history.add_point(SD, area, _today, published_page=os.path.join(GLO, "progress.html"))
print("history:", len(_h["points"]), "points, last", _h["points"][-1]["date"])
DATE_RE = re.compile(r"\d{1,2} (January|February|March|April|May|June|July|August|September|October|November|December) 20\d\d|Preview build, |Built ")
def outputs():
    fs = [os.path.join(GLO, "progress.html")] + [os.path.join(GLO, "states", f) for f in sorted(os.listdir(os.path.join(GLO, "states")))] if os.path.isdir(os.path.join(GLO, "states")) else []
    return {f: DATE_RE.sub("", open(f, encoding="utf-8").read()) for f in fs if os.path.exists(f)}
before = outputs()
subprocess.run([sys.executable, os.path.join(HERE, "build.py"), GLO, "site"], check=True, cwd=HERE)
after = outputs()
changed = [os.path.relpath(f, REPO) for f in after if before.get(f) != after[f]]
print(f"SUBSTANTIVE CHANGES: {len(changed)} file(s)" + ("" if not changed else ": " + ", ".join(changed[:12]) + (" …" if len(changed) > 12 else "")))
