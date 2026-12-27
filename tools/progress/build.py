import json, html, math, re, os, sys
from data import derived, THEMATIC, ALIAS
from hours import model, RATES
from biblio import GENERAL, TOOLS, STATE as BIB
from content_all import build as build_pages
import tracker

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/progress/out"
SITE = len(sys.argv) > 2 and sys.argv[2] == "site"     # site build: links into ../ and states/
os.makedirs(OUT, exist_ok=True)
DETAIL = json.load(open('/home/claude/work/state_detail.json'))
OUTL = json.load(open('/home/claude/work/outlines.json'))
VTCOV = json.load(open('/home/claude/work/vt_cov.json'))
ALL = derived(); HRS, TH, THS = model()
ROWS = [r for r in ALL if r['kind'] != 'territory']; TERR = [r for r in ALL if r['kind'] == 'territory']
SDT = {k: v['types'] for k, v in json.load(open('/home/claude/work/sdata.json')).items()}
PAGES = build_pages(ALL, SDT)
for k, v in BIB.items(): PAGES[k].update(v)
import datetime, zoneinfo
_d = datetime.datetime.now(zoneinfo.ZoneInfo("America/Denver")).date()
DATE = f"{_d.day} {_d.strftime('%B %Y')}"
TODAY = _d.isoformat()
tracker.record_parcel(ALL, TODAY)
esc = html.escape
f0 = lambda n: f"{n:,.0f}"
def pct(v): return "–" if v is None else (f"{v:.0f}%" if v >= 10 or v == 0 else f"{v:.1f}%")
def rng(r): return f"{f0(r[0])}–{f0(r[2])}"
def page_href(ab): return (f"states/{ab.lower()}.html" if SITE else f"{ab.lower()}.html")
HOME = "../progress.html" if SITE else "index.html"

