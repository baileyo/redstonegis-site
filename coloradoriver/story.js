/* The Colorado River: first rights, law, supply, storage, canals and users. Charts are plain SVG; the map is OpenLayers with proj4, as on public_lands/leasing. */
(async () => {
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const BLUE = '#3987e5', ORANGE = '#d95926', AQUA = '#00a888';
const get = n => fetch(`data/${n}.json`, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(n); return r.json(); });
let geo, flow, gages, store, law, events, mov, usr, rts;
try { [geo, flow, gages, store, law, events, mov, usr, rts] = await Promise.all(['map', 'flow', 'gages', 'storage', 'law', 'events', 'moving', 'users', 'rights'].map(get)); }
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
const party = Object.fromEntries(law.parties.map(p => [p.id, p])), LOW = ['CA', 'AZ', 'NV'], UP = ['CO', 'UT', 'WY', 'NM', 'AZU'];
const total = (ids, k) => ids.reduce((a, i) => a + party[i][k], 0), since21 = d => mean(span(d, 2021, d.y0 + d.v.length - 1));
// the five reservations of Arizona v. California: most they may divert, acre-feet, and the oldest priority date
const TRIBES = [['Colorado River Indian Tribes', 719248, 1865, -114.35, 34.0], ['Fort Mojave', 132789, 1890, -114.6, 34.9], ['Fort Yuma (Quechan)', 77966, 1884, -114.58, 32.8], ['Chemehuevi', 11340, 1907, -114.42, 34.52], ['Cocopah', 9707, 1917, -114.76, 32.6]];
const upUse = party.CO.use.v.map((_, i) => [party.CO.use.y0 + i, UP.reduce((a, k) => a + party[k].use.v[i], 0)]), upTop = upUse.reduce((b, r, i) => r[1] > upUse[b][1] ? i : b, 0);
Object.assign(K, {useall: nf(total([...LOW, ...UP, 'MX'], 'recent'), 1), useuppct: nf(100 * total(UP, 'recent') / total(UP, 'paper')),
  evapl: nf(since21(law.evapLower), 1), evapu: nf(since21(law.evapUpper), 1), tribl: nf(since21(law.tribLower), 1),
  upmax: nf(upUse[upTop][1], 1), upmaxy: upUse[upTop][0], ten: nf(last(law.ten.v), 1), teny: law.ten.y0 + law.ten.v.length - 1, five: nf(Math.round(TRIBES.reduce((a, t) => a + t[1], 0) / 1000) * 1000)});
const yr = (s, y) => s.v[y - s.y0], peak = (s, from, way) => s.v.map((v, i) => [s.y0 + i, v]).filter(r => r[0] >= from && r[1] != null).reduce((a, r) => way * r[1] > way * a[1] ? r : a);
const craLo = peak(mov.flow.cra, 2016, -1), craHi = peak(mov.flow.cra, 2016, 1), aw = mov.away, exAvg = k => mean(span(mov.exports[k], ...mov.years));
Object.assign(K, {away: nf(aw.imperial + aw.mwd + aw.upper, 1), awayimp: nf(aw.imperial, 1), awaymwd: nf(aw.mwd, 1), awayup: nf(aw.upper, 1), awayup2: nf(aw.upper, 2), cap21: nf(yr(mov.flow.cap, 2021), 2), cap23: nf(yr(mov.flow.cap, 2023), 2),
  cralo: nf(craLo[1], 2), craloy: craLo[0], crahi: nf(craHi[1], 2), crahiy: craHi[0], iid: nf(mov.users.iid.last / 1e6, 2), co: nf(exAvg('CO'), 1), wy: nf(exAvg('WY') * 1000), copct: nf(100 * exAvg('CO') / exAvg('all'))});
// who uses it
const uBy = Object.fromEntries(usr.users.map(u => [u.id, u])), named = usr.users.reduce((a, u) => a + u.maf, 0);
const farmsAll = usr.byUse.farms + uBy.iid.maf + uBy.cvwd.maf, uy = `${usr.years[0]} to ${usr.years[1]}`;
const WORD = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty'];
const word = (n, cap) => { const w = WORD[n] || nf(n); return cap ? w[0].toUpperCase() + w.slice(1) : w; };
const nLow = usr.users.filter(u => ['CA', 'AZ', 'NV'].includes(u.party)).length;
Object.assign(K, {utotal: nf(usr.total, 1), ufarmpct: nf(100 * farmsAll / usr.total), ufarmpct2: nf(100 * farmsAll / usr.total), uiid: nf(uBy.iid.maf, 1), uiid2: nf(uBy.iid.maf, 1),
  uiidnv: word(Math.round(uBy.iid.maf / .3)), uevap: nf(usr.byUse.evap, 1), uevap2: nf(usr.byUse.evap, 1), uevapx: nf(usr.byUse.evap / uBy.snwa.maf),
  uyears: uy, uyears2: uy, uyears3: uy, un: word(usr.users.length, true), un2: nf(usr.users.length), unlow: word(nLow, true), utoppct: nf(100 * named / usr.total),
  utribes: nf(usr.tribesLower, 2), utribespct: nf(100 * usr.tribesLower * 1e6 / TRIBES.reduce((a, t) => a + t[1], 0)), five2: K.five});
// rights by date: rts.n has a row for each year, with the rights of each kind
const rSum = (a, b, ks = [0, 1, 2]) => rts.n.slice(Math.max(0, a - rts.y0), b - rts.y0 + 1).reduce((t, r) => t + ks.reduce((q, i) => q + r[i], 0), 0), rEnd = rts.y0 + rts.n.length - 1;
const thou = v => nf(Math.round(v / 1000) * 1000), hund = v => nf(Math.round(v / 100) * 100);
Object.assign(K, {rgr22: thou(rSum(0, 1921, [0, 1])), rcl22: thou(rSum(0, 1921, [2])), r83: thou(rts.az1883), r83s: hund(rts.az1883State), rwell: nf(100 * rSum(1970, rEnd, [1]) / rSum(0, rEnd, [1]))});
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
    for (const t of o.yt) s += `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="#26302d"/><text x="${L - 7}" y="${Y(t) + 4}" text-anchor="end">${nf(t, o.yd || 0)}</text>`;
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
      tip.innerHTML = `<b>${o.when(x, i)}</b>` + list.map(([q, v]) => `<span><i style="background:${q.color}"></i>${q.name} ${o.fmt(v)}</span>`).join('') + (o.stack ? `<span>${o.sum || 'Both'} ${o.fmt(rows.reduce((a, r) => a + r[1], 0))}</span>` : '') + (o.note ? o.note(x) : '');
      tip.hidden = false; const w = tip.offsetWidth, k = box.clientWidth / W;
      tip.style.left = Math.max(0, Math.min(box.clientWidth - w, px * k + (px > W / 2 ? -w - 12 : 12))) + 'px';
    };
    const hide = () => { hv.setAttribute('hidden', ''); tip.hidden = true; };
    const nearest = e => { const r = svg.getBoundingClientRect(), v = x0 + ((e.clientX - r.left) * W / r.width - L) / (W - L - R) * (x1 - x0); let lo = 0, hi = P0.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; P0[m][0] < v ? lo = m : hi = m; } show(v - P0[lo][0] < P0[hi][0] - v ? lo : hi); };
    svg.onpointermove = nearest; svg.onpointerdown = nearest; svg.onpointerleave = hide; svg.onblur = hide;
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

// ---------- the rights by date: a year slider under a bar chart; the map draws the same year ----------
const RKIND = [[AQUA, 'Stream, spring or pond, confirmed'], [ORANGE, 'Well, confirmed'], ['#8d85a8', 'Claimed, not yet proved']];
const race = {y: 1922, on: [true, true, true], playing: false, draw: () => {}};   // draw: the map takes this over once it is ready
{
  const box = $('#c-race'), BIN = 5, bins = []; for (let y = rts.y0; y <= rEnd; y += BIN) bins.push(y);
  $('#race-kinds').innerHTML = RKIND.map(([c, t], i) => `<label><input type="checkbox" data-i="${i}" checked><i style="background:${c}"></i><span>${t}</span><b></b></label>`).join('');
  box.innerHTML = `<div></div><input type="range" id="race-y" min="${rts.y0}" max="${rEnd}" step="1" aria-label="Year">`;
  const inp = $('#race-y'), play = $('#race-play'); let W = 0, X, timer;
  const chart_ = () => {
    W = Math.max(280, box.clientWidth); const L = 54, R = 12, T = 18, H = 218, B = 48, y0 = H - B;
    X = y => L + (y - rts.y0) / (rEnd + 1 - rts.y0) * (W - L - R);
    const ks = [0, 1, 2].filter(i => race.on[i]), top = Math.max(1, ...bins.map(b => rSum(b, b + BIN - 1, ks))), step = [500, 1000, 2000, 5000].find(q => top / q <= 4) || 5000, max = Math.ceil(top / step) * step, Y = v => y0 - v / max * (y0 - T);
    let g = ''; for (let t = 0; t <= max; t += step) g += `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="#26302d"/><text x="${L - 7}" y="${Y(t) + 4}" text-anchor="end">${nf(t)}</text>`;
    for (const b of bins) { let v = 0; for (const i of [0, 1, 2].filter(i => race.on[i])) { const n = rSum(b, b + BIN - 1, [i]); g += `<rect data-b="${b}" x="${X(b) + .75}" width="${Math.max(1, X(Math.min(b + BIN, rEnd + 1)) - X(b) - 1.5)}" y="${Y(v + n)}" height="${Y(v) - Y(v + n)}" fill="${RKIND[i][0]}"/>`; v += n; } }
    g += `<line x1="${X(1922)}" x2="${X(1922)}" y1="${T - 4}" y2="${y0}" stroke="#e4e8e2" stroke-dasharray="3 3"/><text class="ref" x="${X(1922) + 5}" y="${T + 6}" stroke="#0c100f" stroke-width="4" paint-order="stroke">1922: the Compact</text>`;
    for (const t of W < 420 ? [1850, 1900, 1950, 2000] : [1850, 1875, 1900, 1925, 1950, 1975, 2000, 2025]) g += `<text x="${X(t)}" y="${H - 2}" text-anchor="middle">${t}</text>`;
    box.firstChild.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Bar chart of rights by five-year period from ${rts.y0} to ${rEnd}. The table below has the numbers.">${g}</svg>`;
    // the thumb's middle runs over the same span as the bars
    inp.style.left = X(rts.y0) - 10 + 'px'; inp.style.width = X(rEnd) - X(rts.y0) + 20 + 'px'; inp.style.top = y0 + 1 + 'px';
    dim();
  };
  const dim = () => $$('rect', box).forEach(r => r.setAttribute('fill-opacity', +r.dataset.b <= race.y ? 1 : .25));
  race.set = y => {
    race.y = Math.max(rts.y0, Math.min(rEnd, y)); inp.value = race.y;
    const by = [0, 1, 2].map(i => rSum(0, race.y, [i])), all = by.reduce((a, v, i) => a + (race.on[i] ? v : 0), 0);
    inp.setAttribute('aria-valuetext', `${race.y}: ${nf(all)} rights`);
    $('#race-n').textContent = race.y; $('#race-s').textContent = `${nf(all)} rights dated by the end of this year`;
    $$('#race-kinds b').forEach((e, i) => e.textContent = nf(by[i])); dim(); race.draw();
  };
  race.stop = () => { clearInterval(timer); if (!race.playing) return; race.playing = false; play.textContent = 'Play'; race.draw(); };
  play.onclick = () => {
    if (race.playing) return race.stop();
    if (race.y >= rEnd) race.set(rts.y0); race.playing = true; play.textContent = 'Pause';
    timer = setInterval(() => { race.set(race.y + 1); if (race.y >= rEnd) race.stop(); }, 100);
  };
  inp.oninput = () => { race.stop(); race.set(+inp.value); };
  $('#race-kinds').onchange = e => { race.on[e.target.dataset.i] = e.target.checked; chart_(); race.set(race.y); };
  chart_(); race.set(race.y);
  new ResizeObserver(() => { if (Math.max(280, box.clientWidth) !== W) chart_(); }).observe(box);
  const dec = []; for (let y = rts.y0; y <= rEnd; y += 10) dec.push(y);
  table('race', ['Dated', 'Stream, confirmed', 'Well, confirmed', 'Claimed'], dec.map(y => [`${y} to ${Math.min(y + 9, rEnd)}`, ...[0, 1, 2].map(i => nf(rSum(y, y + 9, [i])))]).reverse());
}
// large old rights: year, name, note, amount, longitude, latitude, side of the label
const SENIORS = [
  [1861, 'Ute Indian Tribe, Uinta Basin', 'The date of the Uintah Valley reservation', 'several rivers', -110.0, 40.3, 'left'],
  [1865, 'Colorado River Indian Tribes', 'The largest of five tribal rights on the lower river', '719,248 acre-feet', -114.35, 34.0, 'left'],
  [1877, 'Palo Verde Irrigation District', 'Farms around Blythe, California', '219,780 acre-feet', -114.51, 33.73, 'right'],
  [1882, 'Grand Valley Canal', 'Farms around Grand Junction, Colorado', '521 cubic feet a second', -108.350, 39.101, 'right'],
  [1901, 'Imperial Irrigation District', 'The largest right in the lower river’s decree', '2,600,000 acre-feet', -115.5, 32.85, 'top'],
  [1901, 'Gunnison Tunnel', 'Carries the Gunnison to farms around Montrose, Colorado', '1,175 cubic feet a second', -107.650, 38.524, 'left'],
  [1902, 'Shoshone Power Plant', 'Keeps water in the river through Glenwood Canyon', '1,250 cubic feet a second', -107.194, 39.588, 'left'],
  [1921, 'Moffat Tunnel', 'Carries Fraser River water to Denver', '928 cubic feet a second', -105.761, 39.887, 'right'],
  [1968, 'Central Arizona Project', 'Authorized last, and behind California in a shortage', 'what is left of Arizona’s share', -114.16, 34.29, 'left']];
