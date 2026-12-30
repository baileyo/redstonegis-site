import json, time, html
S = json.load(open('/home/claude/fc/sum/summary.json'))
ST = {'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California','CO':'Colorado','CT':'Connecticut','DE':'Delaware','FL':'Florida','GA':'Georgia','HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa','KS':'Kansas','KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland','MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi','MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire','NJ':'New Jersey','NM':'New Mexico','NY':'New York','NC':'North Carolina','ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','RI':'Rhode Island','SC':'South Carolina','SD':'South Dakota','TN':'Tennessee','TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington','WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming','DC':'District of Columbia','PR':'Puerto Rico','GU':'Guam','VI':'U.S. Virgin Islands','MP':'Northern Mariana Islands','AS':'American Samoa'}
e = html.escape
n = lambda v: f'{round(v):,}'
def money(v):
    return f'${v/1e9:.2f}B' if v >= 1e9 else f'${v/1e6:.1f}M' if v >= 1e7 else f'${v/1e6:.2f}M' if v >= 1e6 else f'${v/1e3:.0f}K' if v >= 1e3 else f'${v:.0f}'
def ac(v):
    return f'{v/1e6:.2f} million' if v >= 1e6 else n(v)
pct = lambda a, b: f'{100*a/b:.0f}%' if b else '0%'
pct1 = lambda a, b: ('0%' if not a else '<0.1%' if 100*a/b < .05 else f'{100*a/b:.1f}%') if b else '0%'
day = lambda t: time.strftime('%B %-d', time.gmtime(t / 1000))
asof = time.strftime('%B %-d, %Y', time.gmtime((S['asof'] - 7 * 3600e3) / 1000))
T = S['total']; C = S['cause']
def title(s):
    s = (s or '').strip()
    return ' '.join(w if (any(ch.isdigit() for ch in w) or len(w) <= 2 and w.isupper() and w not in ('OF',)) else w.capitalize() for w in s.split()) if s.isupper() else s
fname = lambda f: f"{e(title(f['name']))} <span class='st'>{f['st']}</span>"
link = lambda f: f"<a href='../#{e(f['id'])}'>{e(title(f['name']))}</a> <span class='st'>{f['st']}</span>"

def bars(rows, color, fmt, maxv=None, cls=''):
    """rows: (label html, value, note). A labeled horizontal bar list; the value is always printed."""
    m = maxv or max(r[1] for r in rows) or 1
    out = [f"<div class='bars {cls}'>"]
    for lab, v, note in rows:
        w = max(0.4, 100 * v / m) if v else 0
        out.append(f"<div class='brow'><div class='bl'>{lab}</div><div class='bt'><i style='width:{w:.2f}%;background:{color}'></i></div><div class='bv'>{fmt(v)}{f'<small>{note}</small>' if note else ''}</div></div>")
    out.append('</div>'); return ''.join(out)

def stack(parts, total, fmt, unit=''):
    """parts: (label, value, color). One 100% bar with a legend that carries every value."""
    seg = ''.join(f"<i style='width:{100*v/total:.3f}%;background:{c}' title='{e(l)}: {fmt(v)} ({pct1(v,total)})'></i>" for l, v, c in parts if v > 0)
    leg = ''.join(f"<li><b style='background:{c}'></b><span>{e(l)}</span><em>{fmt(v)}{unit}</em><strong>{pct1(v,total) if 100*v/total<9.95 else pct(v,total)}</strong></li>" for l, v, c in parts)
    return f"<div class='stack'>{seg}</div><ul class='leg'>{leg}</ul>"

RED, BLUE, GRAY, GREEN = '#A61C00', '#2C5FB3', '#9A8F88', '#1B6B3A'
cz = [('Human', C['Human'], RED), ('Natural', C['Natural'], BLUE), ('Undetermined', C['Undetermined'], GRAY), ('Not recorded', C['Unknown'], '#CFC6C0')]
cause_html = ''.join(f"<div class='cz'><h4>{h}</h4>{stack([(l, d[k], c) for l, d, c in cz], T[k], f)}</div>" for h, k, f in (('Fires', 'n', n), ('Acres burned', 'ac', n), ('Firefighting cost', 'cost', money)))

