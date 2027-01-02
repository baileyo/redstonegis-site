// The projections of the leasing maps, and the rule for when each is used. The continental view is in North America Albers Equal Area Conic
// (ESRI:102008). Once one state fills the map, the view is in the UTM zone that covers most of that state (NAD83).
//   projection.choose() is that rule, for the MapLibre maps (casemap.js) and the OpenLayers maps (sales.js).
//   The rest is for MapLibre, which only knows Web Mercator's square world. Each projection's plane is laid on that square: its origin (96 W,
//   40 N, or the zone's central meridian at 4,400,000 m north) goes to the middle, and meters are multiplied by SCALE, which gives each zoom
//   level the ground scale it has on a Mercator map at 40 N. What MapLibre takes for a longitude and latitude is then only a place on the
//   square: place() gives it for a real one, and real() goes back.
// The lease shapes are put there by .github/lease-map/project.py, so the two must agree. Base map tiles are reshaped here as they load.
window.projection = (function () {
  'use strict';
  var HERE = document.currentScript.src;  // the pages in colorado/ use this file too
  var RAD = Math.PI / 180, A = 6378137, F = 1 / 298.257222101, E2 = F * (2 - F), E = Math.sqrt(E2);
  var SCALE = 1 / Math.cos(40 * RAD), SIDE = 2 * Math.PI * A;
  var ZONES = {}, BY_ZONE = { 5: 'AK HI', 10: 'OR WA', 11: 'CA ID NV', 12: 'AZ MT UT', 13: 'CO NM WY', 14: 'KS ND NE OK SD TX', 15: 'AR IA LA MN MO WI',
    16: 'AL IL IN KY MI MS TN', 17: 'FL GA NC OH SC VA WV', 18: 'CT DC DE MD NJ NY PA VT', 19: 'MA ME NH RI' };
  Object.keys(BY_ZONE).forEach(function (z) { BY_ZONE[z].split(' ').forEach(function (st) { ZONES[st] = Number(z); }); });
  var turn = function (lon) { return (lon + 540) % 360 - 180; };

  // Each has forward(lon, lat) to its own meters from its origin, and inverse(x, y), which gives null where nothing on the earth is.
  function albers() {
    var LAT0 = 40 * RAD, LON0 = -96, LAT1 = 20 * RAD, LAT2 = 60 * RAD;
    var q = function (p) { var s = Math.sin(p); return (1 - E2) * (s / (1 - E2 * s * s) - Math.log((1 - E * s) / (1 + E * s)) / (2 * E)); };
    var m2 = function (p) { return Math.pow(Math.cos(p), 2) / (1 - E2 * Math.pow(Math.sin(p), 2)); };
    var N = (m2(LAT1) - m2(LAT2)) / (q(LAT2) - q(LAT1)), C = m2(LAT1) + N * q(LAT1), RHO0 = A * Math.sqrt(C - N * q(LAT0)) / N;
    return { zone: 0, name: 'North America Albers Equal Area Conic', forward: function (lon, lat) {
      var rho = A * Math.sqrt(C - N * q(lat * RAD)) / N, t = N * RAD * turn(lon - LON0);
      return [rho * Math.sin(t), RHO0 - rho * Math.cos(t)];
    }, inverse: function (x, y) {
      y = RHO0 - y;
      var want = (C - (x * x + y * y) * N * N / (A * A)) / N, lon = Math.atan2(x, y) / N / RAD;
      if (Math.abs(want) >= q(Math.PI / 2) || Math.abs(lon) > 120) return null;
      var p = Math.asin(want / 2);
      for (var i = 0; i < 8; i++) {
        var s = Math.sin(p), d = 1 - E2 * s * s, step = d * d / (2 * Math.cos(p)) * (want - q(p)) / (1 - E2);
        p += step; if (Math.abs(step) < 1e-11) break;
      }
      return [turn(lon + LON0), p / RAD];
    } };
  }
  function utm(zone) {  // Krueger's series
    var LON0 = 6 * zone - 183, NORTH0 = 4400000, n = F / (2 - F), n2 = n * n, n3 = n2 * n, n4 = n3 * n, R = 0.9996 * A / (1 + n) * (1 + n2 / 4 + n4 / 64);
    var AL = [n / 2 - 2 * n2 / 3 + 5 * n3 / 16 + 41 * n4 / 180, 13 * n2 / 48 - 3 * n3 / 5 + 557 * n4 / 1440, 61 * n3 / 240 - 103 * n4 / 140, 49561 * n4 / 161280];
    var BE = [n / 2 - 2 * n2 / 3 + 37 * n3 / 96 - n4 / 360, n2 / 48 + n3 / 15 - 437 * n4 / 1440, 17 * n3 / 480 - 37 * n4 / 840, 4397 * n4 / 161280];
    return { zone: zone, name: 'UTM zone ' + zone + 'N, NAD83', forward: function (lon, lat) {
      var d = turn(lon - LON0) * RAD, s = Math.sin(lat * RAD), t = Math.sinh(Math.atanh(s) - E * Math.atanh(E * s));
      var xi = Math.atan2(t, Math.cos(d)), eta = Math.asinh(Math.sin(d) / Math.hypot(t, Math.cos(d))), x = eta, y = xi;
      AL.forEach(function (a, j) { j = 2 * (j + 1); x += a * Math.cos(j * xi) * Math.sinh(j * eta); y += a * Math.sin(j * xi) * Math.cosh(j * eta); });
      return [R * x, R * y - NORTH0];
    }, inverse: function (x, y) {
      var eta = x / R, xi = (y + NORTH0) / R, u = eta, v = xi;
      if (Math.abs(eta) > 0.8 || Math.abs(xi) > 1.55) return null;  // some 45 degrees to the side, or past the pole
      BE.forEach(function (b, j) { j = 2 * (j + 1); u -= b * Math.cos(j * xi) * Math.sinh(j * eta); v -= b * Math.sin(j * xi) * Math.cosh(j * eta); });
      var t0 = Math.sin(v) / Math.hypot(Math.sinh(u), Math.cos(v)), psi = Math.asinh(t0), s = Math.tanh(psi);
      for (var i = 0; i < 6; i++) s = Math.tanh(psi + E * Math.atanh(E * s));
      return [turn(Math.atan2(Math.sinh(u), Math.cos(v)) / RAD + LON0), Math.asin(s) / RAD];
    } };
  }
  var made = {};
  function get(zone) { return made[zone] || (made[zone] = zone ? utm(zone) : albers()); }

  // ---------- which one
  var areas = [], loading;
  function load() {
    return loading || (loading = fetch(new URL('base_map/areas.json', HERE).href).then(function (r) { if (!r.ok) throw r; return r.json(); }).then(function (g) {
      areas = g.features.map(function (f) { return { st: f.properties.st, name: f.properties.name, box: f.properties.box, polys: f.geometry.coordinates, zone: ZONES[f.properties.st] }; });
    }));
  }
  function inside(ring, x, y) {
    var on = false;
    for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      var a = ring[i], b = ring[j];
      if (a[1] > y !== b[1] > y && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) on = !on;
    }
    return on;
  }
  function stateAt(lon, lat) { return areas.filter(function (s) { return s.polys.some(function (p) { return inside(p[0], lon, lat); }); })[0] || null; }
  function state(st) { return areas.filter(function (s) { return s.st === st || s.name === st; })[0] || null; }

  // the box, in a projection's meters, that holds a box of longitudes and latitudes
  function extent(proj, b) {
    var e = [Infinity, Infinity, -Infinity, -Infinity];
    for (var i = 0; i <= 20; i++) for (var j = 0; j <= 20; j++) {
      var p = proj.forward(b[0] + (b[2] - b[0]) * i / 20, b[1] + (b[3] - b[1]) * j / 20);
      e = [Math.min(e[0], p[0]), Math.min(e[1], p[1]), Math.max(e[2], p[0]), Math.max(e[3], p[1])];
    }
    return e;
  }
  // Meters to a pixel at which a state fills a map of w by h pixels. A small state counts as filling it once 440 km fill 940 pixels.
  function fills(s, w, h) {
    var e = extent(get(s.zone), s.box);
    return Math.max((e[2] - e[0]) / (w - 20), (e[3] - e[1]) / (h - 20), 468);
  }
  // The rule. now: { zone, st, held } as returned last time ({ zone: 0 } at first); at: the real longitude and latitude in the middle of the map;
  // res: meters to a pixel. A state the person picked is held while the map stays on it, though the middle of its box may be over the border.
  function choose(now, at, res, w, h) {
    var s = now.st && state(now.st), here = at && stateAt(at[0], at[1]);
    if (s && res > fills(s, w, h) * 1.5) s = null;
    if (s && now.held && at && at[0] > s.box[0] && at[0] < s.box[2] && at[1] > s.box[1] && at[1] < s.box[3] && res > fills(s, w, h) / 2) return now;
    if (s && (!here || here === s)) return { zone: s.zone, st: s.st };
    if (here && res <= fills(here, w, h) * (s ? 1.5 : 1.03)) return { zone: here.zone, st: here.st };
    return { zone: 0 };
  }

  // ---------- MapLibre's square
  function place(proj, lon, lat) {
    var m = proj.forward(lon, lat);
    return [SCALE * m[0] / A / RAD, Math.atan(Math.sinh(SCALE * m[1] / A)) / RAD];
  }
  function real(proj, at) { return proj.inverse(at.lng * RAD * A / SCALE, A * Math.asinh(Math.tan(at.lat * RAD)) / SCALE); }
  function bounds(proj, box) {
    var e = extent(proj, box), lngLat = function (x, y) { return [SCALE * x / A / RAD, Math.atan(Math.sinh(SCALE * y / A)) / RAD]; };
    return [lngLat(e[0], e[1]), lngLat(e[2], e[3])];
  }
  function resolution(zoom) { return SIDE / 512 / Math.pow(2, zoom) / SCALE; }

  // GeoJSON points and lines. Long pieces of a line are split first: the 49th parallel is a curve in Albers and in UTM.
  // UTM is only good some way to the sides of its zone, so what is further off is left out there.
  // put(point) gives a point's new coordinates.
  function reshapeAll(proj, g, put) {
    var near = function (c) { return !proj.zone || Math.abs(turn(c[0] - 6 * proj.zone + 183)) < 35; };
    var lines = function (all) {
      var out = [];
      all.forEach(function (l) {
        var part = [];
        l.forEach(function (b, i) {
          if (!near(b)) { if (part.length > 1) out.push(part); part = []; return; }
          if (part.length) {
            var a = l[i - 1], n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / 0.1));
            for (var k = 1; k < n; k++) part.push(put([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]));
          }
          part.push(put(b));
        });
        if (part.length > 1) out.push(part);
      });
      return out;
    };
    return { type: 'FeatureCollection', features: (g.features || [g]).filter(function (f) { return f.geometry.type !== 'Point' || near(f.geometry.coordinates); }).map(function (f) {
      var o = f.geometry;
      return { type: 'Feature', properties: f.properties, geometry: { type: o.type, coordinates: o.type === 'Point' ? put(o.coordinates) : lines(o.coordinates) } };
    }) };
  }
  var files = {};
  function geojson(proj, url, put) {
    files[url] = files[url] || fetch(url).then(function (r) { if (!r.ok) throw r; return r.json(); });
    return files[url].then(function (g) { return reshapeAll(proj, g, put || function (c) { return place(proj, c[0], c[1]); }); });
  }

  // ---------- base map tiles
  var T = 256, CELL = 16, sources = {}, kept = new Map();
  // a Web Mercator tile's pixels, or null where the service has none
  function pixels(url) {
    var hit = kept.get(url);
    if (hit) { kept.delete(url); kept.set(url, hit); return hit; }
    hit = fetch(url).then(function (r) {
      if (r.status === 404) return null;
      if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url);
      return r.blob().then(createImageBitmap).then(function (img) {
        var c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true }); c.width = c.height = T;
        g.drawImage(img, 0, 0, T, T); img.close();
        return new Uint32Array(g.getImageData(0, 0, T, T).data.buffer);
      });
    });
    hit.catch(function () { kept.delete(url); });
    kept.set(url, hit);
    if (kept.size > 80) kept.delete(kept.keys().next().value);
    return hit;
  }

  function reshape(src, proj, z, x, y) {
    var inverse = function (u, v) { return proj.inverse(u / SCALE, v / SCALE); };
    var side = SIDE / Math.pow(2, z), left = x * side - SIDE / 2, top = SIDE / 2 - y * side, n = T / CELL + 1, i, j;
    var mid = inverse(left + side / 2, top - side / 2);
    // Source pixels are about the map's size over the lower 48 and half that in Alaska, so there one level up will do. Not when zoomed out:
    // the services draw each level differently, and the change would show as a seam across the map.
    var level = Math.min(src.maxzoom, z > 5 && mid && mid[1] > 53 ? z - 1 : z);
    var tiles = Math.pow(2, level), world = T * tiles, at = [], need = {};
    // where a grid of the tile's points falls in the source, in pixels; between them it is as good as straight
    for (j = 0; j < n; j++) for (i = 0; i < n; i++) {
      var p = inverse(left + side * i * CELL / T, top - side * j * CELL / T);
      at.push(p && Math.abs(p[1]) < 85 ? [(p[0] + 180) / 360 * world - 0.5, (0.5 - Math.asinh(Math.tan(p[1] * RAD)) / (2 * Math.PI)) * world - 0.5] : null);
    }
    var cells = [];
    for (j = 0; j < n - 1; j++) for (i = 0; i < n - 1; i++) {
      var c = [at[j * n + i], at[j * n + i + 1], at[(j + 1) * n + i], at[(j + 1) * n + i + 1]];
      if (c.some(function (v) { return !v; })) continue;
      // a cell over the date line: count on past the edge of the source
      c = c.map(function (v) { return c[0][0] - v[0] > world / 2 ? [v[0] + world, v[1]] : v[0] - c[0][0] > world / 2 ? [v[0] - world, v[1]] : v; });
      cells.push([i, j, c]);
      var xs = c.map(function (v) { return v[0]; }), ys = c.map(function (v) { return v[1]; });
      for (var ty = Math.floor(Math.min.apply(0, ys) / T); ty <= Math.floor((Math.max.apply(0, ys) + 1) / T); ty++) {
        for (var tx = Math.floor(Math.min.apply(0, xs) / T); tx <= Math.floor((Math.max.apply(0, xs) + 1) / T); tx++) {
          if (ty >= 0 && ty < tiles) need[(tx + tiles) % tiles + '/' + ty] = 1;
        }
      }
    }
    var names = Object.keys(need);
    return Promise.all(names.map(function (k) {
      var xy = k.split('/');
      return pixels(src.url.replace('{z}', level).replace('{x}', xy[0]).replace('{y}', xy[1]));
    })).then(function (got) {
      var data = {}, out = new ImageData(T, T);
      names.forEach(function (k, m) { data[k] = got[m]; });
      cells.forEach(function (cell) { fill(out.data, cell, data, tiles); });
      return createImageBitmap(out);
    });
  }
  function fill(px, cell, data, tiles) {
    var c = cell[2], lastX = NaN, lastY = NaN, tile = null;
    var pick = function (u, v) {
      var tx = Math.floor(u / T), ty = Math.floor(v / T);
      if (tx !== lastX || ty !== lastY) { lastX = tx; lastY = ty; tile = data[(tx + tiles) % tiles + '/' + ty]; }
      return tile ? tile[(v - ty * T) * T + u - tx * T] : 0;
    };
    for (var j = 0; j < CELL; j++) for (var i = 0; i < CELL; i++) {
      var a = (i + 0.5) / CELL, b = (j + 0.5) / CELL;
      var u = (c[0][0] * (1 - a) + c[1][0] * a) * (1 - b) + (c[2][0] * (1 - a) + c[3][0] * a) * b;
      var v = (c[0][1] * (1 - a) + c[1][1] * a) * (1 - b) + (c[2][1] * (1 - a) + c[3][1] * a) * b;
      var u0 = Math.floor(u), v0 = Math.floor(v), s = u - u0, t = v - v0, red = 0, green = 0, blue = 0, alpha = 0;
      for (var k = 0; k < 4; k++) {
        var w = (k & 1 ? s : 1 - s) * (k & 2 ? t : 1 - t), p = pick(u0 + (k & 1), v0 + (k >> 1)), f = w * (p >>> 24);
        red += f * (p & 255); green += f * (p >> 8 & 255); blue += f * (p >> 16 & 255); alpha += f;
      }
      if (!alpha) continue;
      var o = ((cell[1] * CELL + j) * T + cell[0] * CELL + i) * 4;
      px[o] = red / alpha + 0.5; px[o + 1] = green / alpha + 0.5; px[o + 2] = blue / alpha + 0.5; px[o + 3] = alpha + 0.5;
    }
  }

  // A MapLibre raster source that shows Web Mercator tiles in the map's projection. protocol() must have been called first;
  // to change the projection, give the source tiles(id, proj).
  function tiles(id, proj) { return ['reshape://' + id + '/' + proj.zone + '/{z}/{x}/{y}']; }
  function raster(id, url, maxzoom, more) {
    sources[id] = { url: url, maxzoom: maxzoom };
    // one level past the source's last, for Alaska
    return Object.assign({ type: 'raster', tiles: tiles(id, get(0)), tileSize: T, maxzoom: maxzoom + 1 }, more);
  }
  function protocol() {
    maplibregl.addProtocol('reshape', function (req) {
      var p = req.url.slice(10).split('/');
      return reshape(sources[p[0]], get(Number(p[1])), Number(p[2]), Number(p[3]), Number(p[4])).then(function (img) { return { data: img }; });
    });
  }

  // ---------- scale bar, with the projection's name: MapLibre's own would measure on the square
  function Scale(proj) { this.proj = proj; }
  Scale.prototype.onAdd = function (map) {
    var el = document.createElement('div'), box = this.el = document.createElement('div'), name = document.createElement('div');
    box.className = 'maplibregl-ctrl'; box.style.marginBottom = '40px';  // clear of the credits, which can be as wide as the map
    el.className = 'maplibregl-ctrl-scale';
    name.style.cssText = 'margin-top:3px;padding:1px 5px;font:11px Inter,system-ui,sans-serif;color:#1B1E23;background:rgba(255,255,255,.75);width:max-content';
    box.appendChild(el); box.appendChild(name);
    this.map = map;
    var self = this;
    this.draw = function () {
      name.textContent = self.proj.name;
      var y = map.getContainer().clientHeight / 2, x = map.getContainer().clientWidth / 2, a = real(self.proj, map.unproject([x - 50, y])), b = real(self.proj, map.unproject([x + 50, y]));
      if (!a || !b) return;
      var h = Math.pow(Math.sin((b[1] - a[1]) * RAD / 2), 2) + Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.pow(Math.sin((b[0] - a[0]) * RAD / 2), 2);
      var feet = 2 * 6371008.8 * Math.asin(Math.sqrt(h)) * 3.28084, miles = feet > 5280, most = miles ? feet / 5280 : feet;
      var ten = Math.pow(10, Math.floor(Math.log(most) / Math.LN10)), n = [5, 3, 2, 1].filter(function (k) { return k * ten <= most; })[0] * ten;
      el.style.width = 100 * n / most + 'px'; el.textContent = n + (miles ? ' mi' : ' ft');
    };
    map.on('move', this.draw); map.on('resize', this.draw); this.draw();
    return box;
  };
  Scale.prototype.onRemove = function () { this.map.off('move', this.draw); this.map.off('resize', this.draw); this.el.remove(); };

  return { ZONES: ZONES, get: get, load: load, state: state, choose: choose, extent: extent, place: place, real: real, bounds: bounds, resolution: resolution,
    geojson: geojson, raster: raster, tiles: tiles, protocol: protocol, Scale: Scale };
})();