CSS = """
/* VOICE: a research report on an archive: exact, sourced, plain.
   IDEA: the project's own black map pages, read as a ledger of what is done.
   PICTURE: a tile map of the states, each tile filled to its coarse coverage, with a parcel strip.
   COLOUR and TYPE: the GLO site's night palette, amber accent; IM Fell English titles, Plex Condensed text, Plex Mono figures.
   LAYOUT: finding and figures first, then the tile map, the ledger table, hours, method, credits. */
:root{--bg:#0c100f;--panel:#141a19;--ink:#e4e8e2;--muted:#9aa79f;--rule:#2d3835;--border:#47554f;--accent:#e9a24a;--teal:#4fc4b5;--fed:#7d9a8c;--warn:#d9776a;
--display:"IM Fell English","Iowan Old Style",Georgia,serif;--ui:"IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--ui);overflow-x:clip}
a{color:var(--accent)} a:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
header.top{display:flex;flex-wrap:wrap;gap:6px 20px;align-items:baseline;padding:12px max(5vw,16px);border-bottom:1px solid var(--rule)}
header.top .brand{font-family:var(--display);font-size:20px} header.top nav{margin-left:auto;display:flex;flex-wrap:wrap;gap:4px 14px;font-size:14px}
header.top nav a{color:var(--muted);text-decoration:none;padding:10px 0} header.top nav a:hover,header.top nav a[aria-current]{color:var(--ink)}
.band{padding:clamp(24px,4vw,56px) max(5vw,16px);max-width:1240px;margin:0 auto}
.band+.band{border-top:1px solid var(--rule)}
h1{font-family:var(--display);font-weight:400;font-size:clamp(32px,4.6vw,50px);line-height:1.05;margin:0 0 14px;text-wrap:balance}
h2{font-family:var(--display);font-weight:400;font-size:clamp(24px,3vw,32px);line-height:1.1;margin:0 0 12px;text-wrap:balance}
h3{font-size:17px;margin:20px 0 6px;font-weight:600}
p{max-width:70ch} .lede{font-size:17px;color:var(--ink)} .muted{color:var(--muted)} .small{font-size:14px}
.byline{font-size:14px;color:var(--muted);margin:0 0 18px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);margin:22px 0}
.kpi{background:var(--panel);padding:14px 16px}.kpi .n{font-family:var(--mono);font-size:clamp(22px,3vw,30px);white-space:nowrap}.kpi .l{font-size:14px;color:var(--muted)}.kpi .r{font-family:var(--mono);font-size:13px;color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:4px;max-width:900px;margin:8px 0 10px}
.tile{position:relative;aspect-ratio:1;background:var(--panel);border:1px solid var(--rule);display:block;text-decoration:none;color:var(--ink);overflow:hidden}
.tile .f{position:absolute;left:0;right:0;bottom:0;background:var(--fed);opacity:.55}.tile.st .f{background:var(--accent);opacity:.6}
.tile .p{position:absolute;left:0;right:0;bottom:0;background:#34493f}.tile.st .p{background:#8a5419}
.tile b{position:absolute;top:3px;left:5px;font-family:var(--mono);font-size:clamp(9px,1.3vw,13px);font-weight:500}
.tile:hover{border-color:var(--ink)} .tile.zero{border-style:dashed}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--muted)}.key i{display:inline-block;width:14px;height:14px;vertical-align:-2px;margin-right:6px}
.scroll{overflow-x:auto} table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:7px 8px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500;white-space:nowrap;cursor:pointer;position:sticky;top:0;background:var(--bg)}
td.nt{min-width:22em}td.n,th.n{text-align:right;font-family:var(--mono);white-space:nowrap}
.dots{white-space:nowrap}.dots i{display:inline-block;width:9px;height:9px;border-radius:50%;border:1px solid var(--border);margin-right:2px}.dots i.h{background:linear-gradient(90deg,var(--accent) 50%,transparent 50%)}.dots i.y{background:var(--accent);border-color:var(--accent)}
.chip{font-size:12px;border:1px solid var(--border);border-radius:3px;padding:1px 6px;white-space:nowrap;color:var(--muted)}.chip.pub{color:var(--teal);border-color:var(--teal)}.chip.bld{color:var(--accent);border-color:var(--accent)}
.bars{display:grid;gap:8px;margin:10px 0}.bar{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) auto;gap:10px;align-items:center;font-size:14px}
.bar .t{height:14px;background:var(--panel);border:1px solid var(--rule);position:relative}.bar .t span{position:absolute;inset:0 auto 0 0;background:var(--accent)}.bar .t span.b{background:var(--teal)}.bar .t span.c{background:var(--fed)}
.bar .v{font-family:var(--mono);white-space:nowrap;min-width:10.5em;text-align:right}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:28px}
.card{background:var(--panel);border:1px solid var(--rule);padding:16px 18px}
ol.flow{list-style:none;padding:0;margin:14px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;counter-reset:s}
ol.flow li{background:var(--panel);border:1px solid var(--rule);border-top:3px solid var(--accent);padding:12px 14px;counter-increment:s;position:relative}
ol.flow li b{display:block;margin-bottom:4px}ol.flow li b::before{content:counter(s) "  ";font-family:var(--mono);color:var(--accent)}
.meters{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:18px 0}
.meter .l{font-size:14px;color:var(--muted)}.meter .n{font-family:var(--mono);font-size:26px}.meter .t{height:8px;background:var(--panel);border:1px solid var(--rule);margin-top:4px}.meter .t span{display:block;height:100%;background:var(--accent)}.meter.p .t span{background:var(--teal)}
.fig{position:relative;min-height:300px;background:var(--panel);border:1px solid var(--rule)}.fig>svg{position:absolute;inset:0;width:100%;height:100%}
.cap{font-size:14px;color:var(--muted);margin-top:6px;max-width:70ch}
.schem{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:14px;align-items:center}
.schem svg{max-height:170px;display:block;margin:auto}.schem .arrow{font-size:28px;color:var(--accent)} .fields{display:flex;flex-wrap:wrap;gap:6px}.fields span{border:1px dashed var(--border);padding:6px 8px;font-size:13px;font-family:var(--mono)}
ol.notes{font-size:14px;padding-left:1.6em}ol.notes li{margin-bottom:8px;max-width:80ch}ul.bib{list-style:none;padding:0;font-size:14px}ul.bib li{padding-left:2em;text-indent:-2em;margin-bottom:8px;max-width:80ch}
sup a{text-decoration:none;font-family:var(--mono);font-size:11px}
.cite{font-size:14px;background:var(--panel);border-left:3px solid var(--accent);padding:10px 14px;max-width:80ch}
button.copy{font:inherit;font-size:14px;color:var(--ink);background:var(--bg);border:1px solid var(--border);border-radius:3px;padding:10px 14px;min-height:44px;cursor:pointer;margin-top:8px}
footer{padding:20px max(5vw,16px);border-top:1px solid var(--rule);font-size:13px;color:var(--muted)}
@media(max-width:600px){.schem{grid-template-columns:1fr}.schem svg{max-height:170px;display:block;margin:auto}.schem .arrow{transform:rotate(90deg);justify-self:center}.bar{grid-template-columns:minmax(0,1fr) auto}.bar .t{grid-column:1/-1;grid-row:2}
table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--rule)}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:9em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:8.5em;margin-inline-start:-9em;color:var(--muted);font-family:var(--ui)}.stack td:empty{display:none}}
"""+tracker.CSS+""""""
HEAD = lambda title: f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IM+Fell+English:ital@0;1&family=IBM+Plex+Sans+Condensed:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{CSS}</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>"""
def NAV(cur):
    base = "" if SITE else "https://redstonegis.com/usa_lands/"
    pre = "../" if (SITE and cur == "state") else ""
    # The page list lives in usa_lands/nav.js, which turns the "All maps" link into the shared menu.
    up = f'<nav><a href="{HOME}">Progress &amp; methods</a></nav>' if cur == "state" else ""
    return f"""<header class="top"><span class="brand">Public Domain to Private Hands</span>{up}<a class="glo-menu" href="{pre}{base}index.html">All maps</a></header><script defer src="{pre}{base}nav.js"></script>"""

AI_NOTE = """Much of this work was done with an AI assistant (Claude, by Anthropic) working in sessions directed by the author.
The assistant wrote and ran the harvest, parsing, placement and build scripts; made machine readings of printed and microfilmed indexes;
transcribed some manuscript pages by eye from page images; and drafted the method notes. The author chose every source, every rule of
counting and placement and every publish, ran the downloads that needed his own sign-ins, and reviewed previews before each release.
Machine readings are labelled as such on the map and on these pages, with the share checked against the original where a check was made.
Open handwriting-recognition models were tested on the author's own computer for the Pennsylvania registers. No AI-generated image is used."""
LICENSE = """Text, figures and the project's own data are released under a <a href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0 International License</a> (CC BY 4.0).
Third-party sources keep their own terms: in particular the Newberry Library's historical boundaries as distributed in USAboundariesData and Gordon DenBoer's Kentucky historical counties are CC BY-NC-SA, so layers built on them carry that licence too;
the Holland Land Company deed tables are CC BY 4.0; the J. S. Frey Maryland plat outlines are not republished until permission is given."""

def tile_map():
    G = """AK0 ME11|WI6 VT10 NH11|WA1 ID2 MT3 ND4 MN5 IL6 MI7 NY9 MA10|OR1 NV2 WY3 SD4 IA5 IN6 OH7 PA8 NJ9 CT10 RI11|CA1 UT2 CO3 NE4 MO5 KY6 WV7 VA8 MD9 DE10|AZ2 NM3 KS4 AR5 TN6 NC7 SC8 DC9|OK4 LA5 MS6 AL7 GA8|HI0 TX4 FL9"""
    by = {r["ab"]: r for r in ROWS}; cells = []
    for y, row in enumerate(G.split("|")):
        for t in row.split():
            ab, x = t[:2], int(t[2:]); r = by[ab]
            cls = "tile" + ("" if r["kind"] == "federal" else " st") + (" zero" if r["area"] == 0 else "")
            href = page_href(ab) if r["page"] else f"#row-{ab}"
            lab = f"{r['name']}: coarse {pct(r['area'])} of area, parcels {pct(r['parcel'])} of titles, {r['status']}"
            cells.append(f'<a class="{cls}" style="grid-column:{x+1};grid-row:{y+1}" href="{href}" aria-label="{esc(lab)}" title="{esc(lab)}">'
                         f'<span class="f" style="height:{r["area"]:.0f}%"></span><span class="p" style="height:{min(r["area"],r["parcel"]):.1f}%"></span><b>{ab}</b></a>')
    return f'<div class="tiles">{"".join(cells)}</div>'

