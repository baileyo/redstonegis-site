"""Progress-over-time charts for progress.html and each state page (data: history.json)."""
import datetime, html, json, math, os
esc = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
_W = "/home/claude/work/history.json"   # written by refresh.py (seed + published copy + today)
H = json.load(open(_W if os.path.exists(_W) else os.path.join(HERE, "history.json")))
D0 = datetime.date.fromisoformat(H.get("start", "2026-07-28"))
day = lambda s: (datetime.date.fromisoformat(s) - D0).days
PTS = sorted(H["points"], key=lambda p: p["date"])
NOTES = H.get("notes", {})
LIVE = "2026-11-01"   # start of the zoomed view

def fmt(s):
    d = datetime.date.fromisoformat(s); return f"{d.day} {d.strftime('%b')}"

# Dated events before and around the map. Each has its source, so the dates can be checked.
NATIONAL = [
    ("2026-07-28", "Project folder 20260728_DOI_GLO set up and first source files downloaded: start of the project", "folder and file dates on Connor's PC"),
    ("2026-09-08", "GLO Records extraction tool written (three versions) and first test pull of Ohio patents", "Code\\GLO Records Extraction Tool v3 file dates"),
    ("2026-09-09", "Federal records downloaded state by state from BLM's GLO Records search, 9–25 September", "each state's _progress.json in Data Extract"),
    ("2026-09-19", "First GeoPackages built from the downloaded records (Round 1 processing, Alabama first)", "Round1 processing.txt, 19 Sep"),
    ("2026-10-08", "Survey-grid join fixed for Kansas, Wisconsin and Ohio (BLM first-division keys)", "build_glo_patents_gis.py backups of 7–8 Oct"),
    ("2026-11-02", "Placement fixed with township outlines and county fitting; web map in progress", "apply_glo_location_fix.py, 2 Nov"),
    ("2026-11-05", "Backfill past BLM's 100,000-record search cap for 27 states, 2–6 November", "each state's _backfill_progress.json; GLO_Download_Audit.xlsx, 6 Nov"),
    ("2026-11-08", "Map live with the 30 federal states (uploaded by hand; day approximate)", "site repository begins 8 Nov; map not yet tracked in it"),
    ("2026-11-15", "Texas and North Carolina added; map tracked in the site repository from here on", "commit 5a98a4e"),
    ("2026-11-29", "Territories added (moved to their own page on 30 Nov)", "publish log, 29–30 Nov"),
    ("2026-11-30", "Progress and methods pages published", "publish log, 30 Nov"),
    ("2026-12-01", "Federal parcels built: 92% of patents get their own quarter-quarter or lot polygon", "parcel build notes, 1–2 Dec"),
]
# Per federal state: first download (earliest _jsonl file) and the backfill past the 100,000-record cap (_backfill_progress.json).
FED_DL = {"Alabama": ("2026-09-23", "2026-11-02"), "Alaska": ("2026-09-25", "2026-11-05"), "Arizona": ("2026-09-11", None),
    "Arkansas": ("2026-09-11", "2026-11-02"), "California": ("2026-09-16", "2026-11-05"), "Colorado": ("2026-09-16", "2026-11-05"),
    "Florida": ("2026-09-17", None), "Idaho": ("2026-09-17", "2026-11-05"), "Illinois": ("2026-09-09", "2026-11-05"),
    "Indiana": ("2026-09-09", "2026-11-03"), "Iowa": ("2026-09-09", "2026-11-05"), "Kansas": ("2026-09-17", "2026-11-03"),
    "Louisiana": ("2026-09-17", "2026-11-03"), "Michigan": ("2026-09-10", "2026-11-03"), "Minnesota": ("2026-09-17", "2026-11-05"),
    "Mississippi": ("2026-09-17", "2026-11-03"), "Missouri": ("2026-09-18", "2026-11-03"), "Montana": ("2026-09-18", "2026-11-05"),
    "Nebraska": ("2026-09-09", "2026-11-04"), "Nevada": ("2026-09-18", None), "New Mexico": ("2026-09-18", "2026-11-04"),
    "North Dakota": ("2026-09-18", "2026-11-06"), "Ohio": ("2026-09-09", "2026-11-04"), "Oklahoma": ("2026-09-18", "2026-11-06"),
    "Oregon": ("2026-09-18", "2026-11-06"), "South Dakota": ("2026-09-18", "2026-11-06"), "Utah": ("2026-09-18", "2026-11-06"),
    "Washington": ("2026-09-19", "2026-11-06"), "Wisconsin": ("2026-09-10", "2026-11-04"), "Wyoming": ("2026-09-19", "2026-11-02")}
