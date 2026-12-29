// Builds public_lands/leasing/base_map/: the state boundaries and cities drawn over the relief and imagery base maps, and the
// states' rough areas, which tell the maps what state they are looking at (projection.js).
//
//   npm install --no-save topojson-server topojson-simplify topojson-client all-the-cities
//   node tools/leasing-basemap/build.js
//
// State boundaries: Census Bureau cartographic boundaries, as served by BLM. Cities: GeoNames (CC BY 4.0), 2,000 people or more.
const fs = require('fs'), path = require('path');
const { topology } = require('topojson-server'), { presimplify, simplify } = require('topojson-simplify'), client = require('topojson-client');
const OUT = path.join(__dirname, '../../public_lands/leasing/base_map');
const STATES = 'https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer/0/query';

async function states() {
  const features = [];
  for (let at = 0; ; at += 5) {
    const q = new URLSearchParams({ where: '1=1', outFields: 'STUSPS,NAME', orderByFields: 'STUSPS', outSR: 4326, resultOffset: at, resultRecordCount: 5, geometryPrecision: 6, f: 'geojson' });
    const r = await (await fetch(STATES + '?' + q)).json();
    if (!r.features) throw new Error(JSON.stringify(r));
    features.push(...r.features);
    if (r.features.length < 5) break;
  }
  if (features.length < 50) throw new Error('Only ' + features.length + ' states');
  // Borders between states keep bends of about 100 m, since they are read against parcels; the coast only about 500 m.
  // The ends of a line never move, so the two still meet.
  const topo = presimplify(topology({ s: { type: 'FeatureCollection', features } }));
  const mesh = (area, which) => { const t = simplify(topo, area); return client.mesh(t, t.objects.s, which).coordinates; };
  const round = l => l.map(c => c.map(v => Math.round(v * 1e4) / 1e4));
  const coordinates = mesh(1e-6, (a, b) => a !== b).concat(mesh(3e-5, (a, b) => a === b)
    .filter(l => l.length > 6)).map(round);
  fs.writeFileSync(path.join(OUT, 'states.json'), JSON.stringify({ type: 'Feature', properties: {}, geometry: { type: 'MultiLineString', coordinates } }));
  areas(topo, features);
  console.log(features.length, 'states,', coordinates.reduce((n, l) => n + l.length, 0), 'points');
}

// The 50 states and DC to about 2 km, each with its box. Alaska's box leaves out the Aleutians west of 170 W.
function areas(topo, features) {
  const t = simplify(topo, 3e-4), all = client.feature(t, t.objects.s).features, out = [];
  all.forEach((f, i) => {
    const p = features[i].properties;
    if (['AS', 'GU', 'MP', 'PR', 'VI'].includes(p.STUSPS) || !f.geometry) return;
    const polys = (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).map(q => [q[0].map(c => c.map(v => Math.round(v * 1e3) / 1e3))]).filter(q => q[0].length > 4);
    const pts = polys.flat(2), x = pts.map(c => c[0]), y = pts.map(c => c[1]);
    const box = p.STUSPS === 'AK' ? [-170, 54, -130, 71.5] : [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)];
    out.push({ type: 'Feature', properties: { st: p.STUSPS, name: p.NAME, box }, geometry: { type: 'MultiPolygon', coordinates: polys } });
  });
  if (out.length !== 51) throw new Error('Areas for ' + out.length + ' states');
  fs.writeFileSync(path.join(OUT, 'areas.json'), JSON.stringify({ type: 'FeatureCollection', features: out }));
}

// Each city gets the first zoom it shows at: large enough for that zoom (state capitals from zoom 5), and clear of the cities already there
function cities() {
  const FLOOR = { 3: 400000, 4: 250000, 5: 50000, 6: 20000, 7: 8000, 8: 4000, 9: 2000 }, GAP = [90, 34];
  const all = require('all-the-cities').filter(c => c.country === 'US' && !/^PPL(X|H|Q|W)$/.test(c.featureCode) && c.population >= 2000)
    .map(c => ({ n: { 'New York City': 'New York', 'Lexington-Fayette': 'Lexington' }[c.name] || c.name.replace(/, D\.C\.$/, ''), p: c.population, cap: /^PPL[AC]$/.test(c.featureCode), at: c.loc.coordinates }))
    .sort((a, b) => (b.n === 'Washington') * 2e6 - (a.n === 'Washington') * 2e6 + b.p - a.p);
  const placed = [];
  Object.keys(FLOOR).map(Number).forEach(z => {
    const world = 512 * 2 ** z, xy = c => [(c.at[0] + 180) / 360 * world, (0.5 - Math.asinh(Math.tan(c.at[1] * Math.PI / 180)) / 2 / Math.PI) * world];
    placed.forEach(c => { c.xy = xy(c); });
    all.forEach(c => {
      if (c.z || c.p < FLOOR[z] && !(c.cap && z >= 5)) return;
      const p = xy(c);
      if (placed.some(o => Math.abs(o.xy[0] - p[0]) < GAP[0] && Math.abs(o.xy[1] - p[1]) < GAP[1])) return;
      c.z = z; c.xy = p; placed.push(c);
    });
  });
  const features = placed.map(c => ({ type: 'Feature', properties: { n: c.n, z: c.z }, geometry: { type: 'Point', coordinates: c.at.map(v => Math.round(v * 1e3) / 1e3) } }));
  fs.writeFileSync(path.join(OUT, 'cities.json'), JSON.stringify({ type: 'FeatureCollection', features }));
  console.log(features.length, 'cities;', features.filter(f => f.properties.z < 5).map(f => f.properties.n).join(', '));
}

states().then(cities);