def dots(stg):
    return '<span class="dots" aria-label="' + ", ".join(f"{n} {'done' if v==1 else 'part' if v else 'not yet'}" for n, v in zip(["sources","harvest","placed","checked","published"], stg)) + '">' + "".join(f'<i class="{"y" if v==1 else "h" if v else ""}"></i>' for v in stg) + "</span>"

def summary():
    fedR = [r for r in ROWS if r["kind"] == "federal"]
    on = sum(r["rec"][0] for r in ROWS); mid = sum(r["rec"][2] for r in ROWS)
    cells = sum(r["cells"] for r in ROWS); cov = sum(r["cells"]*r["area"]/100 for r in ROWS)
    par = sum(r["rec"][2]*r["parcel"]/100 for r in ROWS)
    on_map = sum(1 for r in ROWS if r["status"] == "published")
    T = lambda k, i: sum(h[k][i] for h in HRS.values())
    thy = lambda i: sum(TH[c]["you"][i] for c in TH); tha = lambda i: sum(TH[c]["ai"][i] for c in TH)
    you = [T("you", i) + thy(i) for i in range(3)]; ai = [T("ai", i) + tha(i) for i in range(3)]
    spent = [you[i] + ai[i] for i in range(3)]
    lc = [T("left_c", i) for i in range(3)]; lp = [T("left_p", i) for i in range(3)]
    man = [T("manual", i) for i in range(3)]
    cat = {c: [sum(h["cat"][c]["you"][i] + h["cat"][c]["ai"][i] for h in HRS.values()) + TH[c]["you"][i] + TH[c]["ai"][i] for i in range(3)] for c in ("web", "db", "parcel")}
    grp = lambda f, k: [sum(r[k][i] for r in ROWS if f(r)) for i in range(3)]
    mb = lambda r: r["kind"] in ("state", "texas", "hawaii", "dc") and r["ab"] not in ("VT", "NH", "MA", "CT", "RI", "ME")
    ne = lambda r: r["ab"] in ("VT", "NH", "MA", "CT", "RI", "ME")
    rows = []; trows = []
    for r in ROWS + TERR:
        tgt = trows if r['kind'] == 'territory' else rows
        h = HRS[r["name"]]
        tgt.append(f"""<tr id="row-{r['ab']}"><td>{'<a href="'+page_href(r['ab'])+'">'+esc(r['name'])+'</a>' if r['page'] else esc(r['name'])}</td>
<td>{ {'federal':'Federal public land','state':'State-land','texas':'Texas GLO','hawaii':'Kingdom of Hawaiʻi','dc':'Federal district','territory':'Territory'}[r['kind']]}</td>
<td><span class="chip {'pub' if r['status']=='published' else 'bld' if r['status']=='built' else ''}">{r['status']}</span></td>
<td class="n" data-v="{r['area']}">{pct(r['area'])}</td><td class="n" data-v="{-1 if r['recp'][1] is None else r['recp'][1]}">{pct(r['recp'][1])}{'' if r['recp'][0]==r['recp'][2] else f"<br><span class='muted small'>{pct(r['recp'][0])}–{pct(r['recp'][2])}</span>"}</td>
<td class="small">{esc(r['acres'] or '–')}</td><td data-v="{r['stage']}">{dots(r['stages'])}</td><td class="n" data-v="{r['parcel']}">{pct(r['parcel'])}</td>
<td class="n" data-v="{h['you'][1]+h['ai'][1]}">{f0(h['you'][1]+h['ai'][1])}</td><td class="n" data-v="{r['left_c'][1]}">{f0(r['left_c'][1])}</td><td class="n" data-v="{r['left_p'][1]}">{f0(r['left_p'][1])}</td>
<td class="small muted nt">{esc(r['note'])}</td></tr>""")
    rates = "".join(f"<tr><td>{esc(k.replace('_',' '))}</td><td class='n'>{v[0]:g} / {v[1]:g} / {v[2]:g}</td></tr>" for k, v in RATES.items())
    them = "".join(f"<tr><td>{esc(a)}</td><td><span class='chip {'pub' if s=='published' else ''}'>{s}</span></td><td class='small muted'>{esc(n)}</td></tr>" for a, _, s, n in THEMATIC)
    gen = "".join(f"<li>{b}</li>" for b in GENERAL)
    tools = "".join(f"<li><b>{esc(a)}</b>, {esc(b)}: {esc(c)}.</li>" for a, b, c in TOOLS)
    bar = lambda lab, v, mx, cls="": f'<div class="bar"><span>{lab}</span><span class="t"><span class="{cls}" style="width:{100*v/mx:.1f}%"></span></span><span class="v">{f0(v)} h</span></div>'
    mx = max(cat[c][1] for c in cat)
    fed_lp = grp(lambda r: r["kind"] == "federal", "left_p"); mb_lp = grp(mb, "left_p"); ne_lp = grp(ne, "left_p")
    return HEAD("Project progress and methods") + NAV("home") + f"""
<main>
<section class="band">
<h1>The coarse map is nearly whole; most federal titles now have their own parcel</h1>
<p class="byline">Connor Bailey, Redstone GIS · status as of {DATE} · estimates, with their basis given below</p>
<p class="lede">{on_map} of 51 states and districts are on the main map at a coarse scale, covering {100*cov/cells:.0f}% of the country's land in 0.1° cells.
About {100*par/mid:.0f}% of all original titles have their own drawn boundary. Most of what is left is metes-and-bounds land in the eastern states, where each parcel has to be plotted from its survey.</p>
<div class="kpis">
<div class="kpi"><div class="n">{f0(on)}</div><div class="l">original titles in the database</div><div class="r">of about {f0(mid)} estimated</div></div>
<div class="kpi"><div class="n">{100*cov/cells:.0f}%</div><div class="l">land area with a mapped title (coarse)</div><div class="r">{f0(cov)} of {f0(cells)} cells</div></div>
<div class="kpi"><div class="n">{100*par/mid:.0f}%</div><div class="l">titles with their own polygon (parcel)</div><div class="r">record-weighted</div></div>
<div class="kpi"><div class="n">{f0(spent[1])} h</div><div class="l">spent so far, all work</div><div class="r">{rng(spent)} h</div></div>
<div class="kpi"><div class="n">{f0(lc[1])} h</div><div class="l">left to finish coarse</div><div class="r">{rng(lc)} h</div></div>
<div class="kpi"><div class="n">{f0(lp[1]/1000)}k h</div><div class="l">left to finish parcels</div><div class="r">{f0(lp[0]/1000)}k–{f0(lp[2]/1000)}k h</div></div>
</div>
<h2>Coverage by state</h2>
{tile_map()}
<div class="key"><span><i style="background:var(--fed);opacity:.55"></i>Federal public land: fill = share of area covered</span><span><i style="background:var(--accent);opacity:.6"></i>State-land and others</span><span><i style="background:#34493f"></i><i style="background:#8a5419;margin-left:-4px"></i>Darker fill = share of titles with their own polygon</span><span><i style="border:1px dashed var(--border)"></i>Not yet on the map</span></div>
<p class="small muted">Tap a state for its methods and sources page. Territories are listed separately below.</p>
</section>

{tracker.national(ROWS, TODAY, spent, RATES)}

<section class="band">
<h2>Every state: four measures of progress</h2>
<p class="small muted">Sort by tapping a column. Records gives the likely share with its range where the total is an estimate. Stages: sources found, harvested, placed, checked, published (half dot = partly). Hours are likely values.</p>
<div class="scroll"><table class="stack" id="t"><thead><tr><th>State</th><th>Kind</th><th>Status</th><th class="n">Area</th><th class="n">Records</th><th>Acreage</th><th>Stages</th><th class="n">Parcel</th><th class="n">Hours spent</th><th class="n">Left, coarse</th><th class="n">Left, parcel</th><th>Notes</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
</section>

<section class="band"><div class="two">
<div><h2>Hours spent, by kind of work</h2>
<div class="bars">{bar('Database development', cat['db'][1], mx)}{bar('Website development', cat['web'][1], mx, 'b')}{bar('Parcel survey and tracing', cat['parcel'][1], mx, 'c')}</div>
<p class="small">Of the likely {f0(spent[1])} hours, about <b>{f0(you[1])}</b> are Connor's own time ({rng(you)}) and <b>{f0(ai[1])}</b> are AI-assisted processing ({rng(ai)}).
Doing the same work by hand, abstracting each record and placing it on a dated county map, would take about <b>{f0(man[1])}</b> hours ({rng(man)}), roughly {man[1]/2000:.0f} working years.</p></div>
<div><h2>Hours left</h2>
<div class="bars">{bar('Coarse, all states', lc[1], mb_lp[1])}{bar('Parcels, federal states', fed_lp[1], mb_lp[1], 'c')}{bar('Parcels, New England towns', ne_lp[1], mb_lp[1], 'b')}{bar('Parcels, metes and bounds', mb_lp[1], mb_lp[1])}</div>
<p class="small">Federal parcels were built by rule on 1 December 2026 and extended on 20 December 2026: each GLO land description matched to BLM's PLSS second division (CadNSDI quarter-quarters and lots), or cut from BLM's section outline where BLM has the section undivided. The December 20 pass placed most old-survey lots (numbered within a quarter, mostly in Missouri and Illinois) by acreage and survey layout, holding back 999 that would sit on an existing exact parcel. 95% of the 5.9 million patents in the 30 federal states now have their own parcel polygon and 99% have at least a quarter or section; the rest give no section. Metes-and-bounds grants have to be plotted one survey at a time, at 0.2 to 0.6 hours each unless someone has already drawn them; that is where the {f0(lp[1]/1000)}k hours sit. Finding existing tract maps (as in Pennsylvania's warrantee township maps or Frey's Maryland plats) is the largest saving available.</p></div>
</div></section>

<section class="band"><h2>Territories</h2>
<p class="small">The five territories that never became states have their own map page, <a href="{"territories.html" if SITE else "https://redstonegis.com/usa_lands/territories.html"}">U.S. territories</a>, as a first pass: one entry per present-day municipio, estate, village or county, dated by founding or the start of sales. They are not counted in the totals above.</p>
<div class="tiles" style="grid-template-columns:repeat(12,minmax(0,1fr))">{"".join(f'<a class="tile st" href="{page_href(r["ab"])}" aria-label="{esc(r["name"])}: unit-level first pass" title="{esc(r["name"])}"><span class="f" style="height:{r["area"]:.0f}%"></span><b>{r["ab"]}</b></a>' for r in TERR)}</div>
<div class="scroll"><table class="stack"><thead><tr><th>Territory</th><th>Kind</th><th>Status</th><th class="n">Area</th><th class="n">Records</th><th>Acreage</th><th>Stages</th><th class="n">Parcel</th><th class="n">Hours spent</th><th class="n">Left, coarse</th><th class="n">Left, parcel</th><th>Notes</th></tr></thead><tbody>{''.join(trows)}</tbody></table></div></section>

<section class="band"><h2>Thematic pages</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Page</th><th>Status</th><th>Latest</th></tr></thead><tbody>{them}</tbody></table></div></section>

<section class="band"><div class="two">
<div><h2>How progress is measured</h2>
<p><b>Area</b> is the share of a state's 0.1° cells (about 11 km north to south) whose centre lies inside the state and that hold at least one mapped title. It is computed from the published grid file. A state where titles are spread evenly over each county scores high on area even though no tract is placed exactly.</p>
<p><b>Records</b> is titles in the database divided by the estimated number of original titles in the state's source series. For the federal states the denominator is the GLO search count; for others it comes from the series' own index or, where marked, an estimate.</p>
<p><b>Acreage</b> is shown only where it can be added honestly. In states where grants overlapped or were regranted (Virginia, Maryland, Kentucky, Georgia), summed acres run above the state's area, so no share is given.</p>
<p><b>Stages</b> score five steps equally. <b>Parcel</b> is the share of titles with their own drawn boundary: a tract, lot or survey polygon, or a real section polygon for federal land. Points at a section centroid do not count.</p></div>
<div><h2>How hours are estimated</h2>
<p class="small">Hours spent: each written session note in the project (278 notes, 10–28 November 2026) stands for one or more working sessions, classed by its subject as database, website or parcel work. The federal 30-state build before the notes began is added as a block. Hours left are the author's planning judgments per state, shown in each state's notes. Manual equivalent: records times minutes per step. Low / likely / high:</p>
<div class="scroll"><table><tbody>{rates}</tbody></table></div>
<p class="small muted">These are planning estimates, not a timesheet. Replace the per-session rates with a real time log to tighten them.</p></div>
</div></section>

<section class="band"><h2>Credits</h2>
<div class="two"><div><h3>Archives and record holders</h3><p class="small">U.S. Bureau of Land Management (General Land Office records); Texas General Land Office; State Archives of North Carolina; Library of Virginia; Kentucky Secretary of State, Land Office; Maryland State Archives; Tennessee State Library and Archives; South Carolina Department of Archives and History; Georgia Archives; New Jersey State Archives; New York State Archives and State Library; Pennsylvania State Archives; Delaware Public Archives; Vermont State Archives and Records Administration; New Hampshire State Archives; Massachusetts Archives; Connecticut State Library; Maine State Archives; Rhode Island State Archives; Hawaiʻi State Archives. Each state page names the series used.</p>
<h3>Digitizers and datasets</h3><p class="small">FamilySearch International; Ancestry; Internet Archive; HathiTrust; the Newberry Library's Atlas of Historical County Boundaries; U.S. Census Bureau; U.S. Geological Survey (Protected Areas Database of the United States); Wilderness Connect, University of Montana (wilderness law library and boundaries); U.S. Fish and Wildlife Service, Division of Realty (National Realty Tracts); New York State Department of Environmental Conservation (conservation easements); Railroad Commission of Texas; Ohio Department of Natural Resources; Georgia Geospatial Information Office; Hawaiʻi Statewide GIS Program and the Office of Hawaiian Affairs; USDA Forest Service Research Data Archive; Osher Map Library; David Rumsey Map Collection; Boston Public Library's Leventhal Map Center; the transcribers and compilers whose printed work is the backbone of several states, among them Willard Rouse Jillson, Moses Greenleaf, A. S. Salley, William Nelson, J. H. French, Mary H. Abbe, James F. Smith and David Johnson (TNGenWeb).</p></div>
<div><h3>Tools and software</h3><ul class="small">{tools}</ul>
<h3>People and reviewers</h3><p class="small muted">To be added. Archive staff who help will be credited by office unless they agree to be named.</p></div></div>
<h3>General sources</h3><ul class="bib">{gen}</ul>
</section>

<section class="band"><div class="two">
<div><h2>Use of AI in this project</h2><p class="small">{AI_NOTE}</p></div>
<div><h2>Licence and citation</h2><p class="small">{LICENSE}</p>
<p class="cite" id="cite">Bailey, Connor. “Public Domain to Private Hands: Project Progress and Methods.” Redstone GIS, {DATE}. https://redstonegis.com/usa_lands/progress.html.</p>
<button class="copy" data-c="cite">Copy citation</button></div></div></section>
</main><footer>Redstone GIS · DOI GLO + States Patent Mapping Project · {"Built" if SITE else "Preview build"} {DATE}. Figures are read from the published map data and the project's working notes.</footer>
<script>{{
const t=document.getElementById('t');
t.querySelectorAll('th').forEach((h,i)=>h.addEventListener('click',()=>{{const b=t.tBodies[0],rs=[...b.rows],d=h.dataset.d==='1'?-1:1;h.dataset.d=d===1?'1':'0';
rs.sort((a,c)=>{{const x=a.cells[i],y=c.cells[i];const xv=x.dataset.v,yv=y.dataset.v;return (xv!==undefined?(+xv- +yv):x.textContent.localeCompare(y.textContent))*d}});rs.forEach(r=>b.appendChild(r))}}));
document.querySelectorAll('button.copy').forEach(b=>b.addEventListener('click',async()=>{{try{{await navigator.clipboard.writeText(document.getElementById(b.dataset.c).textContent);b.textContent='Copied'}}catch(e){{b.textContent='Select the text to copy'}}}}));
}}</script></body></html>"""