CAP = 100000

def harvest(rows):
    """Reconstructed: federal records in the project database by date. A state's first download is counted
    at up to the search cap (all of it where no backfill was needed); the rest on its backfill date."""
    ev = {}
    for r in rows:
        if r["name"] not in FED_DL: continue
        a, b = FED_DL[r["name"]]; n = r["rec"][0]
        first = n if not b else min(n, CAP)
        ev[a] = ev.get(a, 0) + first
        if b: ev[b] = ev.get(b, 0) + n - first
    out, tot = [], 0
    for d in sorted(ev): tot += ev[d]; out.append((d, tot))
    return out
FED_EVENTS = [NATIONAL[i] for i in (0, 1, 3, 5, 7, 11)]
STATE_FED_EXTRA = {"Kansas": [NATIONAL[4]], "Wisconsin": [NATIONAL[4]], "Ohio": [NATIONAL[4]],
                   "Alaska": [("2026-12-02", "Alaska U.S. Surveys and BLM conveyed-lands layers matched to patents", "parcel build notes, 2 Dec")]}
# Where the project folder predates the first note, the folder date is the start.
# Checked 3 Dec against file dates in data\Other_States_Research, data\New_York and data\Kentucky on the project PC:
# every state's earliest saved file falls on or after its first project note, except New York (16 Sep).
BEGAN = {"TX": ("2026-11-09", "folder 20261109_Texas_GLO"), "SC": ("2026-11-15", "folder 20261115_SC_State_Plats"),
         "MD": ("2026-11-15", "folder 20261115_Maryland_Land_Patents"),
         "NY": ("2026-09-16", "file dates in data\\New_York: NYS tax parcels, State Archives map A0273-78 scan, refugee-lands report")}
SOURCES_SAVED = {"NY": ("2026-11-09", "Project folder 20261109_New_York_Land_Patents set up", "folder name"),
                 "PA": ("2026-11-15", "McKean County warrant maps georeferenced", "file dates in Other_States_Research\\pennsylvania\\geo"),
                 "WV": ("2026-11-16", "Monongahela tract-map sheets extracted", "file dates in pennsylvania\\_west_virginia\\geo"),
                 "KY": ("2026-11-15", "Kentucky Land Office pages harvested", "file dates in data\\Kentucky\\raw"),
                 "GA": ("2026-11-18", "Georgia Archives plat index harvested", "file dates in Other_States_Research\\georgia"),
                 "TN": ("2026-11-16", "Ocoee plat pages saved from Ancestry", "file dates in tennessee\\ancestry_plats"),
                 "VT": ("2026-11-17", "Statewide charter table built", "file dates in vermont\\out"),
                 "NJ": ("2026-11-16", "East Jersey survey maps georeferenced", "file dates in new_jersey\\east_jersey"),
                 "HI": ("2026-11-27", "Ahupuaʻa polygons and 1848 land table saved", "file dates in Other_States_Research\\hawaii"),
                 "DC": ("2026-11-29", "1791 proprietors and city-lot join built", "file dates in Other_States_Research\\dc\\out"),
                 "TX": ("2026-11-10", "Texas GLO scraper written and pilot run", "file dates in 20261109_Texas_GLO"),
                 "MD": ("2026-11-16", "Anne Arundel patent records and tracts built", "file dates in 20261115_Maryland_Land_Patents\\out"),
                 "SC": ("2026-11-16", "Plat crawl script and first grant-index transcription", "file dates in 20261115_SC_State_Plats"),
                 "CT": ("2026-11-17", "Fire Lands sufferers table built", "file dates in 20261117_Connecticut_Land_Grants\\out"),
                 "ME": ("2026-11-17", "Township-origin table begun", "file dates in 20261117_Maine_Land_Grants"),
                 "MA": ("2026-11-18", "Town-grant table built", "file dates in 20261117_Massachusetts_Maine_Land_Grants\\out"),
                 "NH": ("2026-11-17", "State Papers fetch script written", "file dates in 20261117_New_Hampshire_Land_Grants\\scripts"),
                 "RI": ("2026-11-17", "Vacant-land sales table built", "file dates in 20261117_Rhode_Island_Land_Grants\\out")}