OW = S['own']['classes']; grp = {}
for c in OW: grp[c['group']] = grp.get(c['group'], 0) + c['ac']
otot = sum(grp.values())
GC = {'Federal': '#2F854E', 'State': '#2C5FB3', 'Tribal and Alaska Native': '#C2571A', 'Local government': '#7A5FC0', 'Private or unclassified': '#9A6B1F'}
order = ['Federal', 'State', 'Tribal and Alaska Native', 'Local government', 'Private or unclassified']
own_html = stack([(g, grp[g], GC[g]) for g in order], otot, n, ' ac')
public = grp['Federal'] + grp['State'] + grp['Local government']
fed = sorted([c for c in OW if c['group'] == 'Federal'], key=lambda c: -c['ac'])
fed_html = bars([(e(c['label']), c['ac'], pct1(c['ac'], otot) + ' of all acres') for c in fed], GC['Federal'], lambda v: n(v) + ' ac', cls='wrapl')

size_html = "<div class='tw'><table class='t'><thead><tr><th>Fire size</th><th class='r'>Fires</th><th class='r'>Acres</th><th class='r'>Share</th><th class='r'>Cost</th></tr></thead><tbody>" + ''.join(
    f"<tr><td>{x['label']}</td><td class='r'>{n(x['n'])}</td><td class='r'>{n(x['ac'])}</td><td class='r'>{pct1(x['ac'], T['ac'])}</td><td class='r'>{money(x['cost'])}</td></tr>" for x in S['size']) + '</tbody></table></div>'
MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
def cols(vals, color, fmt, lab):
    m = max(vals) or 1
    return "<div class='cols' role='img' aria-label='" + e(lab) + "'>" + ''.join(
        f"<div class='col' title='{MN[i]}: {fmt(v)}'><span>{fmt(v) if v >= m * .04 else ''}</span><i style='height:{max(1, 112 * v / m):.1f}px;background:{color}'></i><b>{MN[i]}</b></div>" for i, v in enumerate(vals)) + '</div>'
short = lambda v: f'{v/1e6:.1f}M' if v >= 1e6 else f'{v/1e3:.0f}K' if v >= 1e3 else f'{v:.0f}'
smoney = lambda v: f'${v/1e9:.1f}B' if v >= 1e9 else f'${v/1e6:.0f}M' if v >= 1e6 else f'${v/1e3:.0f}K'
mon_html = (f"<div class='mm'><h4>Fires discovered</h4>{cols([m['n'] for m in S['months']], '#6B1200', lambda v: f'{v/1e3:.1f}K' if v >= 1000 else n(v), 'Fires discovered by month')}</div>"
            f"<div class='mm'><h4>Acres burned, by month of discovery</h4>{cols([m['ac'] for m in S['months']], RED, short, 'Acres by month of discovery')}</div>"
            f"<div class='mm'><h4>Firefighting cost, by month of discovery</h4>{cols([m['cost'] for m in S['months']], GREEN, smoney, 'Cost by month of discovery')}</div>")

def ftable(fs, colsdef):
    h = ''.join(f"<th class='{c}'>{t}</th>" for t, c, _ in colsdef)
    b = ''.join('<tr>' + ''.join(f"<td class='{c}'>{fn(f)}</td>" for _, c, fn in colsdef) + '</tr>' for f in fs)
    return f"<div class='tw'><table class='t'><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>"