def notes_html(text):
    def rep(m):
        ns = re.findall(r"\d+", m.group(0))
        return "<sup>" + ",".join(f'<a href="#n{n}" id="r{n}">{n}</a>' for n in ns) + "</sup>"
    return re.sub(r"(\[\d+\])+", rep, esc(text))
def short(entry):
    e = re.sub(r"\s*\[check[^\]]*\]", "", entry)
    qi, ii = e.find("“"), e.find("<i>")
    if e.startswith("<i>"):
        t = re.search(r"<i>(.*?)</i>", e).group(1)
        return f"<i>{re.split(r'[:,;]', t)[0]}</i>."
    m0 = re.search(r"(?<![A-Z])(?<!\b[A-Z][a-z])(?<!Jr)(?<!U\.S)\.\s", e)
    au = e[:m0.start()] if m0 else e.split(". ")[0]
    if re.search(r"^[A-Z][A-Za-z'’-]+, [A-Z]", au): au = au.split(",")[0]
    if qi >= 0 and (ii < 0 or qi < ii):
        t = re.search(r"“(.*?)”", e).group(1).rstrip(".,")
        return f"{au}, “{re.split(r'[:;]', t)[0]}.”"
    if ii >= 0:
        t = re.search(r"<i>(.*?)</i>", e).group(1)
        tt = re.split(r'[:;]', t)[0]
        return f"{au}, <i>{tt}</i>" + ("" if tt.endswith(".") else ".")
    e = e.split(" (")[0].rstrip(". ")
    return (e[:110].rsplit(" ", 1)[0] + "…") if len(e) > 110 else e + "."