PARCEL = {"PA": ("2026-11-10", "McKean County warrant pilot"), "NY": ("2026-11-10", "Military Tract lots"),
          "NJ": ("2026-11-16", "Somerset (Raritan) pilot"), "WV": ("2026-11-16", "Monongahela tract maps"),
          "MD": ("2026-11-16", "Howard County patents"), "TN": ("2026-11-16", "Ocoee District plats"),
          "NH": ("2026-11-18", "Stoddard lots"), "VT": ("2026-11-19", "Glover lots"), "RI": ("2026-11-19", "East Greenwich farms"),
          "GA": ("2026-11-19", "land-lottery lots"), "OH": ("2026-11-24", "section-level placement from ODNR outlines"),
          "CT": ("2026-11-24", "Hartford home lots"), "HI": ("2026-11-27", "grants and awards detail stage"),
          "MA": ("2026-11-28", "Becket lots"), "DE": ("2026-11-29", "tract fitting"), "DC": ("2026-11-29", "city lots"),
          "TX": ("2026-11-15", "survey polygons joined at build (97.5%)"), "SC": ("2026-12-02", "town lots plan")}

def series(names, weight=None):
    """Per point: records on the map, area-weighted coverage, how many of `names` are on the map."""
    out = []
    for p in PTS:
        s = p["s"]
        out.append((p["date"], p.get("approx", False), {n: s[n] for n in names if n in s}))
    return out

def notes_for(toks):
    return [[day(d), sum(c.get(t, 0) for t in toks)] for d, c in sorted(NOTES.items()) if sum(c.get(t, 0) for t in toks)]

def figure(fid, cfg, title, cap, legend):
    leg = "".join(f'<span><i style="background:{c}{";height:3px;vertical-align:4px" if k != "bar" else ";opacity:.6"}"></i>{esc(l)}</span>' for l, c, k in legend)
    return f"""<div class="trk-head"><h2>{title}</h2><div class="seg" role="group" aria-label="Time range">
<button type="button" aria-pressed="false" data-v="all" data-f="{fid}">Whole project (from 28 Jul)</button><button type="button" aria-pressed="true" data-v="live" data-f="{fid}">Since the map (Nov)</button></div></div>
<div class="fig trk" id="{fid}" role="img" aria-label="{esc(cap)}"></div>
<div class="key">{leg}</div>
<script>window.TRK=window.TRK||{{}};TRK["{fid}"]={json.dumps(cfg, separators=(",", ":"))};</script>"""

def events_list(ev):
    return '<ol class="events">' + "".join(f'<li><span class="d">{fmt(d)}{" (about)" if "approximate" in l else ""}</span> {esc(l)}. <span class="muted small">Date from: {esc(src)}.</span></li>' for d, l, src in ev) + "</ol>"

COLORS = {"area": "var(--teal)", "rec": "var(--accent)", "juris": "var(--fed)", "notes": "#5d6b66", "parcel": "#c9b8f0", "dl": "#d8d0a8"}

def record_parcel(rows, today):
    """Parcel share (own drawn boundary) per state, kept from 3 Dec 2026 on; earlier shares were not recorded."""
    P = H.setdefault("parcel", {})
    cur = {r["name"]: r["parcel"] for r in rows}
    mid = sum(r["rec"][2] or 0 for r in rows)
    cur["_all"] = round(sum((r["rec"][2] or 0) * r["parcel"] / 100 for r in rows if r["kind"] != "territory") / max(1, sum(r["rec"][2] or 0 for r in rows if r["kind"] != "territory")) * 100, 1)
    last = P[max(P)] if P else None
    if last != cur: P[today] = cur
    try:
        json.dump(H, open(_W, "w"), separators=(",", ":"))
    except OSError: pass

