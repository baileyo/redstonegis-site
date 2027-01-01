/* The explorer: every layer of the story on one map, with the water rights searchable, on a year slider and downloadable.
   The drawing of rivers, cups and names follows story.js. The rights come from explore.json, explore_points.bin and explore_text.bin,
   written by tools/colorado-river/build_rights.py. */
(async () => {
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const BLUE = '#3987e5', ORANGE = '#d95926', AQUA = '#00a888', GOLD = '#e9a24a', INK = '#e4e8e2', MUTED = '#94a19a', BG = '#0c100f', WATER = '#8fc1f7';
const note = t => { $('#note').textContent = t || ''; $('#note').hidden = !t; };
const load = n => fetch('data/' + n, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(n); return r; });
const get = n => load(n + '.json').then(r => r.json());
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const nf = (v, d = 0) => v.toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const day = s => { const [y, m, d] = s.split('-').map(Number); return `${d} ${MON[m - 1]} ${y}`; };
const mean = a => { const b = a.filter(v => v != null); return b.reduce((s, v) => s + v, 0) / b.length; };
const last = a => a[a.length - 1], plural = (n, w) => `${nf(n)} ${w}${n === 1 ? '' : 's'}`;
if (!window.ol || !window.proj4) return note('The map could not be loaded. Reload the page to try again.');
let geo, flow, gages, store, law, mov, usr, named, info;
try { [geo, flow, gages, store, law, mov, usr, named, info] = await Promise.all(['map', 'flow', 'gages', 'storage', 'law', 'moving', 'users', 'named', 'explore'].map(get)); }
catch (e) { return note('The data could not be loaded. Reload the page to try again.'); }

// ---------- the map ----------
proj4.defs('BASIN', geo.crs); ol.proj.proj4.register(proj4);
const XY = (lon, lat) => proj4('BASIN', [lon, lat]), LL = (x, y) => proj4('BASIN').inverse([x, y]);
const boxOf = ([[w, s], [e, n]]) => ol.extent.boundingExtent([0, .25, .5, .75, 1].flatMap(t => [XY(w + t * (e - w), s), XY(w + t * (e - w), n), XY(w, s + t * (n - s)), XY(e, s + t * (n - s))]));
const small = matchMedia('(max-width:900px)'), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const UI = '"IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif';
await Promise.race([Promise.all(['500 13px', '600 13px', 'italic 600 13px'].map(f => document.fonts.load(f + ' "IBM Plex Sans Condensed"')).concat(document.fonts.load('500 14px "IBM Plex Mono"'))), new Promise(r => setTimeout(r, 2500))]).catch(() => {});
const {Style, Fill, Stroke, Circle, Icon, Text} = ol.style, fmtJ = new ol.format.GeoJSON(), layers = {};
const feats = k => fmtJ.readFeatures(geo[k]);
const add = (id, features, style, o = {}) => layers[id] = new ol.layer.Vector({source: new ol.source.Vector({features}), style, updateWhileAnimating: true, updateWhileInteracting: true, ...o});
const fill = (c, stroke) => new Style({fill: new Fill({color: c}), ...(stroke ? {stroke} : {})});
const line = (color, width, more) => new Style({stroke: new Stroke({color, width, lineCap: 'round', lineJoin: 'round', ...more})});
const near = r => Math.max(0, Math.min(1, Math.log2(2400 / r) / 4)), mix = (a, b, r) => a + (b - a) * near(r);   // 0 with the whole basin in view, 1 close in
const halo = new Stroke({color: 'rgba(8,11,10,.85)', width: 3.5});

const WEB = 20037508.342789244, RZ = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13];   // USGS serves no level 9 relief tiles
layers.relief = new ol.layer.Tile({className: 'relief', source: new ol.source.XYZ({tileGrid: new ol.tilegrid.TileGrid({origin: [-WEB, WEB], resolutions: RZ.map(z => WEB / 128 / 2 ** z)}),
  tileUrlFunction: ([i, x, y]) => `https://basemap.nationalmap.gov/arcgis/rest/services/USGSShadedReliefOnly/MapServer/tile/${RZ[i]}/${y}/${x}`, crossOrigin: 'anonymous',
  attributions: 'Water rights: state water agencies. Rivers and lakes: USGS National Hydrography Dataset. Basins: USGS Watershed Boundary Dataset. Relief: USGS The National Map. States: Census Bureau, Natural Earth'})});
const ctx = Object.fromEntries(feats('context').map(f => [f.get('kind'), f]));
add('sea', [ctx.sea], fill('#101c26'));
add('context', [ctx.state, ctx.nation], f => line(f.get('kind') === 'nation' ? '#a3afa9' : '#6d7b75', f.get('kind') === 'nation' ? 1.4 : 1, {lineDash: f.get('kind') === 'nation' ? [9, 3, 2, 3] : [4, 3], lineCap: 'butt'}));
const tint = {upper: ['rgba(57,135,229,.24)', BLUE], lower: ['rgba(217,89,38,.22)', ORANGE]};
add('basin', feats('basins'), f => fill(tint[f.get('basin')][0]));
add('edge', feats('basins'), f => line(tint[f.get('basin')][1], 1.5));
const RAMP = [[0, 0x13, 0x24, 0x3a], [1, 0x1f, 0x4a, 0x80], [2, 0x2f, 0x70, 0xbf], [3.5, 0x4f, 0x97, 0xea]];
const ramp = v => { let i = 1; while (i < 3 && v > RAMP[i][0]) i++; const a = RAMP[i - 1], b = RAMP[i], t = Math.min(1, (v - a[0]) / (b[0] - a[0])); return `rgba(${[1, 2, 3].map(k => Math.round(a[k] + (b[k] - a[k]) * t))},.88)`; };
add('origin', feats('subbasins'), f => { const v = flow.origin[f.get('huc4')]; return fill(v == null ? 'rgba(59,68,65,.88)' : v < 0 ? 'rgba(90,53,36,.92)' : ramp(v), new Stroke({color: BG, width: 2})); });
const riverF = feats('rivers').sort((a, b) => a.get('cls') - b.get('cls')), lakeF = feats('lakes'), COLO = riverF.find(f => f.get('name') === 'Colorado River');
const riverStyle = (f, r) => f.get('cls') < 1 ? line('#7aa9dc', mix(.75, 1.3, r)) : line(WATER, f.get('cls') * mix(.75, 1.7, r) + .15);
add('rivers', riverF, riverStyle);
add('lakes', lakeF, (f, r) => fill(WATER, r > 900 ? new Stroke({color: WATER, width: .5}) : null));
add('divide', feats('divide'), line(GOLD, 3, {lineDash: [8, 6], lineCap: 'butt'}));

// symbols with a name beside them; the name gives way where there is no room, the symbol never does
const size = (k, r) => mix(4 + 7.4 * k, 6 + 16 * k, r), big = (a, b) => (b.get('k') || 0) - (a.get('k') || 0);
const spot = (at, name, k, html, more) => new ol.Feature({geometry: new ol.geom.Point(XY(...at)), name, k, html, ...more});
const tag = (t, off, r, at) => r > (at || 1100) ? {} : {text: new Text({text: t, font: `500 13px ${UI}`, fill: new Fill({color: INK}), stroke: halo, textAlign: 'left', offsetX: off + 4, padding: [2, 3, 2, 3], overflow: true})};
const dot = (rad, c, stroke, w, t, r) => new Style({image: new Circle({radius: rad, fill: new Fill({color: c}), stroke: new Stroke({color: stroke, width: w}), declutterMode: 'none'}), ...(t ? tag(t, rad, r) : {})});
const DECL = {declutter: 'text'}, ten = g => mean(g.v.slice(-10));
const spark = g => {
  const W = 230, H = 50, m = Math.max(...g.v.filter(v => v != null)), n = Math.max(1, g.v.length - 1); let d = '', pen = false;
  g.v.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + (i / n * W).toFixed(1) + ',' + (H - v / m * (H - 4)).toFixed(1); pen = true; });
  return `<svg width="${W}" height="${H + 16}" style="display:block;margin-top:6px" aria-hidden="true"><path d="${d}" fill="none" stroke="${AQUA}" stroke-width="1.5"/><text x="0" y="${H + 13}" fill="${MUTED}" font-size="12">${g.y0}</text><text x="${W}" y="${H + 13}" text-anchor="end" fill="${MUTED}" font-size="12">${g.y0 + g.v.length - 1}</text></svg>`;
};
const f1 = v => nf(v, v < 1 ? 2 : 1);
add('gages', gages.map(g => spot([g.lon, g.lat], g.name, Math.sqrt(ten(g)), `<b>${g.name}</b><br>${f1(last(g.v))} million acre-feet in water year ${g.y0 + g.v.length - 1}<br>Average of the last ten years ${f1(ten(g))}, whole record ${f1(mean(g.v))}${spark(g)}`)).sort(big),
  (f, r) => dot(size(f.get('k'), r), 'rgba(0,168,136,.8)', BG, 1.5, f.get('name').replace(/, [A-Z]{2}$/, ''), r), DECL);
