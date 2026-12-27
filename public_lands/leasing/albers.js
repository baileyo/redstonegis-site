// North America Albers Equal Area Conic (ESRI:102008) for the MapLibre maps (casemap.js).
// MapLibre only knows Web Mercator's square world, so the Albers plane is laid on that square: 96 W, 40 N goes to its middle, and Albers
// meters are multiplied by SCALE, which gives each zoom level the ground scale it has on a Mercator map at 40 N. What MapLibre takes
// for a longitude and latitude is then only a place on the square: place() gives it for a real one, and real() goes back.
// The lease shapes are put there by .github/lease-map/albers.py, so the two must agree. Base map tiles are reshaped here as they load.
window.albers = (function () {
  'use strict';
  var RAD = Math.PI / 180, A = 6378137, F = 1 / 298.257222101, E2 = F * (2 - F), E = Math.sqrt(E2);
  var LAT0 = 40 * RAD, LON0 = -96, LAT1 = 20 * RAD, LAT2 = 60 * RAD, SCALE = 1 / Math.cos(40 * RAD), SIDE = 2 * Math.PI * A;
  var q = function (p) { var s = Math.sin(p); return (1 - E2) * (s / (1 - E2 * s * s) - Math.log((1 - E * s) / (1 + E * s)) / (2 * E)); };
  var m2 = function (p) { return Math.pow(Math.cos(p), 2) / (1 - E2 * Math.pow(Math.sin(p), 2)); };
  var N = (m2(LAT1) - m2(LAT2)) / (q(LAT2) - q(LAT1)), C = m2(LAT1) + N * q(LAT1), RHO0 = A * Math.sqrt(C - N * q(LAT0)) / N;

  // meters on the square, from its middle
  function forward(lon, lat) {
    var rho = A * Math.sqrt(C - N * q(lat * RAD)) / N, t = N * RAD * ((lon - LON0 + 540) % 360 - 180);
    return [SCALE * rho * Math.sin(t), SCALE * (RHO0 - rho * Math.cos(t))];
  }
  function inverse(x, y) {
    x /= SCALE; y = RHO0 - y / SCALE;
    var want = (C - (x * x + y * y) * N * N / (A * A)) / N, lon = Math.atan2(x, y) / N / RAD;
    if (Math.abs(want) >= q(Math.PI / 2) || Math.abs(lon) > 120) return null;  // nothing on the earth is there
    var p = Math.asin(want / 2);
    for (var i = 0; i < 8; i++) {
      var s = Math.sin(p), d = 1 - E2 * s * s, step = d * d / (2 * Math.cos(p)) * (want - q(p)) / (1 - E2);
      p += step; if (Math.abs(step) < 1e-11) break;
    }
    return [(lon + LON0 + 540) % 360 - 180, p / RAD];
  }
  function place(lon, lat) {
    var m = forward(lon, lat);
    return [m[0] / A / RAD, Math.atan(Math.sinh(m[1] / A)) / RAD];
  }
  function real(at) { return inverse(at.lng * RAD * A, A * Math.asinh(Math.tan(at.lat * RAD))); }

  // the box on the square that holds a box of longitudes and latitudes
  function bounds(w, s, e, n) {
    var b = [[180, 90], [-180, -90]];
    for (var i = 0; i <= 20; i++) for (var j = 0; j <= 20; j++) {
      var p = place(w + (e - w) * i / 20, s + (n - s) * j / 20);
      for (var k = 0; k < 2; k++) { b[0][k] = Math.min(b[0][k], p[k]); b[1][k] = Math.max(b[1][k], p[k]); }
    }
    return b;
  }

  // GeoJSON points and lines. Long pieces of a line are split first: the 49th parallel is a curve in Albers.
  function line(l) {
    var out = [place(l[0][0], l[0][1])];
    for (var i = 1; i < l.length; i++) {
      var a = l[i - 1], b = l[i], n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / 0.1));
      for (var k = 1; k <= n; k++) out.push(place(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n));
    }
    return out;
  }
  function geojson(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw r; return r.json(); }).then(function (g) {
      (g.features || [g]).forEach(function (f) {
        var o = f.geometry;
        o.coordinates = o.type === 'Point' ? place(o.coordinates[0], o.coordinates[1]) : o.coordinates.map(line);
      });
      return g;
    });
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

  function reshape(src, z, x, y) {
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

  // A MapLibre raster source that shows Web Mercator tiles in Albers. protocol() must have been called first.
  function raster(id, url, maxzoom, more) {
    sources[id] = { url: url, maxzoom: maxzoom };
    // one level past the source's last, for Alaska
    return Object.assign({ type: 'raster', tiles: ['albers://' + id + '/{z}/{x}/{y}'], tileSize: T, maxzoom: maxzoom + 1 }, more);
  }
  function protocol() {
    maplibregl.addProtocol('albers', function (req) {
      var p = req.url.slice(9).split('/');
      return reshape(sources[p[0]], Number(p[1]), Number(p[2]), Number(p[3])).then(function (img) { return { data: img }; });
    });
  }

  // ---------- scale bar, with the projection's name: MapLibre's own would measure on the square
  function Scale() {}
  Scale.prototype.onAdd = function (map) {
    var el = document.createElement('div'), box = this.el = document.createElement('div'), name = document.createElement('div');
    box.className = 'maplibregl-ctrl'; box.style.marginBottom = '40px';  // clear of the credits, which can be as wide as the map
    el.className = 'maplibregl-ctrl-scale'; name.textContent = 'North America Albers Equal Area Conic';
    name.style.cssText = 'margin-top:3px;font:11px Inter,system-ui,sans-serif;color:#1B1E23;text-shadow:0 0 2px #FFF,0 0 2px #FFF,0 0 3px #FFF';
    box.appendChild(el); box.appendChild(name);
    this.map = map;
    this.draw = function () {
      var y = map.getContainer().clientHeight / 2, x = map.getContainer().clientWidth / 2, a = real(map.unproject([x - 50, y])), b = real(map.unproject([x + 50, y]));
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

  return { forward: forward, inverse: inverse, place: place, real: real, bounds: bounds, geojson: geojson, raster: raster, protocol: protocol, Scale: Scale };
})();
