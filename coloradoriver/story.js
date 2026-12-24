/* The Colorado River: supply and storage. Charts are plain SVG; the map is MapLibre over OpenFreeMap, as on usa_lands/water.html. */
(async () => {
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const BLUE = '#3987e5', ORANGE = '#d95926', AQUA = '#00a888';
const get = n => fetch(`data/${n}.json`).then(r => { if (!r.ok) throw new Error(n); return r.json(); });
let geo, flow, gages, store;
try { [geo, flow, gages, store] = await Promise.all(['map', 'flow', 'gages', 'storage'].map(get)); }
catch (e) { $('#key').innerHTML = '<b>The data could not be loaded</b>Reload the page to try again.'; return; }

// ---------- numbers in the text ----------
const mean = a => { const b = a.filter(v => v != null); return b.reduce((s, v) => s + v, 0) / b.length; };
const span = (s, a, b) => s.v.slice(Math.max(0, a - s.y0), b - s.y0 + 1);
const last = a => a[a.length - 1];
const nf = (v, d = 0) => v.toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const day = s => { const [y, m, d] = s.split('-').map(Number); return `${d} ${MON[m - 1]} ${y}`; };
const nat = flow.natural, meas = flow.measured, tree = flow.tree, natEnd = nat.y0 + nat.v.length - 1;
const measEnd = meas.y0 + meas.v.length - 1;
const res = store.reservoirs, byName = Object.fromEntries(res.map(r => [r.name, r]));
const P = byName['Lake Powell'], M = byName['Lake Mead'];
const upperTotal = Object.entries(flow.origin).filter(([k]) => k < '1500').reduce((s, [, v]) => s + v, 0);
const share = ks => nf(100 * ks.reduce((s, k) => s + flow.origin[k], 0) / upperTotal);
const run25 = tree.v.map((_, i) => i < 24 ? null : mean(tree.v.slice(i - 24, i + 1)));
const lowI = run25.reduce((b, v, i) => v != null && (b < 0 || v < run25[b]) ? i : b, -1);
const ten = g => mean(g.v.slice(-10));
const at = (s, y, m) => s.v[(y - s.y) * 12 + (m - s.m)];
const n00 = nf(mean(span(nat, 2000, natEnd)), 1);
const K = {
  sqmi: nf(Math.round(geo.subbasins.features.reduce((s, f) => s + f.properties.sqmi, 0) / 10000) * 10000),
  nat2000: nf(mean(span(nat, 2000, natEnd))), nat2000b: n00, nat2000c: n00, nat2000d: n00,
  nat0621: nf(mean(span(nat, 1906, 1921)), 1), natlast: nf(last(nat.v), 1), natlasty: natEnd,
  meas2000: nf(mean(span(meas, 2000, measEnd)), 1), official: flow.lastOfficial, official2: flow.lastOfficial, updated: day(flow.updated),
  top3: share(['1401', '1402', '1405']), top4: share(['1401', '1402', '1405', '1404']),
  treemean: nf(mean(tree.v), 1), treelow: nf(run25[lowI], 1), treelowy: `${tree.y0 + lowI - 24} to ${tree.y0 + lowI}`,
  bothpct: nf(100 * (P.af + M.af) / (P.cap + M.cap)), bothnow: nf((P.af + M.af) / 1e6, 1), asof: day(P.date < M.date ? P.date : M.date),
  both99: nf(at(store.powell.stor, 1999, 12) + at(store.mead.stor, 1999, 12), 1)};
for (const g of gages) K['g' + g.id] = nf(ten(g), 1);
for (const [c, s] of [['p', store.powell], ['m', store.mead]])
  Object.assign(K, {[c + 'now']: nf(s.now, 2), [c + 'date']: day(s.date), [c + 'low']: nf(s.low, 2), [c + 'lowd']: day(s.lowDate)});
$$('[data-k]').forEach(e => { if (K[e.dataset.k] != null) e.textContent = K[e.dataset.k]; });

// ---------- charts ----------
// series: [{name, color, pts: [[x, y|null], …]}]; refs: [{y, label, below}]; x is a year, with months as fractions
function chart(id, o) {
  const box = $('#c-' + id); let svg, geomX;
  const draw = () => {
    const W = Math.max(280, box.clientWidth), H = o.h || (W < 420 ? 240 : 290), L = 44, R = 12, T = 14, B = 26;
    const [x0, x1] = o.x, [y0, y1] = o.y, X = v => L + (v - x0) / (x1 - x0) * (W - L - R), Y = v => H - B - (v - y0) / (y1 - y0) * (H - T - B);
    let s = '';
    for (const t of o.yt) s += `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="#26302d"/><text x="${L - 7}" y="${Y(t) + 4}" text-anchor="end">${nf(t)}</text>`;
    const xt = W < 420 && o.xt.length > 5 ? o.xt.filter((_, i) => i % 2 === 0) : o.xt;
    for (const t of xt) s += `<text x="${X(t)}" y="${H - 6}" text-anchor="middle">${t}</text>`;
    s += `<line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" stroke="#47554f"/>`;
    if (o.stack) {
      const base = o.series[0].pts.map(() => 0);
      for (const q of o.series) {
        const top = q.pts.map((p, i) => base[i] + (p[1] || 0));
        s += `<path fill="${q.color}" stroke="#0c100f" stroke-width="1" d="M${q.pts.map((p, i) => X(p[0]).toFixed(1) + ',' + Y(top[i]).toFixed(1)).join('L')}L${q.pts.map((p, i) => X(p[0]).toFixed(1) + ',' + Y(base[i]).toFixed(1)).reverse().join('L')}Z"/>`;
        top.forEach((v, i) => base[i] = v);
      }
    }
    for (const r of o.refs || []) {
      s += `<line x1="${L}" x2="${W - R}" y1="${Y(r.y)}" y2="${Y(r.y)}" stroke="#94a19a" stroke-width="1.5" stroke-dasharray="6 4"/>`;
      const a = r.at == null ? W - R : X(r.at);
      s += `<text class="ref" x="${a}" y="${Y(r.y) + (r.below ? 15 : -6)}" text-anchor="${r.at == null ? 'end' : 'start'}" stroke="#0c100f" stroke-width="4" paint-order="stroke">${r.label}</text>`;
    }
    if (!o.stack) for (const q of o.series) {
      let d = '', pen = false;
      for (const [x, v] of q.pts) { if (v == null) { pen = false; continue; } d += (pen ? 'L' : 'M') + X(x).toFixed(1) + ',' + Y(v).toFixed(1); pen = true; }
      s += `<path d="${d}" fill="none" stroke="${q.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      const e = [...q.pts].reverse().find(p => p[1] != null);
      s += `<circle cx="${X(e[0])}" cy="${Y(e[1])}" r="4.5" fill="${q.color}" stroke="#0c100f" stroke-width="2"/>`;
    }
    s += `<g class="hv" hidden><line y1="${T}" y2="${H - B}" stroke="#e4e8e2" stroke-opacity=".5"/></g>`;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" tabindex="0" aria-label="${o.aria}">${s}</svg><div class="tip" hidden></div>`;
    svg = $('svg', box); geomX = {L, R, W, X};
    const hv = $('.hv', box), tip = $('.tip', box), P0 = o.series[0].pts; let cur = P0.length - 1;
    const show = i => {
      cur = i = Math.max(0, Math.min(P0.length - 1, i));
      const x = P0[i][0], rows = o.series.map(q => [q, q.pts[i] && q.pts[i][1]]).filter(r => r[1] != null);
      if (!rows.length) return hide();
      const px = X(x); hv.removeAttribute('hidden'); $('line', hv).setAttribute('x1', px); $('line', hv).setAttribute('x2', px);
      $$('circle', hv).forEach(c => c.remove());
      if (!o.stack) rows.forEach(([q, v]) => hv.insertAdjacentHTML('beforeend', `<circle cx="${px}" cy="${Y(v)}" r="4.5" fill="${q.color}" stroke="#0c100f" stroke-width="2"/>`));
      const list = o.stack ? [...rows].reverse() : rows;
      tip.innerHTML = `<b>${o.when(x, i)}</b>` + list.map(([q, v]) => `<span><i style="background:${q.color}"></i>${q.name} ${o.fmt(v)}</span>`).join('') + (o.stack ? `<span>Both ${o.fmt(rows.reduce((a, r) => a + r[1], 0))}</span>` : '') + (o.note ? o.note(x) : '');
      tip.hidden = false; const w = tip.offsetWidth, k = box.clientWidth / W;
      tip.style.left = Math.max(0, Math.min(box.clientWidth - w, px * k + (px > W / 2 ? -w - 12 : 12))) + 'px';
    };
    const hide = () => { hv.setAttribute('hidden', ''); tip.hidden = true; };
    const near = e => { const r = svg.getBoundingClientRect(), v = x0 + ((e.clientX - r.left) * W / r.width - L) / (W - L - R) * (x1 - x0); let lo = 0, hi = P0.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; P0[m][0] < v ? lo = m : hi = m; } show(v - P0[lo][0] < P0[hi][0] - v ? lo : hi); };
    svg.onpointermove = near; svg.onpointerdown = near; svg.onpointerleave = hide; svg.onblur = hide;
    svg.onkeydown = e => { const st = {ArrowLeft: -1, ArrowRight: 1}[e.key]; if (st) { e.preventDefault(); show(cur + st * (o.keyStep || 1)); } };
  };
  draw(); let w = box.clientWidth;
  new ResizeObserver(() => { if (box.clientWidth !== w) { w = box.clientWidth; draw(); } }).observe(box);
}
const table = (id, head, rows) => { $('#t-' + id).innerHTML = `<table><thead><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`; };
const maf = v => nf(v, 1);

const years = nat.v.map((_, i) => nat.y0 + i), natAt = y => nat.v[y - nat.y0] ?? null, measAt = y => meas.v[y - meas.y0] ?? null;
const run10 = f => y => { const a = []; for (let i = y - 9; i <= y; i++) a.push(f(i)); return a.every(v => v != null) ? mean(a) : null; };
function flowChart(avg) {
  $('#f10').setAttribute('aria-pressed', avg); $('#f1').setAttribute('aria-pressed', !avg);
  const f = avg ? [run10(natAt), run10(measAt)] : [natAt, measAt];
  chart('flow', {x: [1905, natEnd + 1], y: [0, 25], yt: [0, 5, 10, 15, 20, 25], xt: [1920, 1940, 1960, 1980, 2000, 2020],
    series: [{name: 'Natural', color: BLUE, pts: years.map(y => [y, f[0](y)])}, {name: 'Measured', color: AQUA, pts: years.map(y => [y, f[1](y)])}],
    refs: [{y: 16.5, label: 'Promised: 16.5'}], fmt: maf, when: y => avg ? `${y - 9} to ${y}` : y,
    note: y => y > flow.lastOfficial ? '<span>Natural flow is preliminary</span>' : '',
    aria: 'Line chart of natural and measured flow at Lees Ferry since 1906 against the 16.5 million acre-feet promised. Arrow keys step through the years.'});
}
flowChart(true); $('#f10').onclick = () => flowChart(true); $('#f1').onclick = () => flowChart(false);
const dash = v => v == null ? '–' : nf(v, 2);
table('flow', ['Water year', 'Natural', 'Measured'], years.map(y => [y + (y > flow.lastOfficial ? ' (preliminary)' : ''), dash(natAt(y)), dash(measAt(y))]).reverse());

chart('tree', {x: [762, 2010], y: [10, 18], yt: [10, 12, 14, 16, 18], xt: [800, 1000, 1200, 1400, 1600, 1800, 2000], h: 250, keyStep: 5,
  series: [{name: 'Average', color: BLUE, pts: run25.map((v, i) => [tree.y0 + i, v]).slice(24)}],
  refs: [{y: 16.5, label: 'Promised: 16.5'}, {y: mean(span(nat, 2000, natEnd)), label: `Since 2000, natural flow: ${n00}`, below: true}],
  fmt: maf, when: y => `${y - 24} to ${y}`, aria: 'Line chart of the 25-year average river flow reconstructed from tree rings, 762 to 2005.'});
table('tree', ['25 years ending', 'Average flow'], run25.map((v, i) => [tree.y0 + i, v]).filter(r => r[1] != null && (r[0] % 5 === 0)).map(r => [r[0], nf(r[1], 2)]).reverse());

const mpts = s => s.v.map((v, i) => { const k = s.y * 12 + s.m - 1 + i; return [k / 12, v]; });
const mon = x => { const k = Math.round(x * 12); return `${MON[k % 12]} ${Math.floor(k / 12)}`; };
const nowY = new Date(P.date).getFullYear() + 1;
const level = (id, s, o) => {
  chart(id, {series: [{name: 'Level', color: o.color, pts: mpts(s.elev).map(([x, v]) => [x, v < o.y[0] ? null : v])}], fmt: v => nf(v, 1) + ' ft', when: mon, keyStep: 12, h: 300, ...o});
  const p = mpts(s.elev); table(id, ['End of month', 'Feet'], p.map(([x, v]) => [mon(x), dash(v)]).reverse());
};
level('powell', store.powell, {color: BLUE, x: [1963, nowY], y: [3350, 3750], yt: [3400, 3500, 3600, 3700], xt: [1970, 1980, 1990, 2000, 2010, 2020],
  refs: [{y: 3700, label: 'Full: 3,700'}, {y: 3510, label: 'Target from 2027: 3,510', at: 1976}, {y: 3490, label: 'Lowest for power: 3,490', below: true}, {y: 3370, label: 'Dead pool: 3,370'}],
  aria: 'Line chart of Lake Powell’s level since 1963, with full pool, power and dead pool lines.'});
level('mead', store.mead, {color: ORANGE, x: [1935, nowY], y: [850, 1250], yt: [900, 1000, 1100, 1200], xt: [1940, 1960, 1980, 2000, 2020],
  refs: [{y: 1219.6, label: 'Full: 1,219.6', at: 1951}, {y: 1075, label: 'Shortage line: 1,075', below: true, at: 1965}, {y: 950, label: 'Lowest for power: 950'}, {y: 895, label: 'Dead pool: 895'}],
  aria: 'Line chart of Lake Mead’s level since 1935, with full pool, shortage, power and dead pool lines.'});
{
  const mp = mpts(store.mead.stor), pp = new Map(mpts(store.powell.stor).map(([x, v]) => [Math.round(x * 12), v]));
  const pw = mp.map(([x]) => [x, pp.get(Math.round(x * 12)) ?? null]);
  chart('both', {stack: true, x: [1937, nowY], y: [0, 50], yt: [0, 10, 20, 30, 40, 50], xt: [1940, 1960, 1980, 2000, 2020], keyStep: 12,
    series: [{name: 'Lake Mead', color: ORANGE, pts: mp}, {name: 'Lake Powell', color: BLUE, pts: pw}], fmt: maf, when: mon,
    aria: 'Stacked area chart of water stored in Lake Mead and Lake Powell since 1937.'});
  table('both', ['End of month', 'Mead', 'Powell', 'Both'], mp.map(([x, v], i) => [mon(x), dash(v), dash(pw[i][1]), dash(v + (pw[i][1] || 0))]).reverse());
}

$('#res').innerHTML = res.map((r, i) => `<li><button data-i="${i}"><span>${r.name}${r.cap ? '' : '*'}</span><span class="bar"><i style="width:${Math.min(100, r.pct)}%"></i></span><span class="n">${r.pct}%</span><span class="m">${nf(r.af / 1000)}</span></button></li>`).join('');

// ---------- map ----------
if (!window.maplibregl) { $('#key').innerHTML = '<b>The map could not be loaded</b>The text and charts still work.'; return; }
const blank = {version: 8, sources: {}, layers: [{id: 'bg', type: 'background', paint: {'background-color': '#0c100f'}}]};
const style = await fetch('https://tiles.openfreemap.org/styles/dark').then(r => r.ok ? r.json() : blank).catch(() => blank);
const small = matchMedia('(max-width:900px)'), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const BASIN = [[-116.2, 31.2], [-105.6, 43.5]];
let map;
try { map = new maplibregl.Map({container: 'map', style, bounds: BASIN, fitBoundsOptions: {padding: 20}, minZoom: 3, maxZoom: 13, scrollZoom: false, dragRotate: false, attributionControl: {compact: true}}); }
catch (e) { $('#key').innerHTML = '<b>This browser cannot draw the map</b>The text and charts still work.'; return; }
map.touchZoomRotate.disableRotation();
map.addControl(new maplibregl.NavigationControl({showCompass: false}), 'top-right');
map.addControl(new maplibregl.ScaleControl({unit: 'imperial'}), 'bottom-right');
await new Promise(r => map.once('load', r));

for (const f of geo.subbasins.features) f.properties.v = flow.origin[f.properties.huc4] ?? -9;
for (const k of ['subbasins', 'basins', 'divide', 'rivers', 'lakes']) map.addSource(k, {type: 'geojson', data: geo[k]});
const pt = (d, p) => ({type: 'FeatureCollection', features: d.map((r, i) => ({type: 'Feature', properties: {i, ...p(r)}, geometry: {type: 'Point', coordinates: [r.lon, r.lat]}}))});
map.addSource('gages', {type: 'geojson', data: pt(gages, g => ({v: ten(g), main: /^Colorado/.test(g.name) ? 1 : 0}))});
map.addSource('res', {type: 'geojson', data: pt(res, r => ({top: Math.sqrt((r.cap || r.top) / 1e6), now: Math.sqrt(r.af / 1e6)}))});
const RAMP = ['interpolate', ['linear'], ['get', 'v'], 0, '#13243a', 1, '#1f4a80', 2, '#2f70bf', 3.5, '#4f97ea'];
// our layers go over the basemap's roads and under its state lines and place names
const first = (style.layers.find(l => l.id === 'boundary_state') || style.layers.find(l => l.type === 'symbol') || {}).id;
const places = style.layers.filter(l => /^place_(?!state|country)/.test(l.id)).map(l => l.id);
if (map.getLayer('boundary_state')) map.setPaintProperty('boundary_state', 'line-color', '#6d7b75');
for (const l of style.layers) if (/^place_/.test(l.id)) map.setPaintProperty(l.id, 'text-color', '#94a19a');
const add = (l, b) => map.addLayer({...l, layout: {...l.layout}}, b);
add({id: 'fill-basin', type: 'fill', source: 'basins', paint: {'fill-color': ['match', ['get', 'basin'], 'upper', BLUE, ORANGE], 'fill-opacity': .2}}, first);
add({id: 'fill-origin', type: 'fill', source: 'subbasins', paint: {'fill-color': ['case', ['<', ['get', 'v'], -5], '#3b4441', ['<', ['get', 'v'], 0], '#5a3524', RAMP], 'fill-opacity': .85}}, first);
add({id: 'line-sub', type: 'line', source: 'subbasins', paint: {'line-color': '#0c100f', 'line-width': 2}}, first);
add({id: 'line-basin', type: 'line', source: 'basins', paint: {'line-color': ['match', ['get', 'basin'], 'upper', BLUE, ORANGE], 'line-width': 1.5, 'line-opacity': .8}}, first);
add({id: 'rivers', type: 'line', source: 'rivers', layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': '#8fc1f7', 'line-width': ['interpolate', ['linear'], ['zoom'], 4, ['*', .7, ['get', 'cls']], 9, ['*', 1.6, ['get', 'cls']]]}}, first);
add({id: 'lakes', type: 'fill', source: 'lakes', paint: {'fill-color': '#8fc1f7'}}, first);
add({id: 'divide', type: 'line', source: 'divide', paint: {'line-color': '#e9a24a', 'line-width': 3, 'line-dasharray': [2, 1.2]}});
const R = k => ['interpolate', ['linear'], ['zoom'], 4, ['+', 2, ['*', 5, k]], 7, ['+', 4, ['*', 11, k]]];
add({id: 'gages', type: 'circle', source: 'gages', paint: {'circle-radius': R(['sqrt', ['get', 'v']]), 'circle-color': AQUA, 'circle-opacity': .8, 'circle-stroke-color': '#0c100f', 'circle-stroke-width': 1.5}});
add({id: 'res-top', type: 'circle', source: 'res', paint: {'circle-radius': R(['get', 'top']), 'circle-color': '#0c100f', 'circle-opacity': .45, 'circle-stroke-color': '#e4e8e2', 'circle-stroke-width': 1.5}});
add({id: 'res-now', type: 'circle', source: 'res', paint: {'circle-radius': R(['get', 'now']), 'circle-color': BLUE, 'circle-opacity': .95}});

// labels are HTML so they need no map fonts
const LAB = {
  lees: [-111.59, 36.865, 'Lees Ferry', '', 'left'], powell: [-110.9, 37.25, 'Lake Powell', '', 'left'], mead: [-114.45, 36.5, 'Lake Mead', '', 'bottom'],
  colo: [-109.95, 38.15, 'Colorado River', 'riv', 'left'], green: [-109.95, 39.55, 'Green River', 'riv', 'right'], sj: [-109.3, 37.2, 'San Juan River', 'riv', 'top'],
  gila: [-113.4, 32.95, 'Gila River', 'riv', 'top'], lcr: [-110.4, 35.0, 'Little Colorado', 'riv', 'top'], canyon: [-112.6, 36.2, 'Grand Canyon', 'riv', 'top'],
  yampa: [-107.9, 40.5, 'Yampa', 'riv', 'bottom'], gunn: [-107.6, 38.55, 'Gunnison', 'riv', 'top'],
  upper: [-109.4, 40.9, 'Upper Basin', 'big', 'center'], lower: [-112.4, 34.3, 'Lower Basin', 'big', 'center'],
  delta: [-114.95, 32.0, 'Gulf of California<br>and the old delta', 'st', 'top'],
  glen: [-111.484, 36.937, 'Glen Canyon Dam', '', 'right'],
  hoover: [-114.74, 36.015, 'Hoover Dam', '', 'left'], imperial: [-114.47, 32.884, 'Imperial Dam', '', 'left'], border: [-114.72, 32.719, 'Mexico border', '', 'right'], paria: [-111.75, 37.05, 'Paria River', 'riv', 'right']};
for (const [k, id] of [['lees', '09380000'], ['hoover', '09421500'], ['imperial', '09429490'], ['border', '09522000']]) {
  const g = gages.find(x => x.id === id); LAB['g_' + k] = [...LAB[k].slice(0, 2), `${LAB[k][2]}<b>${nf(ten(g), 1)}</b>`, '', LAB[k][4], small.matches ? 22 : 31];
}
const ORI = {1401: [-106.9, 39.75], 1402: [-107.4, 38.5], 1403: [-109.0, 38.3], 1404: [-109.3, 41.8], 1405: [-107.9, 40.35], 1406: [-110.3, 39.7], 1407: [-111.5, 37.75], 1408: [-108.6, 36.6], 1502: [-110.3, 35.3], 1501: [-113.6, 36.3], 1503: [-114.4, 34.2]};
const markers = {}, mk = (k, [x, y, html, cls, anchor, off = 8]) => {
  const e = document.createElement('div'); e.className = 'lab ' + cls; e.innerHTML = html;
  const o = {left: [off, 0], right: [-off, 0], top: [0, off], bottom: [0, -off]}[anchor] || [0, 0];
  markers[k] = new maplibregl.Marker({element: e, anchor, offset: o}).setLngLat([x, y]);
};
for (const k in LAB) mk(k, LAB[k]);
for (const k in ORI) { const f = geo.subbasins.features.find(f => f.properties.huc4 === k); mk('o' + k, [...ORI[k], `<b>${nf(flow.origin[k], 1).replace('-', '−')}</b>`, '', 'center']); }
const oriKeys = Object.keys(ORI).map(k => 'o' + k);

const sw = (c, t, cls = '') => `<div class="r"><i class="${cls}" style="background:${c}"></i>${t}</div>`;
const resKey = `<b>Reservoirs, ${day(P.date)}</b>${sw('transparent;border:1.5px solid #e4e8e2', 'What it can hold', 'c')}${sw(BLUE, 'What it holds now', 'c')}`;
const BASE = ['line-basin', 'rivers', 'lakes'];
const VIEWS = {
  basin: {b: BASIN, on: ['fill-basin', ...BASE], lab: small.matches ? ['upper', 'lower', 'mead', 'lees'] : ['upper', 'lower', 'colo', 'green', 'gila', 'mead', 'lees'], key: `<b>The Colorado River basin</b>${sw(BLUE, 'Upper Basin')}${sw(ORANGE, 'Lower Basin')}`},
  origin: {b: BASIN, on: ['fill-origin', 'line-sub', 'rivers', 'lakes'], lab: oriKeys, key: `<b>Natural flow gained in each area</b>Million acre-feet a year, 1991 to 2020<div class="ramp" style="background:linear-gradient(90deg,#13243a,#1f4a80 28%,#2f70bf 57%,#4f97ea)"></div><div class="rl"><span>0</span><span>3.5</span></div>${sw('#5a3524', 'Loses water')}${sw('#3b4441', 'No figures')}`},
  divide: {b: [[-113.4, 35.7], [-109.8, 38.2]], on: ['fill-basin', 'divide', ...BASE], lab: ['lees', 'powell', 'paria', 'canyon'], key: `<b>The Compact’s dividing line</b>${sw('#e9a24a', 'Edge between the two basins', 'l')}${sw(BLUE, 'Upper Basin')}${sw(ORANGE, 'Lower Basin')}`},
  gages: {b: [[-116.6, 31.4], [-109.6, 37.6]], on: ['gages', ...BASE], lab: ['g_lees', 'g_hoover', 'g_imperial', 'g_border', 'delta'], key: `<b>Measured flow at river gages</b>${sw(AQUA, 'Average of the last ten years on record, million acre-feet', 'c')}`},
  supply: {b: [[-112.9, 35.6], [-105.6, 43.5]], on: ['fill-basin', 'gages', ...BASE], lab: small.matches ? ['g_lees', 'colo', 'green', 'yampa'] : ['g_lees', 'colo', 'green', 'yampa', 'gunn'], key: `<b>Everything above Lees Ferry</b>One gage measures what the whole Upper Basin sends down.${sw(AQUA, 'River gage', 'c')}`},
  storage: {b: BASIN, on: ['res-top', 'res-now', ...BASE], lab: ['powell', 'mead'], key: resKey},
  powell: {b: [[-111.9, 36.6], [-109.9, 38.2]], on: ['fill-basin', ...BASE], lab: ['lees', 'powell', 'glen'], key: `<b>Lake Powell</b>${P.pct}% full on ${day(P.date)}. The lake is drawn near full.`},
  mead: {b: [[-115.3, 35.5], [-113.7, 36.8]], on: BASE, lab: ['mead', 'hoover'], key: `<b>Lake Mead</b>${M.pct}% full on ${day(M.date)}. The lake is drawn near full.`}};
const TOGGLE = ['fill-basin', 'fill-origin', 'line-sub', 'line-basin', 'rivers', 'lakes', 'divide', 'gages', 'res-top', 'res-now'];
let view, popup;
const shut = () => { if (popup) { popup.remove(); popup = null; } };
function go(name) {
  if (name === view) return; view = name; const v = VIEWS[name]; shut();
  for (const l of TOGGLE) map.setLayoutProperty(l, 'visibility', v.on.includes(l) ? 'visible' : 'none');
  for (const l of places) map.setLayoutProperty(l, 'visibility', name === 'gages' ? 'none' : 'visible');   // gage labels need the room
  for (const k in markers) v.lab.includes(k) ? markers[k].addTo(map) : markers[k].remove();
  $('#key').innerHTML = v.key; $('#key').classList.toggle('low', name === 'gages');
  map.fitBounds(v.b, {padding: small.matches ? 12 : {top: 30, right: 30, left: 30, bottom: 60}, duration: calm ? 0 : 1400});
}
const steps = $$('.step'), links = $$('header nav a');
function track() {   // the passage crossing a line just below the middle of the reading area sets the map
  const y = small.matches ? innerHeight * .72 : innerHeight * .55;
  const s = [...steps].reverse().find(e => e.getBoundingClientRect().top < y) || steps[0]; go(s.dataset.view);
  const id = s.closest('section').id; links.forEach(a => a.setAttribute('aria-current', a.hash === '#' + id));
}
addEventListener('scroll', track, {passive: true}); addEventListener('resize', track); track();
new ResizeObserver(() => map.resize()).observe($('#map'));

// ---------- clicking the map ----------
const pop = (ll, html) => { shut(); popup = new maplibregl.Popup({maxWidth: '270px', offset: 12}).setLngLat(ll).setHTML(html).addTo(map); };
const resHTML = r => `<b>${r.name}</b><br>${r.dam}${r.built ? `, completed ${r.built}` : ''}, ${r.river} River<br>Holds ${nf(r.af)} acre-feet on ${day(r.date)}: ${r.pct}% of ${r.cap ? 'capacity' : 'the most it has held'}${r.cap ? ` (${nf(r.cap)})` : ` (${nf(r.top)}, ${day(r.topDate)})`}`;
function gageHTML(g) {
  const W = 230, H = 56, m = Math.max(...g.v.filter(v => v != null)), n = Math.max(1, g.v.length - 1); let d = '', pen = false;
  g.v.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + (i / n * W).toFixed(1) + ',' + (H - v / m * (H - 4)).toFixed(1); pen = true; });
  const e = g.y0 + g.v.length - 1, f = v => nf(v, v < 1 ? 2 : 1);
  return `<b>${g.name}</b><br>${f(last(g.v))} million acre-feet in water year ${e}<br>Average of the last ten years ${f(ten(g))}, whole record ${f(mean(g.v))}<svg width="${W}" height="${H + 16}" style="display:block;margin-top:6px"><path d="${d}" fill="none" stroke="${AQUA}" stroke-width="1.5"/><text x="0" y="${H + 13}" fill="#94a19a" font-size="12">${g.y0}</text><text x="${W}" y="${H + 13}" text-anchor="end" fill="#94a19a" font-size="12">${e}</text></svg>`;
}
for (const [l, d, h] of [['gages', gages, gageHTML], ['res-top', res, resHTML]]) {
  map.on('click', l, e => { const f = e.features[0]; pop(f.geometry.coordinates, h(d[f.properties.i])); });
  map.on('mouseenter', l, () => map.getCanvas().style.cursor = 'pointer'); map.on('mouseleave', l, () => map.getCanvas().style.cursor = '');
}
$('#res').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const r = res[b.dataset.i];
  go('storage'); map.flyTo({center: [r.lon, r.lat], zoom: small.matches ? 7 : 8, duration: calm ? 0 : 1200}); pop([r.lon, r.lat], resHTML(r));
};
document.documentElement.dataset.ready = '1';
})();