// A reservoir is a cup: sized by what it can hold, with water standing in it to the percentage it holds now
const res = store.reservoirs, cupBox = rad => [1.8, 2.1].map(k => Math.round(rad * k * (small.matches ? .8 : 1))), cups = new Map();
function cup(w, h, pct) {
  const id = w + ':' + h + ':' + pct; if (cups.has(id)) return cups.get(id);
  const D = 3, c = document.createElement('canvas'), g = c.getContext('2d'), m = 2, t = w * .1; c.width = (w + 2 * m) * D; c.height = (h + 2 * m) * D;
  g.scale(D, D); g.translate(m, m);
  const side = y => t * y / h, q = Math.min(w * .12, 6);
  const wall = () => { g.moveTo(0, 0); g.lineTo(side(h - q), h - q); g.quadraticCurveTo(t, h, t + q, h); g.lineTo(w - t - q, h); g.quadraticCurveTo(w - t, h, w - side(h - q), h - q); g.lineTo(w, 0); };
  g.beginPath(); wall(); g.closePath(); g.fillStyle = 'rgba(12,16,15,.72)'; g.fill();
  const y = h * (1 - Math.min(100, pct) / 100);
  g.save(); g.clip(); g.fillStyle = BLUE; g.fillRect(0, y, w, h - y); g.fillStyle = '#a9d0fb'; g.fillRect(0, y, w, w > 30 ? 2 : 1); g.restore();
  g.beginPath(); wall(); g.lineJoin = g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = w > 30 ? 2 : 1.5; g.stroke();
  cups.set(id, c); return c;
}
add('cups', res.map(r => spot([r.lon, r.lat], r.name, Math.sqrt((r.cap || r.top) / 1e6), `<b>${r.name}</b><br>${r.dam}${r.built ? `, completed ${r.built}` : ''}, ${r.river} River<br>Holds ${nf(r.af)} acre-feet on ${day(r.date)}: ${r.pct}% of ${r.cap ? `capacity (${nf(r.cap)})` : `the most it has held (${nf(r.top)}, ${day(r.topDate)})`}`, {pct: r.pct, below: true})).sort(big), (f, r) => {
  const [w, h] = cupBox(size(f.get('k'), r)), pct = f.get('pct');
  return new Style({image: new Icon({img: cup(w, h, pct), scale: 1 / 3, anchor: [.5, 1], declutterMode: 'none'}), ...(r > 1100 ? {} : {text: new Text({text: `${f.get('name')} ${pct}%`, font: `500 13px ${UI}`, fill: new Fill({color: INK}), stroke: halo, textBaseline: 'top', offsetY: 5, padding: [2, 3, 2, 3], overflow: true})})});
}, DECL);