def parcel_line(name):
    P = H.get("parcel", {})
    return [[day(d), v[name], False] for d, v in sorted(P.items()) if name in v]

def hours_series(spent, base, base_from, base_to, toks, today):
    """Cumulative hours by day, ending at the page's total. The fixed part (`base`: work before notes were kept)
    is spread evenly from base_from to base_to; the rest follows the project notes written each day."""
    nd = {d: sum(c.get(t, 0) for t in toks) for d, c in NOTES.items()}
    ntot = sum(nd.values()) or 1
    t0, t1 = day(base_from), day(base_to); T = day(today)
    out = [[], [], []]; cum = 0
    for x in range(0, T + 1):
        d = (D0 + datetime.timedelta(days=x)).isoformat(); cum += nd.get(d, 0)
        fb = 0 if x < t0 else 1 if x >= t1 else (x - t0 + 1) / (t1 - t0 + 1)
        for i in range(3):
            out[i].append([x, round(base[i] * fb + (spent[i] - base[i]) * cum / ntot, 1)])
    return out

def hours_fig(fid, ser, label, cap):
    mx = max(v for _, v in ser[2]) or 1
    k = 10 ** math.floor(math.log10(mx) - 1)
    top = next(m * k * f for f in (1, 10, 100) for m in (4, 8, 12, 16, 20, 24, 40, 60, 80) if m * k * f >= mx)
    cfg = {"t1": ser[1][-1][0], "live": day(LIVE), "d0": D0.isoformat(), "ymax": top, "unit": "h", "nodots": 1,
           "lines": [{"l": "High estimate", "c": "#7a6a52", "p": ser[2], "dash": 1, "from": 1},
                     {"l": "Likely", "c": "var(--accent)", "p": ser[1], "from": 1},
                     {"l": "Low estimate", "c": "#7a6a52", "p": ser[0], "dash": 1, "from": 1}],
           "bars": [], "barl": "", "marks": []}
    return f"""<div class="trk-head"><h3>{esc(label)}</h3><div class="seg" role="group" aria-label="Time range">
<button type="button" aria-pressed="false" data-v="all" data-f="{fid}">Whole project</button><button type="button" aria-pressed="true" data-v="live" data-f="{fid}">Since Nov</button></div></div>
<div class="fig trk trk-h" id="{fid}" role="img" aria-label="{esc(cap)}"></div>
<div class="key"><span><i style="background:var(--accent);height:3px;vertical-align:4px"></i>Likely hours, cumulative</span><span><i style="background:#7a6a52;height:3px;vertical-align:4px"></i>Low and high estimates</span></div>
<script>window.TRK=window.TRK||{{}};TRK["{fid}"]={json.dumps(cfg, separators=(",", ":"))};</script>"""

def hours_rates(R):
    per = [(R["connor_per_session"][i] + R["ai_per_session"][i]) * R["undocumented"][i] for i in range(3)]
    return per