def parcel_block(name):
    """Federal states: how the patents were matched to BLM parcels (tools/progress/parcels_federal.csv)."""
    import csv, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parcels_federal.csv")
    row = next((x for x in csv.DictReader(open(f)) if x["name"] == name), None)
    if not row: return ""
    I = lambda k: int(row[k]); live = I("patents") - I("cancelled")
    parts = [("On the BLM quarter-quarter, lot or survey named (Alaska: also U.S. and mineral surveys, and the BLM conveyed-land parcels of the patent's case: Native allotments, ANCSA, State, homesites)" if row["state"] == "AK" else "On the BLM quarter-quarter or lot named, or the BLM special survey (mineral survey) cited", I("exact_qq_or_lot")),
             ("Cut from the BLM section outline (section undivided in BLM's layer)", I("aliquot_cut")),
             ("By position where BLM numbers the quarter-quarter as a lot", I("by_position")),
             ("Other parcel level (lot shown by its aliquot; part of a quarter-quarter, cut from it by the aliquot named)", I("parcel_level") - I("exact_qq_or_lot") - I("aliquot_cut") - I("by_position")),
             ("Quarter section only (old-survey lot numbered within its quarter, e.g. 2NW)", I("quarter_for_lot")),
             ("Whole section only (no aliquot, or lot not in BLM's layer)", I("section")),
             ("Estimated from the township grid (township laid out in tracts)", I("grid_estimate")),
             ("Partly placed", I("with_polygon") - I("parcel_level") - I("quarter_for_lot") - I("section") - I("grid_estimate")),
             ("Not placed (no section given)", I("none"))]
    bars = "".join(f'<div class="bar"><span>{esc(l)}</span><span class="t"><span style="width:{100*v/live:.1f}%"></span></span><span class="v">{f0(v)} · {100*v/live:.0f}%</span></div>'
                   for l, v in parts if v > 0)
    return (f"<h3>Parcels</h3><div class=\"bars\">{bars}</div>"
            f"<p class=\"cap\">{f0(live)} patents (GLO document type Patent; cancelled patents, survey plats, land status records and control-document entries left out). Each land description in the GLO record (aliquot such as NW¼SE¼, or a government lot) was matched to "
            f"the BLM Cadastral National Spatial Data Infrastructure second division; one patent's descriptions are joined into one polygon. "
            f"{row['parcel_pct']}% have their own parcel polygon, covering {I('unique_parcel_acres')/1e6:.1f} million acres of ground once overlaps are counted once. "
            f"Built 1 December 2026, extended 20 December 2026; one GeoPackage per state (patent_parcels layer, with each patent's matching level).</p>")

