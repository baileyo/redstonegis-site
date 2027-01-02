# The Colorado wildlife review, public_lands/leasing/colorado/. Run by leasing_pages.py, whose names it uses, so both sets of pages always carry
# the current scripts' addresses. The pages hold no results: colorado/co.js fills them from review_data/, which exists only on the server, behind the login.
CO=[('Main','Home','./'),('Species','Species Review','species.html'),('Leases','Leases','leases.html'),('History','Historical Leases','history.html'),('Sales','Upcoming Sales','sales.html'),('Noms','Nominations','nominations.html'),('Review','Sale Review','review.html')]
SG="font-family: 'Space Grotesk', sans-serif"
def conav(cur):
    items=''.join(f'<a data-page="{k}" href="{u}"{" aria-current=page" if k==cur else ""} style="padding: 12px 12px; border-radius: 8px; text-decoration: none; font-size: 15px; font-weight: {600 if k==cur else 500}; color: {"#FFFFFF" if k==cur else INK}; background: {RED if k==cur else "transparent"}">{t}</a>' for k,t,u in CO)
    return f'''<header style="background: {CARD}; border-bottom: 1px solid {LINE}">
<div style="max-width: 1280px; margin: 0 auto; padding: 14px 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px">
<a href="./" style="display: flex; align-items: center; gap: 10px; text-decoration: none; color: {INK}">
<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><rect x="1" y="1" width="32" height="32" rx="7" fill="{RED}"/><path d="M7 24 L13 12 L18 20 L21 15 L27 24 Z" fill="#FFFFFF"/></svg>
<span style="{SG}; font-weight: 700; font-size: 19px">Colorado Lease and Wildlife Review</span></a>
<nav aria-label="Main" style="display: flex; flex-wrap: wrap; gap: 4px; flex: 1 1 auto">{items}</nav>
<a href="../" style="font-size: 14px">All states</a></div></header>'''
COFOOT=f'''<footer style="border-top: 1px solid {LINE}; margin-top: 48px"><div style="max-width: 1280px; margin: 0 auto; padding: 24px 32px; font-size: 13px; line-height: 1.6; color: {MUT}">
Leases: BLM Mineral &amp; Land Records System. Sales and nominations: BLM National Fluids Lease Sale System. Habitat: Colorado Parks and Wildlife, <a href="https://services5.arcgis.com/ttNGmDvKQA7oeDQ3/arcgis/rest/services/CPWSpeciesData/FeatureServer">Species Activity Mapping</a>. A review tool by Redstone GIS, not a finding by either agency.</div></footer>'''
def copage(k,title,body):
    scripts=('mapfull','basemap','projection','casemap') if 'id="cm"' in body else ()
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="data:,">
<title>{title} | Colorado Lease and Wildlife Review | Redstone GIS</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
a{{color:{RED}}}a:hover{{color:#7A1A1F}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
.t{{border-collapse:separate;border-spacing:0;width:100%;font-size:14px}}
.t th,.t td{{border-bottom:1px solid {LINE};padding:11px 12px;text-align:left;vertical-align:top}}
.t thead th{{background:#EFEDE6;font-weight:600;font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:{MUT}}}
.t .n{{text-align:right;font-variant-numeric:tabular-nums}}
.t tr.all>*{{background:#F7F6F2}}
.sub{{font-size:12px;font-weight:400;color:{MUT};margin-top:2px}}
.scrolls{{overflow:auto;max-height:620px;border:1px solid {LINE};border-radius:8px}}
.scrolls thead th{{position:sticky;top:0;z-index:1}}
.bt{{height:8px;background:#EFEDE6;border-radius:4px;margin:4px 0 6px}}
.bt div{{height:8px;border-radius:4px}}
.lv{{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}}
.tb{{display:grid;grid-template-columns:minmax(110px,220px) 1fr 60px;gap:12px;align-items:center;font-size:14px}}
.tb .n{{text-align:right;font-variant-numeric:tabular-nums}}
{POPUP}
form label{{min-width:0;max-width:100%}}
@media (max-width:640px){{.tb{{grid-template-columns:110px 1fr 48px}} main{{padding:20px 16px !important}} h1{{font-size:30px !important}} section{{padding:16px !important}}}}
</style>
</head>
<body data-page="{k}">
<div style="min-height: 100vh; background: {GROUND}; color: {INK}; font-family: Inter, system-ui, sans-serif">
<div id="banner" style="background: #FBE7CF; color: #5C3208; font-size: 14px; text-align: center; padding: 10px 16px">Loading the Colorado review.</div>
{conav(k)}
<main style="max-width: 1280px; margin: 0 auto; padding: 32px">
{body}
</main>
{COFOOT}
</div>
{"".join(f'<script src="../{s}.js" defer></script>' + chr(10) for s in scripts)}<script src="co.js" defer></script>
</body>
</html>
'''
def head(t,sub): return f'<h1 style="margin: 0 0 6px; {SG}; font-size: 36px">{t}</h1>\n<p style="margin: 0 0 20px; font-size: 16px; line-height: 1.5; color: {MUT}; max-width: 900px">{sub}</p>'
def grid(*k): return '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px">'+''.join(k)+'</div>'
def pick(i,label,options,first=None):
    o=(f'<option value="">{first}</option>' if first else '')+''.join(f'<option value="{v}">{t}</option>' for v,t in options)
    return f'<label style="{lab}">{label}<select id="{i}" style="{ctl}; max-width: 100%">{o}</select></label>'
def button(i,t): return f'<button id="{i}" type="button" style="height: 44px; padding: 0 16px; border: none; border-radius: 8px; background: {INK}; color: #FFFFFF; font: inherit; font-size: 14px; font-weight: 600; cursor: pointer">{t}</button>'
def form(*x): return '<form onsubmit="return false" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px">'+''.join(x)+'</form>'
def comap(label,extra=''): return f'''<div id="cm-wrap">{extra}<div id="cm" style="height: 600px; border-radius: 10px; overflow: hidden; border: 1px solid {LINE}; background: #F2F0EA" role="region" aria-label="{label}"></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 8px; font-size: 13px; color: {MUT}"><span id="cm-legend" style="display: contents"></span><span id="cm-note">Zoom in and click a shape for its record and the species on it.</span></div></div>'''
SPT='<thead><tr><th scope="col" style="width: 26%">Species</th><th scope="col" class="n">Historical</th><th scope="col" class="n">Current</th><th scope="col" class="n">Future</th><th scope="col" class="n">Change ahead</th></tr></thead><tbody id="spt"><tr><td colspan="5">Loading.</td></tr></tbody>'
HOW=f'''<ul style="margin: 0; padding-left: 18px; font-size: 14px; line-height: 1.7">
<li><strong>Historical</strong> is ground that has been under a federal oil, gas or geothermal lease that is now closed. Some of it is under a newer lease today.</li>
<li><strong>Current</strong> is ground under a lease that exists or is pending now.</li>
<li><strong>Future</strong> is current leases plus every proposed parcel and open nomination, as if all were leased and no current lease ended. It is an upper limit, not a forecast.</li>
<li><strong>Proposed</strong> is parcels on a scheduled sale, and parcels sold whose lease is not in BLM&#39;s records yet. <strong>Nominated</strong> is open nominations not on a sale.</li>
<li><strong>Key habitat</strong> is where animals breed, gather or winter: production and nesting areas, roosts, severe winter range, concentration areas, migration corridors, and what CPW calls priority or core habitat. Species with no such layer are measured on their range. This grouping is ours, not a CPW ranking.</li>
<li><strong>Left out</strong> of the totals: historic range, nests CPW lists as destroyed, areas it rates as unlikely habitat, and ferret release sites on private land, which CPW shows only as a whole county. Most fish and some amphibians are mapped by whole watershed, so their figures are coarse.</li>
<li><strong>Levels</strong> are the share of that habitat under lease: Minimal under 1%, Low 1 to 5%, Moderate 5 to 15%, High 15 to 30%, Very high 30% or more. The cut-offs are ours.</li></ul>
<p style="margin: 14px 0 0; font-size: 14px; line-height: 1.6; color: {MUT}">This measures how much habitat is open to development under a lease. It does not measure wells, roads or effects on animals: many leases are never drilled, and lease terms can limit work in sensitive seasons. State and private mineral leases are not included. Ground under several leases counts once.</p>'''
comain=head('Colorado Leases and Wildlife Habitat',"How much of each species&#39; habitat in Colorado has been, is, or may be under a federal oil, gas or geothermal lease.")+grid(*[kpi(t,'','',k) for t,k in [('Historical lease acres','historical'),('Current lease acres','current'),('Proposed acres','proposed'),('Nominated acres','nominated')]])+f'''
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">{h2("Most Leased Habitat Today",'The 10 species with the largest share of key habitat, where they breed, gather or winter, under a current lease.')}
<div style="overflow-x: auto"><table class="t" style="min-width: 760px">{SPT}</table></div><p style="margin: 14px 0 0"><a href="species.html" style="font-weight: 600">See every species</a></p></section>
<div style="display: flex; flex-wrap: wrap; gap: 24px"><div style="flex: 1 1 480px; min-width: 0">{card(h2("Ground Leased by Decade","Colorado acres under federal oil, gas and geothermal leases issued in each decade.")+'<svg id="sd" role="img" style="width: 100%"></svg><p id="undated" class="sub" style="margin: 12px 0 0"></p>')}</div>
<div style="flex: 1 1 480px; min-width: 0">{card(h2("How This Is Measured")+HOW)}</div></div>'''
st=''.join(f'<label style="display: inline-flex; align-items: center; gap: 6px; min-height: 36px"><input type="checkbox" id="st-{k}"{"" if k=="historical" else " checked"}/><span style="width: 14px; height: 14px; background: {c}; opacity: .8"></span>{t}</label>' for k,t,c in [('historical','Historical','#2A82C9'),('current','Current','#A3242A'),('proposed','Proposed','#C2701A'),('nominated','Nominated','#7A3FA8')])
cospecies=head('Species Review','Each species Colorado Parks and Wildlife maps, and how much of its habitat federal leases have covered, cover now, and could cover.')+f'''
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">{h2("All Species","Share of habitat under lease. Select a species to review it below.")}
{form(f'<label style="{lab}; flex: 1 1 200px">Find a species<input id="sq" type="search" style="{ctl}"/></label>',pick('sort','Sort by',[('current','Current share'),('historical','Historical share'),('future','Future share'),('added','Change ahead'),('acres','Current acres'),('name','Name')]),pick('grp','Group',[],'All groups'),pick('use','Measured on',[('key','Key habitat'),('range','Range only')],'Either'),button('dl','Download CSV'))}
<div class="scrolls" tabindex="0" role="region" aria-label="All species"><table class="t" style="min-width: 760px">{SPT}</table></div><p id="spt-more" class="sub" style="margin: 10px 0 0"></p></section>
<section id="detail" style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">
{form(pick('sp','Species',[]),pick('act','Habitat on the map',[]))}
<h2 id="d-name" style="margin: 0; {SG}; font-size: 26px"></h2><p id="d-text" style="margin: 8px 0 16px; font-size: 16px; line-height: 1.6; max-width: 900px"></p>
{comap('Map of the species habitat and leases',f'<div role="group" aria-label="Leases on the map" style="display: flex; flex-wrap: wrap; gap: 4px 18px; font-size: 14px; margin-bottom: 8px">{st}</div>')}
<h3 style="margin: 28px 0 4px; font-size: 17px">Acres by Habitat</h3><p class="sub" style="margin: 0 0 10px">The smaller figure is the share of that habitat.</p>
<div style="overflow-x: auto"><table class="t" style="min-width: 900px"><thead><tr><th scope="col">Habitat</th><th scope="col" class="n">Habitat acres</th><th scope="col" class="n">Historical</th><th scope="col" class="n">Current</th><th scope="col" class="n">Proposed</th><th scope="col" class="n">Nominated</th><th scope="col" class="n">Future</th><th scope="col" class="n">Added, never leased before</th></tr></thead><tbody id="dt"></tbody></table></div>
<h3 style="margin: 28px 0 4px; font-size: 17px">Leasing by Decade</h3><p id="dd-sub" class="sub" style="margin: 0 0 10px"></p><svg id="dd" role="img" style="width: 100%"></svg><p id="undated" class="sub" style="margin: 12px 0 0"></p></section>
{card(h2("How This Is Measured")+HOW+'<p id="skipped" class="sub" style="margin: 12px 0 0"></p>')}'''
def colist(title,sub,unit,label,extra='',mid='',order='Largest first'):
    f=form(pick('sp','Species',[],'All species'),pick('hab','Habitat',[('','All mapped habitat'),('key','Key habitat only')]),extra,f'<label style="{lab}; flex: 1 1 200px">Search<input id="q2" type="search" style="{ctl}"/></label>',pick('order','Order',[('',order),('species','Most species first')]),button('dl','Download CSV'))
    return head(title,sub)+f'''
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px; margin-bottom: 24px">{f}
<p id="hab-note" style="margin: 0 0 14px; font-size: 15px; font-weight: 600"></p>{comap(label)}</section>
{grid(kpi(unit,'','','found'),kpi('In key habitat','','','withkey'),kpi('Species','','','species'))}{mid}
<div style="margin-bottom: 24px">{card(h2("Key Habitat Touched Most Often",f"Number of the {unit.lower()} above in each species&#39; key habitat. One can be in several.")+'<div id="top" style="display: flex; flex-direction: column; gap: 8px"></div>')}</div>
<section style="background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 24px">{h2(unit)}
<div class="scrolls" tabindex="0" role="region" aria-label="{unit}"><table class="t" style="min-width: 1000px"><thead><tr id="lh"></tr></thead><tbody id="lt"><tr><td>Loading.</td></tr></tbody></table></div><p id="lt-more" class="sub" style="margin: 10px 0 0"></p>
<p class="sub" style="margin: 6px 0 0">A record is in a habitat when at least 1 acre or 1% of it is.</p></section>'''
decade=card(h2("Ground Leased by Decade","Colorado acres under leases issued in each decade.")+'<svg id="sd" role="img" style="width: 100%"></svg><p id="undated" class="sub" style="margin: 12px 0 0"></p>')
sched=card(h2("Scheduled Lease Sales")+'<div style="overflow-x: auto"><table class="t" style="min-width: 720px"><thead><tr><th scope="col">Sale date</th><th scope="col">Type</th><th scope="col" class="n">Parcels</th><th scope="col" class="n">Acres</th><th scope="col">Stage</th><th scope="col">Protests closed</th></tr></thead><tbody id="sch"></tbody></table></div>')
BODY={'Main':comain,'Species':cospecies,
 'Leases':colist('Leases','Current federal oil, gas and geothermal leases in Colorado, and the species habitat under each.','Leases','Map of current leases and habitat'),
 'History':colist('Historical Leases','Closed federal oil, gas and geothermal leases in Colorado, and the species habitat under each. Habitat is as CPW maps it today, not as it was when the lease was in force.','Closed leases','Map of closed leases and habitat',pick('dec','Issued in',[],'Any year'),f'<div style="margin-bottom: 24px">{decade}</div>','Newest first'),
 'Sales':colist('Upcoming Lease Sales','Colorado parcels on a scheduled federal lease sale, and parcels sold whose lease is not in BLM&#39;s records yet, with the species habitat on each.','Proposed parcels','Map of proposed parcels and habitat','',f'<div style="margin-bottom: 24px">{sched}</div>'),
 'Noms':colist('Nominated Lands','Colorado lands nominated for leasing and not yet on a sale, with the species habitat on each.','Nominations','Map of nominated lands and habitat'),
 'Review':colist('Lease Sale Review','Colorado parcels in federal lease sales held in the last three years, what they sold for, and the species habitat on each.','Parcels','Map of parcels in held sales and habitat',pick('sale','Lease sale',[],'All held sales'),'','Highest total first')}
COOUT=f'{OUT}/colorado'
os.makedirs(COOUT,exist_ok=True)
def cofresh(html):
    def tag(m):
        with open(f'{COOUT}/{m[1]}','rb') as f: return f'<script src="{m[1]}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"'
    return re.sub(r'<script src="((?:\.\./)?[\w-]+\.js)"',tag,html)
for k,t,u in CO:
    with open(f'{COOUT}/{"index.html" if k=="Main" else u}','w') as f: f.write(cofresh(copage(k,t,BODY[k])))