// canals and tunnels, wider where they carry more
const carry = {...mov.recent, coach: mov.users.cvwd.recent / 1e6, ...Object.fromEntries(mov.tunnelUse.map(t => [t.id, t.kaf / 1000]))};
const row = (a, b) => b ? `<br>${a}: ${b}` : '';
const tunnelName = t => t.name.replace(/,.*/, '');
function pipeHTML(k) {
  const t = mov.tunnelUse.find(q => q.id === k), l = named.lines[k], d = named.draws[k];
  if (t) return `<b>${tunnelName(t)}</b>${row('To', t.to)}${row('Owner', t.owner)}${row('Built', t.built)}${row('Length', t.miles && t.miles + ' miles')}<br>Carries ${nf(t.kaf * 1000)} acre-feet a year (${t.years})`;
  if (l) return `<b>${l[0]}</b><br>${l[1]}<br>${l[2]}`;
  return `<b>${d[0]}</b><br>${d[1]}<br>${k === 'mex' ? 'Received' : 'Took'} ${nf(last(mov.flow[k].v), 2)} million acre-feet in ${mov.flow[k].y0 + mov.flow[k].v.length - 1}, and ${nf(mov.recent[k], 2)} a year since 2021${mov.flow[k].v.length > 8 ? spark(mov.flow[k]) : ''}`;
}
add('feeders', fmtJ.readFeatures(mov.feeders), (f, r) => line(WATER, mix(.6, 1.7, r)));
add('pipes', ['canals', 'tunnels'].flatMap(k => fmtJ.readFeatures(mov[k])).map(f => (f.set('html', pipeHTML(f.get('id'))), f)), (f, r) => { const w = Math.max(1.6, 2.3 * (carry[f.get('id')] || 0)) * mix(.8, 1.6, r); return [line(BG, w + 2), line(GOLD, w)]; });
const intakes = Object.keys(named.draws).map(k => spot(mov.at[k], named.draws[k][0], Math.sqrt(mov.recent[k]), pipeHTML(k))), outlets = mov.tunnelUse.filter(t => mov.outlets[t.id]).map(t => spot(mov.outlets[t.id], tunnelName(t), Math.sqrt(t.kaf / 1000), pipeHTML(t.id)));
add('ends', [...intakes, ...outlets].sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(233,162,74,.85)', BG, 1.5, f.get('name'), r), DECL);

// who holds and uses it
const STATE = {CA: 'California', AZ: 'Arizona', NV: 'Nevada', CO: 'Colorado', UT: 'Utah', NM: 'New Mexico', WY: 'Wyoming'};
const USEC = {farms: AQUA, cities: BLUE, cap: GOLD, out: ORANGE};
add('users', usr.users.map(u => spot([u.lon, u.lat], u.name, Math.sqrt(u.maf), `<b>${u.name}</b><br>${u.kind}, ${STATE[u.party]}<br>${u.what}<br>${u.last == null ? `Its tunnels carry ${nf(Math.round(u.maf * 1e3) * 1000)} acre-feet a year (${u.years})` : `Used ${nf(u.maf * 1e6)} acre-feet a year, ${u.years}<br>In ${usr.years[1]}: ${nf(u.last)}`}`, {use: u.use})).sort(big),
  (f, r) => dot(size(f.get('k'), r), USEC[f.get('use')] + 'd9', BG, 1.5, f.get('name'), r), DECL);
const parties = law.parties.filter(p => p.lon);
add('shares', parties.map(p => spot([p.lon, p.lat], p.name, Math.sqrt(p.paper), `<b>${p.name}</b><br>Share on paper: ${nf(p.paper, 2)} million acre-feet a year<br>${p.id === 'MX' ? 'Delivered' : 'Used'}: ${nf(p.recent, 2)}, the average of ${p.years[0]} to ${p.years[1]}`, {k2: Math.sqrt(p.recent), t: `${p.name}\n${nf(p.recent, 1)} of ${nf(p.paper, 1)}`})).sort(big),
  (f, r) => [dot(size(f.get('k2'), r), 'rgba(0,168,136,.9)', BG, .01), Object.assign(dot(size(f.get('k'), r), 'rgba(12,16,15,.2)', INK, 1.5)), new Style({text: tag(f.get('t'), size(f.get('k'), r), r, 1e9).text})], DECL);
add('tribes', named.tribes.map(t => spot([t[3], t[4]], t[0] + ' Reservation', Math.sqrt(t[1] / 1e5), `<b>${t[0]} Reservation</b><br>May divert up to ${nf(t[1])} acre-feet a year<br>Oldest right dates from ${t[2]}`)).sort(big), (f, r) => dot(size(f.get('k'), r), 'rgba(180,142,232,.85)', BG, 1.5, f.get('name').replace(' Reservation', ''), r), DECL);
add('seniors', named.seniors.map(s => spot([s[4], s[5]], s[1], 0, `<b>${s[1]}</b><br>${s[2]}<br>${s[0] === 1968 ? 'Authorized in' : 'Right dated'} ${s[0]}<br>${s[3][0].toUpperCase() + s[3].slice(1)}`, {t: `${s[0]} ${s[1]}`})), (f, r) => dot(6, INK, BG, 2, f.get('t'), Math.min(r, 1700) - 600), DECL);

const PLACES = [[-107.6, 43.0, 'WYOMING'], [-111.7, 39.3, 'UTAH'], [-105.9, 38.9, 'COLORADO'], [-116.6, 39.3, 'NEVADA'], [-111.9, 34.9, 'ARIZONA'], [-106.4, 34.2, 'NEW MEXICO'], [-117.6, 35.6, 'CALIFORNIA'], [-112.2, 30.6, 'SONORA'], [-113.4, 43.3, 'IDAHO'],
  [-104.99, 39.74, 'Denver'], [-111.89, 40.76, 'Salt Lake City'], [-115.14, 36.17, 'Las Vegas'], [-112.07, 33.45, 'Phoenix'], [-110.97, 32.22, 'Tucson'], [-118.24, 34.05, 'Los Angeles'], [-117.16, 32.72, 'San Diego'], [-106.65, 35.08, 'Albuquerque'],
  [-108.55, 39.06, 'Grand Junction'], [-111.65, 35.2, 'Flagstaff'], [-114.62, 32.69, 'Yuma'], [-115.45, 32.62, 'Mexicali'], [-108.21, 36.73, 'Farmington'], [-109.2, 41.59, 'Rock Springs'], [-109.55, 38.57, 'Moab'], [-113.58, 37.1, 'St. George'], [-111.46, 36.91, 'Page'], [-110.25, 36.73, 'Kayenta'], [-112.53, 37.05, 'Kanab'], [-111.6, 37.77, 'Escalante'], [-114.98, 36.04, 'Henderson'], [-114.06, 35.19, 'Kingman'],
  [-107.88, 37.28, 'Durango'], [-107.88, 38.48, 'Montrose'], [-107.32, 39.55, 'Glenwood Springs'], [-106.83, 40.48, 'Steamboat Springs'], [-107.55, 40.52, 'Craig'], [-109.53, 40.46, 'Vernal'], [-110.81, 39.6, 'Price'], [-109.86, 42.87, 'Pinedale'], [-108.59, 37.35, 'Cortez'], [-108.74, 35.53, 'Gallup'], [-109.71, 32.83, 'Safford'], [-110.0, 34.25, 'Show Low'], [-112.47, 34.54, 'Prescott'], [-114.32, 34.48, 'Lake Havasu City'], [-114.6, 33.61, 'Blythe']];
const isState = t => t === t.toUpperCase(), LATER = PLACES.findIndex(p => p[2] === 'Moab');
layers.places = add('places', PLACES.map(([x, y, t], i) => new ol.Feature({geometry: new ol.geom.Point(XY(x, y)), t, i})), (f, r) => {
  const t = f.get('t'), st = isState(t); if (f.get('i') >= LATER && r > 700) return null;
  return new Style({zIndex: st ? 1 : 0, ...(st ? {} : {image: new Circle({radius: 2.5, fill: new Fill({color: INK})})}),
    text: new Text({text: st ? [...t].join('\u200a') : t, font: `500 ${small.matches ? 11 : st ? 12 : 13}px ${UI}`, fill: new Fill({color: st ? '#8b9892' : '#c3cdc7'}), stroke: halo, offsetY: st ? 0 : -10, padding: [2, 4, 2, 4]})});
}, DECL);

// ---------- the rights: painted straight into the pixels of a canvas, as there are too many for a vector layer ----------
const KIND = [[AQUA, 'Stream, spring or pond, confirmed'], [ORANGE, 'Well, confirmed'], ['#8d85a8', 'Claimed, not yet proved'], ['#6b736f', 'No date found']];
const Y0 = info.y0, Y1 = info.y1, R = {n: 0};            // R holds the points once they are here: x, y, right, kind, state
const S = {from: Y0, to: Y1, kinds: [true, true, true, false], state: '', find: null, playing: false};
const col = KIND.map(([c], i) => { const n = parseInt(c.slice(1), 16); return ((i > 1 ? 0xd0 : 0xf0) << 24 | (n & 255) << 16 | (n >> 8 & 255) << 8 | n >> 16) >>> 0; });
const upto = y => y < Y0 ? 0 : info.upto[y - Y0];          // points dated by the end of a year
const each = (fn, kinds = S.kinds) => {                   // every point shown now: those in the span of years, then the undated
  for (let i = upto(S.from - 1), e = upto(S.to); i < e; i++) if (R.ok[i] && kinds[R.k[i]]) fn(i);
  if (kinds[3]) for (let i = info.dated; i < R.n; i++) if (R.ok[i]) fn(i);
};
layers.rights = new ol.layer.Layer({className: 'rights', render: fs => {
  const c = R.canvas || (R.canvas = Object.assign(document.createElement('canvas'), {className: 'rights'})), pr = fs.pixelRatio, W = Math.round(fs.size[0] * pr), H = Math.round(fs.size[1] * pr);
  c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none';
  if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
  const g = c.getContext('2d'); if (!R.n) { g.clearRect(0, 0, W, H); return c; }
  const img = g.createImageData(W, H), px = new Uint32Array(img.data.buffer), res_ = fs.viewState.resolution, r = res_ / pr, [cx, cy] = fs.viewState.center, k = 1 / r, few = S.find && R.shown < 4000;
  const ox = (info.x - cx) / r + W / 2, oy = H / 2 - (info.y - cy) / r, d = Math.max(2, Math.round((few ? mix(4, 7, res_) : res_ < 60 ? 7 : mix(small.matches ? 1.3 : 1.7, 5, res_)) * pr)), edge = d >= 5 * pr ? 1 : 0;
  const paint = (i, v) => {   // a square, with a dark edge once it is big enough to need one
    const a = Math.round(ox + R.x[i] * k - d / 2), b = Math.round(oy - R.y[i] * k - d / 2); if (a < 1 || b < 1 || a + d >= W || b + d >= H) return;
    for (let q = -edge; q < d + edge; q++) for (let p = -edge, o = (b + q) * W + a; p < d + edge; p++) px[o + p] = p < 0 || q < 0 || p >= d || q >= d ? 0xff0f100c : v;
  };
  const fresh = S.playing ? upto(Math.max(S.from - 1, S.to - 3)) : 1e9;
  for (const want of [[3], [2], [0, 1]]) { const on = [0, 1, 2, 3].map(q => S.kinds[q] && want.includes(q)); if (on.some(Boolean)) each(i => { if (i < fresh || i >= info.dated) paint(i, col[R.k[i]]); }, on); }
  if (S.playing) each(i => { if (i >= fresh && i < info.dated) paint(i, 0xffe2e8e4); });
  g.putImageData(img, 0, 0); return c;
}});

// ---------- names along the water: they follow the bends of their river, on its smoother stretches, as in the story ----------
layers.water = new ol.layer.Vector({source: new ol.source.Vector(), declutter: 'text', style: f => new Style({text: new Text({
  text: f.get('t'), font: f.get('font'), placement: 'line', textBaseline: 'middle', maxAngle: 1.2, overflow: true, declutterMode: 'obstacle', padding: [1, 1, 1, 1], fill: new Fill({color: '#1259b8'}), stroke: new Stroke({color: '#fff', width: 3.5})})})});
const pen = document.createElement('canvas').getContext('2d'), widthOf = (t, font) => { pen.font = font; return pen.measureText(t).width; };
const partsOf = f => { const g = f.getGeometry(); return g.getType() === 'LineString' ? [g.getCoordinates()] : g.getCoordinates(); };
const NAMED = riverF.filter(f => f.get('name')).sort((a, b) => b.get('cls') - a.get('cls')), LAKES = lakeF.filter(f => f.get('name')).map(f => ({f, g: f.getGeometry(), area: f.getGeometry().getArea()})).sort((a, b) => b.area - a.area);
const STEP = 3, REACH = 9, WEIGHT = Array.from({length: 2 * REACH + 1}, (_, k) => Math.exp(-(((k - REACH) / 5) ** 2) / 2));
function even(px) {   // the same line with points STEP apart
  const out = [px[0]]; let need = STEP;
  for (let i = 1; i < px.length; i++) {
    let [x, y] = px[i - 1]; const [x1, y1] = px[i]; let d = Math.hypot(x1 - x, y1 - y);
    while (d >= need) { x += (x1 - x) * need / d; y += (y1 - y) * need / d; out.push([x, y]); d = Math.hypot(x1 - x, y1 - y); need = STEP; }
    need -= d;
  }
  return out;
}
const smooth = px => { const e = even(px); return even(e.map((_, i) => { let sx = 0, sy = 0, n = 0; WEIGHT.forEach((w, k) => { const p = e[i + k - REACH]; if (p) { sx += p[0] * w; sy += p[1] * w; n += w; } }); return [sx / n, sy / n]; })); };
function nameWater() {
  const src = layers.water.getSource(), sz = map.getSize(), r = map.getView().getResolution(); src.clear();
  if (!sz || !r || map.getView().getAnimating() || !layers.rivers.getVisible()) return;
  const [W, H] = sz, [cx, cy] = map.getView().getCenter(), s = small.matches, taken = [];
  const toPx = ([x, y]) => [(x - cx) / r + W / 2, (cy - y) / r + H / 2], toMap = ([x, y]) => [cx + (x - W / 2) * r, cy - (y - H / 2) * r];
  const zoomed = map.getView().getResolutionForExtent(BASIN, [W - (s ? 24 : 60), H - (s ? 24 : 60)]) / r, inView = ([x, y]) => x > -40 && y > -40 && x < W + 40 && y < H + 40;
  const runs = f => { const out = []; for (const part of partsOf(f)) { let run = null; for (const c of part) { const p = toPx(c); if (inView(p)) (run || out[out.push(run = []) - 1]).push(p); else run = null; } } return out.filter(o => o.length > 1); };
  const put = (t, font, fs, paths, ease = 0) => {
    const w = widthOf(t, font) + 6, n = Math.ceil(w / STEP); let best = null;
    for (const path of paths) for (let a = 0; a + n < path.length; a += 3) {
      let win = path.slice(a, a + n + 1); if (win[0][0] > win[n][0]) win = win.reverse(); let turn = 0, worst = 0;
      const dir = i => Math.atan2(win[i + 3][1] - win[i][1], win[i + 3][0] - win[i][0]);
      for (let i = 0; i + 6 <= n; i += 3) { let d = Math.abs(dir(i + 3) - dir(i)); if (d > Math.PI) d = 2 * Math.PI - d; turn += d; worst = Math.max(worst, d); }
      if (worst > .42 + ease || turn > Math.min(2.2, w / 75) + ease) continue;
      for (const side of [-1, 1]) {
        const gap = fs * .75 + 4, at = win.map((p, i) => { const q = win[Math.max(0, i - 2)], u = win[Math.min(n, i + 2)], L = Math.hypot(u[0] - q[0], u[1] - q[1]) || 1; return [p[0] - (u[1] - q[1]) / L * gap * side, p[1] + (u[0] - q[0]) / L * gap * side]; });
        const mid = win[n >> 1], cost = turn * 18 + Math.hypot(mid[0] - W / 2, mid[1] - H / 2) * .15 + (side > 0 ? 3 : 0);
        if ((!best || cost < best.cost) && !at.some(([x, y]) => x < 8 || y < 10 || x > W - 8 || y > H - 10 || taken.some(q => Math.hypot(x - q[0], y - q[1]) < q[2] + fs * .6))) best = {cost, at};
      }
    }
    if (!best) return false;
    for (let i = 0; i < best.at.length; i += 3) taken.push([...best.at[i], fs * .6 + 3]);
    src.addFeature(new ol.Feature({t, font, geometry: new ol.geom.LineString(best.at.map(toMap))})); return true;
  };
  const river = (f, less = 0, ironed = 0) => { const c = f.get('cls'), fs = (c === 3 ? 18 : c === 2 ? 15 : 13) - (s ? 3 : 0) - less; return put(f.get('name'), `italic 600 ${fs}px ${UI}`, fs, runs(f).map(run => { let p = smooth(run); for (let i = 0; i < ironed; i++) p = smooth(p); return p; }), less * .08); };
  [[0, 0], [2, 0], [4, 0], [2, 3], [4, 3], [4, 8]].some(q => river(COLO, ...q));
  if (zoomed <= 1.12) return;
  if (layers.lakes.getVisible()) for (const l of LAKES) if (l.area / r / r > 120) {   // a lake's name sits level across its middle
    const p = toPx(ol.extent.getCenter(l.g.getExtent())), fs = s ? 11 : 13, t = l.f.get('name'), font = `600 ${fs}px ${UI}`, w = widthOf(t, font) + 10;
    if (inView(p)) put(t, font, fs, [-6, 14, 34].map(dy => Array.from({length: Math.ceil(w / STEP) + 2}, (_, i) => [p[0] - w / 2 + i * STEP, p[1] + dy])));
  }
  for (const f of NAMED) if (f !== COLO && (f.get('cls') > 1 || zoomed > 1.25)) river(f);
}

const popEl = document.createElement('div'); popEl.className = 'pop'; popEl.hidden = true;
const popup = new ol.Overlay({element: popEl, positioning: 'bottom-center', offset: [0, -12], stopEvent: true});
const ringF = new ol.Feature(); add('ring', [ringF], new Style({image: new Circle({radius: 11, stroke: new Stroke({color: GOLD, width: 3})})}));
const BASIN = ol.extent.buffer(feats('basins').reduce((e, f) => ol.extent.extend(e, f.getGeometry().getExtent()), ol.extent.createEmpty()), 8000);
const map = new ol.Map({target: 'map', overlays: [popup],
  layers: ['relief', 'sea', 'basin', 'origin', 'context', 'edge', 'rivers', 'feeders', 'lakes', 'rights', 'pipes', 'divide', 'ends', 'gages', 'shares', 'tribes', 'users', 'cups', 'seniors', 'places', 'water', 'ring'].map(k => layers[k]),
  view: new ol.View({projection: 'BASIN', center: XY(-110.9, 37.3), resolution: 2400, minResolution: 4, maxResolution: 5000, enableRotation: false, extent: boxOf([[-121, 28], [-101, 46.5]]), constrainOnlyCenter: true}),
  interactions: ol.interaction.defaults.defaults({altShiftDragRotate: false, pinchRotate: false}),
  controls: ol.control.defaults.defaults({rotate: false, attributionOptions: {collapsible: true, collapsed: true}}).extend([new ol.control.ScaleLine({units: 'us', minWidth: 60})])});
const view = map.getView();
const fit = (e, ms = 900) => { shut(); view.cancelAnimations(); view.fit(e, {size: map.getSize(), padding: small.matches ? [60, 16, 30, 16] : [30, 30, 50, 30], minResolution: 40, duration: calm ? 0 : ms}); };
const shut = () => { popEl.hidden = true; popup.setPosition(undefined); ringF.setGeometry(undefined); };
const pop = (xy, html, below) => {
  popEl.innerHTML = '<button type="button" aria-label="Close">×</button>' + html; popEl.hidden = false; popEl.firstChild.onclick = shut;
  popup.setPositioning(below ? 'top-center' : 'bottom-center'); popup.setOffset([0, below ? 10 : -12]); popup.setPosition(xy); map.renderSync();   // so that it is measured where it now stands
  popup.panIntoView({margin: 12, animation: calm ? undefined : {duration: 250}});
};
const flyTo = (xy, r, done) => { shut(); view.cancelAnimations(); if (calm) { view.setCenter(xy); view.setResolution(r); return done(); } view.animate({center: xy, resolution: r, duration: 1000}, ok => ok && done()); };

// ---------- the layer list ----------
// id: group, name, swatch, the map layers it turns on, on at the start, what the colours mean
const CHOICES = {
  river: ['basin', 'Rivers and lakes', [WATER, 'l'], ['rivers', 'lakes', 'water'], 1],
  basin: ['basin', 'Upper and Lower Basin', [BLUE], ['basin'], 0, 'Blue is the Upper Basin, orange the Lower Basin.'],
  origin: ['basin', 'Where the water comes from', ['#4f97ea'], ['origin'], 0, 'Natural flow gained in each area, 1991 to 2020: brighter blue is more, up to 3.5 million acre-feet a year. Brown areas lose water. Grey has no figures.'],
  divide: ['basin', 'The Compact’s dividing line', [GOLD, 'd'], ['divide'], 0],
  places: ['basin', 'States and cities', [MUTED, 'c'], ['places'], 1],
  relief: ['basin', 'Terrain', ['#3b4441'], ['relief'], 1],
  cups: ['works', 'Reservoirs and how full they are', [BLUE], ['cups'], 0, `Each cup is sized by what the reservoir can hold. The water stands at its level on ${day(res[0].date)}.`],
  pipes: ['works', 'Canals and tunnels', [GOLD, 'l'], ['pipes', 'feeders', 'ends'], 0, 'Wider lines and larger circles carry more. A circle is where water leaves the river, or comes out of a tunnel.'],
  gages: ['works', 'River gages', [AQUA, 'c'], ['gages'], 0, 'Sized by the average flow of the last ten years on record.'],
  seniors: ['law', 'Large old rights', [INK, 'c'], ['seniors'], 0],
  tribes: ['law', 'Tribal rights, lower river', ['#b48ee8', 'c'], ['tribes'], 0, 'Sized by the most each reservation may divert.'],
  users: ['law', 'Largest users', [ORANGE, 'c'], ['users'], 0, `Sized by use, ${usr.years[0]} to ${usr.years[1]}. Green is farms, blue cities, gold the Central Arizona Project, orange water piped out of the basin.`],
  shares: ['law', 'State shares and use', [AQUA, 'c'], ['shares'], 0, 'The ring is the share on paper. The green circle is use since 2021, in million acre-feet a year.']};
const on = Object.fromEntries(Object.entries(CHOICES).map(([k, c]) => [k, !!c[4]]));
const swatch = ([c, cls = '']) => `<i class="${cls}" style="${cls === 'd' ? 'border-color' : 'background'}:${c}"></i>`;
for (const [k, c] of Object.entries(CHOICES)) $(`[data-group=${c[0]}]`).insertAdjacentHTML('beforeend', `<label class="row"><input type="checkbox" data-l="${k}">${swatch(c[2])}<span>${c[1]}</span></label>${c[5] ? `<p data-k="${k}">${c[5]}</p>` : ''}`);
const showLayers = () => { for (const [k, c] of Object.entries(CHOICES)) { for (const l of c[3]) layers[l].setVisible(on[k]); $(`[data-l=${k}]`).checked = on[k]; const p = $(`[data-k=${k}]`); if (p) p.hidden = !on[k]; } nameWater(); save(); };
$('#panel').addEventListener('change', e => { const k = e.target.dataset.l; if (k) { on[k] = e.target.checked; shut(); showLayers(); } });
$('#kinds').innerHTML = KIND.map(([c, t], i) => `<label class="row"><input type="checkbox" data-i="${i}">${swatch([c])}<span>${t}</span><b></b></label>`).join('');
$('#kinds').onchange = e => { S.kinds[e.target.dataset.i] = e.target.checked; shut(); bars(); count(); };
$('#state').insertAdjacentHTML('beforeend', info.states.map(s => [STATE[s], s]).sort().map(([t, s]) => `<option value="${s}">${t}</option>`).join(''));
$('#state').onchange = e => { S.state = e.target.value; filter(); if (S.state) toShown(); };

// ---------- the years ----------
const BIN = 5, box = $('#years'); let W = 0, X, timer;
box.innerHTML = `<div></div>${['from', 'to'].map(k => `<input type="range" id="y-${k}" min="${Y0}" max="${Y1}" step="1" aria-label="${k === 'from' ? 'First' : 'Last'} year">`).join('')}`;
const lo = $('#y-from'), hi = $('#y-to');
function bars() {   // new rights in each five years, by kind, for the filter in use
  W = Math.max(260, box.clientWidth); const H = box.clientHeight, L = 48, Rt = 14, T = 8, y0 = H - 42;
  X = y => L + (y - Y0) / (Y1 + 1 - Y0) * (W - L - Rt);
  const n = Math.ceil((Y1 + 1 - Y0) / BIN), b = R.bins || Array.from({length: n}, () => [0, 0, 0]), ks = [0, 1, 2].filter(i => S.kinds[i]);
  const top = Math.max(1, ...b.map(q => ks.reduce((a, i) => a + q[i], 0))), Y = v => y0 - v / top * (y0 - T);
  let g = `<line x1="${L}" x2="${W - Rt}" y1="${y0}" y2="${y0}" stroke="#47554f"/>${R.bins ? `<text x="${L - 7}" y="${T + 9}" text-anchor="end">${nf(top)}</text><text x="${L - 7}" y="${y0 + 2}" text-anchor="end">0</text>` : ''}`;
  b.forEach((q, j) => { let v = 0; for (const i of ks) if (q[i]) { g += `<rect data-y="${Y0 + j * BIN}" x="${X(Y0 + j * BIN) + .75}" width="${Math.max(1, X(Math.min(Y0 + (j + 1) * BIN, Y1 + 1)) - X(Y0 + j * BIN) - 1.5)}" y="${Y(v + q[i])}" height="${Y(v) - Y(v + q[i])}" fill="${KIND[i][0]}"/>`; v += q[i]; } });
  g += `<line x1="${X(Y0)}" x2="${X(Y1)}" y1="${y0 + 14}" y2="${y0 + 14}" stroke="#47554f" stroke-width="4" stroke-linecap="round"/><line id="run" y1="${y0 + 14}" y2="${y0 + 14}" stroke="${GOLD}" stroke-width="4"/>`;
  for (const t of W < 520 ? [1850, 1900, 1950, 2000] : [1850, 1875, 1900, 1925, 1950, 1975, 2000, 2025]) g += `<text x="${X(t)}" y="${H - 2}" text-anchor="middle">${t}</text>`;
  box.firstChild.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Bar chart of rights by the five-year period they date from">${g}</svg>`;
  for (const e of [lo, hi]) { e.style.left = X(Y0) - 11 + 'px'; e.style.width = X(Y1) - X(Y0) + 22 + 'px'; e.style.top = y0 + 0 + 'px'; }
  years();
}
function years() {
  lo.value = S.from; hi.value = S.to; lo.style.zIndex = S.from > (Y0 + Y1) / 2 ? 3 : 1; hi.style.zIndex = 2;
  $('#run').setAttribute('x1', X(S.from)); $('#run').setAttribute('x2', X(S.to));
  $$('rect', box).forEach(r => r.setAttribute('fill-opacity', +r.dataset.y + BIN > S.from && +r.dataset.y <= S.to ? 1 : .25));
  $('#span').textContent = S.from === S.to ? S.from : `${S.from}–${S.to}`;
}
const seen = {at: 0};
function count() {   // rights, not points: one with several places counts once
  if (!R.n) return; if (!seen.m) seen.m = new Uint32Array(info.rights); const v = ++seen.at; let n = 0, pts = 0; const by = [0, 0, 0, 0];
  const lone = i => i < info.dated || R.firstOf[R.r[i]] >= info.dated;   // a right that has a date anywhere is not counted as undated
  each(i => { pts++; const q = R.r[i]; if (seen.m[q] !== v && lone(i)) { seen.m[q] = v; n++; by[R.k[i]]++; } }, [true, true, true, true].map((_, i) => S.kinds[i]));
  // what each kind would show, whether or not it is ticked
  const all = ++seen.at, tot = [0, 0, 0, 0]; each(i => { const q = R.r[i]; if (seen.m[q] !== all && lone(i)) { seen.m[q] = all; tot[R.k[i]]++; } }, [true, true, true, true]);
  $$('#kinds b').forEach((e, i) => e.textContent = nf(tot[i])); $$('#kinds input').forEach((e, i) => e.checked = S.kinds[i]);
  R.shown = pts; const gone = by[3], t = n - gone;
  $('#count').textContent = gone ? `${nf(t)} dated rights and ${nf(gone)} undated` : `${plural(t, 'right')} dated in this span`;
  lo.setAttribute('aria-valuetext', `${S.from}`); hi.setAttribute('aria-valuetext', `${S.to}: ${plural(t, 'right')}`);
  $('#csv').disabled = !R.text || !pts; layers.rights.changed(); if (!S.playing) save();
}
const stop = () => { clearInterval(timer); if (!S.playing) return; S.playing = false; $('#play').textContent = 'Play'; count(); };
$('#play').onclick = () => {
  if (S.playing) return stop(); shut();
  if (S.from >= Y1) S.from = Y0; if (S.to >= Y1) S.to = S.from; S.playing = true; $('#play').textContent = 'Pause'; years(); count();
  timer = setInterval(() => { S.to++; if (S.to >= Y1) { S.to = Y1; years(); return stop(); } years(); count(); }, 100);
};
lo.oninput = () => { stop(); S.from = Math.min(+lo.value, S.to); years(); count(); };
hi.oninput = () => { stop(); S.to = Math.max(+hi.value, S.from); years(); count(); };
new ResizeObserver(() => { if (Math.max(260, box.clientWidth) !== W || box.clientHeight !== R.h) { R.h = box.clientHeight; bars(); } }).observe(box);

// which points pass the state and the search, and the bars that go with them
function filter() {
  if (!R.n) return; const T = R.text, f = S.find, st = info.states.indexOf(S.state), ok = R.ok; let has = null;
  if (f && T) {
    if (f.by === 'text') { const q = f.v.toLowerCase(), hit = a => a.map(t => t.toLowerCase().includes(q)), o = hit(T.owners), s = hit(T.sources); has = i => o[T.owner[i]] || s[T.source[i]]; }
    else { const v = T[f.by + 's'].indexOf(f.v); has = i => T[f.by][i] === v; }
  }
  for (let i = 0; i < R.n; i++) ok[i] = (st < 0 || R.s[i] === st) && (!has || has(i)) ? 1 : 0;
  const first = new Uint8Array(info.rights), b = Array.from({length: Math.ceil((Y1 + 1 - Y0) / BIN)}, () => [0, 0, 0]);
  for (let y = Y0, i = 0; y <= Y1; y++) for (const e = upto(y); i < e; i++) if (ok[i] && !first[R.r[i]]) { first[R.r[i]] = 1; b[Math.floor((y - Y0) / BIN)][R.k[i]]++; }
  R.bins = b; bars(); count();
}
function toShown() { let e = ol.extent.createEmpty(); each(i => ol.extent.extendCoordinate(e, [info.x + R.x[i], info.y + R.y[i]])); if (!ol.extent.isEmpty(e) || R.shown === 1) fit(ol.extent.buffer(e, 1500)); }

// ---------- search ----------
const THINGS = [...PLACES.map(p => [isState(p[2]) ? null : p[2], 'City', XY(p[0], p[1]), 250]),
  ...['cups', 'gages', 'users', 'tribes', 'seniors'].flatMap(k => layers[k].getSource().getFeatures().map(f => [f.get('name'), {cups: 'Reservoir', gages: 'River gage', users: 'Large user', tribes: 'Tribal right', seniors: 'Large old right'}[k], f.getGeometry().getCoordinates(), k === 'users' ? 500 : 250, k, f])),
  ...[...intakes, ...outlets].map(f => [f.get('name'), 'Canal or tunnel', f.getGeometry().getCoordinates(), 400, 'pipes', f]),
  ...NAMED.map(f => [f.get('name'), 'River', null, 0, 'river', f]), ...LAKES.filter(l => !res.some(r => l.f.get('name').includes(r.name))).map(l => [l.f.get('name'), 'Lake', null, 0, 'river', l.f])].filter(t => t[0]);
const q = $('#q'), found = $('#found'); let hits = [], wait;
function lists() {   // each name and stream, with how many rights carry it
  const T = R.text; for (const by of ['owner', 'source']) {
    const n = new Uint32Array(T[by + 's'].length), pairs = new Set(); for (let i = 0; i < R.n; i++) { const k = T[by][i] * 262144 + R.r[i]; if (!pairs.has(k)) { pairs.add(k); n[T[by][i]]++; } }
    T[by + 'N'] = n; T[by + 'L'] = T[by + 's'].map(t => t.toLowerCase());
  }
  T.idL = T.id.map(t => t.toLowerCase());
}
const rank = (list, t, count_, n) => { const out = []; for (let i = 0; i < list.length; i++) { const at = list[i].indexOf(t); if (at >= 0) out.push([list[i] === t ? 0 : at === 0 || list[i][at - 1] === ' ' ? 1 : 2, -(count_ ? count_[i] : 0), i]); } out.sort((a, b) => a[0] - b[0] || a[1] - b[1]); return [out.slice(0, n).map(o => o[2]), out.length]; };
function search() {
  const raw = q.value.trim().replace(/\s+/g, ' '), t = raw.toLowerCase(); hits = []; let h = ''; const T = R.text;
  const item = (label, small_, fn) => { h += `<button type="button" data-h="${hits.push(fn) - 1}"><span>${esc(label)}</span><small>${esc(small_)}</small></button>`; };
  if (t.length < 2) { found.hidden = true; return; }
  const [th] = rank(THINGS.map(x => x[0].toLowerCase()), t, null, 5);
  if (th.length) { h += '<div class="g">On the map</div>'; for (const i of th) item(THINGS[i][0], THINGS[i][1], () => showThing(THINGS[i])); }
  if (T) {
    const [ids] = /\d/.test(t) ? rank(T.idL, t, null, 6) : [[]], [ow, owN] = rank(T.ownerL, t, T.ownerN, 6), [so, soN] = rank(T.sourceL, t, T.sourceN, 6);
    if (ids.length) { h += '<div class="g">Right numbers</div>'; for (const i of ids) item(T.id[i], STATE[info.states[R.s[R.firstOf[i]]]], () => showRight(i)); }
    if (ow.length) { h += '<div class="g">Names on rights</div>'; for (const i of ow) item(T.owners[i], plural(T.ownerN[i], 'right'), () => find({by: 'owner', v: T.owners[i]})); }
    if (so.length) { h += '<div class="g">Streams and other sources</div>'; for (const i of so) item(T.sources[i], plural(T.sourceN[i], 'right'), () => find({by: 'source', v: T.sources[i]})); }
    if (owN + soN > 1) { h += '<div class="g">Everything</div>'; item(`All names and streams with “${raw}”`, `${nf(owN + soN)} spellings`, () => find({by: 'text', v: raw})); }
    if (!h) h = '<p>Nothing found. The states’ files shorten and misspell many names, so try one word.</p>';
  } else h += R.failed ? '<p>The names on the rights could not be loaded.</p>' : '<p>The names on the rights are still loading.</p>';
  found.innerHTML = h; found.hidden = false;
}
q.oninput = () => { clearTimeout(wait); wait = setTimeout(search, 120); }; q.onfocus = () => { if (q.value) search(); };
q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); clearTimeout(wait); search(); const b = $('button', found); if (b && !found.hidden) b.click(); } if (e.key === 'ArrowDown') { const b = $('button', found); if (b) { e.preventDefault(); b.focus(); } } if (e.key === 'Escape') found.hidden = true; };
found.onkeydown = e => { const bs = $$('button', found), i = bs.indexOf(document.activeElement); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const j = i + (e.key === 'ArrowDown' ? 1 : -1); j < 0 ? q.focus() : (bs[j] || bs[i]).focus(); } if (e.key === 'Escape') { found.hidden = true; q.focus(); } };
found.onclick = e => { const b = e.target.closest('button'); if (!b) return; found.hidden = true; panel(false); hits[+b.dataset.h](); };
document.addEventListener('pointerdown', e => { if (!small.matches && !e.target.closest('#found, #q')) found.hidden = true; });
function showThing([name, , xy, r, layer, f]) {
  stop(); if (layer) { on[layer] = true; showLayers(); }
  if (xy) return flyTo(xy, r, () => f ? pop(xy, f.get('html'), f.get('below')) : 0);
  fit(f.getGeometry().getExtent());
}
function find(f) {
  stop(); S.find = f; q.value = ''; S.state = ''; $('#state').value = '';
  chip(); filter();
  // open up the years and kinds if they would hide what was asked for
  let n = 0; each(() => n++); if (!n) { S.from = Y0; S.to = Y1; each(() => n++); } if (!n) S.kinds = [true, true, true, true];
  bars(); count(); toShown();
}
const chip = () => { const f = S.find; $('#chip').hidden = !f; if (f) $('#chip span').textContent = f.by === 'text' ? `Names and streams with “${f.v}”` : (f.by === 'source' ? 'Source: ' : 'Name: ') + (f.v || 'none given'); };
$('#chip button').onclick = () => { S.find = null; chip(); filter(); };
function showRight(j) {
  stop(); const got = []; for (let i = R.firstOf[j]; i < R.n; i++) if (R.r[i] === j) got.push(i);
  S.find = null; chip(); S.state = ''; $('#state').value = ''; for (const i of got) S.kinds[R.k[i]] = true;
  const y = R.yearOf(got[0]); if (y) { S.from = Math.min(S.from, y); S.to = Math.max(S.to, y); } filter();
  const xy = at(got[0]); flyTo(xy, 40, () => { ringF.setGeometry(new ol.geom.Point(xy)); pop(xy, one(got[0]) + (got.length > 1 ? `<br>Takes water at ${got.length} places` : '')); });
}