def state_page(ab):
    r = next(x for x in ALL if x["ab"] == ab); c = PAGES[ab]; b = c; h = HRS[r["name"]]
    det = DETAIL.get(r["name"], {"hist": {}, "cells": []}); outl = OUTL.get(r["name"]) or OUTL[ALIAS[r["name"]]]
    if ab == "AK":
        outl = [[[x - 360 if x > 0 else x, y] for x, y in ring] for ring in outl]
        det = {"hist": det["hist"], "cells": [[la, lo - 3600 if lo > 1800 else lo, n] for la, lo, n in det["cells"]]}
    meters = "".join(f'<div class="meter{" p" if k=="Parcel" else ""}"><div class="l">{k}</div><div class="n">{pct(v)}</div><div class="t"><span style="width:{min(100,v or 0):.1f}%"></span></div><div class="small muted">{d}</div></div>'
                     for k, v, d in [("Area, coarse", r["area"], f"{r['cells']} cells in the state"),
                                     ("Records", r["recp"][1], (f"{f0(r['rec'][0])} of about {f0(r['rec'][2])}" + ("" if r["recp"][0]==r["recp"][2] else f" ({pct(r['recp'][0])}–{pct(r['recp'][2])})")) if r["rec"][2] else f"{f0(r['rec'][0])} units; total titles not yet known"),
                                     ("Stages", r["stage"], "sources, harvest, place, check, publish"),
                                     ("Parcel", r["parcel"], "own drawn boundary")])
    steps = "".join(f"<li><b>{esc(a)}</b>{esc(d)}</li>" for a, d in c["steps"])
    meth = "".join(f"<p><b>{esc(a)}</b> {notes_html(t)}</p>" for a, t in c["method"])
    cau = "".join(f"<li>{esc(x)}</li>" for x in c["cautions"])
    sch = c["schematic"]
    if sch["kind"] in ("index", "plss", "town"):
        left = '<div class="card"><div class="small muted">Source record</div><div class="fields">' + "".join(f"<span>{esc(f)}</span>" for f in sch["fields"]) + "</div></div>"
    else:
        left = '<div class="card"><div class="small muted">Lotting plan</div><svg viewBox="0 0 200 120" width="100%" role="img" aria-label="A regular grid of numbered lots">' + "".join(
            f'<rect x="{10+j*30}" y="{10+i*25}" width="30" height="25" fill="none" stroke="#9aa79f"/><text x="{25+j*30}" y="{27+i*25}" fill="#e4e8e2" font-size="9" text-anchor="middle" font-family="IBM Plex Mono">{i*6+j+1}</text>' for i in range(4) for j in range(6)) + "</svg></div>"
    if sch["kind"] == "town":
        right = '<div class="card"><div class="small muted">Joined to its own outline</div><svg viewBox="0 0 200 120" width="100%" role="img" aria-label="An entry filling its own outline among neighbours"><path d="M10 20 L80 10 L95 60 L20 70 Z M80 10 L150 18 L140 70 L95 60 Z M150 18 L190 30 L185 100 L140 70 Z M20 70 L95 60 L100 112 L14 108 Z M95 60 L140 70 L185 100 L100 112 Z" fill="none" stroke="#9aa79f" stroke-width=".8"/><path d="M80 10 L150 18 L140 70 L95 60 Z" fill="rgba(233,162,74,.5)" stroke="#e9a24a" stroke-width="1.5"/></svg></div>'
    elif sch["kind"] == "grid":
        right = '<div class="card"><div class="small muted">Laid out in the present town</div><svg viewBox="0 0 200 120" width="100%" role="img" aria-label="The same grid fitted inside an irregular town outline"><defs><clipPath id="tw"><path d="M18 14 L182 6 L190 108 L12 114 Z"/></clipPath></defs><g clip-path="url(#tw)">' + "".join(
            f'<rect x="{12+j*30}" y="{6+i*27}" width="30" height="27" fill="rgba(233,162,74,.18)" stroke="#e9a24a" stroke-width=".8"/>' for i in range(4) for j in range(6)) + '</g><path d="M18 14 L182 6 L190 108 L12 114 Z" fill="none" stroke="#e4e8e2" stroke-width="1.5"/></svg></div>'
    else:
        right = '<div class="card"><div class="small muted">' + ("Placed at the middle of its stream in the district" if sch["kind"]=="index" else "Matched to its own section") + '</div><svg viewBox="0 0 200 120" width="100%" role="img" aria-label="' + ("A grant point on a stream inside a district outline" if sch["kind"]=="index" else "A section polygon highlighted in a township grid") + '">' + (
            '<path d="M14 20 L120 8 L188 40 L170 112 L30 104 Z" fill="none" stroke="#e4e8e2" stroke-width="1.5"/><path d="M30 90 C70 60 110 80 150 30" fill="none" stroke="#4fc4b5" stroke-width="2"/><circle cx="96" cy="68" r="5" fill="#e9a24a"/>'
            if sch["kind"] == "index" else "".join(f'<rect x="{40+j*20}" y="{0+i*20}" width="20" height="20" fill="{"#e9a24a" if (i,j)==(2,3) else "none"}" stroke="#9aa79f" stroke-width=".7"/>' for i in range(6) for j in range(6))) + "</svg></div>"
    acc = c["accuracy"]
    if acc.get("hist") == "vt":
        bins = [0]*5
        for _, _, _, cv in VTCOV: bins[0 if cv < 80 else 1 if cv < 90 else 2 if cv < 95 else 3 if cv < 99 else 4] += 1
        labs = ["under 80%", "80–89%", "90–94%", "95–98%", "99–100%"]; mx = max(bins)
        accb = "".join(f'<div class="bar"><span>{l}</span><span class="t"><span style="width:{100*v/mx:.0f}%"></span></span><span class="v">{v} towns</span></div>' for l, v in zip(labs, bins))
    else:
        tot = sum(v for _, v in acc["bars"]) or 1
        accb = "".join(f'<div class="bar"><span>{esc(l)}</span><span class="t"><span style="width:{100*v/tot:.1f}%"></span></span><span class="v">{f0(v)} · {100*v/tot:.0f}%</span></div>' for l, v in acc["bars"])
        accb += "".join(f'<div class="bar"><span>{esc(l)}</span><span class="t"><span class="b" style="width:{100*v/t:.1f}%"></span></span><span class="v">{f0(v)} of {f0(t)}</span></div>' for l, v, t in acc.get("also", []))
    bib = "".join(f'<li id="b{i}">{x}</li>' for i, x in enumerate(b["bib"], 1))
    cited = set(int(x) for _, t in c["method"] for x in re.findall(r"\[(\d+)\]", t))
    notes = "".join(f'<li id="n{i}" value="{i}">{short(x)} <a href="#b{i}">See bibliography</a>. <a href="#r{i}" aria-label="back to text">↩</a></li>' for i, x in enumerate(b["bib"], 1) if i in cited)
    cr_a = "; ".join(esc(x) for x in b["credit_archives"]); cr_d = "; ".join(esc(x) for x in b["credit_digit"])
    dec = {}
    for y, v in det["hist"].items(): dec[int(y)//10*10] = dec.get(int(y)//10*10, 0) + v
    data = json.dumps({"cells": det["cells"], "outline": outl, "dec": sorted(dec.items())})
    url = f"https://redstonegis.com/usa_lands/states/{ab.lower()}.html"
    sp = h["you"][1] + h["ai"][1]
    return HEAD(f"{r['name']}: methods and sources") + NAV("state") + f"""
<main>
<section class="band">
<p class="small"><a href="{HOME}">← All states</a></p>
<h1>{esc(r['name'])}: methods and sources</h1>
<p class="byline">Connor Bailey, Redstone GIS · {DATE} · <span class="chip {'pub' if r['status']=='published' else ''}">{r['status']}</span> · unit of record: {esc(r['unit'])}</p>
<p class="lede">{esc(c['lede'])}</p>
<div class="meters">{meters}</div>
<h2>How it was built</h2><ol class="flow">{steps}</ol>
</section>

{tracker.state(r, TODAY, HRS[r["name"]], RATES)}

<section class="band"><div class="two">
<div><h2>Where the titles are</h2><div class="fig" id="map" role="img" aria-label="Map of {esc(r['name'])} with each 0.1 degree cell shaded by the number of mapped titles"></div>
<p class="cap">Each square is a 0.1° cell of the published map, shaded by the number of titles it holds; outline is the present state. {f0(len(det['cells']))} cells.</p></div>
<div><h2>When they were granted</h2><div class="fig" id="hist" role="img" aria-label="Bar chart of mapped titles by decade"></div>
<p class="cap">{f"Titles on the map by decade of grant, {r['y0']}–{r['y1']}." if r['y0'] else "No titles on the map yet."}</p></div>
</div></section>

<section class="band"><h2>Method</h2>{meth}
<h3>From record to map</h3><div class="schem">{left}<span class="arrow" aria-hidden="true">→</span>{right}</div><p class="cap">{esc(sch['caption'])} Public-domain page images will replace these drawings on the website.</p>
<h3>{esc(acc['title'])}</h3><div class="bars">{accb}</div><p class="cap">{esc(acc['note'])}</p>
<h3>Cautions</h3><ul>{cau}</ul>
{parcel_block(r['name'])}</section>

<section class="band"><div class="two">
<div><h2>What is left</h2><p>{c.get('next_html') or esc(c['next'])}</p>
<div class="kpis"><div class="kpi"><div class="n">{f0(sp)} h</div><div class="l">spent so far</div></div><div class="kpi"><div class="n">{f0(r['left_c'][1])} h</div><div class="l">left, coarse</div></div><div class="kpi"><div class="n">{f0(r['left_p'][1])} h</div><div class="l">left, parcels</div></div></div>
<p class="small">Spent: {f0(h['you'][1])} h of Connor's time ({rng(h['you'])}) and {f0(h['ai'][1])} h AI-assisted ({rng(h['ai'])}), from {sum(h['sessions'].values())} session notes.
Left to finish coarse: {rng(r['left_c'])} h (likely {f0(r['left_c'][1])}). Left to reach parcels: {rng(r['left_p'])} h. By hand, the work done so far would take about {f0(h['manual'][1])} h.</p></div>
<div><h2>Credits</h2><p class="small"><b>Records:</b> {cr_a}.</p><p class="small"><b>Digitizing and data:</b> {cr_d}.</p>
<p class="small"><b>Tools:</b> Python and GeoPandas, D3, ArcGIS Pro; Claude (Anthropic) for scripts, readings and drafts, as described on the <a href="{HOME}#cite">progress page</a>.</p></div>
</div></section>

<section class="band"><div class="two">
<div><h2>Notes</h2><ol class="notes">{notes}</ol></div>
<div><h2>Bibliography</h2><ul class="bib">{bib}</ul></div></div>
<h3>How to cite this page</h3>
<p class="cite" id="cite">Bailey, Connor. “Public Domain to Private Hands: {esc(r['name'])}, Methods and Sources.” Redstone GIS, {DATE}. {url}.</p>
<button class="copy" data-c="cite">Copy citation</button>
<p class="small muted">{LICENSE}</p>
</section></main>
<footer>Redstone GIS · DOI GLO + States Patent Mapping Project · {"Built" if SITE else "Preview build"} {DATE}.</footer>
<script>{{
const D={data};
const css=getComputedStyle(document.documentElement),A=css.getPropertyValue('--accent').trim(),M=css.getPropertyValue('--muted').trim(),R=css.getPropertyValue('--rule').trim(),I=css.getPropertyValue('--ink').trim();
function mk(el){{let s=el.querySelector('svg');if(!s){{s=document.createElementNS('http://www.w3.org/2000/svg','svg');el.appendChild(s)}}return s}}
const mapEl=document.getElementById('map'),hEl=document.getElementById('hist');
function drawMap(){{const s=mk(mapEl),W=mapEl.clientWidth,H=mapEl.clientHeight;if(!W)return;if(!D.cells.length)mapEl.dataset.empty=1;
 const pts=D.outline.flat();let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;pts.forEach(([x,y])=>{{x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}});
 const k=Math.cos((y0+y1)/2*Math.PI/180),sc=Math.min((W-24)/((x1-x0)*k),(H-24)/(y1-y0)),ox=(W-(x1-x0)*k*sc)/2,oy=(H-(y1-y0)*sc)/2;
 const P=(x,y)=>[ox+(x-x0)*k*sc,oy+(y1-y)*sc];const mx=Math.max(...D.cells.map(c=>c[2]));
 const cells=D.cells.map(([la,lo,n])=>{{const[x,y]=P(lo/10-180,la/10-90+.1);const op=.15+.85*Math.log(1+n)/Math.log(1+mx);return `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{(.1*k*sc+.3).toFixed(1)}}" height="${{(.1*sc+.3).toFixed(1)}}" fill="${{A}}" fill-opacity="${{op.toFixed(2)}}"/>`}}).join('');
 const ol=D.outline.map(r=>'<path d="M'+r.map(([x,y])=>P(x,y).map(v=>v.toFixed(1)).join(' ')).join('L')+'Z" fill="none" stroke="'+I+'" stroke-width="1.2"/>').join('');
 s.innerHTML=cells+ol}}
function drawHist(){{const s=mk(hEl),W=hEl.clientWidth,H=hEl.clientHeight;if(!W)return;if(!D.dec.length){{s.innerHTML=`<text x="${{W/2}}" y="${{H/2}}" fill="${{M}}" font-size="14" text-anchor="middle">Nothing on the map yet</text>`;return}}const d=D.dec,m=Math.max(...d.map(x=>x[1])),l=46,b=26,bw=(W-l-10)/d.length;
 const yt=[0,m/2,m].map(v=>`<text x="${{l-6}}" y="${{H-b-(H-b-12)*v/m+4}}" fill="${{M}}" font-size="12" text-anchor="end" font-family="IBM Plex Mono">${{v>=1000?Math.round(v/1000)+'k':Math.round(v)}}</text><line x1="${{l}}" x2="${{W-6}}" y1="${{H-b-(H-b-12)*v/m}}" y2="${{H-b-(H-b-12)*v/m}}" stroke="${{R}}"/>`).join('');
 const bars=d.map(([y,v],i)=>`<rect x="${{(l+i*bw+1).toFixed(1)}}" y="${{(H-b-(H-b-12)*v/m).toFixed(1)}}" width="${{Math.max(1,bw-2).toFixed(1)}}" height="${{((H-b-12)*v/m).toFixed(1)}}" fill="${{A}}"><title>${{y}}s: ${{v.toLocaleString()}}</title></rect>`).join('');
 const step=Math.ceil(d.length/(W<520?4:8));const xl=d.map(([y],i)=>i%step?'':`<text x="${{l+i*bw+bw/2}}" y="${{H-8}}" fill="${{M}}" font-size="12" text-anchor="middle" font-family="IBM Plex Mono">${{y}}</text>`).join('');
 s.innerHTML=yt+bars+xl}}
const roM=new ResizeObserver(drawMap);roM.observe(mapEl);const roH=new ResizeObserver(drawHist);roH.observe(hEl);
document.querySelectorAll('button.copy').forEach(b=>b.addEventListener('click',async()=>{{try{{await navigator.clipboard.writeText(document.getElementById(b.dataset.c).textContent);b.textContent='Copied'}}catch(e){{b.textContent='Select the text to copy'}}}}));
}}</script></body></html>"""

if __name__ == "__main__":
    name = "progress.html" if SITE else "index.html"
    fin = lambda h: h.replace("</body></html>", f"<script>{tracker.JS}</script></body></html>") if "TRK[" in h else h
    open(f"{OUT}/{name}", "w").write(fin(summary()))
    if SITE: os.makedirs(f"{OUT}/states", exist_ok=True)
    for ab in [r["ab"] for r in ALL]:
        open(f"{OUT}/{'states/' if SITE else ''}{ab.lower()}.html", "w").write(fin(state_page(ab)))
    print("built", OUT)