def national(rows, today, spent=None, R=None):
    names = {r["name"]: r for r in rows}
    cells = sum(r["cells"] for r in rows); mid = sum(r["rec"][2] or 0 for r in rows)
    area, rec, jur = [], [], []
    for d, approx, s in series(names):
        x = day(d)
        area.append([x, round(100 * sum(names[n]["cells"] * (v[1] or 0) / 100 for n, v in s.items()) / cells, 1), approx])
        rec.append([x, round(100 * sum(v[0] for v in s.values()) / mid, 1), approx])
        jur.append([x, round(100 * len(s) / len(rows), 1), approx, len(s)])
    hv = [[day(d), round(100 * v / mid, 1), False, v] for d, v in harvest(rows)]
    allnotes = sorted({t for c in NOTES.values() for t in c})
    cfg = {"t1": day(today), "live": day(LIVE), "d0": D0.isoformat(),
           "lines": [{"l": "Federal records downloaded into the project database (reconstructed)", "c": COLORS["dl"], "p": hv, "dash": 1},
                     {"l": "Land area with a mapped title", "c": COLORS["area"], "p": area},
                     {"l": "Records on the map, share of the estimated total", "c": COLORS["rec"], "p": rec},
                     {"l": "States and DC on the map, of 51", "c": COLORS["juris"], "p": jur, "dash": 1},
                     {"l": "Titles with their own polygon (recorded from 3 Dec)", "c": COLORS["parcel"], "p": parcel_line("_all"), "from": 1}],
           "bars": notes_for(allnotes), "barl": "notes per day",
           "marks": [[day(d), l] for d, l, _ in NATIONAL]}
    hrs = ""
    if spent and R:
        base = [R["fed_base_connor"][i] + R["fed_base_ai"][i] + R["site_base_connor"][i] + R["site_base_ai"][i] for i in range(3)]
        ser = hours_series(spent, base, "2026-07-28", "2026-11-09", sorted({t for c in NOTES.values() for t in c}), today)
        hrs = hours_fig("trk-hours", ser, "Hours spent over time", "Line chart of cumulative hours spent on the project from 28 July 2026 to today, with low and high estimates") + f"""
<p class="cap">The same hours as the estimate above, laid out by date. About {base[1]:,.0f} hours ({base[0]:,.0f}–{base[2]:,.0f}) are the federal build and the first map page, done before notes were kept; they are spread evenly from 28 July to 9 November, since the hours of each day were not logged. The rest follows the project notes written each day, at about {hours_rates(R)[1]:.2g} hours a note ({hours_rates(R)[0]:.2g}–{hours_rates(R)[2]:.2g}), so the line rises with the days of heaviest work. It ends at today's total.</p>"""
    last = PTS[-1]["s"]
    fig = figure("trk-all", cfg, "Progress over time", "Line chart from 28 July 2026 to today of land area covered, records on the map and states on the map, with project notes per day as bars",
                 [("Federal records downloaded", COLORS["dl"], "line"), ("Land area covered", COLORS["area"], "line"), ("Records on the map, of estimated total", COLORS["rec"], "line"), ("States and DC on the map", COLORS["juris"], "line"), ("Own polygon (from 3 Dec)", COLORS["parcel"], "line"), ("Project notes per day", COLORS["notes"], "bar")])
    emb = json.dumps(H, separators=(",", ":")).replace("</", "<\\/")
    return f"""<section class="band">{fig}
<script type="application/json" id="progress-history">{emb}</script>
<p class="cap">Each line steps up on the day the published map changed. The values are read from every saved version of the main map page in the site's repository ({len(PTS)-1} dated versions since 15 November), measured the same way as today's figures above; records are shown against today's estimated total, so the line shows the share of the whole job done by that date. The point for early November is reconstructed: the map was then uploaded by hand and its day is not recorded, so it is drawn from the first saved version less the two states added that day. Before November the work was downloading and building the federal records, which put nothing on a public map. The pale dashed line reconstructs that work from the file dates of each state's download logs on the project computer: a state's first download is counted at up to BLM's 100,000-record search cap, and the rest on the day it was backfilled. It is drawn against the same estimated total as the records line, so it shows how much of the whole job was in hand. The numbered marks are the dated steps. Bars count the project's written notes per day (kept from 10 November on); earlier sessions left no notes. The tracker adds a point each night when the map changes. The share of titles with their own polygon was not recorded before 3 December, so that line starts there; the federal parcels built on 1 December are the step that brought it to its present level.</p>
<details><summary>Dated steps and where each date comes from</summary>{events_list(NATIONAL)}</details>
{hrs}</section>"""