// ---------- one right in words ----------
const at = i => [info.x + R.x[i], info.y + R.y[i]];
const parts = v => { const y = Math.floor(v / 10000), m = Math.floor(v / 100) % 100, d = v % 100; return m < 1 || m > 12 ? [y] : d < 1 || d > 31 ? [y, m] : [y, m, d]; };
const when = v => { const [y, m, d] = parts(v); return [d, m && MON[m - 1], y].filter(Boolean).join(' '); };
const iso = v => v ? parts(v).map((p, i) => String(p).padStart(i ? 2 : 4, '0')).join('-') : '';
function record(st, id) {   // the state's own page for a right, where its address can be worked out from the number
  let m; if (st === 'UT') return 'https://www.waterrights.utah.gov/search/?q=' + encodeURIComponent(id);
  if (st === 'CO' && (m = /^(\d{7})\b/.exec(id))) return 'https://dwr.state.co.us/Tools/Structures/' + m[1];
  if (st === 'NV' && (m = /^(\w+)/.exec(id))) return 'https://tools.water.nv.gov/permitinformation.aspx?app=' + m[1];
  if (st === 'NM' && (m = /^([A-Z]+)-(\d+)(?:-(\w+))?$/.exec(id))) return `https://nmwrrs.ose.nm.gov/ReportDispatcher?type=WRHTML&name=WaterRightSummaryHTML.jrxml&basin=${m[1]}&nbr=${m[2]}&suffix=${m[3] || ''}`;
}
function one(i) {
  const T = R.text, st = info.states[R.s[i]]; if (!T) return `<b>${KIND[R.k[i]][1]}</b><br>${i < info.dated ? 'Dated ' + (R.yearOf(i) === Y0 ? Y0 + ' or earlier' : R.yearOf(i)) : ''}<br><span class="m">Details are still loading.</span>`;
  const id = T.id[R.r[i]], own = T.owners[T.owner[i]], src = T.sources[T.source[i]], use = T.uses[T.use[i]], ty = T.types[T.type[i]], url = record(st, id);
  const amt = [T.cfs[i] && `${T.cfs[i].toLocaleString('en-US', {maximumFractionDigits: 4})} cubic feet a second`, T.af[i] && `${T.af[i].toLocaleString('en-US', {maximumFractionDigits: 2})} acre-feet`].filter(Boolean).join(', ');
  return `<b>${esc(own || src || id)}</b><br>${T.date[i] ? 'Dated ' + when(T.date[i]) : 'No date found'}<br>${KIND[R.k[i]][1].replace('No date found', 'Right')}${own && src ? `<br>From ${esc(src)}` : ''}${use ? `<br>For ${esc(use.toLowerCase() === 'other' ? 'other uses' : use.toLowerCase())}` : ''}${amt ? '<br>Up to ' + amt : ''}<br><span class="m">${STATE[st]} ${esc(id)}${ty ? ', ' + esc(ty) : ''}</span>${url ? `<br><a href="${esc(url)}" target="_blank" rel="noopener">State record</a>` : ''}`;
}
function rightsAt([mx, my]) {
  if (!R.n || !layers.rights.getVisible()) return null; const r = view.getResolution() * (small.matches ? 9 : 6), x = mx - info.x, y = my - info.y, got = [], had = new Set(); let pts = 0;
  each(i => { if (Math.abs(R.x[i] - x) < r && Math.abs(R.y[i] - y) < r) { pts++; if (!had.has(R.r[i])) { had.add(R.r[i]); got.push(i); } } });
  if (!got.length) return null; if (got.length === 1) return {xy: at(got[0]), html: one(got[0])};
  const some = got.slice(0, 25), dated = got.filter(i => i < info.dated);
  return {xy: [mx, my], html: `<b>${nf(got.length)} rights at or near this spot</b><br><span class="m">${dated.length ? 'Oldest first. ' : ''}${got.length > 25 ? 'The first 25 are listed; zoom in to separate them.' : ''}</span><div class="many">${some.map(i => `<div class="one">${one(i)}</div>`).join('')}</div>`};
}
const PICK = ['cups', 'gages', 'shares', 'tribes', 'users', 'seniors', 'ends', 'pipes'].map(k => layers[k]);
const hit = e => map.forEachFeatureAtPixel(e.pixel, f => f.get('html') && f, {hitTolerance: 4, layerFilter: l => PICK.includes(l)});
map.on('singleclick', e => { stop(); shut(); const f = hit(e); if (f) return pop(f.getGeometry().getType() === 'Point' ? f.getGeometry().getCoordinates() : e.coordinate, f.get('html'), f.get('below')); const r = rightsAt(e.coordinate); if (r) pop(r.xy, r.html); });
map.on('pointermove', e => { if (!e.dragging) map.getTargetElement().style.cursor = hit(e) ? 'pointer' : ''; });
map.on('movestart', () => layers.water.setOpacity(0)); map.on('moveend', () => { nameWater(); layers.water.setOpacity(1); save(); });

