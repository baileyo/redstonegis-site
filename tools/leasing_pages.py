import hashlib, json, os, re
R=None
INK='#1B1E23'; MUT='#565C65'; RED='#A3242A'; GROUND='#F7F6F2'; LINE='#DEDBD3'; CARD='#FFFFFF'
PAGES=[('Main','Home'),('Leases','Leases'),('History','Historical Leases'),('Sales','Upcoming Sales'),('Noms','Nominations'),('Review','Sale Review')]
URL={'Main':'./','Leases':'leases.html','History':'history.html','Sales':'sales.html','Noms':'nominations.html','Review':'review.html'}
def nav(cur):
    items=''.join(
      f'<a href="{URL[f]}" style="padding: 12px 14px; border-radius: 8px; text-decoration: none; font-size: 15px; font-weight: {600 if f==cur else 500}; color: {"#FFFFFF" if f==cur else INK}; background: {RED if f==cur else "transparent"}">{t}</a>'
      for f,t in PAGES)
    return f'''<header style="background: {CARD}; border-bottom: 1px solid {LINE}">
<div style="max-width: 1280px; margin: 0 auto; padding: 14px 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 16px 32px">
<a href="./" style="display: flex; align-items: center; gap: 10px; text-decoration: none; color: {INK}">
<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><rect x="1" y="1" width="32" height="32" rx="7" fill="{RED}"/><path d="M7 24 L13 12 L18 20 L21 15 L27 24 Z" fill="#FFFFFF"/></svg>
<span style="font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 19px">Public Lands Lease Explorer</span></a>
<nav aria-label="Main" style="display: flex; flex-wrap: wrap; gap: 4px; flex: 1 1 auto">{items}</nav>
<form style="display: flex; gap: 8px; align-items: center" role="search" onsubmit="return false">
<label for="q" class="sr">Search</label>
<input id="q" type="search" placeholder="Serial, legacy serial, company, county" style="width: 300px; max-width: 70vw; height: 44px; box-sizing: border-box; padding: 0 14px; border: 1px solid {LINE}; border-radius: 8px; font: inherit; font-size: 14px; background: {GROUND}"/>
</form>
</div></header>'''
FOOT=f'''<footer style="border-top: 1px solid {LINE}; margin-top: 48px"><div style="max-width: 1280px; margin: 0 auto; padding: 24px 32px; display: flex; flex-wrap: wrap; gap: 12px 32px; justify-content: space-between; font-size: 13px; color: {MUT}">
<span>Data: BLM Mineral &amp; Land Records System (MLRS), harvested weekly. Sale results: BLM sale notices and results. Built by Redstone GIS.</span>
<span><a href="https://www.blm.gov/services/land-records/mlrs">About MLRS</a> · Downloads · API · About the data</span></div></footer>'''
MAPS=('Leases','History','Sales','Noms','Review')  # pages with a zoomable map, which get the full screen button
EXTRA={'Main':'\n<script src="statesize.js" defer></script>','Leases':'\n<script src="casemap.js" defer></script>\n<script src="leasemap.js" defer></script>','History':'\n<script src="history.js" defer></script>\n<script src="casemap.js" defer></script>\n<script src="leasetime.js" defer></script>'}
FULL='\n<script src="mapfull.js" defer></script>\n<script src="basemap.js" defer></script>\n<script src="projection.js" defer></script>'
CSS={'Main':'.ss-a{cursor: pointer; outline: none}\n.ss-a path{fill: #A3242A}\n.ss-a:hover path, .ss-a:focus-visible path{fill: #7A1A1F}\n.ss-none{cursor: default}\n@media (max-width: 359px){#ss-by button{padding: 0 5px !important; font-size: 12px !important}}\n.ss-pub path{fill: #2F6B45}\n.ss-pub:hover path, .ss-pub:focus-visible path{fill: #1D4A2E}\n.ss-a:focus-visible path{stroke: #1B1E23; stroke-width: 2; vector-effect: non-scaling-stroke}\n.ss-a text{text-anchor: middle; font-family: Inter, system-ui, sans-serif}\n','Review':'.scrolls{overflow: auto; max-height: 560px; border: 1px solid #DEDBD3; border-radius: 8px}\n.scrolls thead th{position: sticky; top: 0; z-index: 1}\n.scrolls tr.total>*{position: sticky; bottom: 0; background: #EFEDE6}\n.nw{white-space: nowrap}\n#rs td, #rs th{padding: 11px 7px; font-size: 13px}\n.t:has(#rs) thead th{padding: 11px 7px}\n'}
def page(name,title,body,h):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>{title} | Public Lands Lease Explorer | Redstone GIS</title>
<link rel="canonical" href="https://redstonegis.com/public_lands/leasing/{URL[name] if name!='Main' else ''}">
<meta name="description" content="Federal oil and gas leases, expressions of interest, proposed lease sales and lease sale results from BLM's Mineral &amp; Land Records System (MLRS).">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
a{{color:{RED}}}a:hover{{color:#7A1A1F}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
.t{{border-collapse: separate; border-spacing: 0; overflow: clip; width: 100%; font-size: 14px}}
.t th{{position: relative}}
.t th, .t td{{border-bottom: 1px solid {LINE}; padding: 11px 12px; text-align: left; vertical-align: top}}
.t thead th{{background: #EFEDE6; font-weight: 600; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: {MUT}}}
.t tbody tr:last-child td, .t tbody tr:last-child th{{border-bottom: none}}
{CSS.get(name,'')}@media (max-width: 640px){{main{{padding:20px 16px !important}} h1{{font-size:32px !important}}}}
</style>
</head>
<body>
<div style="min-height: 100vh; background: {GROUND}; color: {INK}; font-family: Inter, system-ui, sans-serif">
<div id="banner" style="background: #FBE7CF; color: #5C3208; font-size: 14px; text-align: center; padding: 10px 16px">Preview: this site is a design prototype. Figures in [brackets] are placeholders and map shading is illustrative until live data is connected.</div>
{nav(name)}
<main style="max-width: 1280px; margin: 0 auto; padding: 32px">
{body}
</main>
{FOOT}
</div>
<script src="leasing.js" defer></script>{FULL if name in MAPS else ""}
<script src="sales.js" defer></script>{EXTRA.get(name, "")}
</body>
</html>
'''
def kpi(label,val,note,kid=''):
    return f'<div style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 20px"><div style="font-size: 13px; color: {MUT}; font-weight: 500">{label}</div><div id="k-{kid}" style="font-family: \'Space Grotesk\', sans-serif; font-size: 34px; font-weight: 700; margin-top: 6px">{val}</div><div id="kn-{kid}" style="font-size: 13px; color: {MUT}; margin-top: 6px">{note}</div></div>'
def card(inner,extra=''):
    return f'<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; {extra}">{inner}</section>'
def h2(t,sub=''):
    s=f'<p style="margin: 6px 0 0; font-size: 14px; color: {MUT}">{sub}</p>' if sub else ''
    return f'<div style="margin-bottom: 16px"><h2 style="margin: 0; font-family: \'Space Grotesk\', sans-serif; font-size: 22px">{t}</h2>{s}</div>'
SCALE=['#FBE3E0','#F2AFA7','#DE6E64','#B9342F','#7E171B']
TILES=[('WA',0,1,1),('ID',0,2,0),('MT',0,3,3),('ND',0,4,3),('MN',0,5,0),
('OR',1,1,1),('NV',1,2,2),('WY',1,3,4),('SD',1,4,1),
('CA',2,1,2),('UT',2,2,4),('CO',2,3,4),('NE',2,4,1),
('AZ',3,2,1),('NM',3,3,4),('KS',3,4,1),
('OK',4,4,2),('TX',4,3,1),('AK',4,0,2),('ES',2,5,1)]
def tilemap(title,note):
    cells=''
    for st,r,c,v in TILES:
        x=c*64; y=r*64; fill=SCALE[v]; tc='#FFFFFF' if v>=3 else INK
        cells+=f'<rect class="tm" data-st="{st}" x="{x}" y="{y}" width="58" height="58" rx="6" fill="{fill}"/><text x="{x+29}" y="{y+35}" text-anchor="middle" font-size="15" font-weight="600" fill="{tc}" font-family="Inter, sans-serif" class="tmt" data-st="{st}">{st}</text>'
    leg=''.join(f'<span style="display: inline-block; width: 36px; height: 12px; background: {c}"></span>' for c in SCALE)
    return f'''<div style="display: flex; flex-direction: column; gap: 12px">
<div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; align-items: baseline"><strong style="font-size: 15px">{title}</strong><span class="tmnote" style="font-size: 12px; color: {MUT}">{note}</span></div>
<div style="background: #F2F0EA; border-radius: 10px; padding: 20px; display: flex; justify-content: center"><svg viewBox="0 0 380 316" style="width: 100%; max-width: 460px; height: auto" role="img" aria-label="Tile map of states, shaded by lease count">{cells}</svg></div>
<div style="display: flex; align-items: center; gap: 8px; font-size: 12px; color: {MUT}">Fewer {leg} More · click a state to drill into counties and field offices</div></div>'''
def chip(t,bg,fg):
    return f'<span style="display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: {bg}; color: {fg}">{t}</span>'
def filt(labels):
    return '<div style="display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px">'+''.join(
      f'<button type="button" style="height: 44px; padding: 0 16px; border: 1px solid {LINE}; border-radius: 8px; background: {CARD}; font: inherit; font-size: 14px; color: {INK}">{l} ▾</button>' for l in labels)+f'<button type="button" style="height: 44px; padding: 0 16px; border: none; border-radius: 8px; background: {INK}; color: #FFFFFF; font: inherit; font-size: 14px; font-weight: 600">Download CSV / GeoJSON</button></div>'

# ---------- Home
# states resized by acres leased, drawn by statesize.js
SEL=f'display: block; margin-top: 4px; height: 40px; max-width: 100%; padding: 0 10px; border: 1px solid {LINE}; border-radius: 8px; background: #FFFFFF; color: {INK}; font: inherit; font-size: 14px'
SIZES=''.join(f'<button type="button" data-by="{k}" aria-pressed="{str(k=="leased").lower()}" style="height: 38px; padding: 0 9px; white-space: nowrap; border: none; font: inherit; font-size: 14px; font-weight: 600; cursor: pointer">{t}</button>' for k,t in [('leased','Acres leased'),('acres','Public acres'),('percent','Public %')])
AGENCY=''.join(f'<option value="{k}">{t}</option>' for k,t in [('','All five agencies'),('BLM','Bureau of Land Management'),('FS','Forest Service'),('FWS','Fish and Wildlife Service'),('NPS','National Park Service'),('DOD','Department of Defense')])
SHARES='<option value="0">Any percent</option>'+''.join(f'<option value="{n}">At least {n}%</option>' for n in (5,10,25,50))
statesize=card(f'''<h2 style="margin: 0; font-family: 'Space Grotesk', sans-serif; font-size: 22px">Leases and Public Lands by State</h2>
<p id="ss-sub" style="margin: 6px 0 16px; font-size: 14px; color: {MUT}">Each state is sized by its acres of current federal oil, gas and geothermal leases, not by its land area.</p>
<div id="ss-tools" hidden><div style="display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: flex-end; margin-bottom: 16px; font-size: 13px; color: {MUT}">
<div><div id="ss-by-l" style="margin-bottom: 4px">Size states by</div><div id="ss-by" role="group" aria-labelledby="ss-by-l" style="display: inline-flex; border: 1px solid {LINE}; border-radius: 8px; overflow: hidden">{SIZES}</div></div>
<label>Federal agency<select id="ss-agency" style="{SEL}">{AGENCY}</select></label>
<label>Public land in the state<select id="ss-min" style="{SEL}">{SHARES}</select></label></div></div>
<p id="ss-head" style="margin: 0 0 16px; font-size: 17px; font-weight: 600"></p>
<div style="background: #F2F0EA; border-radius: 10px; padding: 16px"><div id="ss" style="position: relative; min-height: 240px; font-size: 14px; color: {MUT}">Loading the acres by state...</div></div>
<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 24px; margin-top: 12px; font-size: 13px; color: {MUT}"><span id="ss-key" style="display: inline-flex; align-items: center; gap: 8px"></span><span>Select a state to list its leases</span></div>
<p id="ss-tiny" style="margin: 10px 0 0; font-size: 13px; line-height: 1.5; color: {MUT}"></p>
<p id="ss-src" hidden style="margin: 10px 0 0; font-size: 13px; line-height: 1.5; color: {MUT}">Public land here is what these five agencies managed on 30 Sep 2024. Other agencies, such as the Bureau of Reclamation, are not counted. Hawaii includes about 253,000 acres under water. Source: Congressional Research Service, <a href="https://www.congress.gov/crs-product/R42346">report R42346</a>.</p>
<details id="ss-more" hidden style="margin-top: 14px"><summary style="cursor: pointer; font-size: 14px; font-weight: 600; padding: 8px 0">Show the numbers for every state</summary><div style="overflow-x: auto; margin-top: 8px"><table class="t"><thead><tr><th scope="col">State</th><th scope="col" style="text-align: right">Acres leased</th><th scope="col" style="text-align: right">Leases</th><th scope="col" id="ss-land" style="text-align: right">Public land acres</th><th scope="col" style="text-align: right">% of state</th></tr></thead><tbody id="ss-rows"></tbody></table></div></details>''')
home=f'''<section style="padding: 24px 0 32px; display: flex; flex-direction: column; gap: 12px; max-width: 860px">
<h1 style="margin: 0; font-family: 'Space Grotesk', sans-serif; font-size: 46px; line-height: 1.1">Every federal lease, nomination and sale, in one public record.</h1>
<p style="margin: 0; font-size: 18px; line-height: 1.5; color: {MUT}">Search and map all cases in BLM's Mineral &amp; Land Records System, from historical LR2000 leases to this quarter's sale results. Updated every Sunday.</p></section>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px">
{kpi("Authorized oil, gas &amp; geothermal leases","54,987","MLRS fluid cases, 14 Nov 2026","auth")}
{kpi("Closed fluid mineral cases","453,625","Leases, agreements and permits, back to LR2000","closed")}
{kpi("Pending cases","978","Fluid minerals awaiting action","pend")}
{kpi("Active mining claims","596,178","Of 4.4 million on record","mine")}
</div>
<div style="display: flex; flex-wrap: wrap; gap: 24px">
<div style="flex: 999 1 560px; min-width: 0">{statesize}</div>
<div style="flex: 1 1 340px; display: flex; flex-direction: column; gap: 24px">
{card(h2("Upcoming Lease Sales")+f'<p id="h-next" style="margin: 0 0 14px; font-size: 15px; line-height: 1.5; color: {MUT}">BLM holds oil and gas lease sales quarterly in each state office. Sale notices and nominated parcels are being added to this site.</p><a href="sales.html" style="display: inline-flex; align-items: center; height: 44px; padding: 0 16px; border-radius: 8px; background: {RED}; color: #FFFFFF; text-decoration: none; font-weight: 600">See Upcoming Sales</a>')}
{card(h2("Latest Sale Results")+f'<p id="h-lr-when" style="margin: 0 0 4px; font-size: 14px; color: {MUT}">Colorado, Wyoming and Nevada, 8 to 10 Dec 2026</p><div id="h-lr-amt" style="font-family: \'Space Grotesk\', sans-serif; font-size: 28px; font-weight: 700">$37.9 million</div><p id="h-lr-note" style="margin: 6px 0 14px; font-size: 14px; color: {MUT}">188 parcels sold · 260,803 acres · Nevada&#39;s 3 parcels drew no bids</p><a href="review.html" style="font-weight: 600">Open the Sale Review</a>')}
{card(h2("Changed Since the Last Pull")+f'<ul style="margin: 0; padding-left: 18px; font-size: 14px; line-height: 1.8"><li><span id="ch-added">[n]</span> new cases added</li><li><span id="ch-closed">[n]</span> fluid mineral cases closed or expired</li><li><span id="ch-lessee">[n]</span> cases with new lessees</li></ul><p style="margin: 10px 0 0; font-size: 13px; color: {MUT}">Since the last pull<span id="ch-since"></span>, from the weekly change log.</p>')}
</div></div>'''

# ---------- Leases
bars=''
import math
for i in range(40):
    hgt=30+int(60*abs(math.sin(i/6)))+i
    bars+=f'<rect x="{i*15}" y="{160-hgt}" width="11" height="{hgt}" fill="#E7E4DC"/>'
STS=['AK','AZ','CA','CO','ES','ID','MT','NM','NV','OR','UT','WY']
opts=''.join(f'<option value="{x}">{x}</option>' for x in STS)
ctl=f'height: 44px; box-sizing: border-box; padding: 0 12px; border: 1px solid {LINE}; border-radius: 8px; background: {CARD}; font: inherit; font-size: 14px; color: {INK}'
lab=f'display: flex; flex-direction: column; gap: 4px; font-size: 12px; font-weight: 600; color: {MUT}'
POPUP=".maplibregl-popup-content{font: 13px/1.45 Inter, system-ui, sans-serif; max-height: 280px; overflow-y: auto; padding: 14px 16px}"
leases=f"""<h1 style="margin: 0 0 6px; font-family: 'Space Grotesk', sans-serif; font-size: 36px">Leases</h1>
<p style="margin: 0 0 20px; font-size: 16px; color: {MUT}">Federal leases and other BLM land and mineral cases, mapped by type. Leases by year are on <a href="history.html">Historical Leases</a>. <span id="asof"></span></p>
<style>
#lm-types button{{display: flex; justify-content: space-between; align-items: center; gap: 12px; width: 100%; min-height: 44px; padding: 8px 12px; border: 1px solid {LINE}; border-radius: 8px; background: {CARD}; color: {INK}; font: inherit; font-size: 14px; text-align: left; cursor: pointer}}
#lm-types button[aria-pressed="true"]{{background: {INK}; border-color: {INK}; color: #FFFFFF; font-weight: 600}}
#lm-types button span+span{{font-size: 12px; font-weight: 400; white-space: nowrap; opacity: .8}}
{POPUP}
</style>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">
{h2("Map by Type",'<span id="lm-sub">Pick a type. Zoom in and click a shape to see every case on that ground.</span>')}
<div id="lm-wrap" class="mapfull-side" style="display: flex; flex-wrap: wrap; gap: 16px">
<div class="mapfull-panel" style="flex: 1 1 270px; display: flex; flex-direction: column; gap: 14px">
<div id="lm-types" role="group" aria-label="Type of case" style="display: flex; flex-direction: column; gap: 6px"></div>
<div role="group" aria-label="Status" style="display: flex; flex-direction: column; font-size: 14px">
<label style="display: flex; align-items: center; gap: 8px; min-height: 36px"><input type="checkbox" id="lm-open" checked/><span style="width: 14px; height: 14px; background: {RED}; opacity: .75"></span>Existing or pending <span id="lm-n-open" style="color: {MUT}; font-size: 12px"></span></label>
<label style="display: flex; align-items: center; gap: 8px; min-height: 36px"><input type="checkbox" id="lm-closed"/><span style="width: 14px; height: 14px; background: #2E5E80; opacity: .75"></span>Closed <span id="lm-n-closed" style="color: {MUT}; font-size: 12px"></span></label></div>
<label style="{lab}">Zoom to<select id="lm-state" style="{ctl}"><option value="">Lower 48</option></select></label>
</div>
<div style="flex: 999 1 560px; min-width: 0"><div id="lm" style="height: 620px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="Map of cases of the chosen type"></div>
<p id="lm-note" style="margin: 8px 0 0; font-size: 12px; color: {MUT}">Loading the map.</p></div></div>
</section>
<div style="margin-bottom: 24px">{card(tilemap("Existing Oil, Gas and Geothermal Leases by State","Shading illustrative in this prototype"))}</div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">
{h2("Existing Leases",'<span id="lt-sub">Pick a state to list its authorized leases.</span>')}
<form id="lf" onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px">
<label style="{lab}">State<select id="f-state" style="{ctl}"><option value="">Choose a state</option>{opts}</select></label>
<label style="{lab}; flex: 1 1 260px">Search serial, lessee, county or field office<input id="f-q" type="search" style="{ctl}"/></label>
<label style="{lab}">Expiring<select id="f-exp" style="{ctl}"><option value="">Any time</option><option value="90">Within 90 days</option><option value="365">Within 12 months</option></select></label>
<a id="dl" href="#" aria-disabled="true" style="display: inline-flex; align-items: center; height: 44px; padding: 0 16px; border-radius: 8px; background: {INK}; color: #FFFFFF; text-decoration: none; font-size: 14px; font-weight: 600">Download CSV</a>
</form>
<div style="overflow-x: auto"><table class="t" style="min-width: 980px"><thead><tr><th scope="col" style="width: 13%">Serial</th><th scope="col" style="width: 13%">LR2000 serial</th><th scope="col" style="width: 11%">County</th><th scope="col" style="width: 13%">Field office</th><th scope="col" style="width: 20%">Lessee</th><th scope="col" style="width: 8%; text-align: right">Acres</th><th scope="col" style="width: 9%">Effective</th><th scope="col" style="width: 13%">Status</th></tr></thead><tbody id="lt"><tr><td colspan="8" style="color: {MUT}">Choose a state above to load its leases.</td></tr></tbody></table></div>
<p id="lt-more" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>
<p style="margin: 8px 0 0; font-size: 13px; color: {MUT}">States are BLM administrative states: NM includes Oklahoma, Kansas and Texas, and ES is Eastern States. BLM lists a lessee name on only a small share of leases in its public data.</p>
</section>"""

# ---------- Historical leases. The first chart is filled by leasing.js (summary.json), the charts by type by history.js (history.json).
history=f"""<h1 style="margin: 0 0 6px; font-family: 'Space Grotesk', sans-serif; font-size: 36px">Historical Leases</h1>
<p style="margin: 0 0 20px; font-size: 16px; color: {MUT}">Federal mineral leases issued and closed each year since 1920. <span id="asof"></span></p>
<style>{POPUP}</style>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">
{h2("Leasing Through Time",'Press Play or drag the slider to see which leases were active each year. Zoom in and click a lease for its record.')}
<form onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px">
<label style="{lab}">Type<select id="ht-type" disabled style="{ctl}; max-width: 100%"></select></label>
<label style="{lab}">Period<select id="ht-span" disabled style="{ctl}"><option value="1">1 year</option><option value="5">5 years</option><option value="10">10 years</option><option value="all">Cumulative since 1920</option><option value="custom">Custom</option></select></label>
<span id="ht-custom" style="display: none; gap: 12px"><label style="{lab}">From<input id="ht-from" type="number" step="1" inputmode="numeric" disabled style="{ctl}; width: 92px"/></label>
<label style="{lab}">To<input id="ht-to" type="number" step="1" inputmode="numeric" disabled style="{ctl}; width: 92px"/></label></span>
<label style="{lab}">Zoom to<select id="ht-state" style="{ctl}"><option value="">Lower 48</option></select></label>
<label style="display: flex; align-items: center; gap: 8px; min-height: 44px; font-size: 14px"><input type="checkbox" id="ht-open" disabled/>Only leases that still exist today</label>
</form>
<div id="ht-wrap">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-bottom: 12px">
<button id="ht-play" type="button" disabled style="height: 44px; width: 84px; border: none; border-radius: 8px; background: {RED}; color: #FFFFFF; font: inherit; font-size: 14px; font-weight: 600; cursor: pointer">Play</button>
<output id="ht-now" for="ht-year" style="font-family: 'Space Grotesk', sans-serif; font-size: 30px; font-weight: 700; min-width: 76px"></output>
<span style="flex: 1 1 260px; display: flex; align-items: center; gap: 10px; font-size: 12px; color: {MUT}"><span id="ht-first"></span><input id="ht-year" type="range" step="1" disabled aria-label="Year" style="flex: 1; min-width: 0; height: 44px; margin: 0; accent-color: {RED}"/><span id="ht-last"></span></span>
</div>
<div id="ht" style="height: 600px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="Map of leases active in the period shown"></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 8px; font-size: 13px; font-variant-numeric: tabular-nums">
<span><span style="display: inline-block; width: 14px; height: 14px; background: {RED}; opacity: .8; vertical-align: -2px"></span> <span id="ht-n-active">Active in the year shown</span></span>
<span><span style="display: inline-block; width: 14px; height: 14px; background: #7A3FA8; opacity: .75; vertical-align: -2px"></span> <span id="ht-n-maybe">May still be active, closing date unknown</span></span>
<span><span style="display: inline-block; width: 14px; height: 14px; background: {MUT}; opacity: .4; vertical-align: -2px"></span> <span id="ht-n-ended">Leased earlier</span></span></div>
</div>
<p id="ht-note" style="margin: 12px 0 0; font-size: 13px; line-height: 1.5; color: {MUT}">Loading the map.</p>
</section>
<div style="margin-bottom: 24px">{card(h2("Leases Issued and Closed per Year",'<span id="py-note">Bars show layout only, not data.</span>')+f'<svg id="py" viewBox="0 0 600 180" style="width: 100%; height: auto" role="img" aria-label="Chart of leases issued and closed per year">{bars}<line x1="0" y1="160" x2="600" y2="160" stroke="{MUT}"/></svg><div id="py-leg" style="display: flex; gap: 16px; font-size: 12px; color: {MUT}; margin-top: 8px"></div>')}</div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">
{h2("Leases by Type",'<span id="hs-sub">Each chart has its own scale. Hover a year to compare types.</span>')}
<form onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 20px">
<label style="{lab}">Show<select id="hs-what" style="{ctl}"><option value="issued">Leases issued</option><option value="closed">Leases closed</option></select></label>
<label style="{lab}">State<select id="hs-state" style="{ctl}"><option value="">All states</option></select></label>
<label style="{lab}">From<select id="hs-from" style="{ctl}"><option value="1920">1920</option><option value="1950">1950</option><option value="1980">1980</option><option value="2000">2000</option></select></label>
<button id="hs-dl" type="button" disabled style="height: 44px; padding: 0 16px; border: none; border-radius: 8px; background: {INK}; color: #FFFFFF; font: inherit; font-size: 14px; font-weight: 600">Download CSV</button>
</form>
<div id="hs" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 28px 32px"></div>
<p id="hs-note" style="margin: 20px 0 0; font-size: 13px; line-height: 1.5; color: {MUT}"></p>
<details style="margin-top: 16px"><summary style="cursor: pointer; font-size: 14px; font-weight: 600">Show as a table</summary><div style="overflow: auto; max-height: 480px; margin-top: 12px"><table class="t" style="min-width: 860px"><thead id="hs-th"></thead><tbody id="hs-tb"></tbody></table></div></details>
</section>"""

# ---------- Sales (proposed + EOI). Filled by sales.js from sale_data/ (mlrs_sales.py on Aurelius1).
def sel(i,label,first,extra=''):
    return f'<label style="{lab}{extra}">{label}<select id="{i}" style="{ctl}"><option value="">{first}</option></select></label>'
fun=['Nominated','Still in review','On a sale','Sold','Not sold','Not available or withdrawn']
funnel=''.join(f'<div style="display: flex; align-items: center; gap: 12px"><span style="width: 170px; font-size: 13px">{l}</span><div style="flex: 1; background: #F2F0EA; border-radius: 6px; height: 28px"><div class="fn-bar" data-i="{i}" style="width: 0%; height: 28px; border-radius: 6px; background: {SCALE[min(4,i+1)]}"></div></div><span class="fn-n" data-i="{i}" style="width: 120px; font-size: 13px; text-align: right; color: {MUT}">[acres]</span></div>' for i,l in enumerate(fun))
sales=f'''<h1 style="margin: 0 0 6px; font-family: 'Space Grotesk', sans-serif; font-size: 36px">Upcoming Lease Sales</h1>
<p style="margin: 0 0 20px; font-size: 16px; color: {MUT}">Every competitive oil, gas and geothermal lease sale BLM has scheduled. Lands nominated for leasing are on <a href="nominations.html">Nominations</a>. <span id="s-asof"></span></p>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); max-width: 640px; gap: 16px; margin-bottom: 24px">
{kpi("Scheduled sales","[N]","Not yet held","sales")}
{kpi("Parcels on scheduled sales","[N]","[acres] acres","parcels")}
</div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">
{h2("Scheduled Lease Sales",'From BLM&#39;s National Fluids Lease Sale System. Dates are subject to change by BLM. Pick a state to map the lands on its sales, or press Map on a sale to zoom to it.')}
<form onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px">
{sel("s-state","State","All states")}{sel("s-type","Sale type","All types")}
</form>
<div id="nmap-wrap" style="display: none; margin-bottom: 16px">
<div id="nmap" style="height: 520px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="Map of the lands on scheduled sales"></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; margin-top: 8px; font-size: 12px; color: {MUT}"><span id="nmap-legend" style="display: contents"></span><span id="nmap-note"></span></div></div>
<div style="overflow-x: auto"><table class="t" style="min-width: 940px"><thead><tr><th scope="col" style="width: 12%">Sale date</th><th scope="col" style="width: 7%">State</th><th scope="col" style="width: 10%">Type</th><th scope="col" style="width: 8%; text-align: right">Parcels</th><th scope="col" style="width: 10%; text-align: right">Acres</th><th scope="col" style="width: 21%">Stage</th><th scope="col" style="width: 24%">Documents</th><th scope="col" style="width: 8%"><span class="sr">Map</span></th></tr></thead><tbody id="st"><tr><th scope="row">[Sale date]</th><td>[State]</td><td>[Type]</td><td style="text-align: right">[N]</td><td style="text-align: right">[acres]</td><td>{chip("Notice posted","#DCE7F2","#1F4466")}</td><td>Sale notice</td><td></td></tr></tbody></table></div>
<p id="st-more" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>
</section>
'''
noms=f'''<h1 style="margin: 0 0 6px; font-family: 'Space Grotesk', sans-serif; font-size: 36px">Nominated Lands</h1>
<p style="margin: 0 0 20px; font-size: 16px; color: {MUT}">Lands nominated for oil, gas and geothermal leasing by expressions of interest, and where each stands. Pick a state to map and list its open nominations. <span id="n-asof"></span></p>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); max-width: 640px; gap: 16px; margin-bottom: 24px">
{kpi("Open nominations","[N]","Lands nominated and not yet sold or closed","noms")}
{kpi("Nominated acres open","[acres]","Across all states","nacres")}
</div>
<div style="display: flex; flex-wrap: wrap; gap: 24px; margin-bottom: 24px">
<div style="flex: 1 1 420px; min-width: 0">{card(tilemap("Open Nominated Acres by State","Shading illustrative in this prototype"))}</div>
<div style="flex: 999 1 520px; min-width: 0">{card(h2("From Nomination to Sale",'<span id="fn-sub">Acres nominated in the last two years, by where they stand now.</span>')+f'<div style="display: flex; flex-direction: column; gap: 10px">{funnel}</div><p id="fn-note" style="margin: 14px 0 0; font-size: 13px; color: {MUT}"></p>')}</div></div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">
{h2("Open Nominations",'<span id="nt-sub">Pick a state to list its nominated lands.</span>')}
<form id="nf" onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px">
{sel("n-state","State","Choose a state")}
<label style="{lab}; flex: 1 1 260px">Search legal description, county, field office or parcel<input id="n-q" type="search" style="{ctl}"/></label>
{sel("n-status","Status","Any status")}
<button id="n-dl" type="button" disabled style="height: 44px; padding: 0 16px; border: none; border-radius: 8px; background: {INK}; color: #FFFFFF; font: inherit; font-size: 14px; font-weight: 600">Download CSV</button>
</form>
<div id="nmap-wrap" style="display: none; margin-bottom: 16px">
<div id="nmap" style="height: 520px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="Map of nominated lands"></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; margin-top: 8px; font-size: 12px; color: {MUT}">
<span><span style="display: inline-block; width: 14px; height: 14px; background: #1F4466; opacity: .7; vertical-align: -3px"></span> On a scheduled sale</span>
<span><span style="display: inline-block; width: 14px; height: 14px; background: {RED}; opacity: .7; vertical-align: -3px"></span> Pending</span>
<span><span style="display: inline-block; width: 14px; height: 14px; background: #C2701A; opacity: .7; vertical-align: -3px"></span> Submitted or filed</span>
<span><span style="display: inline-block; width: 14px; height: 14px; border: 2px dashed {INK}; box-sizing: border-box; vertical-align: -3px"></span> Approximate: whole section shown</span>
<span id="nmap-note"></span></div></div>
<div style="overflow-x: auto"><table class="t" style="min-width: 1000px"><thead><tr><th scope="col" style="width: 26%">Legal land description</th><th scope="col" style="width: 11%">County</th><th scope="col" style="width: 13%">Field office</th><th scope="col" style="width: 8%; text-align: right">Acres</th><th scope="col" style="width: 9%">Filed</th><th scope="col" style="width: 15%">Status</th><th scope="col" style="width: 18%">Parcel and sale</th></tr></thead><tbody id="nt"><tr><td colspan="7" style="color: {MUT}">Choose a state above to load its nominated lands.</td></tr></tbody></table></div>
<p id="nt-more" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>
<p style="margin: 8px 0 0; font-size: 13px; color: {MUT}">Open means Pending, Submitted or Filed in BLM&#39;s system, or on a sale not yet held. Shapes are drawn from BLM&#39;s survey grid (PLSS CadNSDI) by section, quarter-quarter and lot; click a row to find it on the map. Nominator names are left out. Source: <a href="https://nflss.blm.gov/s/applications">BLM National Fluids Lease Sale System</a>.</p>
</section>'''

# ---------- Review. Filled by sales.js from sale_data/results.json.
def cols(cs):
    return ''.join(f'<th scope="col"{" style=" + chr(34) + "text-align: right" + chr(34) if c[0]==">" else ""}>{c.lstrip(">")}</th>' for c in cs)
MONEY=['>Acres','>High bid per acre','>Advanced rental','>Total bonus','>Admin fee','>Total','>Total per acre']
def sumtable(tid,cs,width,scroll=''):
    # scroll: a name for the table, which then scrolls inside its own box with its heading and total row in view
    box=f'class="scrolls" tabindex="0" role="region" aria-label="{scroll}"' if scroll else 'style="overflow-x: auto"'
    return f'<div {box}><table class="t" style="min-width: {width}px"><thead><tr>{cols(cs)}</tr></thead><tbody id="{tid}"></tbody></table></div>'
review=f'''<h1 style="margin: 0 0 6px; font-family: 'Space Grotesk', sans-serif; font-size: 36px">Lease Sale Review</h1>
<p style="margin: 0 0 20px; font-size: 16px; color: {MUT}">How many parcels sold, for how much, and to whom, for every competitive sale in the last three years. <span id="r-asof"></span></p>
<form onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 20px">
{sel("r-state","State","All states")}{sel("r-year","Year","All years")}{sel("r-type","Sale type","All types")}{sel("r-sale","Lease sale","All lease sales")}
</form>
<div id="nmap-wrap" style="display: none; margin-bottom: 24px">
<div id="nmap" style="height: 520px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="Map of the parcels in the chosen lease sale"></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; margin-top: 8px; font-size: 12px; color: {MUT}"><span id="nmap-legend" style="display: contents"></span><span id="nmap-note"></span></div></div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px">
{kpi("Leases sold","[N] of [N]","Sales held in the selected period","sold")}
{kpi("Total receipts","[$]","Bonus bids, first-year rental and fees","rcpt")}
{kpi("Total per acre","[$]","Total receipts divided by acres","tpa")}
{kpi("Median bid per acre","[$]","Parcels with a published bid","bpa")}
{kpi("Top 5 buyers&#39; share","[x]%","Of acres sold with a buyer named","top5")}
</div>
<section id="ls-wrap" style="display: none; background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">
{h2("Lease Sale Summary",'<span id="ls-sub"></span>')}
<h3 style="margin: 0 0 8px; font-size: 16px">By Lessee</h3>
{sumtable("lb",["Lessee name",">Leases sold"]+MONEY,1080)}
<h3 style="margin: 24px 0 8px; font-size: 16px">By Lease</h3>
{sumtable("ls",["Lease","Parcel","Lessee name"]+MONEY,1180,"Every lease in the sale")}
<p id="ls-note" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>
</section>
<div style="display: flex; flex-wrap: wrap; gap: 24px; margin-bottom: 24px">
<div style="flex: 1 1 100%; min-width: 0">{card(h2("Sales Held",'<span id="rs-sub">Newest first. Map shows a sale&#39;s leases and its summary.</span>')+sumtable("rs",["Sale date",'<span class="sr">Map</span>',"State","Type",">Leases sold"]+MONEY+["Top buyer"],1180)+f'<p id="rs-more" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>')}</div>
<div style="flex: 1 1 400px; min-width: 0">{card(h2("Receipts by Sale",'<span id="rb-sub">The 12 largest in the selected period, US dollars.</span>')+f'<div id="rb" style="display: flex; flex-direction: column; gap: 10px"></div>')}</div></div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">
{h2("Top Buyers","Ranked by acres won in the selected period.")}
<div style="overflow-x: auto"><table class="t" style="min-width: 680px"><thead><tr><th scope="col" style="width: 6%">Rank</th><th scope="col" style="width: 34%">Buyer</th><th scope="col" style="width: 12%; text-align: right">Leases</th><th scope="col" style="width: 14%; text-align: right">Acres</th><th scope="col" style="width: 18%; text-align: right">Total paid</th><th scope="col" style="width: 16%; text-align: right">Avg bid $/acre</th></tr></thead><tbody id="rt"><tr><th scope="row">1</th><td>[Company name]</td><td style="text-align: right">[parcels]</td><td style="text-align: right">[acres]</td><td style="text-align: right">[$ total]</td><td style="text-align: right">[$/acre]</td></tr></tbody></table></div>
<p id="rt-note" style="margin: 12px 0 0; font-size: 13px; color: {MUT}"></p>
</section>
<p style="margin: 16px 0 0; font-size: 13px; color: {MUT}">Sources: sale results files in <a href="https://nflss.blm.gov/s/sales">BLM&#39;s National Fluids Lease Sale System</a> (per parcel, with buyer and bid). Total is the high bid (total bonus), the first year&#39;s advanced rental and the administrative fee; total per acre is that total divided by the acres leased. Sales with no results file there, mostly 2024 and 2025, show the leases BLM MLRS records as issued from that sale, with acres but no bids or buyers.</p>'''


OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public_lands','leasing')
os.makedirs(OUT,exist_ok=True)
FN={'Main':'index.html','Leases':'leases.html','History':'history.html','Sales':'sales.html','Noms':'nominations.html','Review':'review.html'}
# Browsers keep the site's scripts for 30 days, so each script's address carries a hash of its contents: a changed script is
# a new address, and visitors get it right away. Run this file again after changing any script in public_lands/leasing.
def fresh(html):
    def tag(m):
        with open(f'{OUT}/{m[1]}','rb') as f: return f'<script src="{m[1]}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"'
    return re.sub(r'<script src="([\w-]+\.js)"',tag,html)
for n,t,b in [('Main','Home',home),('Leases','Leases',leases),('History','Historical Leases',history),('Sales','Upcoming Sales',sales),('Noms','Nominations',noms),('Review','Lease Sale Review',review)]:
    open(f'{OUT}/{FN[n]}','w').write(fresh(page(n,t,b,0)))
print(os.listdir(OUT))
# the Colorado pages use the same look and scripts
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'colorado_pages.py')) as f: exec(compile(f.read(),'colorado_pages.py','exec'))