def state(r, today, h=None, R=None):
    n, ab = r["name"], r["ab"]
    mid = r["rec"][2]; ser = [(d, a, s[n]) for d, a, s in series([n]) if n in s]
    cur = ser[-1][2][0] if ser else 0
    denom = mid or cur or 1
    area = [[day(d), v[1] if v[1] is not None else 0, a] for d, a, v in ser]
    rec = [[day(d), round(100 * v[0] / denom, 1), a, v[0]] for d, a, v in ser]
    toks = [ab.lower()] + (["fed"] if r["kind"] == "federal" else ["terr"] if r["kind"] == "territory" else [])
    ev = []
    if r["kind"] == "federal":
        ev = list(FED_EVENTS) + STATE_FED_EXTRA.get(n, [])
    else:
        nd = [d for d, c in sorted(NOTES.items()) if c.get(ab.lower())]
        if ab in BEGAN: ev.append((BEGAN[ab][0], "Work begins", BEGAN[ab][1]))
        elif nd: ev.append((nd[0], "Work begins (first project note)", "project notes"))
        if ser:
            d0, a0, _ = ser[0]
            ev.append((d0, "First on the main map" + (" (day approximate)" if a0 else ""), "saved versions of the map page"))
        if ab in PARCEL: ev.append((PARCEL[ab][0], f"Parcel-scale work begins: {PARCEL[ab][1]}", "project notes"))
        if ab in SOURCES_SAVED: ev.append(SOURCES_SAVED[ab])
    rank = lambda e: (e[0], 0 if e[1].startswith("Work begins") else 1 if e[1].startswith("First") else 2)
    ev = sorted(set(ev), key=rank)
    hv = []
    if n in FED_DL:
        a_, b_ = FED_DL[n]; first = cur if not b_ else min(cur, CAP)
        hv = [[day(a_), round(100 * first / denom, 1), False, first]] + ([[day(b_), round(100 * cur / denom, 1), False, cur]] if b_ else [])
        ev += [(a_, "Records downloaded from BLM's GLO Records search" + (f" (stopped at the {CAP:,}-record cap)" if b_ else ""), "_progress.json in Data Extract"),
               ] + ([(b_, "Backfill past the cap: the rest of the records downloaded", "_backfill_progress.json")] if b_ else [])
        ev = sorted(set(ev), key=rank)
    rl = "Records on the map, share of the estimated total" if mid else "Records on the map, share of today's count (total not yet known)"
    cfg = {"t1": day(today), "live": day(LIVE), "d0": D0.isoformat(),
           "lines": ([{"l": "Records downloaded into the project database", "c": COLORS["dl"], "p": hv, "dash": 1}] if hv else []) + [{"l": "Land area with a mapped title", "c": COLORS["area"], "p": area}, {"l": rl, "c": COLORS["rec"], "p": rec},
                     {"l": "Titles with their own polygon (recorded from 3 Dec)", "c": COLORS["parcel"], "p": parcel_line(n), "from": 1}],
           "bars": notes_for(toks), "barl": "notes per day",
           "marks": [[day(d), l] for d, l, _ in ev]}
    fig = figure("trk-st", cfg, "Progress over time", f"Line chart of {n}'s land area covered and records on the map from 28 July 2026 to today, with project notes per day as bars",
                 ([("Records downloaded", COLORS["dl"], "line")] if hv else []) + [("Land area covered", COLORS["area"], "line"), ("Records" + (", of estimated total" if mid else ", of today's count"), COLORS["rec"], "line"), ("Own polygon (from 3 Dec)", COLORS["parcel"], "line"), ("Project notes per day", COLORS["notes"], "bar")])
    hrs = ""
    if h and R:
        spent = [h["you"][i] + h["ai"][i] for i in range(3)]
        nsess = sum(h["sessions"].values()); per = hours_rates(R)
        base = [max(0, spent[i] - nsess * per[i]) for i in range(3)]
        fed = r["kind"] == "federal"
        hser = hours_series(spent, base, "2026-07-28" if fed else (ev[0][0] if ev else "2026-11-10"), "2026-11-09" if fed else (ev[0][0] if ev else "2026-11-10"), [ab.lower()], today)
        hrs = hours_fig("trk-hours", hser, f"Hours spent on {n} over time", f"Line chart of cumulative hours spent on {n}") + f"""
<p class="cap">The hours estimate for {esc(n)} laid out by date: {"its share of the federal build before notes were kept, spread evenly from 28 July to 9 November, then " if fed else ""}about {per[1]:.2g} hours ({per[0]:.2g}–{per[2]:.2g}) for each project note, on the day it was written{" (notes on all federal states as a group are counted on the progress page, not here)" if fed else ""}.</p>"""
    changes = []
    prev = None
    for d, a, v in ser:
        if prev is None or v[0] != prev[0]:
            changes.append(f"<tr><td>{fmt(d)}{' (about)' if a else ''}</td><td class='n'>{v[0]:,}</td><td class='n'>{'–' if v[1] is None else f'{v[1]:g}%'}</td></tr>")
        prev = v
    tbl = f'<details><summary>Every change to {esc(n)} on the map ({len(changes)})</summary><div class="scroll"><table class="stack"><thead><tr><th>Date</th><th class="n">Records</th><th class="n">Area</th></tr></thead><tbody>{"".join(changes)}</tbody></table></div></details>' if changes else ""
    return f"""<section class="band">{fig}
<p class="cap">Lines step up on the days {esc(n)} changed on the published map, read from the saved versions of the map page{" (the early-November point is reconstructed, since the map was then uploaded by hand)" if r["kind"] == "federal" else ""}. {'The pale dashed line is the records downloaded from BLM, dated by the state' + chr(39) + 's download logs on the project computer (counted at up to the 100,000-record search cap on the first download, the rest on the backfill day). ' if n in FED_DL else ''}Bars count the project's written notes about {esc(n)} per day{" (including notes on all 30 federal states as a group)" if r["kind"] == "federal" else " (including notes on the territories as a group)" if r["kind"] == "territory" else ""}, kept from 10 November on. The own-polygon line starts on 3 December, when it began to be recorded. Numbered marks:</p>
{events_list(ev)}{tbl}{hrs}</section>"""