cshort = lambda f: {'Human': 'Human', 'Natural': 'Natural', 'Undetermined': 'Undetermined'}.get(f['c1'], 'Not recorded')
top_ac = ftable(S['top_acres'][:10], [('Fire', '', link), ('Acres', 'r', lambda f: n(f['ac'])), ('Cost', 'r', lambda f: money(f['cost']) if f['cost'] else 'Not reported'), ('Cause', '', cshort)])
top_cost = ftable(S['top_cost'][:10], [('Fire', '', link), ('Cost', 'r', lambda f: money(f['cost'])), ('Acres', 'r', lambda f: n(f['ac'])), ('Cost per acre', 'r', lambda f: '$' + n(f['cost'] / f['ac']) if f['ac'] else ''), ('Cause', '', cshort)])
top_pers = bars([(link(f), f['pers'], '') for f in S['top_pers']], '#6B1200', n)
top_struct = bars([(link(f), f['sd'], '') for f in S['top_struct']], '#2A1410', n)
sts = sorted(S['states'].items(), key=lambda x: (-x[1]['cost'], -x[1]['ac']))
st_cost = bars([(e(ST.get(k, k)), v['cost'], pct(v['cost'], T['cost'])) for k, v in sts[:10]], GREEN, money)
def strow(k, v):
    known = v['human'] + v['natural']
    return (f"<tr><td>{e(ST.get(k, k))}</td><td class='r'>{n(v['n'])}</td><td class='r'>{n(v['ac'])}</td><td class='r'>{money(v['cost']) if v['cost'] else '–'}</td>"
            f"<td class='r'>{pct(v['human'], v['n'])}</td><td class='r'>{pct(v['natural'], v['n'])}</td><td class='r'>{n(v['sd']) if v['sd'] else '–'}</td><td class='r'>{v['dth'] or '–'}</td><td class='r'>{v['inj'] or '–'}</td></tr>")
st_html = ("<div class='tw'><table class='t'><thead><tr><th>State</th><th class='r'>Fires</th><th class='r'>Acres</th><th class='r'>Cost</th><th class='r'>Human-caused</th><th class='r'>Natural</th><th class='r'>Structures destroyed</th><th class='r'>Deaths</th><th class='r'>Injuries</th></tr></thead><tbody>"
           + ''.join(strow(k, v) for k, v in sts if v['n']) + '</tbody></table></div>')
deaths = ''.join(f"<li><span>{link(f)}</span> <b>{f['dth']}</b></li>" for f in S['deaths'])
inj = ''.join(f"<li><span>{link(f)}</span> <b>{f['inj']}</b></li>" for f in S['injuries'])
P = S['pers']; wk = P['weekly']; W, H = 520, 190; mx = max(wk)
xs = lambda i: 8 + i * (W - 16) / (len(wk) - 1); ys = lambda v: 18 + (H - 44) * (1 - v / mx)
path = 'M' + 'L'.join(f'{xs(i):.1f},{ys(v):.1f}' for i, v in enumerate(wk))
pk = wk.index(mx)
ticks = ''.join(f"<text x='{xs((time.mktime((2026, m + 1, 1, 0, 0, 0, 0, 0, 0)) - time.mktime((2026, 1, 1, 0, 0, 0, 0, 0, 0))) / 604800):.1f}' y='{H - 6}'>{MN[m]}</text>" for m in range(12))
hov = ''.join(f"<rect x='{xs(i) - (W - 16) / (len(wk) - 1) / 2:.1f}' y='0' width='{(W - 16) / (len(wk) - 1):.1f}' height='{H - 24}' fill='transparent'><title>Week of {time.strftime('%b %-d', time.gmtime(1767225600 + i * 604800))}: up to {n(v)} people</title></rect>" for i, v in enumerate(wk))
pers_svg = (f"<svg class='area' viewBox='0 0 {W} {H}' role='img' aria-label='People assigned to fires by week, peaking at {n(mx)} in mid-August'>"
            f"<path d='{path}L{xs(len(wk) - 1):.1f},{H - 26}L{xs(0):.1f},{H - 26}Z' fill='#6B1200' opacity='.16'/><path d='{path}' fill='none' stroke='#6B1200' stroke-width='2' stroke-linejoin='round'/>"
            f"<line x1='8' x2='{W - 8}' y1='{H - 26}' y2='{H - 26}' stroke='#D9CBC6'/><circle cx='{xs(pk):.1f}' cy='{ys(mx):.1f}' r='4.5' fill='#6B1200' stroke='#fff' stroke-width='2'/>"
            f"<text class='pk' x='{xs(pk) - 10:.1f}' y='{ys(mx) + 4:.1f}' text-anchor='end'>{n(P['peak'])} on {day(P['peak_day'])}</text>{ticks}{hov}</svg>")