// ---------- downloads ----------
function give(name, type, parts_) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(parts_, {type})); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); }
$('#csv').onclick = () => {
  const T = R.text, [x0, y0, x1, y1] = $('#inview').checked ? view.calculateExtent(map.getSize()) : [-1e9, -1e9, 1e9, 1e9];
  const c = t => /[",\n]/.test(t) || /^[=+@-]/.test(t) ? `"${(/^[=+@-]/.test(t) ? "'" : '') + t.replace(/"/g, '""')}"` : t;   // the quote mark stops a spreadsheet reading a name as a formula
  const kinds = ['stream_confirmed', 'well_confirmed', 'claimed', 'no_date'], out = ['state,right_number,kind,priority_date,name,source,use,right_type,flow_cfs,volume_acre_feet,longitude,latitude\n']; let n = 0;
  each(i => { const [x, y] = at(i); if (x < x0 || x > x1 || y < y0 || y > y1) return; const [lon, lat] = LL(x, y); n++;
    out.push([info.states[R.s[i]], c(T.id[R.r[i]]), kinds[R.k[i]], iso(T.date[i]), c(T.owners[T.owner[i]]), c(T.sources[T.source[i]]), c(T.uses[T.use[i]]), c(T.types[T.type[i]]), T.cfs[i] || '', T.af[i] || '', lon.toFixed(5), lat.toFixed(5)].join(',') + '\n'); });
  if (!n) { note('No rights are in view.'); return setTimeout(note, 3000); }
  give('colorado-river-water-rights.csv', 'text/csv', ['\ufeff', ...out]);
};
const GEO = {'Rivers': ['rivers', () => geo.rivers], 'Lakes': ['lakes', () => geo.lakes], 'Basin and sub-basins': ['basins', () => geo.subbasins], 'Canals': ['canals', () => mov.canals], 'Tunnels': ['tunnels', () => mov.tunnels]};
const FILES = [['Reservoirs now', 'reservoirs_now.csv'], ['Largest lower river users', 'lower_basin_users.csv'], ['Canals by year', 'lower_canals.csv'], ['Tunnels', 'tunnels.csv'], ['Use by state', 'use_by_state.csv'], ['Rights by year', 'rights_by_year.csv']];
$('#files').innerHTML = Object.keys(GEO).map(k => `<li><span>${k}</span><button type="button" data-g="${k}">GeoJSON</button></li>`).join('') + FILES.map(([t, f]) => `<li><span>${t}</span><a href="data/${f}" download>CSV</a></li>`).join('');
$('#files').onclick = e => {
  const k = e.target.dataset.g; if (!k) return; const fs = fmtJ.readFeatures(GEO[k][1]());
  for (const f of fs) { const id = f.get('id'), t = mov.tunnelUse.find(x => x.id === id), d = named.draws[id] || named.lines[id]; if (t) f.setProperties({name: tunnelName(t), owner: t.owner, acre_feet_a_year: Math.round(t.kaf * 1000)}); else if (d) f.set('name', d[0]); }
  give(`colorado-river-${GEO[k][0]}.geojson`, 'application/geo+json', [fmtJ.writeFeatures(fs, {featureProjection: 'BASIN', dataProjection: 'EPSG:4326', decimals: 5})]);
};

// ---------- the panel on a phone ----------
function panel(open) { if (!small.matches) return; $('#panel').classList.toggle('open', open); $('#done').hidden = !open; $('#open').setAttribute('aria-expanded', open); if (open) $('#done').focus(); }
$('#open').onclick = () => panel(true); $('#done').onclick = () => { panel(false); $('#open').focus(); };
small.addEventListener('change', () => { $('#panel').classList.remove('open'); $('#done').hidden = true; });

// ---------- the address keeps the view, so that it can be shared ----------
let ready = false, saveT;
function save() {
  if (!ready) return; clearTimeout(saveT); saveT = setTimeout(() => {
    const [lon, lat] = LL(...view.getCenter()), p = new URLSearchParams(); p.set('at', [lon.toFixed(3), lat.toFixed(3), Math.round(view.getResolution())].join(','));
    if (S.from !== Y0 || S.to !== Y1) p.set('years', S.from + '-' + S.to); if (S.state) p.set('state', S.state); if (S.find) p.set(S.find.by, S.find.v);
    p.set('rights', S.kinds.map(Number).join('')); p.set('layers', Object.keys(on).filter(k => on[k]).join(','));
    history.replaceState(null, '', '#' + p);
  }, 300);
}
const p = new URLSearchParams(location.hash.slice(1));
{
  const y = /^(\d{4})-(\d{4})$/.exec(p.get('years') || ''), c = v => Math.max(Y0, Math.min(Y1, +v)); if (y) { S.from = c(y[1]); S.to = Math.max(S.from, c(y[2])); }
  if (/^[01]{4}$/.test(p.get('rights') || '')) S.kinds = [...p.get('rights')].map(v => v === '1');
  if (info.states.includes(p.get('state'))) $('#state').value = S.state = p.get('state');
  for (const by of ['owner', 'source', 'text']) if (p.get(by)) S.find = {by, v: p.get(by)};
  if (p.has('layers')) { const l = p.get('layers').split(','); for (const k in on) on[k] = l.includes(k); }
}
showLayers(); chip(); bars(); $$('#kinds input').forEach((e, i) => e.checked = S.kinds[i]);
const v = (p.get('at') || '').split(',').map(Number);
if (v.length === 3 && v.every(Number.isFinite) && v[2] > 0) { view.setCenter(XY(v[0], v[1])); view.setResolution(v[2]); } else { map.updateSize(); fit(BASIN, 0); }
new ResizeObserver(() => map.updateSize()).observe($('#map'));

// ---------- the rights arrive: first the points, then the words ----------
async function unpack(name) {   // gzip, unless the server or the browser has already undone it
  const b = await load(name).then(r => r.arrayBuffer()), h = new Uint8Array(b, 0, 2); if (h[0] !== 0x1f || h[1] !== 0x8b) return b;
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
note('Loading the water rights');
const words = unpack('explore_text.bin'); words.catch(() => {});
try {
  const b = new Uint8Array(await unpack('explore_points.bin')), n = info.n; if (b.length !== n * 11) throw new Error('points');
  const wide = o => { const a = new Uint32Array(n); for (let i = 0; i < n; i++) a[i] = b[o + i] | b[o + n + i] << 8 | b[o + 2 * n + i] << 16; return a; };
  Object.assign(R, {x: wide(0), y: wide(3 * n), r: wide(6 * n), k: b.subarray(9 * n, 10 * n), s: b.subarray(10 * n), ok: new Uint8Array(n).fill(1), firstOf: new Int32Array(info.rights).fill(-1), n});
  for (let i = 0; i < n; i++) if (R.firstOf[R.r[i]] < 0) R.firstOf[R.r[i]] = i;
  R.yearOf = i => { if (i >= info.dated) return 0; let a = 0, z = info.upto.length - 1; while (a < z) { const m = a + z >> 1; info.upto[m] > i ? z = m : a = m + 1; } return Y0 + a; };
  filter(); $('#play').disabled = false; note('');
} catch (e) { note('The water rights could not be loaded. Reload the page to try again.'); }
ready = true;
if (R.n) try { R.text = JSON.parse(new TextDecoder().decode(await words)); lists(); if (S.find) filter(); else count(); if (q.value && document.activeElement === q) search(); } catch (e) { R.failed = true; }
document.documentElement.dataset.ready = '1';
})();