CSS = """.trk-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 16px;justify-content:space-between}.trk-head h2{margin-bottom:6px}
.seg{display:flex;border:1px solid var(--border);border-radius:3px;overflow:hidden}.seg button{font:inherit;font-size:14px;color:var(--muted);background:var(--bg);border:0;padding:8px 12px;min-height:40px;cursor:pointer}.seg button+button{border-left:1px solid var(--border)}.seg button[aria-pressed=true]{color:var(--bg);background:var(--accent)}
.fig.trk{min-height:340px}.fig.trk-h{min-height:260px}@media(max-width:600px){.fig.trk{min-height:300px}}
ol.events{font-size:14px;padding-left:24px;margin:8px 0}ol.events li{margin:3px 0}ol.events .d{font-family:var(--mono);color:var(--accent)}
details{margin:10px 0}summary{cursor:pointer;color:var(--accent);font-size:14px;min-height:32px}"""

JS = r"""(function(){
const css=getComputedStyle(document.documentElement),V=v=>v.startsWith('var(')?css.getPropertyValue(v.slice(4,-1)).trim():v;
const M=V('var(--muted)'),R=V('var(--rule)'),I=V('var(--ink)'),A=V('var(--accent)'),BG=V('var(--panel)');
const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function dt(c,x){const d=new Date(c.d0+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+x);return d}
function lab(c,x){const d=dt(c,x);return d.getUTCDate()+' '+MON[d.getUTCMonth()]}
function draw(id){const el=document.getElementById(id),c=TRK[id];if(!el||!c)return;const W=el.clientWidth,H=el.clientHeight;if(!W)return;
 let s=el.querySelector('svg');if(!s){s=document.createElementNS('http://www.w3.org/2000/svg','svg');el.appendChild(s)}
 const z=el.dataset.v==='live',t0=z?c.live:0,t1=c.t1+1,l=40,r=12,top=30,bh=c.bars.length?40:0,gap=c.bars.length?24:0,bot=24,ph=H-top-bh-gap-bot;
 const ym=c.ymax||100,u=c.unit||'%',X=x=>l+(Math.max(t0,Math.min(t1,x))-t0)/(t1-t0)*(W-l-r),Y=v=>top+ph-ph*v/ym;let o='';
 [0,.25,.5,.75,1].map(f=>f*ym).forEach(v=>{o+=`<line x1="${l}" x2="${W-r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${R}"/><text x="${l-6}" y="${Y(v)+4}" fill="${M}" font-size="11" text-anchor="end" font-family="IBM Plex Mono">${u==='%'?v+'%':(v>=1000?(v/1000)+'k':v)}</text>`});
 // x ticks: months, or weekly in the zoomed view
 for(let x=t0;x<=t1;x++){const d=dt(c,x);if(z?d.getUTCDay()===1:d.getUTCDate()===1){o+=`<line x1="${X(x)}" x2="${X(x)}" y1="${top}" y2="${H-bot}" stroke="${R}" stroke-dasharray="2 3"/><text x="${X(x)}" y="${H-6}" fill="${M}" font-size="11" text-anchor="middle" font-family="IBM Plex Mono">${z?lab(c,x):MON[d.getUTCMonth()]}</text>`}}
 // notes per day
 const nb=!c.bars.length,by=top+ph+gap,bm=Math.max(1,...c.bars.map(b=>b[1])),bw=Math.max(1.5,(W-l-r)/(t1-t0)-1);
 if(!nb)o+=`<text x="${l}" y="${by-6}" fill="${M}" font-size="11">${c.barl}</text>`;
 c.bars.forEach(([x,n])=>{if(x<t0)return;const h=bh*n/bm;o+=`<rect x="${(X(x)).toFixed(1)}" y="${(by+bh-h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="#5d6b66"><title>${lab(c,x)}: ${n} note${n>1?'s':''}</title></rect>`});
 if(!nb)o+=`<text x="${l-6}" y="${by+10}" fill="${M}" font-size="11" text-anchor="end" font-family="IBM Plex Mono">${bm}</text>`;
 // milestone marks
 c.marks.forEach(([x,t],i)=>{if(x<t0)return;const px=X(x);o+=`<line x1="${px}" x2="${px}" y1="${top-4}" y2="${top+ph}" stroke="${A}" stroke-opacity=".45" stroke-dasharray="1 3"/><g><circle cx="${px}" cy="${top-14}" r="8" fill="${BG}" stroke="${A}"/><text x="${px}" y="${top-10}" fill="${A}" font-size="10" text-anchor="middle" font-family="IBM Plex Mono">${i+1}</text><title>${lab(c,x)}: ${t}</title></g>`});
 // step lines, carried to today
 c.lines.forEach(L=>{const col=V(L.c);const p=L.p.filter(q=>q[0]<=c.t1);if(!p.length)return;let d=L.from?`M${X(p[0][0])} ${Y(p[0][1])}`:`M${X(p[0][0])} ${Y(0)}`,dots='';
  p.forEach((q,i)=>{d+=` L${X(q[0])} ${i?Y(p[i-1][1]):L.from?Y(q[1]):Y(0)} L${X(q[0])} ${Y(q[1])}`;if(q[0]>=t0&&!c.nodots)dots+=`<circle cx="${X(q[0])}" cy="${Y(q[1])}" r="${q[2]?4:2.5}" fill="${q[2]?BG:col}" stroke="${col}"><title>${lab(c,q[0])}${q[2]?' (about)':''}: ${q[1]}${u}${q[3]!=null?' ('+q[3].toLocaleString()+')':''} · ${L.l}</title></circle>`});
  d+=` L${X(t1)} ${Y(p[p.length-1][1])}`;o+=`<path d="${d}" fill="none" stroke="${col}" stroke-width="2" ${L.dash?'stroke-dasharray="5 4"':''}/>`+dots});
 o+=`<line x1="${X(c.t1)}" x2="${X(c.t1)}" y1="${top}" y2="${top+ph}" stroke="${I}" stroke-opacity=".5"/><text x="${X(c.t1)-4}" y="${top+ph-6}" fill="${I}" font-size="11" text-anchor="end">today</text>`;
 s.innerHTML=o}
Object.keys(window.TRK||{}).forEach(id=>{const el=document.getElementById(id);el.dataset.v='live';new ResizeObserver(()=>draw(id)).observe(el)});
document.querySelectorAll('.seg button').forEach(b=>b.addEventListener('click',()=>{const el=document.getElementById(b.dataset.f);el.dataset.v=b.dataset.v;b.parentNode.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));draw(b.dataset.f)}));
})();"""