$('#seniors-list').innerHTML = SENIORS.map((r, i) => `<li><button data-i="${i}"><span class="n" style="text-align:left">${r[0]}</span><span>${r[1]}<small>${r[2]}</small></span><span class="m">${r[3]}</span></button></li>`).join('');

// ---------- the law ----------
{
  const top = 4.4, f2 = v => nf(v, v < .1 ? 2 : 1), bar = p => `<span class="bar"><i class="u" style="width:${100 * p.recent / top}%"></i><i class="p" style="width:${100 * p.paper / top}%"></i></span>`;
  const row = p => `<tr><td>${p.name}</td><td>${f2(p.paper)}</td><td>${f2(p.recent)}</td><td>${nf(100 * p.recent / p.paper)}%</td><td class="b">${bar(p)}</td></tr>`;
  const sum = (t, ids) => `<tr class="s"><td>${t}</td><td>${nf(total(ids, 'paper'), 1)}</td><td>${nf(total(ids, 'recent'), 1)}</td><td>${nf(100 * total(ids, 'recent') / total(ids, 'paper'))}%</td><td class="b"></td></tr>`;
  $('#alloc').innerHTML = `<thead><tr><th></th><th>Share on paper</th><th>Used since 2021</th><th>Part used</th><th class="b"></th></tr></thead><tbody>${LOW.map(i => row(party[i])).join('')}${sum('Lower Basin', LOW)}${UP.map(i => row(party[i])).join('')}${sum('Upper Basin', UP)}${row(party.MX)}${sum('All', [...LOW, ...UP, 'MX'])}</tbody>`;
  $('#t-tribes').innerHTML = `<thead><tr><th>Reservation</th><th>Acre-feet a year</th><th>Oldest right</th></tr></thead><tbody>${TRIBES.map(t => `<tr><td>${t[0]}</td><td>${nf(t[1])}</td><td>${t[2]}</td></tr>`).join('')}</tbody>`;
  const R = [['Arizona', 2.8, .76], ['California', 4.4, .44], ['Nevada', .3, .05], ['Mexico', 1.5, .25]];
  $('#t-rules').innerHTML = `<thead><tr><th></th><th>Full share</th><th>Cut</th><th>Left</th></tr></thead><tbody>${R.map(([n, a, c]) => `<tr><td>${n}</td><td>${nf(a, 2)}</td><td>−${nf(c, 2)}</td><td>${nf(a - c, 2)}</td></tr>`).join('')}<tr class="s"><td>All four</td><td>9.00</td><td>−1.50</td><td>7.50</td></tr></tbody>`;
}
const useIds = ['CA', 'AZ', 'NV', 'MX', 'CO', 'UT', 'WY', 'NM'];
$('#use-seg').innerHTML = useIds.map(i => `<button data-p="${i}" aria-pressed="false">${party[i].name}</button>`).join('');
function useChart(id) {
  const p = party[id], y = p.use.v.map((v, i) => [p.use.y0 + i, v]), hi = Math.max(p.paper, ...p.use.v.filter(v => v != null));
  const step = [.1, .2, .5, 1, 2].find(s => hi * 1.12 / s <= 6), max = Math.ceil(hi * 1.12 / step) * step, d = step < 1 ? 1 : 0, y1 = last(y)[0];
  $$('#use-seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.p === id));
  $('#use-t').textContent = `${p.name}: ${id === 'MX' ? 'water delivered' : 'use'} against share`;
  chart('use', {x: [y[0][0] - 1, y1 + 1], y: [0, max], yt: Array.from({length: Math.round(max / step) + 1}, (_, i) => i * step), yd: d,
    xt: [1980, 1990, 2000, 2010, 2020], series: [{name: id === 'MX' ? 'Delivered' : 'Used', color: AQUA, pts: y}], refs: [{y: p.paper, label: `Share on paper: ${nf(p.paper, 1)}`, at: id === 'CA' ? 1986 : 1972, below: id === 'CA' || id === 'MX'}],
    fmt: v => nf(v, 2), when: v => v, aria: `Line chart of ${p.name}’s ${id === 'MX' ? 'deliveries' : 'use'} each year from ${y[0][0]} to ${y1} against its share of ${nf(p.paper, 1)} million acre-feet.`});
  $('#use-n').innerHTML = {lower: 'Use of the main river only. Water from the state’s own tributaries and wells is not charged to this share.', upper: `Reclamation’s provisional figures, all sources. Evaporation from Lake Powell and other shared reservoirs is not included.`,
    mexico: 'Deliveries counted toward the treaty. In wet years Mexico may be given up to 1.7 million. Since 2020 it has taken cuts and left some water in Lake Mead.'}[p.basin];
  table('use', ['Year', 'Million acre-feet', 'Part of share'], y.map(([a, v]) => [a, dash(v), v == null ? '–' : nf(100 * v / p.paper) + '%']).reverse());
}
useChart('CA'); $('#use-seg').onclick = e => { const b = e.target.closest('button'); if (b) useChart(b.dataset.p); };
{
  const t = law.ten.v.map((v, i) => [law.ten.y0 + i, v]);
  chart('ten', {x: [t[0][0] - 1, last(t)[0] + 1], y: [60, 160], yt: [60, 80, 100, 120, 140, 160], xt: [1940, 1960, 1980, 2000, 2020], series: [{name: 'Ten-year total', color: AQUA, pts: t}],
    refs: [{y: 82.5, label: 'With half of Mexico’s water: 82.5', at: 1933}, {y: 75, label: 'In the Compact: 75', below: true, at: 1933}], fmt: maf, when: y => `${y - 9} to ${y}`,
    aria: 'Line chart of the flow at Lee Ferry added up over ten years, from 1931, against the 75 and 82.5 million acre-feet lines.'});
  table('ten', ['Ten years ending', 'Total'], t.map(([y, v]) => [y, nf(v, 1)]).reverse());
}

// the timeline: a strip of dots by kind of law, and a card for the one chosen
const KIND = {states: 'Deals among states', congress: 'Acts of Congress', court: 'Court rulings', rules: 'Operating rules', mexico: 'With Mexico', tribes: 'Tribal rights', use: 'On the ground'};
let ev = events.findIndex(e => e.y === 1922), tlDraw;
{
  const box = $('#tl'), kinds = ['states', 'congress', 'court', 'rules', 'mexico', 'tribes', 'use'];
  const draw = tlDraw = () => {
    const W = Math.max(280, box.clientWidth), L = W < 420 ? 112 : 128, R = 12, row = 27, T = 6, H = T + row * kinds.length + 24, X = y => L + 8 + (y - 1865) / (2027 - 1865) * (W - L - R - 8), Y = k => T + row * (kinds.indexOf(k) + .5);
    let s = '';
    for (const y of [1880, 1900, 1920, 1940, 1960, 1980, 2000, 2020]) if (W > 420 || y % 40 === 0) s += `<line x1="${X(y)}" x2="${X(y)}" y1="${T}" y2="${H - 22}" stroke="#1d2624"/><text x="${X(y)}" y="${H - 5}" text-anchor="middle">${y}</text>`;
    for (const k of kinds) s += `<line x1="${L}" x2="${W - R}" y1="${Y(k)}" y2="${Y(k)}" stroke="#2d3835"/><text x="0" y="${Y(k) + 4}">${KIND[k]}</text>`;
    const order = events.map((e, i) => i).sort((a, b) => (a === ev) - (b === ev));
    for (const i of order) { const e = events[i], on = i === ev; s += `<g class="ev" data-i="${i}" role="button" tabindex="0" aria-label="${e.y}: ${e.h}"${on ? ' aria-current="true"' : ''}><title>${e.y}: ${e.h}</title><circle class="hit" cx="${X(e.y)}" cy="${Y(e.t)}" r="12" fill="transparent"/><circle cx="${X(e.y)}" cy="${Y(e.t)}" r="${on ? 8 : 5.5}" fill="${on ? '#e9a24a' : '#94a19a'}" stroke="#0c100f" stroke-width="2"/></g>`; }
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="group" aria-label="Timeline of the Law of the River, 1868 to 2026">${s}</svg>`;
  };
  $('#evl').innerHTML = events.map((e, i) => `<li><button data-i="${i}"><b>${e.y}</b><span>${e.h}</span></button></li>`).join('');
  let w = 0; new ResizeObserver(() => { if (box.clientWidth !== w) { w = box.clientWidth; draw(); } }).observe(box);
}
function pick(i, focus) {
  ev = Math.max(0, Math.min(events.length - 1, i)); const e = events[ev], a = ([t, u]) => `<a href="${u}">${t}</a>`; tlDraw();
  $('#card').innerHTML = `<div class="yr">${e.y}</div><h3>${e.h}</h3><p>${e.p}</p><div class="foot"><span>${a(e.src)}${e.src2 ? ', ' + a(e.src2) : ''}</span><span class="nav"><button data-d="-1"${ev ? '' : ' disabled'}>Earlier</button><button data-d="1"${ev < events.length - 1 ? '' : ' disabled'}>Later</button></span></div>`;
  if (focus) { const b = $(`#card [data-d="${focus}"]`); (b.disabled ? $('#card button:enabled') : b).focus({preventScroll: true}); }
  showEvent();
}
let showEvent = () => {};   // the map takes this over once it is ready
const chosen = e => { const b = e.target.closest('[data-i]'); return b ? +b.dataset.i : null; };
$('#tl').onclick = e => { const i = chosen(e); if (i != null) pick(i); };
$('#tl').onkeydown = e => { const i = chosen(e); if (i != null && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(i); $(`#tl [data-i="${i}"]`).focus(); } };
$('#evl').onclick = e => { const i = chosen(e); if (i != null) { pick(i); $('#timeline').scrollIntoView(); } };
$('#card').onclick = e => { const b = e.target.closest('[data-d]'); if (b) pick(ev + +b.dataset.d, b.dataset.d); };
pick(ev);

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

// ---------- canals and tunnels ----------
// id: name, who gets the water, note under the chart, text above the chart
const DRAWS = {
  aac: ['All-American Canal', 'Imperial Irrigation District, Coachella Valley Water District', 'Measured below Pilot Knob, near Yuma.', 'Imperial and Coachella hold some of the oldest rights on the lower river. Their draw has eased since 2003, when they agreed to save water and sell it to San Diego and other cities, and again since 2023, when the federal government began paying for more.'],
  mex: ['Mexico, at Morelos Dam', 'Irrigation District 014, Mexicali, Tecate, Tijuana', 'Deliveries counted toward the treaty. In wet years Mexico may be given up to 1.7 million. Flood water that reached the border is left out.', 'The treaty of 1944 promises Mexico 1.5 million acre-feet a year. Mexico has taken less since 2020 under agreements on shortage and on saving water in Lake Mead.'],
  cap: ['Central Arizona Project', 'Phoenix, Tucson, central Arizona farms and tribes', 'Measured at the intake on Lake Havasu.', 'The canal to Phoenix and Tucson started in 1985 and reached about 1.5 million acre-feet a year. Under the 2022 shortage it dropped by almost 30% in one year.'],
  cra: ['Colorado River Aqueduct', 'Metropolitan Water District: Los Angeles, San Diego and 24 other agencies', 'Measured at the intake on Lake Havasu to 2021, then from Reclamation’s accounts.', 'The aqueduct to Southern California ran nearly full into 2002, partly on water that Arizona was not yet using. It was cut back in 2003 and has swung up and down since.'],
  pvid: ['Palo Verde Canal', 'Palo Verde Irrigation District, around Blythe', 'Water diverted. More than half of it drains back to the river.', 'Palo Verde’s right dates from 1877, the oldest of California’s large ones. Its draw has fallen as Metropolitan pays farmers to leave some fields dry.'],
  gila: ['Gila Gravity Main Canal', 'Wellton-Mohawk, Yuma Mesa and other Arizona farm districts near Yuma', 'Water diverted. Some of it drains back to the river.', 'This canal leaves the Arizona side of Imperial Dam and feeds the winter vegetable fields around Yuma.'],
  crit: ['Colorado River Indian Reservation canal', 'Colorado River Indian Tribes, around Parker', 'Water diverted. Some of it drains back to the river.', 'The tribes hold one of the largest rights on the lower river and one of the oldest, from 1865. In Arizona they farm around Parker.'],
  snwa: ['Las Vegas intake, Lake Mead', 'Southern Nevada Water Authority: Las Vegas, Henderson, North Las Vegas', '', '']};
const drawKeys = Object.keys(DRAWS).sort((a, b) => mov.recent[b] - mov.recent[a]);
$('#draws').innerHTML = drawKeys.map(k => `<li><button data-d="${k}"><span>${DRAWS[k][0]}<small>${DRAWS[k][1]}</small></span><span class="bar"><i style="width:${100 * mov.recent[k] / mov.recent.aac}%"></i></span><span class="n">${nf(mov.recent[k], 1)}</span></button></li>`).join('');
$('#draw-seg').innerHTML = drawKeys.filter(k => DRAWS[k][3]).map(k => `<button data-d="${k}" aria-pressed="false">${{aac: 'All-American', mex: 'Mexico', cap: 'Central Arizona', cra: 'Southern California', pvid: 'Palo Verde', gila: 'Gila Gravity', crit: 'Colorado River tribes'}[k]}</button>`).join('');
function drawChart(k) {
  const s = mov.flow[k], y = s.v.map((v, i) => [s.y0 + i, v]), hi = Math.max(...s.v.filter(v => v != null)), step = [.2, .5, 1].find(q => hi * 1.05 / q <= 7), max = Math.ceil(hi * 1.05 / step) * step, y1 = last(y)[0];
  $$('#draw-seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.d === k));
  $('#draw-t').textContent = DRAWS[k][0]; $('#draw-n').textContent = DRAWS[k][2]; $('#draw-p').textContent = DRAWS[k][3];
  chart('draw', {x: [y[0][0] - 1, y1 + 1], y: [0, max], yt: Array.from({length: Math.round(max / step) + 1}, (_, i) => i * step), yd: step < 1 ? 1 : 0, xt: [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020].filter(t => t > y[0][0]),
    series: [{name: k === 'mex' ? 'Delivered' : 'Taken', color: AQUA, pts: y}], fmt: v => nf(v, 2), when: v => v, aria: `Line chart of the water taken by ${DRAWS[k][0]} each year from ${y[0][0]} to ${y1}.`});
  table('draw', ['Year', 'Million acre-feet'], y.map(([a, v]) => [a, dash(v)]).reverse());
}
drawChart('cap'); $('#draw-seg').onclick = e => { const b = e.target.closest('button'); if (b) drawChart(b.dataset.d); };
{
  const kt = v => nf(v), rows = ids => mov.tunnelUse.filter(t => ids(t.id)).map(t => `<tr><td>${t.name}<small>${t.to}</small></td><td>${t.built ?? '–'}</td><td>${kt(t.kaf)}</td><td><small>${t.years}</small></td></tr>`).join('');
  const west = ['strawberry', 'duchesne', 'sjc'], head = '<thead><tr><th></th><th>Built</th><th>Carries</th><th>Average of</th></tr></thead>';
  $('#t-front').innerHTML = head + `<tbody>${rows(i => !west.includes(i))}</tbody>`; $('#t-west').innerHTML = head + `<tbody>${rows(i => west.includes(i))}</tbody>`;
  const E = mov.exports, ey = E.all.v.map((_, i) => E.all.y0 + i), of = f => ey.map((y, i) => [y, f(i)]);
  chart('exp', {stack: true, sum: 'All', x: [ey[0], last(ey)], y: [0, 1.2], yt: [0, .2, .4, .6, .8, 1, 1.2], yd: 1, xt: [1980, 1990, 2000, 2010, 2020],
    series: [{name: 'Colorado', color: BLUE, pts: of(i => E.CO.v[i])}, {name: 'New Mexico', color: ORANGE, pts: of(i => E.NM.v[i])}, {name: 'Utah and Wyoming', color: AQUA, pts: of(i => E.UT.v[i] + E.WY.v[i])}],
    fmt: v => nf(v, 2), when: v => v, aria: 'Stacked area chart of water sent out of the Upper Basin by Colorado, New Mexico, and Utah with Wyoming, 1971 to 2025.'});
  table('exp', ['Year', 'Colorado', 'New Mexico', 'Utah', 'Wyoming', 'All'], ey.map((y, i) => [y, ...['CO', 'NM', 'UT', 'WY', 'all'].map(k => nf(E[k].v[i], 3))]).reverse());
}

$('#res').innerHTML = res.map((r, i) => `<li><button data-i="${i}"><span>${r.name}${r.cap ? '' : '*'}</span><span class="bar"><i style="width:${Math.min(100, r.pct)}%"></i></span><span class="n">${r.pct}%</span><span class="m">${nf(r.af / 1000)}</span></button></li>`).join('');

// ---------- who uses it: a flow chart from each state to each use to the largest users ----------
const USEC = {farms: AQUA, cities: BLUE, cap: '#e9a24a', out: ORANGE, evap: '#7f8c86', mexico: '#b48ee8'};
const USEN = {farms: 'Farms', cities: 'Cities and industry', cap: 'Central Arizona Project', out: 'Piped out of the basin', evap: 'Lost from reservoirs', mexico: 'Delivered to Mexico'};
const PARTYN = {CO: 'Colorado', UT: 'Utah', WY: 'Wyoming', NM: 'New Mexico', AZU: 'Arizona (upper)', URES: 'Upper reservoirs', CA: 'California', AZ: 'Arizona', NV: 'Nevada', LRES: 'Lower reservoirs', MX: 'Mexico'};
const PARTYL = {...PARTYN, URES: 'Powell, Flaming Gorge and the Aspinall Unit', LRES: 'Mead, Mohave and Havasu'};
const OTHER = {farms: 'Other farms, mostly upstream', cities: 'Other towns and industry', out: 'Other tunnels and ditches', cap: 'Other'};
const SKN = {iid: 'Imperial Irrigation District', cap: 'Central Arizona Project', mwd: 'Metropolitan Water District', cvwd: 'Coachella Valley W.D.', pvid: 'Palo Verde I.D.', crit: 'Colorado River Indian Tribes', wm: 'Wellton-Mohawk I.D.D.', ycwua: 'Yuma County Water Users', snwa: 'Las Vegas (SNWA)', ymidd: 'Yuma Mesa I.D.D.', fmit: 'Fort Mojave Tribe', yid: 'Yuma I.D.', cbt: 'Colorado-Big Thompson', denver: 'Denver Water', cup: 'Central Utah projects', sjc: 'San Juan-Chama'};
const UORDER = Object.keys(USEN), PORDER = Object.keys(PARTYN).filter(k => usr.flows.some(f => f[0] === k));
const useSum = k => usr.flows.filter(f => f[1] === k).reduce((a, f) => a + f[2], 0);
const ends = [];   // the third column: named users, then what is left of each use
for (const k of ['farms', 'cities', 'cap', 'out']) {
  const us = usr.users.filter(u => u.use === k).sort((a, b) => b.maf - a.maf), left = useSum(k) - us.reduce((a, u) => a + u.maf, 0);
  ends.push(...us.map(u => ({id: u.id, name: u.name, use: k, v: u.maf})));
  if (left > .01) ends.push({id: 'other_' + k, name: OTHER[k], use: k, v: left, other: true});
}
$('#sk-lg').innerHTML = UORDER.map(k => `<span><i class="a" style="background:${USEC[k]}"></i>${USEN[k]}</span>`).join('');
const v2 = v => nf(v, v < 1 ? 2 : 1);
function sankey() {
  const box = $('#c-sankey'), W = Math.max(520, box.clientWidth), H = 680, T = 6, B = 6, NW = 10;
  const x0 = 0, x2 = W - 214, x1 = Math.round(x2 * .47);
  const cols = [PORDER.map(k => ({k, v: usr.flows.filter(f => f[0] === k).reduce((a, f) => a + f[2], 0)})), UORDER.map(k => ({k, v: useSum(k)})), ends.map(e => ({k: e.id, v: e.v, e}))];
  const GAP = [7, 16, 3], k = Math.min(...cols.map((c, i) => (H - T - B - GAP[i] * (c.length - 1)) / c.reduce((a, n) => a + n.v, 0)));
  for (const [i, c] of cols.entries()) {   // stack each column, centred
    const h = c.reduce((a, n) => a + n.v * k, 0) + GAP[i] * (c.length - 1); let y = T + (H - T - B - h) / 2;
    for (const n of c) { n.y = y; n.h = Math.max(1, n.v * k); n.out = n.y; n.in = n.y; y += n.v * k + GAP[i]; }
  }
  const at = (i, key) => cols[i].find(n => n.k === key);
  const band = (xa, ya, xb, yb, h, c, t) => { const m = (xa + xb) / 2; return `<path d="M${xa},${ya.toFixed(1)}C${m},${ya.toFixed(1)} ${m},${yb.toFixed(1)} ${xb},${yb.toFixed(1)}v${h.toFixed(1)}C${m},${(yb + h).toFixed(1)} ${m},${(ya + h).toFixed(1)} ${xa},${(ya + h).toFixed(1)}Z" fill="${c}" fill-opacity=".42"><title>${t}</title></path>`; };
  let s = '';
  for (const p of cols[0]) for (const u of UORDER) {   // state to use, in the order of the uses on the right
    const f = usr.flows.filter(q => q[0] === p.k && q[1] === u).reduce((a, q) => a + q[2], 0); if (!f) continue;
    const a = p, b = at(1, u), h = f * k; s += band(x0 + NW, a.out, x1, b.in, h, USEC[u], `${PARTYL[p.k]}, ${USEN[u].toLowerCase()}: ${v2(f)} million acre-feet a year`); a.out += h; b.in += h;
  }
  for (const n of cols[2]) { const a = at(1, n.e.use), h = n.v * k; s += band(x1 + NW, a.out, x2, n.y, h, USEC[n.e.use], `${n.e.name}: ${v2(n.v)} million acre-feet a year`); a.out += h; }
  for (const [i, c] of cols.entries()) for (const n of c) s += `<rect x="${[x0, x1, x2][i]}" y="${n.y.toFixed(1)}" width="${NW}" height="${n.h.toFixed(1)}" fill="${i === 0 ? '#c9d1cc' : USEC[i === 1 ? n.k : n.e.use]}"/>`;
  const spread = (ls, lo, hi, gap) => {   // labels in order, at least gap apart, kept inside the chart
    for (let i = 1; i < ls.length; i++) ls[i].ly = Math.max(ls[i].ly, ls[i - 1].ly + gap);
    if (ls.length && last(ls).ly > hi) { last(ls).ly = hi; for (let i = ls.length - 2; i >= 0; i--) ls[i].ly = Math.min(ls[i].ly, ls[i + 1].ly - gap); }
    for (const l of ls) l.ly = Math.max(lo, l.ly);
  };
  const lab = (x, n, name, v, two) => { const lead = Math.abs(n.ly - (n.y + n.h / 2)) > 3, y = n.ly + (two ? -3 : 4);
    return (lead ? `<path d="M${x},${(n.y + n.h / 2).toFixed(1)}L${x + 4},${n.ly.toFixed(1)}" stroke="#5d6b65" fill="none"/>` : '') +
      `<text class="n" x="${x + 6}" y="${y.toFixed(1)}" stroke="#0c100f" stroke-width="3.5" paint-order="stroke">${name}${two ? `<tspan class="v" x="${x + 6}" dy="15">` : ' <tspan class="v" dx="2">'}${v2(n.v)}</tspan></text>`; };
  cols[0].forEach(n => n.ly = n.y + n.h / 2); spread(cols[0], T + 6, H - B - 4, 15);
  for (const n of cols[0]) s += lab(x0 + NW, n, PARTYN[n.k], n.v);
  for (const n of cols[1]) { n.ly = n.y + n.h / 2; s += lab(x1 + NW, n, USEN[n.k], n.v, true); }
  cols[2].forEach(n => n.ly = n.y + n.h / 2); spread(cols[2], T + 6, H - B - 4, 14.5);
  for (const n of cols[2]) s += lab(x2 + NW, n, n.e.other ? n.e.name : SKN[n.e.id] || n.e.name, n.v);
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Flow chart: water used from the Colorado River, from each state to each use and on to the largest users, ${uy}. The same figures are in the table below.">${s}</svg>`;
}
sankey(); { let w = $('#c-sankey').clientWidth; new ResizeObserver(() => { const b = $('#c-sankey'); if (b.clientWidth !== w) { w = b.clientWidth; sankey(); } }).observe($('#c-sankey')); }
table('sankey', ['From', 'Use', 'Million acre-feet a year'], [...usr.flows].sort((a, b) => PORDER.indexOf(a[0]) - PORDER.indexOf(b[0]) || UORDER.indexOf(a[1]) - UORDER.indexOf(b[1])).map(f => [PARTYL[f[0]], USEN[f[1]], nf(f[2], 3)]));
const STATE = {CA: 'California', AZ: 'Arizona', NV: 'Nevada', CO: 'Colorado', UT: 'Utah', NM: 'New Mexico'};
$('#users-list').innerHTML = usr.users.map(u => `<li><button data-u="${u.id}"><span>${u.name}<small>${u.kind}, ${STATE[u.party]}. ${u.what}</small></span><span class="bar"><i style="width:${100 * u.maf / usr.users[0].maf}%;background:${USEC[u.use]}"></i></span><span class="n">${v2(u.maf)}</span></button></li>`).join('');

// ---------- map ----------
if (!window.ol || !window.proj4) { $('#key').innerHTML = '<b>The map could not be loaded</b>The text and charts still work.'; return; }
// Albers Equal Area Conic centred on the basin. map.json is already in these metres; points come as longitude and latitude.
proj4.defs('BASIN', geo.crs); ol.proj.proj4.register(proj4);
const XY = (lon, lat) => proj4('BASIN', [lon, lat]);
const boxOf = ([[w, s], [e, n]]) => ol.extent.boundingExtent([0, .25, .5, .75, 1].flatMap(t => [XY(w + t * (e - w), s), XY(w + t * (e - w), n), XY(w, s + t * (n - s)), XY(e, s + t * (n - s))]));
const small = matchMedia('(max-width:900px)'), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
await Promise.race([Promise.all(['500 13px', '600 13px', 'italic 600 13px'].map(f => document.fonts.load(f + ' "IBM Plex Sans Condensed"')).concat(document.fonts.load('19px "IM Fell English"'), document.fonts.load('500 14px "IBM Plex Mono"'))), new Promise(r => setTimeout(r, 2500))]).catch(() => {});

const {Style, Fill, Stroke, Circle, Icon, Text} = ol.style, INK = '#e4e8e2', MUTED = '#94a19a', BG = '#0c100f', WATER = '#8fc1f7';
const fmtJ = new ol.format.GeoJSON(), layers = {};
const feats = k => fmtJ.readFeatures(geo[k]);
const pts = (d, p) => d.map((r, i) => new ol.Feature({geometry: new ol.geom.Point(XY(r.lon, r.lat)), i, ...p(r)}));
const add = (id, features, style, o = {}) => layers[id] = new ol.layer.Vector({source: new ol.source.Vector({features}), style, updateWhileAnimating: true, updateWhileInteracting: true, ...o});
const fill = (c, stroke) => new Style({fill: new Fill({color: c}), ...(stroke ? {stroke} : {})});
const line = (color, width, more) => new Style({stroke: new Stroke({color, width, lineCap: 'round', lineJoin: 'round', ...more})});
// t runs from 0 with the whole basin in view to 1 with a single reservoir in view
const near = r => Math.max(0, Math.min(1, Math.log2(2400 / r) / 4)), mix = (a, b, r) => a + (b - a) * near(r);

const WEB = 20037508.342789244, RZ = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13];   // USGS serves no level 9 relief tiles
const relief = new ol.layer.Tile({className: 'relief', source: new ol.source.XYZ({tileGrid: new ol.tilegrid.TileGrid({origin: [-WEB, WEB], resolutions: RZ.map(z => WEB / 128 / 2 ** z)}),
  tileUrlFunction: ([i, x, y]) => `https://basemap.nationalmap.gov/arcgis/rest/services/USGSShadedReliefOnly/MapServer/tile/${RZ[i]}/${y}/${x}`, crossOrigin: 'anonymous',
  attributions: 'Rivers and lakes: USGS National Hydrography Dataset. Basins: USGS Watershed Boundary Dataset. Relief: USGS The National Map. States: Census Bureau, Natural Earth'})});
const ctx = Object.fromEntries(feats('context').map(f => [f.get('kind'), f]));
add('sea', [ctx.sea], fill('#101c26'));
const tint = {upper: ['rgba(57,135,229,.24)', BLUE], lower: ['rgba(217,89,38,.22)', ORANGE]};
add('fill-basin', feats('basins'), f => fill(tint[f.get('basin')][0]));
const RAMP = [[0, 0x13, 0x24, 0x3a], [1, 0x1f, 0x4a, 0x80], [2, 0x2f, 0x70, 0xbf], [3.5, 0x4f, 0x97, 0xea]];
const ramp = v => { let i = 1; while (i < 3 && v > RAMP[i][0]) i++; const a = RAMP[i - 1], b = RAMP[i], t = Math.min(1, (v - a[0]) / (b[0] - a[0])); return `rgba(${[1, 2, 3].map(k => Math.round(a[k] + (b[k] - a[k]) * t))},.88)`; };
add('fill-origin', feats('subbasins'), f => { const v = flow.origin[f.get('huc4')]; return fill(v == null ? 'rgba(59,68,65,.88)' : v < 0 ? 'rgba(90,53,36,.92)' : ramp(v), new Stroke({color: BG, width: 2})); });
add('context', [ctx.state, ctx.nation], f => line(f.get('kind') === 'nation' ? '#a3afa9' : '#6d7b75', f.get('kind') === 'nation' ? 1.4 : 1, {lineDash: f.get('kind') === 'nation' ? [9, 3, 2, 3] : [4, 3], lineCap: 'butt'}));
add('line-basin', feats('basins'), f => line(tint[f.get('basin')][1], 1.5));
const riverStyle = (f, r) => f.get('cls') < 1 ? line('#7aa9dc', mix(.75, 1.3, r)) : line(WATER, f.get('cls') * mix(.75, 1.7, r) + .15);
const lakeStyle = (f, r) => fill(WATER, r > 900 ? new Stroke({color: WATER, width: .5}) : null);
const riverF = feats('rivers').sort((a, b) => a.get('cls') - b.get('cls')), lakeF = feats('lakes'), COLO = riverF.find(f => f.get('name') === 'Colorado River');
const onMain = f => ['Lake Powell', 'Lake Mead', 'Lake Mohave', 'Lake Havasu'].includes(f.get('name'));
add('rivers', riverF.filter(f => f !== COLO), riverStyle);
add('lakes', lakeF.filter(f => !onMain(f)), lakeStyle);
add('main', [COLO, ...lakeF.filter(onMain)], (f, r) => (f === COLO ? riverStyle : lakeStyle)(f, r));
add('divide', feats('divide'), line('#e9a24a', 3, {lineDash: [8, 6], lineCap: 'butt'}));
const dot = (rad, c, stroke, w) => new Style({image: new Circle({radius: rad, fill: new Fill({color: c}), stroke: new Stroke({color: stroke, width: w})})});
const size = (k, r) => mix(4 + 7.4 * k, 6 + 16 * k, r);
const big = (a, b) => b.get('k') - a.get('k');
add('gages', pts(gages, g => ({k: Math.sqrt(ten(g))})).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(0,168,136,.8)', BG, 1.5));
// A reservoir is a cup: its face is sized by what the reservoir can hold, and water stands in it to the percentage it holds now.
// It stands on its reservoir, so that Lake Mohave's cup, just downstream, is clear of Lake Mead's.
const cupBox = rad => [1.8, 2.1].map(k => Math.round(rad * k * (small.matches ? .8 : 1))), cups = new Map(), WATERLINE = '#a9d0fb';
function cup(w, h, pct) {   // the drawing, kept for each size
  const id = w + ':' + h + ':' + pct; if (cups.has(id)) return cups.get(id);
  const D = 3, c = document.createElement('canvas'), g = c.getContext('2d'), m = 2, lw = w > 30 ? 2 : 1.5, t = w * .1; c.width = (w + 2 * m) * D; c.height = (h + 2 * m) * D;
  g.scale(D, D); g.translate(m, m);
  const side = y => t * y / h, q = Math.min(w * .12, 6);   // how far the wall leans in at depth y; the rounding of the foot
  const wall = () => { g.moveTo(0, 0); g.lineTo(side(h - q), h - q); g.quadraticCurveTo(t, h, t + q, h); g.lineTo(w - t - q, h); g.quadraticCurveTo(w - t, h, w - side(h - q), h - q); g.lineTo(w, 0); };
  g.beginPath(); wall(); g.closePath(); g.fillStyle = 'rgba(12,16,15,.72)'; g.fill();
  const y = h * (1 - Math.min(100, pct) / 100);
  g.save(); g.clip(); g.fillStyle = BLUE; g.fillRect(0, y, w, h - y); g.fillStyle = WATERLINE; g.fillRect(0, y, w, w > 30 ? 2 : 1); g.restore();
  g.beginPath(); wall(); g.lineJoin = g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = lw; g.stroke();
  cups.set(id, c); return c;
}
add('cups', pts(res, r => ({k: Math.sqrt((r.cap || r.top) / 1e6), pct: r.pct})).sort(big), (f, r) => {
  const [w, h] = cupBox(size(f.get('k'), r)), pct = f.get('pct'), fs = Math.min(17, Math.round(w * .28)), top = h * (1 - Math.min(100, pct) / 100);
  return new Style({image: new Icon({img: cup(w, h, pct), scale: 1 / 3, anchor: [.5, 1]}),
    ...(w > 36 ? {text: new Text({text: pct + '%', font: `500 ${fs}px "IBM Plex Mono"`, fill: new Fill({color: '#fff'}), offsetY: (top > fs * 1.8 ? top - fs * .75 : top + fs) - h})} : {})});
});

add('share-paper', pts(law.parties.filter(p => p.lon), p => ({k: Math.sqrt(p.paper), p})).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(12,16,15,.45)', INK, 1.5));
add('share-use', pts(law.parties.filter(p => p.lon), p => ({k: Math.sqrt(p.recent), p})).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(0,168,136,.9)', BG, .01));
add('tribes', TRIBES.map(t => new ol.Feature({geometry: new ol.geom.Point(XY(t[3], t[4])), k: Math.sqrt(t[1] / 1e5), t})).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(0,168,136,.85)', BG, 1.5));
add('marks', [], dot(5.5, '#e9a24a', BG, 2));

// Canals and tunnels: wider where they carry more, with a circle where a canal takes its water in or a tunnel lets it out.
const GOLD = '#e9a24a', movF = k => fmtJ.readFeatures(mov[k]), carry = {...mov.recent, coach: mov.users.cvwd.recent / 1e6, ...Object.fromEntries(mov.tunnelUse.map(t => [t.id, t.kaf / 1000]))};
add('feeders', movF('feeders'), (f, r) => line(WATER, mix(.6, 1.7, r)));
const pipe = (f, r) => { const w = Math.max(1.6, 2.3 * (carry[f.get('id')] || 0)) * mix(.8, 1.6, r); return [line(BG, w + 2), line(GOLD, w)]; };
add('canals', movF('canals'), pipe); add('tunnels', movF('tunnels'), pipe);
const spot = (k, at, v) => new ol.Feature({geometry: new ol.geom.Point(XY(...at)), k: Math.sqrt(v), d: k});
add('draws', drawKeys.map(k => spot(k, mov.at[k], mov.recent[k])).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(233,162,74,.85)', BG, 1.5));
add('users', usr.users.map(u => new ol.Feature({geometry: new ol.geom.Point(XY(u.lon, u.lat)), k: Math.sqrt(u.maf), u})).sort(big), (f, r) => dot(size(f.get('k'), r), USEC[f.get('u').use] + 'd9', BG, 1.5));
add('outs', mov.tunnelUse.filter(t => mov.outlets[t.id]).map(t => spot(t.id, mov.outlets[t.id], t.kaf / 1000)).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(233,162,74,.85)', BG, 1.5));

add('seniors', SENIORS.map(r => new ol.Feature({geometry: new ol.geom.Point(XY(r[4], r[5])), s: r})), dot(6, GOLD, BG, 2));

// The rights are drawn straight into the pixels of their own canvas: 184,000 points are too many for a vector layer.
// Claims go underneath. While the years play, the newest points are white.
const rightsAt = {n: 0};
layers.rights = new ol.layer.Layer({className: 'rights', render: fs => {
  const c = rightsAt.canvas || (rightsAt.canvas = Object.assign(document.createElement('canvas'), {className: 'rights'})), pr = fs.pixelRatio, W = Math.round(fs.size[0] * pr), H = Math.round(fs.size[1] * pr);
  c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none';
  if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
  const g = c.getContext('2d'); if (!rightsAt.x) { g.clearRect(0, 0, W, H); return c; }
  const img = g.createImageData(W, H), px = new Uint32Array(img.data.buffer), r = fs.viewState.resolution / pr, [cx, cy] = fs.viewState.center;
  const kx = rts.step / r, ky = rts.step / r, ox = (rts.x - cx) / r + W / 2, oy = H / 2 - (rts.y - cy) / r, d = Math.max(2, Math.round(mix(small.matches ? 1.3 : 1.7, 5, fs.viewState.resolution) * pr));
  const upto = rts.upto[race.y - rts.y0], fresh = race.playing && race.y > rts.y0 ? rts.upto[Math.max(0, race.y - rts.y0 - 2)] : upto, {x, y, k} = rightsAt;
  const paint = (i, col) => { const a = Math.round(ox + x[i] * kx - d / 2), b = Math.round(oy - y[i] * ky - d / 2); if (a < 0 || b < 0 || a + d > W || b + d > H) return; for (let q = 0; q < d; q++) for (let p = 0, o = (b + q) * W + a; p < d; p++) px[o + p] = col; };
  if (race.on[2]) for (let i = 0; i < fresh; i++) if (k[i] === 2) paint(i, rightsAt.col[2]);
  for (let i = 0; i < fresh; i++) if (k[i] !== 2 && race.on[k[i]]) paint(i, rightsAt.col[k[i]]);
  for (let i = fresh; i < upto; i++) if (race.on[k[i]]) paint(i, 0xffe2e8e4);
  g.putImageData(img, 0, 0); return c;
}});
rightsAt.col = RKIND.map(([c], i) => { const n = parseInt(c.slice(1), 16); return ((i === 2 ? 0xd0 : 0xf0) << 24 | (n & 255) << 16 | (n >> 8 & 255) << 8 | n >> 16) >>> 0; });
race.draw = () => layers.rights.changed();
fetch('data/rights.bin', {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error('rights'); return r.arrayBuffer(); }).then(b => {
  const v = new DataView(b), n = b.byteLength / 5; rightsAt.x = new Uint16Array(n); rightsAt.y = new Uint16Array(n); rightsAt.k = new Uint8Array(n);
  for (let i = 0; i < n; i++) { rightsAt.x[i] = v.getUint16(i * 5, true); rightsAt.y[i] = v.getUint16(i * 5 + 2, true); rightsAt.k[i] = v.getUint8(i * 5 + 4); }
  rightsAt.n = n; layers.rights.changed();
}).catch(() => { VIEWS.rights.key = '<b>The rights could not be loaded</b>Reload the page to try again.'; if (view === 'rights') $('#key').innerHTML = VIEWS.rights.key; });
function rightsHTML([mx, my]) {   // what is at a clicked spot, for the year on the slider
  if (!rightsAt.x) return null; const r = map.getView().getResolution() * 5 / rts.step, qx = (mx - rts.x) / rts.step, qy = (my - rts.y) / rts.step, got = [], upto = rts.upto[race.y - rts.y0];
  for (let i = 0; i < upto; i++) if (Math.abs(rightsAt.x[i] - qx) < r && Math.abs(rightsAt.y[i] - qy) < r && race.on[rightsAt.k[i]]) got.push(i);
  if (!got.length) return null; const yearOf = i => { let a = 0, b = rts.upto.length - 1; while (a < b) { const m = a + b >> 1; rts.upto[m] > i ? b = m : a = m + 1; } return rts.y0 + a; };
  const when = i => yearOf(i) === rts.y0 ? rts.y0 + ' or earlier' : yearOf(i), num = [0, 1, 2].map(q => got.filter(i => rightsAt.k[i] === q).length);
  return `<b>${got.length === 1 ? 'One right here' : nf(got.length) + ' rights at or near this spot'}</b><br>${got.length === 1 ? 'Dated ' + when(got[0]) : 'Oldest: ' + when(got[0]) + '. Newest by ' + race.y + ': ' + yearOf(last(got))}${num.map((v, q) => v ? `<br>${RKIND[q][1]}${got.length > 1 ? ': ' + nf(v) : ''}` : '').join('')}`;
}

// Labels. The story's own come first; places are dropped where they would touch one.
const LAB = {
  lees: [-111.59, 36.865, 'Lees Ferry', '', 'left'], canyon: [-112.6, 36.2, 'Grand Canyon', 'st', 'top'],
  upper: [-109.4, 41.35, 'Upper Basin', 'big', 'center'], lower: [-111.3, 34.45, 'Lower Basin', 'big', 'center'],
  delta: [-114.6, 31.5, 'Gulf of California\nand the old delta', 'st', 'left'], glen: [-111.484, 36.937, 'Glen Canyon Dam', '', 'right'],
  hoover: [-114.74, 36.015, 'Hoover Dam', '', 'left'], imperial: [-114.47, 32.884, 'Imperial Dam', '', 'left'], border: [-114.72, 32.719, 'Mexico border', '', 'right']};
for (const [k, id] of [['lees', '09380000'], ['hoover', '09421500'], ['imperial', '09429490'], ['border', '09522000']]) {
  const g = gages.find(x => x.id === id); LAB['g_' + k] = [LAB[k][0], LAB[k][1], LAB[k][2], '', LAB[k][4], nf(ten(g), 1), Math.sqrt(ten(g))];
}
for (const p of law.parties) if (p.lon) LAB['s' + p.id] = [p.lon, p.lat, p.name, '', {CA: 'bottom', MX: 'right'}[p.id] || 'left', `${nf(p.recent, 1)} of ${nf(p.paper, 1)}`, Math.sqrt(p.paper)];
TRIBES.forEach((t, i) => LAB['t' + i] = [t[3], t[4], t[0], '', i === 2 ? 'right' : 'left', nf(t[1]), Math.sqrt(t[1] / 1e5)]);
events.forEach((e, i) => (e.at || []).forEach(([t, x, y, a], j) => LAB[`e${i}_${j}`] = [x, y, t, '', a || 'left']));
const DLAB = {aac: ['All-American Canal', 'bottom'], cap: ['Central Arizona Project', 'left'], cra: ['Colorado River Aqueduct', 'right'], pvid: ['Palo Verde Canal', 'right'], gila: ['Gila Gravity Main Canal', 'left'], crit: ['Colorado River Indian Reservation', 'left'], snwa: ['Las Vegas', 'right'], mex: ['Mexico', 'left']};
for (const k in DLAB) LAB['d_' + k] = [...mov.at[k], DLAB[k][0], '', DLAB[k][1], nf(mov.recent[k], 1), Math.sqrt(mov.recent[k]) * (k === 'cra' ? 1.7 : 1)];
const TLAB = {adams: 'left', moffat: 'left', roberts: 'left', homestake: 'right', boustead: 'left', twin: 'left', hoosier: 'left', strawberry: 'left', duchesne: 'left', sjc: 'left'};
for (const t of mov.tunnelUse) if (TLAB[t.id]) LAB['x_' + t.id] = [...mov.outlets[t.id], t.name.replace(/,.*/, '').replace('San Juan-Chama tunnels', 'San Juan-Chama'), '', TLAB[t.id], nf(t.kaf), Math.sqrt(t.kaf / 1000) * (t.id === 'homestake' ? 2.2 : 1)];
Object.assign(LAB, {x_co: [-105.35, 39.75, 'Front Range', '', 'left', nf(exAvg('CO'), 1)], x_ut: [-111.4, 40.3, 'Wasatch Front', '', 'right', nf(exAvg('UT'), 1)], x_nm: [-106.55, 36.85, 'Rio Grande', '', 'left', nf(exAvg('NM'), 1)]});
const ULAB = {iid: ['Imperial', 'left'], cap: ['Central Arizona Project', 'left'], mwd: ['Metropolitan', 'left'], cvwd: ['Coachella Valley', 'right'], pvid: ['Palo Verde', 'left'], crit: ['Colorado River Indian Tribes', 'left'],
  wm: ['Wellton-Mohawk', 'top'], ycwua: ['Yuma County', 'right'], snwa: ['Southern Nevada', 'left'], ymidd: ['Yuma Mesa', 'bottom'], fmit: ['Fort Mojave', 'left'], yid: ['Yuma I.D.', 'top'],
  cbt: ['Colorado-Big Thompson', 'right'], denver: ['Denver Water', 'right'], cup: ['Central Utah', 'right'], sjc: ['San Juan-Chama', 'left']};
for (const u of usr.users) LAB['u_' + u.id] = [u.lon, u.lat, (ULAB[u.id] || [u.name])[0], '', (ULAB[u.id] || [, 'left'])[1], v2(u.maf), Math.sqrt(u.maf)];
SENIORS.forEach((r, i) => LAB['r' + i] = [r[4], r[5], r[1].replace(' Irrigation District', '').replace(', ', ',\n'), '', r[6], String(r[0])]);
LAB.nodates = [-108.05, 36.3, 'New Mexico:\nno dates', 'st', 'center'];
const ORI = {1401: [-106.9, 39.75], 1402: [-107.4, 38.5], 1403: [-108.75, 38.1], 1404: [-109.3, 41.8], 1405: [-107.9, 40.35], 1406: [-110.3, 39.7], 1407: [-111.35, 38.15], 1408: [-108.6, 36.6], 1502: [-110.3, 35.3], 1501: [-113.6, 36.3], 1503: [-113.55, 34.75]};
for (const k in ORI) LAB['o' + k] = [...ORI[k], '', '', 'center', nf(flow.origin[k], 1).replace('-', '−')];
const oriKeys = Object.keys(ORI).map(k => 'o' + k);
// a fourth value puts the name left of its dot: above it, Phoenix would hide the stream that joins Lake Pleasant to the Gila
const PLACES = [[-107.6, 43.0, 'WYOMING'], [-111.7, 39.3, 'UTAH'], [-105.9, 38.9, 'COLORADO'], [-116.6, 39.3, 'NEVADA'], [-111.9, 34.9, 'ARIZONA'], [-106.4, 34.2, 'NEW MEXICO'], [-117.6, 35.6, 'CALIFORNIA'], [-112.2, 30.6, 'SONORA'], [-113.4, 43.3, 'IDAHO'],
  [-104.99, 39.74, 'Denver'], [-111.89, 40.76, 'Salt Lake City'], [-115.14, 36.17, 'Las Vegas'], [-112.07, 33.45, 'Phoenix', 'left'], [-110.97, 32.22, 'Tucson'], [-118.24, 34.05, 'Los Angeles'], [-117.16, 32.72, 'San Diego'], [-106.65, 35.08, 'Albuquerque'],
  [-108.55, 39.06, 'Grand Junction'], [-111.65, 35.2, 'Flagstaff'], [-114.62, 32.69, 'Yuma'], [-115.45, 32.62, 'Mexicali'], [-108.21, 36.73, 'Farmington'], [-109.2, 41.59, 'Rock Springs'], [-109.55, 38.57, 'Moab'], [-113.58, 37.1, 'St. George'], [-111.46, 36.91, 'Page'], [-110.25, 36.73, 'Kayenta'], [-112.53, 37.05, 'Kanab'], [-111.6, 37.77, 'Escalante'], [-114.98, 36.04, 'Henderson'], [-114.06, 35.19, 'Kingman']];
const TOWNS = new Set(['Moab', 'St. George', 'Page', 'Kayenta', 'Kanab', 'Escalante', 'Henderson', 'Kingman']);
const UI = '"IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif';
const halo = new Stroke({color: 'rgba(8,11,10,.85)', width: 3.5}), thin = new Stroke({color: 'rgba(8,11,10,.6)', width: 2.5}),   // thin lets rivers show behind place names
  ALIGN = {left: 'left', right: 'right'}, BASEL = {top: 'top', bottom: 'bottom'};
let view = null;
const labelStyle = f => {
  const [, , t, cls, a, n, k] = LAB[f.get('k')], s = small.matches, px = cls === 'big' ? (s ? 15 : 19) : s ? 11 : 13;
  const font = cls === 'big' ? `${px}px "IM Fell English",Georgia,serif` : `500 ${px}px ${UI}`, mono = t && n && n.includes(' of ') ? font : `500 ${s ? 12 : 14}px "IBM Plex Mono",monospace`;
  const off = k ? size(k, map.getView().getResolution() || 2400) + 4 : 8;
  return new Style({text: new Text({text: n ? (t ? [t, font, '\n', font, n, mono] : [n, mono]) : t, font, fill: new Fill({color: cls === 'st' ? MUTED : INK}), stroke: halo,
    textAlign: ALIGN[a] || 'center', justify: n && t ? ALIGN[a] || 'center' : 'center', textBaseline: BASEL[a] || 'middle', offsetX: {left: off, right: -off}[a] || 0, offsetY: {top: off, bottom: -off}[a] || 0, padding: [2, 3, 2, 3], overflow: true})});
};
const labelSrc = new ol.source.Vector();
const labFeat = Object.fromEntries(Object.keys(LAB).map(k => [k, new ol.Feature({k, geometry: new ol.geom.Point(XY(...LAB[k]))})]));
layers.labels = new ol.layer.Vector({source: labelSrc, style: labelStyle, declutter: 'text', zIndex: 20, updateWhileAnimating: true, updateWhileInteracting: true});
add('places', PLACES.map(([x, y, t, side]) => new ol.Feature({t, side, geometry: new ol.geom.Point(XY(x, y))})), (f, r) => {
  if (TOWNS.has(f.get('t')) && (r > 900 || layers.gages.getVisible())) return null;   // small towns only where there is room
  const t = f.get('t'), st = t === t.toUpperCase(), px = small.matches ? 10 : 12;
  if (layers.cups.getVisible()) {   // no names showing through the cups
    const [x, y] = f.getGeometry().getCoordinates(), half = t.length * px * (st ? .35 : .23), cx = f.get('side') ? x - (18 + half) * r : x, cy = st || f.get('side') ? y : y + 9 * r;
    if (layers.cups.getSource().getFeatures().some(c => { const [a, b] = c.getGeometry().getCoordinates(), [w, h] = cupBox(size(c.get('k'), r)); return Math.abs(cx - a) < (w / 2 + half) * r && cy > b - 8 * r && cy < b + (h + 8) * r; })) return null;
  }
  return new Style({zIndex: st ? 1 : 0, ...(st ? {} : {image: new Circle({radius: 2, fill: new Fill({color: MUTED})})}),
    text: new Text({text: st ? [...t].join('\u200a') : t, font: `${st ? 500 : 400} ${px}px ${UI}`, fill: new Fill({color: st ? '#7f8c86' : '#a9b5af'}), stroke: thin, offsetY: st || f.get('side') ? 0 : -9, ...(f.get('side') ? {textAlign: 'right', offsetX: -18} : {}), padding: [2, 4, 2, 4]})});
}, {declutter: 'text', zIndex: 10});

// nameWater() has already kept these clear of the other labels, so they are always drawn, and towns give way to them
layers.water = new ol.layer.Vector({source: new ol.source.Vector(), zIndex: 15, declutter: 'text', style: f => new Style({text: new Text({
  text: f.get('t'), font: f.get('font'), placement: 'line', textBaseline: 'middle', maxAngle: 1.2, overflow: true, declutterMode: 'obstacle', padding: [1, 1, 1, 1], fill: new Fill({color: '#1259b8'}), stroke: new Stroke({color: '#fff', width: 3.5})})})});

const popEl = document.createElement('div'); popEl.className = 'pop'; popEl.hidden = true;
const popup = new ol.Overlay({element: popEl, positioning: 'bottom-center', offset: [0, -12], stopEvent: true});
const map = new ol.Map({target: 'map', overlays: [popup],
  layers: [relief, ...['sea', 'fill-basin', 'fill-origin', 'context', 'line-basin', 'rivers', 'feeders', 'lakes', 'main', 'rights', 'canals', 'tunnels', 'divide', 'gages', 'cups', 'share-paper', 'share-use', 'tribes', 'seniors', 'marks', 'draws', 'outs', 'users', 'places', 'water', 'labels'].map(k => layers[k])],
  view: new ol.View({projection: 'BASIN', center: XY(-110.9, 37.3), resolution: 2400, minResolution: 30, maxResolution: 5000, enableRotation: false, extent: boxOf([[-121, 28], [-101, 46.5]]), constrainOnlyCenter: true}),
  interactions: ol.interaction.defaults.defaults({mouseWheelZoom: false, altShiftDragRotate: false, pinchRotate: false}),
  controls: ol.control.defaults.defaults({rotate: false, attributionOptions: {collapsible: true, collapsed: true}}).extend([new ol.control.ScaleLine({units: 'us', minWidth: 60})])});

const sw = (c, t, cls = '') => `<div class="r${cls.includes('opt') ? ' opt' : ''}"><i class="${cls}" style="background:${c}"></i>${t}</div>`;
const cupKey = (pct, t) => `<div class="r"><svg width="16" height="19" viewBox="-1 -1 16 19" aria-hidden="true">${pct ? '<path d="M.7 8H13.3L12.5 15.5Q12.4 17 11 17H3Q1.6 17 1.5 15.5Z" fill="#3987e5"/>' : ''}<path d="M0 0L1.5 15.5Q1.6 17 3 17H11Q12.4 17 12.5 15.5L14 0" fill="none" stroke="#e4e8e2" stroke-width="1.5" stroke-linecap="round"/></svg>${t}</div>`;
const resKey = `<b>Reservoirs, ${day(P.date)}</b>${cupKey(0, 'Cup: what it can hold')}${cupKey(1, 'Water: how full it is now')}`;
const WET = ['rivers', 'lakes', 'main'], BASE = ['line-basin', ...WET], BASIN = ol.extent.buffer(ol.extent.boundingExtent(feats('basins').flatMap(f => { const e = f.getGeometry().getExtent(); return [[e[0], e[1]], [e[2], e[3]]]; })), 8000);
const lakeNote = r => `${r.pct}% full on ${day(r.date)}. The outline is the one the U.S. Geological Survey maps, larger than the lake is now.`;
const PIPES = ['line-basin', 'feeders', 'canals', 'tunnels', ...WET], LOWBOX = boxOf([[-118.4, 31.8], [-110.6, 36.4]]);
const drawKey = `<b>Water taken from the lower river</b>Million acre-feet a year, 2021 to 2025${sw(GOLD, 'Canal, wider where it carries more', 'l opt')}${sw(GOLD, 'Where the water leaves the river', 'c opt')}`;
const tunKey = `<b>Tunnels out of the basin</b>Thousands of acre-feet a year${sw(GOLD, 'Tunnel', 'l opt')}${sw(GOLD, 'Where the water comes out', 'c opt')}${sw(WATER, 'Rivers, and streams that feed a tunnel', 'l opt')}`;
const VIEWS = {
  basin: {b: BASIN, on: ['fill-basin', ...BASE], lab: ['upper', 'lower', 'lees'], key: `<b>The Colorado River basin</b>${sw(BLUE, 'Upper Basin')}${sw(ORANGE, 'Lower Basin')}`},
  origin: {b: BASIN, on: ['fill-origin', ...WET], lab: oriKeys, key: `<b>Natural flow gained in each area</b>Million acre-feet a year, 1991 to 2020<div class="ramp" style="background:linear-gradient(90deg,#13243a,#1f4a80 28%,#2f70bf 57%,#4f97ea)"></div><div class="rl"><span>0</span><span>3.5</span></div>${sw('#5a3524', 'Loses water')}${sw('#3b4441', 'No figures')}`},
  divide: {b: boxOf([[-113.4, 35.7], [-109.8, 38.2]]), on: ['fill-basin', 'divide', ...BASE], lab: ['lees', 'canyon'], key: `<b>The Compact’s dividing line</b>${sw('#e9a24a', 'Edge between the two basins', 'l')}${sw(BLUE, 'Upper Basin')}${sw(ORANGE, 'Lower Basin')}`},
  gages: {b: boxOf([[-116.6, 31.4], [-109.6, 37.6]]), on: ['gages', ...BASE], lab: ['g_lees', 'g_hoover', 'g_imperial', 'g_border', 'delta'], key: `<b>Measured flow at river gages</b>${sw(AQUA, 'Average of the last ten years on record, million acre-feet', 'c')}`},
  supply: {b: boxOf([[-112.9, 35.6], [-105.6, 43.5]]), on: ['fill-basin', 'gages', ...BASE], lab: ['g_lees'], key: `<b>Everything above Lees Ferry</b>One gage measures what the whole Upper Basin sends down.${sw(AQUA, 'River gage', 'c')}`},
  rights: {b: BASIN, on: ['rights', ...BASE], lab: ['nodates'], key: `<b>Water rights by date</b>${RKIND.map(([c, t]) => sw(c, t)).join('')}`},
  seniors: {pad: [30, 60, 12, 40], b: BASIN, on: ['fill-basin', 'seniors', ...BASE], lab: SENIORS.map((_, i) => 'r' + i), key: `<b>Large old rights</b>${sw(GOLD, 'Where the water is taken, and the date of the right', 'c')}`},
  shares: {b: BASIN, on: ['fill-basin', 'share-paper', 'share-use', ...BASE], lab: law.parties.filter(p => p.lon).map(p => 's' + p.id), key: `<b>Shares and use</b>Million acre-feet a year${sw('transparent;border:1.5px solid #e4e8e2', 'Share on paper', 'c')}${sw(AQUA, 'Used since 2021', 'c')}`},
  event: {b: BASIN, on: ['fill-basin', 'marks', ...BASE], lab: [], key: ''},
  ferry: {b: boxOf([[-112.9, 35.6], [-105.6, 43.5]]), on: ['fill-basin', 'divide', ...BASE], lab: small.matches ? ['lees'] : ['lees', 'upper'], key: `<b>What the upper states must let pass</b>The Compact measures it at one point.${sw('#e9a24a', 'Edge between the two basins', 'l')}`},
  tribes: {b: boxOf([[-116.2, 32.3], [-112.6, 35.4]]), on: ['tribes', ...BASE], lab: TRIBES.map((_, i) => 't' + i), key: `<b>Tribal rights to the lower river</b>${sw(AQUA, 'Most each reservation may divert, acre-feet a year', 'c')}`},
  rules: {b: boxOf([[-116.6, 31.8], [-109.6, 38.2]]), on: ['fill-basin', ...BASE], lab: ['lees', 'glen', 'hoover', 'border'], key: `<b>Where the rules bite</b>Releases from Glen Canyon Dam and Hoover Dam${sw(BLUE, 'Upper Basin')}${sw(ORANGE, 'Lower Basin')}`},
  storage: {b: BASIN, on: ['cups', ...BASE], lab: [], key: resKey},
  powell: {b: boxOf([[-111.9, 36.6], [-109.9, 38.2]]), on: ['fill-basin', ...BASE], lab: ['lees', 'glen'], key: `<b>Lake Powell</b>${lakeNote(P)}`},
  mead: {b: boxOf([[-115.3, 35.5], [-113.7, 36.8]]), on: BASE, lab: ['hoover'], key: `<b>Lake Mead</b>${lakeNote(M)}`},
  moving: {pad: [12, 34, 12, 12], b: ol.extent.extend(boxOf([[-118.3, 33], [-117, 34.3]]), BASIN), on: ['fill-basin', 'draws', 'outs', ...PIPES], lab: ['d_aac', 'd_cap', 'd_cra', 'x_co', 'x_ut', 'x_nm'], key: `<b>Canals and tunnels</b>Million acre-feet a year${sw(GOLD, 'Wider lines carry more', 'l opt')}${sw(GOLD, 'Where it leaves the river, or comes out of a tunnel', 'c opt')}`},
  canals: {pad: [60, 12, 12, 12], b: LOWBOX, on: ['fill-basin', 'draws', ...PIPES], lab: drawKeys.map(k => 'd_' + k), key: drawKey},
  cap: {pad: [80, 12, 12, 12], b: boxOf([[-114.7, 31.8], [-110.6, 34.7]]), on: ['draws', ...PIPES], lab: ['d_cap'], key: drawKey},
  cra: {pad: [50, 12, 12, 12], b: boxOf([[-118.4, 32.5], [-113.9, 34.8]]), on: ['draws', ...PIPES], lab: ['d_cra'], key: drawKey},
  aac: {pad: [12, 30, 12, 12], b: boxOf([[-116.6, 32.2], [-113.5, 34.0]]), on: ['draws', ...PIPES], lab: ['d_aac', 'd_mex', 'd_gila', 'd_pvid'], key: drawKey},
  tunnels: {pad: [30, 60, 12, 12], b: boxOf([[-107, 38.95], [-105.1, 40.5]]), on: ['fill-basin', 'outs', ...PIPES], lab: ['adams', 'moffat', 'roberts', 'homestake', 'boustead', 'twin', 'hoosier'].map(k => 'x_' + k), key: tunKey},
  west: {pad: [60, 60, 12, 12], b: boxOf([[-112.9, 36.3], [-105.3, 42]]), on: ['fill-basin', 'outs', ...PIPES], lab: ['x_strawberry', 'x_duchesne', 'x_sjc'], key: tunKey},
  users: {pad: [12, 34, 12, 12], b: ol.extent.extend(boxOf([[-118.3, 33], [-104.4, 40.7]]), BASIN), on: ['users', 'canals', 'tunnels', ...BASE], lab: usr.users.map(u => 'u_' + u.id),
    key: `<b>The largest users</b>Million acre-feet a year, ${uy}${['farms', 'cities', 'cap', 'out'].map(k => sw(USEC[k], USEN[k], 'c')).join('')}${sw(GOLD, 'Canal or tunnel', 'l opt')}`}};
const TOGGLE = ['fill-basin', 'fill-origin', 'line-basin', ...WET, 'divide', 'gages', 'cups', 'share-paper', 'share-use', 'tribes', 'marks', 'feeders', 'canals', 'tunnels', 'draws', 'outs', 'users', 'rights', 'seniors'];
const shut = () => { popEl.hidden = true; popup.setPosition(undefined); };
function frame(v) {
  if (!map.getSize() || !map.getSize()[0]) map.updateSize();
  map.getView().cancelAnimations();
  map.getView().fit(v.b, {size: map.getSize(), padding: small.matches ? v.pad || [12, 12, 12, 12] : [30, 30, 60, 30], duration: calm || !framed ? 0 : 1400, callback: nameWater}); framed = true;
}
let framed = false, touched = false;

// ---------- names along the water ----------
// Names follow the bends of their river, on its smoother stretches, clear of the other labels and symbols. With the whole
// basin in view only the Colorado is named; the rest come in as the map zooms.
const pen = document.createElement('canvas').getContext('2d');
const widthOf = (t, font) => { pen.font = font; return pen.measureText(t).width; };
const partsOf = f => { const g = f.getGeometry(); return g.getType() === 'LineString' ? [g.getCoordinates()] : g.getCoordinates(); };
const NAMED = riverF.filter(f => f.get('name')).sort((a, b) => b.get('cls') - a.get('cls') );
const LAKES = lakeF.filter(f => f.get('name')).map(f => {
  const g = f.getGeometry(), on = NAMED.find(r => partsOf(r).some(p => p.some(c => g.intersectsCoordinate(c))));
  return {name: f.get('name'), area: g.getArea(), at: ol.extent.getCenter(g.getExtent()), g, on, gauged: res.some(r => f.get('name').includes(r.name))};
}).sort((a, b) => b.area - a.area);
const STEP = 3;   // pixels between the points of a label's path
function even(px) {   // the same line with points STEP apart
  const out = [px[0]]; let need = STEP;
  for (let i = 1; i < px.length; i++) {
    let [x, y] = px[i - 1]; const [x1, y1] = px[i]; let d = Math.hypot(x1 - x, y1 - y);
    while (d >= need) { x += (x1 - x) * need / d; y += (y1 - y) * need / d; out.push([x, y]); d = Math.hypot(x1 - x, y1 - y); need = STEP; }
    need -= d;
  }
  return out;
}
const REACH = 9, WEIGHT = Array.from({length: 2 * REACH + 1}, (_, k) => Math.exp(-(((k - REACH) / 5) ** 2) / 2));
function smooth(px) {   // a line with its small bends averaged out; that shortens it, so space the points again
  const e = even(px);
  return even(e.map((_, i) => { let sx = 0, sy = 0, n = 0; WEIGHT.forEach((w, k) => { const p = e[i + k - REACH]; if (p) { sx += p[0] * w; sy += p[1] * w; n += w; } }); return [sx / n, sy / n]; }));
}
function nameWater() {
  const src = layers.water.getSource(), size_ = map.getSize(), r = map.getView().getResolution(); src.clear();
  if (!view || !size_ || !r || map.getView().getAnimating()) return;
  const [W, H] = size_, [cx, cy] = map.getView().getCenter(), s = small.matches;
  const toPx = ([x, y]) => [(x - cx) / r + W / 2, (cy - y) / r + H / 2], toMap = ([x, y]) => [cx + (x - W / 2) * r, cy - (y - H / 2) * r];
  const zoomed = map.getView().getResolutionForExtent(BASIN, [W - (s ? 24 : 60), H - (s ? 24 : 90)]) / r;   // 1 with the whole basin in view
  // what a name must keep clear of: boxes and circles in pixels, and cells that hold a drawn river
  const boxes = [], rounds = [], wet = new Set(), cell = (x, y) => (x >> 2) + ':' + (y >> 2);
  const frame_ = $('#map').getBoundingClientRect();
  for (const e of [$('#key'), ...$$('#map .ol-zoom, #map .ol-scale-line, #map .ol-attribution')]) { const b = e.getBoundingClientRect(); boxes.push([b.left - frame_.left - 6, b.top - frame_.top - 6, b.right - frame_.left + 6, b.bottom - frame_.top + 6]); }
  for (const k of VIEWS[view].lab) {
    const [x, y, t, cls, a, n, q] = LAB[k], p = toPx(XY(x, y)), fs = cls === 'big' ? (s ? 15 : 19) : s ? 11 : 13, lines = [...t.split('\n').filter(Boolean), ...(n ? [n] : [])];
    const w = Math.max(...lines.map(l => widthOf(l, `500 ${n === l ? fs + 1 : fs}px ${n === l ? '"IBM Plex Mono"' : cls === 'big' ? '"IM Fell English"' : UI}`))), h = lines.length * fs * 1.25, off = q ? size(q, r) + 4 : 8;
    const x0 = a === 'left' ? p[0] + off : a === 'right' ? p[0] - off - w : p[0] - w / 2, y0 = a === 'top' ? p[1] + off : a === 'bottom' ? p[1] - off - h : p[1] - h / 2;
    boxes.push([x0 - 4, y0 - 3, x0 + w + 4, y0 + h + 3]);
  }
  for (const l of ['gages', 'share-paper', 'tribes', 'marks', 'draws', 'outs', 'seniors']) if (layers[l].getVisible()) for (const f of layers[l].getSource().getFeatures()) rounds.push([...toPx(f.getGeometry().getCoordinates()), (f.get('k') ? size(f.get('k'), r) : 6) + 2]);
  if (layers.cups.getVisible()) for (const f of layers.cups.getSource().getFeatures()) { const [x, y] = toPx(f.getGeometry().getCoordinates()), [w, h] = cupBox(size(f.get('k'), r)); boxes.push([x - w / 2 - 3, y - h - 3, x + w / 2 + 3, y + 3]); }
  const inView = ([x, y]) => x > -40 && y > -40 && x < W + 40 && y < H + 40;
  const runs = f => {   // the stretches of a river that are in view, in pixels
    const out = [];
    for (const part of partsOf(f)) { let run = null; for (const c of part) { const p = toPx(c); if (inView(p)) (run || out[out.push(run = []) - 1]).push(p); else run = null; } }
    return out.filter(o => o.length > 1);
  };
  const drawn = new Map(riverF.map(f => [f, runs(f)]));
  for (const rs of drawn.values()) for (const run of rs) for (let i = 1; i < run.length; i++) {
    const [x, y] = run[i - 1], [x1, y1] = run[i], n = Math.ceil(Math.hypot(x1 - x, y1 - y) / 3) || 1;
    for (let k = 0; k <= n; k++) wet.add(cell(x + (x1 - x) * k / n, y + (y1 - y) * k / n));
  }
  // a river takes its name from a stretch outside the larger lakes, where there is one
  const shore = new Set(), pool_ = ([x, y]) => Math.round(x / 12) + ':' + Math.round(y / 12);
  for (const l of LAKES) if (l.area / r / r > 150) for (const poly of l.g.getCoordinates()) for (const c of (l.g.getType() === 'Polygon' ? poly : poly[0])) if (Array.isArray(c)) shore.add(pool_(toPx(c)));
  const put = (t, font, fs, paths, near_, reach, ease = 0) => {   // near_: the box of the lake to stay beside, within reach
    const gapTo = ([x, y]) => Math.hypot(Math.max(near_[0] - x, 0, x - near_[2]), Math.max(near_[1] - y, 0, y - near_[3]));
    const w = widthOf(t, font) + 6, n = Math.ceil(w / STEP); let best = null;
    for (const path of paths) for (let a = 0; a + n < path.length; a += 2) {
      let win = path.slice(a, a + n + 1); if (win[0][0] > win[n][0]) win = win.reverse();
      let turn = 0, worst = 0;
      const dir = i => Math.atan2(win[i + 3][1] - win[i][1], win[i + 3][0] - win[i][0]);
      for (let i = 0; i + 6 <= n; i += 3) { let d = Math.abs(dir(i + 3) - dir(i)); if (d > Math.PI) d = 2 * Math.PI - d; turn += d; worst = Math.max(worst, d); }
      if (worst > .42 + ease || turn > Math.min(2.2, w / 75) + ease) continue;
      const mid = win[n >> 1], far = near_ ? Math.hypot(mid[0] - (near_[0] + near_[2]) / 2, mid[1] - (near_[1] + near_[3]) / 2) * .5 : Math.hypot(mid[0] - W / 2, mid[1] - H / 2) * .15 + [win[0], win[n >> 2], mid, win[n - (n >> 2)], win[n]].filter(q => shore.has(pool_(q))).length * 70;
      if (near_ && Math.min(...win.map(gapTo)) > reach) continue;
      for (const side of [-1, 1]) for (const gap of [fs * .75 + 3, fs * .75 + 9]) {   // above the river or below it
        const at_ = win.map((p, i) => { const q = win[Math.max(0, i - 2)], u = win[Math.min(n, i + 2)], L = Math.hypot(u[0] - q[0], u[1] - q[1]) || 1; return [p[0] - (u[1] - q[1]) / L * gap * side, p[1] + (u[0] - q[0]) / L * gap * side]; });
        let cost = turn * 18 + far + (gap > fs * .75 + 4 ? 5 : 0) + (side > 0 ? 3 : 0), ok = true;
        for (const [x, y] of at_) {
          if (x < 8 || y < 10 || x > W - 8 || y > H - 10 || boxes.some(b => x > b[0] - fs * .6 && x < b[2] + fs * .6 && y > b[1] - fs * .6 && y < b[3] + fs * .6) || rounds.some(c => Math.hypot(x - c[0], y - c[1]) < c[2] + fs * .6)) { ok = false; break; }
          for (const dy of [-4, 0, 4]) if (wet.has(cell(x, y + dy))) cost += 4;
        }
        if (ok && (!best || cost < best.cost)) best = {cost, at_};
      }
    }
    if (!best) return false;
    for (let i = 0; i < best.at_.length; i += 2) rounds.push([...best.at_[i], fs * .6 + 2]);
    src.addFeature(new ol.Feature({t, font, geometry: new ol.geom.LineString(best.at_.map(toMap))}));
    return true;
  };
  const river = (f, less = 0, ironed = 0) => { const c = f.get('cls'), fs = (c === 3 ? 18 : c === 2 ? 15 : 13) - (s ? 3 : 0) - less; return put(f.get('name'), `italic 600 ${fs}px ${UI}`, fs, (drawn.get(f) || []).map(run => { let p = smooth(run); for (let i = 0; i < ironed; i++) p = smooth(p); return p; }), null, 0, less * .08); };
  const lake = l => {
      const p = toPx(l.at), fs = (l.area > 3e8 ? 15 : 12.5) - (s ? 2 : 0), font = `600 ${fs}px ${UI}`; if (!inView(p)) return;
      // along the river it sits on, or level beside it where it is small or off the named rivers
      const along = l.on ? drawn.get(l.on).map(smooth) : [], w = widthOf(l.name, font) + 12;
      const e = l.g.getExtent(), box = [...toPx([e[0], e[3]]), ...toPx([e[2], e[1]])];
      if (along.length && put(l.name, font, fs, along, box, 0)) return;
      const flat = []; for (const y of [p[1], p[1] + 6, p[1] - 6]) for (const x of [p[0] + 8, p[0] - 8 - w, p[0] - w / 2]) flat.push(Array.from({length: Math.ceil(w / STEP) + 1}, (_, i) => [x + i * STEP, y]));
      put(l.name, font, fs, flat, box, 30);
    };
  const colorado = () => [[0, 0], [2, 0], [4, 0], [2, 3], [4, 3], [4, 8]].some(([less, ironed]) => river(COLO, less, ironed));   // where it is crowded, smaller and then on a straighter line, so that it is always there
  if (zoomed < 3) colorado();
  if (zoomed > 1.12) {
    const shown = LAKES.filter(l => l.area / r / r > 45 || (l.gauged && layers.cups.getVisible()));
    shown.filter(l => l.area > 3e8).forEach(lake);
    if (zoomed >= 3) colorado();   // close in, the lake is the subject
    NAMED.filter(f => f !== COLO && (f.get('cls') > 1 || zoomed > 1.25)).forEach(f => river(f));
    shown.filter(l => l.area <= 3e8).forEach(lake);
  }
  fade([layers.water], 0, 1, 350);
}
map.on('movestart', () => layers.water.setOpacity(0));
map.on('moveend', nameWater);

// ---------- fading ----------
const fades = new Set();
function fade(ls, from, to, ms, wait = 0) {
  for (const l of ls) l.setOpacity(from);
  if (calm) { for (const l of ls) l.setOpacity(to); return; }
  const f = {t: -wait, last: 0}; for (const g of fades) if (g.ls.some(l => ls.includes(l))) fades.delete(g); f.ls = ls; fades.add(f);
  const tick = now => {
    if (!fades.has(f)) return;
    f.t += f.last ? Math.min(100, now - f.last) : 0; f.last = now;
    const k = Math.max(0, Math.min(1, f.t / ms)); for (const l of ls) l.setOpacity(from + (to - from) * k);
    k < 1 ? requestAnimationFrame(tick) : fades.delete(f);
  };
  requestAnimationFrame(tick);
}
// The opening: the Colorado alone, then its tributaries, then the two basins with their names and key.
const LATER = [[['rivers', 'lakes'], 1800], [['fill-basin', 'line-basin', 'labels'], 4000]];
let intro = false;
function playIntro() {
  if (calm || view !== 'basin') return;
  intro = true; for (const [ls, wait] of LATER) fade(ls.map(l => layers[l]), 0, 1, 1500, wait);
  $('#key').classList.add('wait'); setTimeout(() => intro && $('#key').classList.remove('wait'), 4000);
}
function stopIntro() {
  if (!intro) return; intro = false; $('#key').classList.remove('wait');
  const ls = LATER.flatMap(([l]) => l.map(k => layers[k])); for (const g of fades) if (g.ls.some(l => ls.includes(l))) fades.delete(g);
  for (const l of ls) l.setOpacity(1);
}
function go(name) {
  if (name === view) return; view = name; if (name !== 'rights') race.stop(); touched = false; const v = VIEWS[name]; shut(); stopIntro();
  for (const l of TOGGLE) layers[l].setVisible(v.on.includes(l));
  labelSrc.clear(); labelSrc.addFeatures(v.lab.map(k => labFeat[k]));
  $('#key').innerHTML = v.key; $('#key').classList.toggle('low', name === 'gages');
  frame(v);
}
showEvent = () => {   // the event view shows the places the chosen entry is about
  const e = events[ev], v = VIEWS.event; v.b = e.box ? boxOf(e.box) : BASIN; v.lab = (e.at || []).map((_, j) => `e${ev}_${j}`);
  v.key = `<b>${e.y}: ${e.h}</b>${e.at ? '' : 'This one applies to the whole basin.'}`;
  const src = layers.marks.getSource(); src.clear(); src.addFeatures((e.at || []).filter(a => a[3] !== 'center').map(a => new ol.Feature(new ol.geom.Point(XY(a[1], a[2])))));
  if (view === 'event') { view = null; go('event'); }
};
showEvent();
const steps = $$('.step'), links = $$('header nav a');
function track() {   // the passage crossing a line just below the middle of the reading area sets the map
  const y = small.matches ? innerHeight * .72 : innerHeight * .55;
  const s = [...steps].reverse().find(e => e.getBoundingClientRect().top < y) || steps[0]; go(s.dataset.view);
  const id = s.closest('section').id; links.forEach(a => { const on = a.hash === '#' + id; if (on && a.getAttribute('aria-current') !== 'true') a.parentNode.scrollLeft = a.offsetLeft - a.parentNode.offsetLeft - 40; a.setAttribute('aria-current', on); });
}
addEventListener('scroll', track, {passive: true}); addEventListener('resize', track); track(); playIntro();
map.on('pointerdrag', () => touched = true);
new ResizeObserver(() => { map.updateSize(); if (!touched) { framed = false; frame(VIEWS[view]); } }).observe($('#map'));

// ---------- clicking the map ----------
const pop = (xy, html, below) => {   // below: under a cup, which stands on its point
  popEl.innerHTML = '<button type="button" aria-label="Close">×</button>' + html; popEl.hidden = false; $('button', popEl).onclick = shut;
  popup.setPositioning(below ? 'top-center' : 'bottom-center'); popup.setOffset([0, below ? 10 : -12]); popup.setPosition(xy); popup.panIntoView({margin: 12, animation: calm ? undefined : {duration: 250}});
};
const resHTML = r => `<b>${r.name}</b><br>${r.dam}${r.built ? `, completed ${r.built}` : ''}, ${r.river} River<br>Holds ${nf(r.af)} acre-feet on ${day(r.date)}: ${r.pct}% of ${r.cap ? 'capacity' : 'the most it has held'}${r.cap ? ` (${nf(r.cap)})` : ` (${nf(r.top)}, ${day(r.topDate)})`}`;
function sparkline(g) {
  const W = 230, H = 56, m = Math.max(...g.v.filter(v => v != null)), n = Math.max(1, g.v.length - 1); let d = '', pen = false;
  g.v.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + (i / n * W).toFixed(1) + ',' + (H - v / m * (H - 4)).toFixed(1); pen = true; });
  return `<svg width="${W}" height="${H + 16}" style="display:block;margin-top:6px"><path d="${d}" fill="none" stroke="${AQUA}" stroke-width="1.5"/><text x="0" y="${H + 13}" fill="#94a19a" font-size="12">${g.y0}</text><text x="${W}" y="${H + 13}" text-anchor="end" fill="#94a19a" font-size="12">${g.y0 + g.v.length - 1}</text></svg>`;
}
function gageHTML(g) {
  const e = g.y0 + g.v.length - 1, f = v => nf(v, v < 1 ? 2 : 1);
  return `<b>${g.name}</b><br>${f(last(g.v))} million acre-feet in water year ${e}<br>Average of the last ten years ${f(ten(g))}, whole record ${f(mean(g.v))}${sparkline(g)}`;
}
const shareHTML = p => `<b>${p.name}</b><br>Share on paper: ${nf(p.paper, 2)} million acre-feet a year<br>${p.id === 'MX' ? 'Delivered' : 'Used'}: ${nf(p.recent, 2)}, the average of ${p.years[0]} to ${p.years[1]}${p.id === 'AZ' ? '<br>Main river only. Arizona also holds 0.05 in the Upper Basin.' : ''}`;
const tribeHTML = t => `<b>${t[0]} Reservation</b><br>May divert up to ${nf(t[1])} acre-feet a year<br>Oldest right dates from ${t[2]}`;
const LINES = {coach: ['Coachella Canal', 'Coachella Valley Water District', 'Branches off the All-American Canal. 123 miles.'], sd: ['San Diego Aqueduct', 'San Diego County Water Authority', 'Branches off the Colorado River Aqueduct. No separate figure here.']};
function pipeHTML(k) {
  const t = mov.tunnelUse.find(q => q.id === k), row = (a, b) => b ? `<br>${a}: ${b}` : '';
  if (t) return `<b>${t.name.replace(/,.*/, '')}</b>${row('To', t.to)}${row('Owner', t.owner)}${row('Built', t.built)}${row('Length', t.miles && t.miles + ' miles')}<br>Carries ${nf(t.kaf * 1000)} acre-feet a year (${t.years})`;
  if (LINES[k]) return `<b>${LINES[k][0]}</b><br>${LINES[k][1]}<br>${LINES[k][2]}${k === 'coach' ? `<br>The district used ${nf(mov.users.cvwd.recent)} acre-feet a year, 2021 to 2025` : ''}`;
  const s = mov.flow[k], more = {aac: ['Reclamation, run by the Imperial Irrigation District', '1940', '80 miles', '15,155 cubic feet per second'], cap: ['Central Arizona Water Conservation District', '1973–1993', '336 miles'], cra: ['Metropolitan Water District of Southern California', '1933–1941', '242 miles', 'about 1.25 million acre-feet a year']}[k] || [];
  const spark = s.v.length > 8 ? sparkline(s) : '';
  return `<b>${DRAWS[k][0]}</b><br>${DRAWS[k][1]}${row(k === 'cap' ? 'Run by' : 'Owner', more[0])}${row('Built', more[1])}${row('Length', more[2])}${row('Capacity', more[3])}<br>${k === 'mex' ? 'Received' : 'Took'} ${nf(last(s.v), 2)} million acre-feet in 2025, and ${nf(mov.recent[k], 2)} a year since 2021${spark}`;
}
const userHTML = u => `<b>${u.name}</b><br>${u.kind}, ${STATE[u.party]}<br>${u.what}<br>${u.last == null ? `Its tunnels carry ${nf(Math.round(u.maf * 1e3) * 1000)} acre-feet a year (${u.years})` : `Used ${nf(u.maf * 1e6)} acre-feet a year, ${u.years}<br>In ${usr.years[1]}: ${nf(u.last)}`}`;
const seniorHTML = r => `<b>${r[1]}</b><br>${r[2]}<br>${r[0] === 1968 ? 'Authorized in' : 'Right dated'} ${r[0]}<br>${r[3][0].toUpperCase() + r[3].slice(1)}`;
const hit = e => map.forEachFeatureAtPixel(e.pixel, (f, l) => f.get('s') ? [f, seniorHTML(f.get('s'))] : f.get('u') ? [f, userHTML(f.get('u'))] : f.get('d') ? [f, pipeHTML(f.get('d'))] : f.get('id') ? [f, pipeHTML(f.get('id'))] : f.get('p') ? [f, shareHTML(f.get('p'))] : f.get('t') ? [f, tribeHTML(f.get('t'))] : l === layers.gages ? [f, gageHTML(gages[f.get('i')])] : [f, resHTML(res[f.get('i')])], {hitTolerance: 4, layerFilter: l => [layers.gages, layers.cups, layers['share-paper'], layers.tribes, layers.draws, layers.outs, layers.canals, layers.tunnels, layers.seniors].includes(l)});
map.on('singleclick', e => { const h = hit(e); h ? pop(h[0].getGeometry().getType() === 'Point' ? h[0].getGeometry().getCoordinates() : e.coordinate, h[1], h[0].get('pct') != null) : (q => q ? pop(e.coordinate, q) : shut())(view === 'rights' && rightsHTML(e.coordinate)); });
map.on('pointermove', e => { if (!e.dragging) map.getTargetElement().style.cursor = hit(e) ? 'pointer' : ''; });
$('#res').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const r = res[b.dataset.i], xy = XY(r.lon, r.lat);
  go('storage'); shut(); touched = true; map.getView().cancelAnimations();
  map.getView().animate({center: xy, resolution: small.matches ? 700 : 450, duration: calm ? 0 : 1200}, done => done && pop(xy, resHTML(r), true));
};
$('#draws').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const k = b.dataset.d, xy = XY(...mov.at[k]);
  go('canals'); shut(); touched = true; map.getView().cancelAnimations();
  map.getView().animate({center: xy, resolution: small.matches ? 700 : 450, duration: calm ? 0 : 1200}, done => done && pop(xy, pipeHTML(k)));
};
$('#seniors-list').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const r = SENIORS[b.dataset.i], xy = XY(r[4], r[5]);
  go('seniors'); shut(); touched = true; map.getView().cancelAnimations();
  map.getView().animate({center: xy, resolution: small.matches ? 900 : 600, duration: calm ? 0 : 1200}, done => done && pop(xy, seniorHTML(r)));
};
$('#users-list').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const u = uBy[b.dataset.u], xy = XY(u.lon, u.lat);
  go('users'); shut(); touched = true; map.getView().cancelAnimations();
  map.getView().animate({center: xy, resolution: small.matches ? 900 : 600, duration: calm ? 0 : 1200}, done => done && pop(xy, userHTML(u)));
};
document.documentElement.dataset.ready = '1';
})();