big15 = S['size'][0]

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>2026 Wildfire Year in Review</title>
<meta name="description" content="The 2026 U.S. wildfire season in numbers: fires, acres, cause, firefighting cost, structures, land ownership, firefighters, deaths and injuries.">
<meta name="theme-color" content="#A61C00">
<!--ANALYTICS-->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Public+Sans:wght@400;500;600&display=swap">
<style>
:root{{--redstone:#A61C00;--oxide:#6B1200;--basalt:#2A1410;--shell:#FBF1EE;--blush:#E6B8AF;--white:#fff;--ink:#2A1410;--ink2:#5A4640;--ink3:#8A7770;--rule:#E4D5D0;--cost:#1B6B3A;
  --display:"Oswald","Arial Narrow",Impact,sans-serif;--body:"Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--r:14px;color-scheme:light}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--shell);color:var(--ink);font:16px/1.55 var(--body);-webkit-text-size-adjust:100%}}
a{{color:var(--redstone);text-decoration-thickness:1px;text-underline-offset:2px}}
.wrap{{max-width:1080px;margin:0 auto;padding-left:max(18px,env(safe-area-inset-left,0px));padding-right:max(18px,env(safe-area-inset-right,0px))}}
header.top{{background:var(--white);border-bottom:4px solid var(--redstone)}}
header.top .wrap{{display:flex;align-items:center;gap:14px;padding-block:10px;flex-wrap:wrap}}
header.top img{{height:30px;display:block}}
header.top nav{{margin-left:auto;display:flex;gap:16px;font:500 14px var(--display);letter-spacing:.06em;text-transform:uppercase}}
header.top nav a{{text-decoration:none}}
.hero{{background:linear-gradient(120deg,#6B1200,#A61C00 55%,#C2401F);color:#fff}}
.hero .wrap{{padding-block:44px 40px}}
.kicker{{font:500 13px var(--display);letter-spacing:.16em;text-transform:uppercase;opacity:.85;margin:0 0 8px}}
h1{{font:700 clamp(34px,6vw,58px)/1.02 var(--display);text-transform:uppercase;letter-spacing:.01em;margin:0 0 14px;text-wrap:balance}}
.hero p.lede{{font-size:clamp(17px,2.2vw,20px);max-width:62ch;margin:0;opacity:.96}}
.hero p.asof{{font-size:13.5px;opacity:.8;margin:14px 0 0}}
.tiles{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:-26px;position:relative}}
.tile{{background:var(--white);border:1px solid var(--rule);border-radius:var(--r);padding:14px 16px 13px;box-shadow:0 6px 18px rgba(42,20,16,.06);min-width:0}}
.tile .k{{font:500 12px var(--display);letter-spacing:.1em;text-transform:uppercase;color:var(--ink3)}}
.tile .v{{font:600 clamp(26px,3.6vw,38px)/1.05 var(--display);margin:3px 0 2px;font-variant-numeric:tabular-nums}}
.tile .x{{font-size:13px;color:var(--ink2);line-height:1.35}}
.tile.cost .v{{color:var(--cost)}} .tile.fire .v{{color:var(--oxide)}}
main section{{padding-block:38px 6px}}
h2{{font:600 clamp(24px,3.4vw,32px)/1.1 var(--display);text-transform:uppercase;letter-spacing:.02em;margin:0 0 6px;color:var(--oxide);text-wrap:balance}}
h2 small{{display:block;font:500 13px var(--display);letter-spacing:.14em;color:var(--ink3);margin-bottom:6px}}
h3{{font:600 18px var(--display);letter-spacing:.03em;text-transform:uppercase;margin:0 0 10px}}
h4{{font:500 13px var(--display);letter-spacing:.09em;text-transform:uppercase;color:var(--ink2);margin:0 0 8px}}
p.say{{max-width:70ch;margin:0 0 18px;color:var(--ink2);font-size:17px}}
p.say b{{color:var(--ink);font-weight:600}}
.card{{background:var(--white);border:1px solid var(--rule);border-radius:var(--r);padding:18px 20px;min-width:0}}
.grid2{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}
.grid3{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.stack{{display:flex;gap:2px;height:26px;border-radius:6px;overflow:hidden;background:var(--white)}}
.stack i{{display:block;min-width:2px}}
.leg{{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:4px;font-size:14.5px}}
.leg li{{display:grid;grid-template-columns:14px minmax(0,1fr) auto 46px;gap:8px;align-items:baseline}}
.leg b{{width:12px;height:12px;border-radius:3px;display:block;align-self:center}}
.leg em{{font-style:normal;color:var(--ink2);font-variant-numeric:tabular-nums}}
.leg strong{{font:600 15px var(--display);text-align:right;font-variant-numeric:tabular-nums}}
.cz+.cz{{margin-top:20px}}
.bars{{display:grid;gap:7px}}
.brow{{display:grid;grid-template-columns:minmax(120px,32%) minmax(0,1fr) auto;gap:10px;align-items:center;font-size:14.5px}}
.bl{{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.wrapl .bl{{white-space:normal;line-height:1.2}}
.bt{{height:14px;background:#F4E9E5;border-radius:4px;overflow:hidden}}
.bt i{{display:block;height:100%;border-radius:0 4px 4px 0}}
.bv{{font:600 15px var(--display);font-variant-numeric:tabular-nums;white-space:nowrap;min-width:74px;text-align:right}}
.bv small{{display:block;font:400 11.5px var(--body);color:var(--ink3)}}
.st{{font:500 11.5px var(--display);letter-spacing:.06em;color:var(--ink3)}}
.cols{{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:2px;height:152px}}
.col{{display:flex;flex-direction:column;justify-content:flex-end;min-width:0}}
.col i{{display:block;flex:none;border-radius:4px 4px 0 0;width:100%}}
.col span{{text-align:center;font:500 10.5px var(--display);color:var(--ink2);white-space:nowrap;overflow:hidden;padding-bottom:2px}}
.col b{{font:500 11px var(--display);letter-spacing:.04em;color:var(--ink3);text-align:center;padding-top:4px;text-transform:uppercase}}
.mm+.mm{{margin-top:22px}}
.tw{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
table.t{{width:100%;border-collapse:collapse;font-size:14.5px;font-variant-numeric:tabular-nums}}
.t th{{font:500 12px var(--display);letter-spacing:.08em;text-transform:uppercase;color:var(--ink3);text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--rule);white-space:nowrap}}
.t td{{padding:7px 10px 7px 0;border-bottom:1px solid #F1E6E2;white-space:nowrap}}
.t td+td,.t th+th{{padding-left:14px}}
.t .r{{text-align:right;padding-right:0}}
.t tr:last-child td{{border-bottom:0}}
svg.area{{width:100%;height:auto;display:block}}
svg.area text{{font:500 11px var(--display);fill:var(--ink3);letter-spacing:.04em;text-transform:uppercase}}
svg.area text.pk{{font:600 14px var(--display);fill:var(--ink);text-transform:none;letter-spacing:0}}
ul.plain{{list-style:none;margin:0;padding:0;display:grid;gap:5px;font-size:14.5px}}
ul.plain li{{display:flex;justify-content:space-between;gap:10px;border-bottom:1px solid #F1E6E2;padding-bottom:5px}}
ul.plain li:last-child{{border:0}}
ul.plain b{{font:600 15px var(--display)}}
.note{{font-size:13.5px;color:var(--ink3);margin:10px 0 0;max-width:80ch}}
.caveat{{border-left:4px solid var(--redstone);background:var(--white);border-radius:0 var(--r) var(--r) 0;padding:12px 16px;font-size:15px;color:var(--ink2);margin:0 0 16px;max-width:80ch}}
details.all{{margin-top:14px}} details.all summary{{cursor:pointer;font:500 14px var(--display);letter-spacing:.06em;text-transform:uppercase;color:var(--redstone)}}
details.all[open] summary{{margin-bottom:10px}}
.method ul{{margin:0;padding-left:20px;display:grid;gap:8px;font-size:15px;color:var(--ink2);max-width:86ch}}
.method b{{color:var(--ink);font-weight:600}}
footer{{margin-top:44px;background:var(--basalt);color:#E8D9D4;font-size:14px}}
footer .wrap{{padding-block:22px;display:flex;gap:16px;flex-wrap:wrap;justify-content:space-between}}
footer a{{color:#fff}}
@media (max-width:480px){{.col span{{font-size:9px;letter-spacing:-.02em}}.col b{{font-size:9.5px;letter-spacing:0}}}}
@media (max-width:860px){{.tiles{{grid-template-columns:repeat(2,minmax(0,1fr))}}.grid2,.grid3{{grid-template-columns:1fr}}.brow{{grid-template-columns:minmax(96px,38%) minmax(0,1fr) auto}}.bv{{min-width:58px}}header.top nav{{margin-left:0;width:100%}}}}
@media print{{.hero{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}section{{break-inside:avoid}}details.all>*{{display:block}}}}
</style>
</head>
<body>
<header class="top"><div class="wrap"><a href="/" aria-label="Redstone GIS home"><img src="/assets/redstone-gis-logo.svg" alt="Redstone GIS" onerror="this.replaceWith(document.createTextNode('Redstone GIS'))"></a><nav><a href="../">Explore the fire maps</a><a href="#method">How this was made</a></nav></div></header>
<div class="hero"><div class="wrap">
  <p class="kicker">The Cost of Fire &middot; 2026 year in review</p>
  <h1>The 2026 wildfire season in numbers</h1>
  <p class="lede">{n(T['n'])} wildfires burned {ac(T['ac'])} acres across the United States in 2026. Fighting them cost at least {money(T['cost'])}, and public reports count at least {n(T['sd'])} structures destroyed and {T['dth']} people killed.</p>
  <p class="asof">Figures from NIFC's WFIGS records as of {asof}. Losses come from public reports and are incomplete.</p>
</div></div>
<main class="wrap">
<div class="tiles">
  <div class="tile fire"><div class="k">Wildfires</div><div class="v">{n(T['n'])}</div><div class="x">{n(sum(x['n'] for x in S['size'][:3]))} reached 1,000 acres or more</div></div>
  <div class="tile fire"><div class="k">Acres burned</div><div class="v">{T['ac']/1e6:.2f}M</div><div class="x">{pct(big15['ac'], T['ac'])} of it in the {big15['n']} largest fires</div></div>
  <div class="tile cost"><div class="k">Firefighting cost</div><div class="v">{money(T['cost'])}</div><div class="x">Reported by {n(T['nc'])} fires; ${n(T['cost']/T['ac'])} per acre burned</div></div>
  <div class="tile"><div class="k">Peak firefighters</div><div class="v">{n(P['peak'])}</div><div class="x">People assigned on {day(P['peak_day'])}, across {P['peak_fires']} fires</div></div>
  <div class="tile"><div class="k">Structures destroyed</div><div class="v">{n(T['sd'])}+</div><div class="x">Counted on {S['loss_fires']} fires with public reports</div></div>
  <div class="tile"><div class="k">Deaths</div><div class="v">{T['dth']}</div><div class="x">On {len(S['deaths'])} fires</div></div>
  <div class="tile"><div class="k">Injuries</div><div class="v">{T['inj']}+</div><div class="x">Reported on {len(S['injuries'])} fires</div></div>
  <div class="tile"><div class="k">Public land burned</div><div class="v">{pct(public, otot)}</div><div class="x">{pct(grp['Private or unclassified'], otot)} private, {pct(grp['Tribal and Alaska Native'], otot)} tribal</div></div>
</div>

<section id="acres"><h2><small>Fires and acres</small>A few very large fires did most of the burning</h2>
<p class="say">Most of the year's fires stayed small: <b>{n(S['size'][5]['n'])}</b> of {n(T['n'])} never reached 10 acres. The <b>{big15['n']} fires of 100,000 acres or more</b> burned {ac(big15['ac'])} acres, {pct(big15['ac'], T['ac'])} of the total. July fires alone account for {pct(S['months'][6]['ac'], T['ac'])} of the acres and {pct(S['months'][6]['cost'], T['cost'])} of the cost.</p>
<div class="grid2"><div class="card"><h3>By fire size</h3>{size_html}</div><div class="card"><h3>Through the year</h3>{mon_html}</div></div>
<div class="card" style="margin-top:14px"><h3>The ten largest fires</h3>{top_ac}</div>
</section>

<section id="cause"><h2><small>Cause</small>People started more fires; natural fires burned more land</h2>
<p class="say">Where a cause is recorded, <b>human-caused fires outnumber natural ones {C['Human']['n']/C['Natural']['n']:.1f} to 1</b>. Natural fires burned <b>{pct(C['Natural']['ac'], T['ac'])} of the acres</b> and drew {pct(C['Natural']['cost'], T['cost'])} of the cost. Human-caused fires destroyed most of the counted structures: {n(C['Human']['sd'])} of {n(T['sd'])}. {pct(C['Undetermined']['n'] + C['Unknown']['n'], T['n'])} of fires have no determined cause on record.</p>
<div class="card">{cause_html}</div>
</section>

<section id="cost"><h2><small>Cost</small>{money(T['cost'])} to fight, and counting</h2>
<p class="say">Only <b>{n(T['nc'])} fires</b> report a cost, so the total is a floor. The incidents' own projections of final cost add up to <b>{money(S['final_est'])}</b>. {e(ST[sts[0][0]])} carried {pct(sts[0][1]['cost'], T['cost'])} of the national cost, and the three costliest states together {pct(sum(v['cost'] for _, v in sts[:3]), T['cost'])}. The ten costliest fires account for {pct(sum(f['cost'] for f in S['top_cost'][:10]), T['cost'])}.</p>
<div class="grid2"><div class="card"><h3>Cost by state, top ten</h3>{st_cost}</div><div class="card"><h3>The ten costliest fires</h3>{top_cost}</div></div>
<p class="note">Cost is the WFIGS estimated cost to date as entered by each incident. It covers suppression only, not property loss, recovery or economic damage.</p>
</section>

<section id="land"><h2><small>Whose land burned</small>About half public, {pct(grp['Private or unclassified'], otot)} private</h2>
<p class="say"><b>{ac(public)} acres</b> burned on federal, state and local public land, and <b>{ac(grp['Private or unclassified'])}</b> on private land. Tribal and Alaska Native lands account for {ac(grp['Tribal and Alaska Native'])} acres. Among federal agencies, the Bureau of Land Management and the Forest Service each had about {fed[0]['ac']/1e6:.1f} million acres burn.</p>
<div class="grid2"><div class="card"><h3>Acres by owner</h3>{own_html}</div><div class="card"><h3>Federal acres by agency</h3>{fed_html}</div></div>
<p class="note">Each fire's final mapped perimeter was laid over the BLM Surface Management Agency map and its acres split by owner. That covers {n(S['own']['overlay_fires'])} fires and {pct(S['own']['overlay_ac'], T['ac'])} of the acres. Smaller and unmapped fires are counted whole under the owner at their point of origin. Land with no agency on the BLM map is private or unclassified.</p>
</section>

<section id="people"><h2><small>Firefighters</small>More than {n(P['peak'] // 1000 * 1000)} people assigned at the peak</h2>
<p class="say">On <b>{day(P['peak_day'])}</b>, about <b>{n(P['peak'])} people</b> were assigned across {P['peak_fires']} fires, the most on any day of the year. {n(P['fires_with'])} fires reported personnel at some point. The largest single assignment was {e(title(S['top_pers'][0]['name']))} in {e(ST[S['top_pers'][0]['st']])}, with {n(S['top_pers'][0]['pers'])} people.</p>
<div class="grid2"><div class="card"><h3>People assigned, by week</h3>{pers_svg}<p class="note">The highest daily total in each week, added up from the personnel figure on each fire's perimeter records. A reading is carried up to five days until the next one.</p></div><div class="card"><h3>Largest assignments</h3>{top_pers}</div></div>
<p class="note">WFIGS does not publish a national count of firefighters. This figure counts people assigned to fires that have mapped perimeter records, so it runs low: it leaves out initial-attack crews on small fires and anyone not assigned to a named incident. Adding every fire's own peak gives {n(P['sum_peaks'])}, but that counts the same crews again as they move from fire to fire.</p>
</section>

<section id="losses"><h2><small>Losses</small>Structures, deaths and injuries</h2>
<p class="caveat">These are minimums. WFIGS does not carry structure or injury counts, so they come from news and agency reports for {S['loss_fires']} fires: the 25 costliest and those in Wikipedia's 2026 United States wildfires table. A fire with no figure here may still have had losses. Each fire's sources are on its page in the map.</p>
<div class="grid3">
  <div class="card"><h3>Structures destroyed</h3><p class="say" style="font-size:15px;margin-bottom:12px"><b>At least {n(T['sd'])}</b>, plus {T['sm']} damaged. Two fires account for {pct(S['top_struct'][0]['sd'] + S['top_struct'][1]['sd'], T['sd'])}.</p>{top_struct}</div>
  <div class="card"><h3>Deaths: {T['dth']}</h3><ul class="plain">{deaths}</ul><p class="note">The larger of the WFIGS fatality count and the reported count for each fire. Includes firefighters and civilians.</p></div>
  <div class="card"><h3>Injuries: {T['inj']}+</h3><ul class="plain">{inj}</ul><p class="note">Injuries are the least complete figure here; most fires report none publicly.</p></div>
</div>
</section>

<section id="states"><h2><small>By state</small>Every state and territory with a fire on record</h2>
<div class="card">{st_html}</div>
<p class="note">Ranked by cost, then acres. Human-caused and Natural are shares of each state's fires; the remainder is undetermined or not recorded.</p>
</section>

<section id="method" class="method"><h2><small>Method</small>How these numbers were made</h2>
<ul>
<li><b>Source:</b> NIFC WFIGS Incident Locations and Daily Perimeters, extracted {asof}. Every wildfire discovered in 2026 is counted; prescribed burns and complex parent records are excluded.</li>
<li><b>Year not closed:</b> agencies keep correcting sizes, costs and causes for months after a season. Expect these figures to move, cost most of all.</li>
<li><b>Acres:</b> each incident's reported size. Months group fires by discovery date, so a fire that started in July and burned into September counts in July.</li>
<li><b>Cause:</b> the WFIGS FireCause field. "Undetermined" is the agencies' own entry; "Not recorded" means the field is empty.</li>
<li><b>Land ownership:</b> BLM Surface Management Agency map tiles, sampled inside each final perimeter at roughly 20 to 150 meters per sample. Bureau of Indian Affairs and Alaska Native lands are reported as tribal, not public.</li>
<li><b>Coverage:</b> WFIGS holds what agencies report into the national system. Many local fires, especially in the East and South, never reach it.</li>
<li><b>Losses:</b> news and agency reports gathered by hand, last updated in November 2026. "At least" counts are added at their minimum.</li>
</ul>
<p class="note" style="margin-top:14px">Open any fire in the <a href="../">Cost of Fire map</a> for its day-by-day growth, cost and sources.</p>
</section>
</main>
<footer><div class="wrap"><span>Redstone GIS &middot; The Cost of Fire, 2026</span><span><a href="../">Fire maps</a> &middot; <a href="/">redstonegis.com</a></span></div></footer>
</body>
</html>
"""
open('index.html', 'w').write(page.replace('<!--ANALYTICS-->', '<script defer src="/analytics/rs.js"></script>'))
open('art.html', 'w').write(page.replace('<!--ANALYTICS-->', '').replace("href='../#", "href='https://redstonegis.com/FireCost/#").replace('href="../"', 'href="https://redstonegis.com/FireCost/"').replace('src="/assets/', 'src="https://redstonegis.com/assets/').replace('href="/"', 'href="https://redstonegis.com/"'))
print(len(page))
