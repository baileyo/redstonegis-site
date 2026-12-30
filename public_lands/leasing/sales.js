// Public Lands Lease Explorer: fills the sales, nominations and sale review pages, and
// the two sale cards on the home page, from sale_data/ (built weekly on Aurelius1 by
// mlrs_sales.py from BLM's National Fluids Lease Sale System). If sale_data/ is
// missing, the pages keep their prototype content.
(function () {
  'use strict';
  var SCALE = ['#FBE3E0', '#F2AFA7', '#DE6E64', '#B9342F', '#7E171B'];
  var INK = '#1B1E23', MUT = '#565C65', RED = '#A3242A', LINE = '#DEDBD3';
  var $ = function (id) { return document.getElementById(id); };
  var set = function (id, text) { var el = $(id); if (el) el.textContent = text; };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US', { maximumFractionDigits: 0 }); };
  var usd = function (n) {
    n = Number(n || 0);
    if (n >= 1e6) return '$' + (n / 1e6).toLocaleString('en-US', { maximumFractionDigits: 1 }) + ' million';
    return '$' + n.toLocaleString('en-US', { maximumFractionDigits: 0 });
  };
  var dollars = function (n, cents) {
    return n == null ? '' : '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: cents ? 2 : 0, maximumFractionDigits: cents ? 2 : 0 });
  };
  // what a set of leases came to; money only from leases whose bids BLM has posted
  var totals = function (rows) {
    var t = { n: rows.length, acres: 0, high: null, rental: 0, bonus: 0, fee: 0, total: 0, bidN: 0, bidAcres: 0, perAcre: null };
    rows.forEach(function (r) {
      t.acres += r.acres || 0;
      if (r.total == null) return;
      t.bidN++; t.bidAcres += r.acres || 0;
      t.rental += r.rental || 0; t.bonus += r.bonus || 0; t.fee += r.admin_fee || 0; t.total += r.total;
      if (r.bid_per_acre != null) t.high = Math.max(t.high || 0, r.bid_per_acre);
    });
    if (t.bidAcres) t.perAcre = t.total / t.bidAcres;
    return t;
  };
  // the money columns, in the order of BLM's results report, with the total per acre after them
  var moneyCells = function (t) {
    var td = function (v) { return '<td style="text-align:right">' + v + '</td>'; };
    var acres = td(!t.n ? '' : t.acres.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
    if (!t.bidN) return acres + '<td colspan="6" style="text-align:right;color:' + MUT + '">' + (t.n ? 'Bids not posted by BLM' : '') + '</td>';
    return acres + td(dollars(t.high, t.high % 1)) + td(dollars(t.rental)) + td(dollars(t.bonus)) + td(dollars(t.fee)) + td(dollars(t.total)) +
      td('<strong>' + dollars(t.perAcre, true) + '</strong>');
  };
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var niceDate = function (iso) {
    if (!iso) return '';
    var p = iso.split('-');
    return Number(p[2]) + ' ' + MONTHS[Number(p[1]) - 1] + ' ' + p[0];
  };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  var safeUrl = function (u) { return /^https:\/\//.test(u || '') ? u : '#'; };
  var chip = function (t, bg, fg) {
    return '<span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;background:' + bg + ';color:' + fg + '">' + esc(t) + '</span>';
  };
  var getJSON = function (u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r.json(); }); };
  var fill = function (id, values, label) {
    var el = $(id); if (!el) return;
    values.forEach(function (v) {
      var o = document.createElement('option'); o.value = v; o.textContent = label ? label(v) : v; el.appendChild(o);
    });
  };
  var uniq = function (a) { return a.filter(function (v, i) { return v && a.indexOf(v) === i; }).sort(); };
  var STATE_NOTE = 'States are BLM administrative states: NM includes Oklahoma, Kansas and Texas, and ES is Eastern States.';
  var HELD = { 'Sale Held': 1, 'Sale Completed': 1 };
  // individuals' names are withheld in the data; they are not ranked as one buyer
  var named = function (r) { return r.lessee && r.lessee.indexOf('name withheld') === -1; };
  var asOf = null;

  function shade(values, unit, onClick) {
    var vals = Object.keys(values).map(function (k) { return values[k]; }).filter(Boolean).sort(function (a, b) { return a - b; });
    if (!vals.length) return;
    var breaks = [1, 2, 3, 4].map(function (i) { return vals[Math.floor(vals.length * i / 5)]; });
    document.querySelectorAll('rect.tm').forEach(function (rect) {
      var st = rect.getAttribute('data-st'), n = values[st] || 0, cls = 0;
      while (cls < 4 && n >= breaks[cls]) cls++;
      rect.setAttribute('fill', n ? SCALE[cls] : '#F2F0EA');
      var t = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      t.textContent = st + ': ' + fmt(n) + ' ' + unit;
      rect.appendChild(t);
      var label = document.querySelector('text.tmt[data-st="' + st + '"]');
      if (label) label.setAttribute('fill', n && cls >= 3 ? '#FFFFFF' : INK);
      if (n && onClick) { rect.style.cursor = 'pointer'; rect.addEventListener('click', function () { onClick(st); }); }
    });
    document.querySelectorAll('.tmnote').forEach(function (el) { el.textContent = 'Hover a state for its ' + unit + ', click to list them'; });
  }

  // ---------- stage of a scheduled sale, from its dates
  function stage(s) {
    if (s.status === 'Postponed') return chip('Postponed' + (s.reason ? ': ' + s.reason : ''), '#F6D9D6', '#7E171B');
    if (s.status === 'Cancelled') return chip('Cancelled', '#EFEDE6', INK);
    if (s.protest_end && s.notice && asOf >= s.notice && asOf <= s.protest_end) return chip('Protest period to ' + niceDate(s.protest_end), '#FBE7CF', '#7A4410');
    if (s.notice && asOf >= s.notice) return chip('Sale notice posted', '#DCE7F2', '#1F4466');
    if (s.cutoff && asOf <= s.cutoff) return chip('Taking nominations to ' + niceDate(s.cutoff), '#DCEBDD', '#1F5130');
    return chip('Parcels in review' + (s.reason ? ': ' + s.reason : ''), '#EFEDE6', INK);
  }
  function docLinks(s) {
    var d = s.docs || [];
    var notice = d.filter(function (x) { return x.category === 'Sale Notice' || x.category === 'Amend Sale Notice'; });
    var out = notice.slice(0, 2).map(function (x) {
      return '<a href="' + esc(safeUrl(x.url)) + '" rel="noopener">' + esc(x.category === 'Amend Sale Notice' ? 'Amended notice' : 'Sale notice') + '</a>';
    });
    var nepa = d.filter(function (x) { return x.category === 'NEPA Link'; })[0];
    // a NEPA Link record holds the ePlanning address in its title
    if (nepa) out.push('<a href="' + esc(safeUrl(/^https:\/\//.test(nepa.title || '') ? nepa.title : nepa.url)) + '" rel="noopener">Environmental review</a>');
    var files = s.files || d.length;
    if (files > out.length) out.push('<a href="https://nflss.blm.gov/s/sales" rel="noopener">' + fmt(files) + ' files in NFLSS</a>');
    return out.join(' · ') || '<span style="color:' + MUT + '">None yet</span>';
  }

  function mapBtn(s) {
    return '<button type="button" class="mapbtn" data-sale="' + esc(s.id) + '" data-st="' + esc(s.state) + '" aria-label="Map the ' + esc(s.state + ' ' + niceDate(s.date)) + ' sale" style="height:32px;padding:0 12px;border:1px solid ' + RED + ';border-radius:6px;background:#FFFFFF;color:' + RED + ';font:inherit;font-size:13px;font-weight:600;cursor:pointer">Map</button>';
  }

  // ---------- upcoming sales page
  function salesPage(sales) {
    var upcoming = sales.filter(function (s) { return !HELD[s.status] && (s.date || '') >= asOf; });
    var parcels = upcoming.reduce(function (t, s) { return t + (s.parcels || 0); }, 0);
    var acres = upcoming.reduce(function (t, s) { return t + (s.acres || 0); }, 0);
    set('k-sales', fmt(upcoming.length)); set('kn-sales', 'Next: ' + (upcoming.length ? niceDate(upcoming.map(function (s) { return s.date; }).sort()[0]) : 'none scheduled'));
    set('k-parcels', fmt(parcels)); set('kn-parcels', fmt(acres) + ' acres, where BLM has listed them');
    set('s-asof', 'Updated weekly; data as of ' + niceDate(asOf) + '.');
    fill('s-state', uniq(upcoming.map(function (s) { return s.state; })));
    fill('s-type', uniq(upcoming.map(function (s) { return s.type; })));
    var draw = function () {
      var st = $('s-state').value, ty = $('s-type').value;
      var rows = upcoming.filter(function (s) { return (!st || s.state === st) && (!ty || s.type === ty); })
        .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
      $('st').innerHTML = rows.map(function (s) {
        return '<tr><th scope="row">' + esc(niceDate(s.date)) + '</th><td>' + esc(s.state) + '</td><td>' + esc(s.type) + '</td><td style="text-align:right">' +
          (s.parcels ? fmt(s.parcels) : '<span style="color:' + MUT + '">Not set</span>') + '</td><td style="text-align:right">' + (s.acres ? fmt(s.acres) : '') +
          '</td><td>' + stage(s) + '</td><td>' + docLinks(s) + '</td><td>' +
          (s.parcels ? mapBtn(s) : '') +
          '</td></tr>';
      }).join('') || '<tr><td colspan="8" style="color:' + MUT + '">No scheduled sales match.</td></tr>';
      set('st-more', fmt(rows.length) + ' scheduled sales. ' + STATE_NOTE);
    };
    $('s-state').addEventListener('change', function () { draw(); saleShapes(this.value, upcoming); });
    $('s-type').addEventListener('change', draw);
    $('st').addEventListener('click', function (e) {
      var b = e.target.closest('button.mapbtn'); if (!b) return;
      saleShapes(b.getAttribute('data-st'), upcoming, b.getAttribute('data-sale'));
    });
    draw();
  }

  // ---------- nominations page
  function nomsPage(summ) {
    if (!summ) return;
    set('n-asof', 'Updated weekly; data as of ' + niceDate(asOf) + '.');
    set('k-noms', fmt(summ.open)); set('kn-noms', 'Of ' + fmt(summ.total) + ' nominated lands on record');
    set('k-nacres', fmt(summ.open_acres));
    var acresBy = {};
    Object.keys(summ.open_by_state).forEach(function (k) { acresBy[k] = summ.open_by_state[k].acres; });
    shade(acresBy, 'open nominated acres', function (st) { $('n-state').value = st; loadNoms(st); $('nf').scrollIntoView({ behavior: 'smooth' }); });

    // funnel: lands filed in the last two calendar years, by where they stand now
    var y0 = Number(asOf.slice(0, 4)) - 1, sums = [0, 0, 0, 0, 0, 0], counts = [0, 0, 0, 0, 0, 0];
    var bucket = { Pending: 1, Submitted: 1, Filed: 1, Sold: 3, 'Not Sold': 4, Unavailable: 5, Withdrawn: 5, 'Unable to Process': 5, Duplicate: 5 };
    summ.counts.forEach(function (c) {
      if (Number(c[1]) < y0) return;
      var b = bucket[c[2]]; if (b === undefined) return;
      sums[0] += c[4]; counts[0] += c[3]; sums[b] += c[4]; counts[b] += c[3];
      if (b >= 3 && b <= 4) { sums[2] += c[4]; counts[2] += c[3]; }
    });
    document.querySelectorAll('.fn-bar').forEach(function (el) {
      var i = Number(el.getAttribute('data-i')); el.style.width = (sums[0] ? Math.max(0.5, sums[i] / sums[0] * 100) : 0) + '%';
    });
    document.querySelectorAll('.fn-n').forEach(function (el) { var i = Number(el.getAttribute('data-i')); el.textContent = fmt(sums[i]) + ' ac'; });
    set('fn-sub', 'Acres nominated since 1 Jan ' + y0 + ', by where they stand now.');
    set('fn-note', 'On a sale counts lands already offered, sold or not. Not available includes lands BLM found closed to leasing, already leased or duplicated, and nominations withdrawn or not processed. ' + fmt(counts[0]) + ' land records in all.');

    var states = Object.keys(summ.open_by_state).sort();
    fill('n-state', states, function (st) { return st + ' (' + fmt(summ.open_by_state[st].lands) + ')'; });
    fill('n-status', ['Pending', 'Submitted', 'Filed', 'On a scheduled sale']);
    $('n-state').addEventListener('change', function () { loadNoms(this.value); });
    $('n-q').addEventListener('input', drawNoms); $('n-status').addEventListener('change', drawNoms);
    $('n-dl').addEventListener('click', downloadNoms);
    $('nt').addEventListener('click', function (e) { var tr = e.target.closest('tr[data-land]'); if (tr) zoomTo(tr.getAttribute('data-land')); });
    var h = (location.hash || '').slice(1).toUpperCase();
    if (h && summ.open_by_state[h]) { $('n-state').value = h; loadNoms(h); }
  }

  // ---------- map of nominated lands and sale parcels (OpenLayers, loaded only when a state is chosen).
  // Drawn in the state's UTM zone, or in Albers when more than a state is in view (projection.js has the rule); USGS The National
  // Map draws the basemap in that projection (basemap.js has the choices), and OpenLayers reshapes BLM's public lands tiles to it.
  var OL_VER = '10.11.0', PROJ4_VER = '2.23.0', map = null, mapReady = null, shapeCache = {}, byLand = {};
  var vsrc = null, vlayer = null, bases = {}, overlay = null, look = { hi: '', focus: null, view: null, fc: null };
  var statesSrc = null, citiesSrc = null;
  function loadScript(src) {
    return new Promise(function (ok, fail) { var js = document.createElement('script'); js.src = src; js.onload = ok; js.onerror = fail; document.head.appendChild(js); });
  }
  function hexA(hex, a) {
    var n = parseInt(hex.slice(1), 16); return 'rgba(' + (n >> 16) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
  }
  function colorOf(p) { return p.c || (p.onsale ? '#1F4466' : p.status === 'Pending' ? RED : '#C2701A'); }
  function styleFor(f, res) {
    var p = f.getProperties(), col = colorOf(p), dim = look.focus && p.sale !== look.focus ? 0.22 : 1;
    var sale = !!p.f, wide = res > 120;
    var out = [new ol.style.Style({
      fill: new ol.style.Fill({ color: hexA(p.f || col, (p.approx ? 0.2 : p.a || 0.55) * dim) }),
      stroke: new ol.style.Stroke({ color: hexA(col, dim), width: p.a ? (wide ? 0.6 : 1.2) : sale ? (wide ? 1.5 : 2.5) : (wide ? 2 : 0.8) })
    })];
    if (p.approx) out.push(new ol.style.Style({ stroke: new ol.style.Stroke({ color: hexA(INK, dim), width: 1.2, lineDash: [4, 4] }) }));
    if (look.hi && p.land === look.hi) out.push(new ol.style.Style({ stroke: new ol.style.Stroke({ color: '#000', width: 3 }) }));
    // small lands vanish when a whole state is in view, so they also show as dots there
    if (res > 150) out.push(new ol.style.Style({
      geometry: function (g) { g = g.getGeometry(); return g.getInteriorPoints ? g.getInteriorPoints() : g.getInteriorPoint(); },
      // a shaded lease keeps its shade as a dot, a little larger so that the shade can be read
      image: new ol.style.Circle({ radius: p.a ? (res > 600 ? 3.5 : 4.5) : res > 600 ? 2.5 : 3.5, fill: new ol.style.Fill({ color: p.a ? p.f : hexA(col, 0.85 * dim) }),
        stroke: p.a ? new ol.style.Stroke({ color: col, width: 1 }) : undefined })
    }));
    return out;
  }
  // ---------- parcel labels, from about 1:100,000 in. Map scale is worked out at the usual 96 dots per inch.
  var PX = 0.0254 / 96, LABEL_SCALE = 110000, lsrc = null, llayer = null;
  // past sales: the lease serial number. Upcoming sales: the parcel number, since BLM gives a serial only once a lease
  // issues. Nominations: the nomination's serial number.
  function labelOf(p) {
    if (p.review) return (p.serial || p.parcel) + (p.ta != null ? '\n' + acreLabel(p.ta) : '');
    var r = byLand[p.land] || {};
    return p.parcel || (p.sale && r.parcel) || r.application || '';
  }
  // one label for each block of touching pieces, so a parcel in scattered blocks is named on every block
  function drawLabels(feats) {
    var groups = {}, out = [];
    feats.forEach(function (f) {
      var p = f.getProperties(), t = labelOf(p); if (!t) return;
      var k = t + '|' + (p.sale || ''), g = groups[k] = groups[k] || { t: t, sale: p.sale, polys: [] };
      f.getGeometry().getPolygons().forEach(function (poly) { g.polys.push({ g: poly, e: poly.getExtent(), up: -1 }); });
    });
    Object.keys(groups).forEach(function (k) {
      var ps = groups[k].polys, near = 30, blocks = {};
      var root = function (i) { while (ps[i].up >= 0) i = ps[i].up; return i; };
      for (var i = 0; i < ps.length; i++) for (var j = 0; j < i; j++) {
        var a = ps[i].e, b = ps[j].e;
        if (a[0] - near <= b[2] && b[0] - near <= a[2] && a[1] - near <= b[3] && b[1] - near <= a[3]) {
          var x = root(i), y = root(j); if (x !== y) ps[x].up = y;
        }
      }
      ps.forEach(function (q, i) { var r = root(i); (blocks[r] = blocks[r] || []).push(q); });
      Object.keys(blocks).forEach(function (r) {
        var e = ol.extent.createEmpty(); blocks[r].forEach(function (q) { ol.extent.extend(e, q.e); });
        var c = ol.extent.getCenter(e), best = null, d0 = Infinity;
        blocks[r].forEach(function (q) {
          var m = ol.extent.getCenter(q.e), d = Math.pow(m[0] - c[0], 2) + Math.pow(m[1] - c[1], 2);
          if (d < d0) { d0 = d; best = q; }
        });
        out.push(new ol.Feature({ geometry: new ol.geom.Point(best.g.getInteriorPoint().getCoordinates().slice(0, 2)), t: groups[k].t, sale: groups[k].sale, size: ol.extent.getArea(e) }));
      });
    });
    out.sort(function (a, b) { return b.get('size') - a.get('size'); }); // where labels collide, the larger block keeps its own
    lsrc.clear(); lsrc.addFeatures(out);
  }
  function labelStyle(f, res) {
    if (look.focus && f.get('sale') !== look.focus) return null;
    var t = f.get('t');
    // a past sale zoomed out: only the total per acre
    if (res > LABEL_SCALE * PX) { t = t.split('\n')[1]; if (!t) return null; }
    return new ol.style.Style({ zIndex: -f.get('size'), text: new ol.style.Text({ text: t, offsetY: res > 150 ? -12 : 0, // clear of the dots drawn there
      font: '600 12px Inter,system-ui,sans-serif', overflow: true,
      fill: new ol.style.Fill({ color: INK }), stroke: new ol.style.Stroke({ color: '#FFFFFF', width: 3.5 }) }) });
  }
  function cityStyle(f, res) {
    // the zoom each city starts at is a web map zoom; at 40 degrees north that is this many meters to a pixel
    if (f.get('z') > Math.log(59959 / res) / Math.LN2) return null;
    var big = f.get('z') <= 4, halo = new ol.style.Stroke({ color: 'rgba(255,255,255,.92)', width: 3 }), ink = new ol.style.Fill({ color: INK });
    return new ol.style.Style({ zIndex: -f.get('z'), image: new ol.style.Circle({ radius: big ? 4 : 3.5, fill: ink, stroke: new ol.style.Stroke({ color: '#FFFFFF', width: 1.5 }) }),
      text: new ol.style.Text({ text: f.get('n'), font: big ? '600 13px Inter,system-ui,sans-serif' : '500 12px Inter,system-ui,sans-serif', textAlign: 'left', offsetX: 7, fill: ink, stroke: halo }) });
  }
  // the state lines and cities, again in each new projection
  function drawBase(code) {
    [[baseMap.states, statesSrc], [baseMap.cities, citiesSrc]].forEach(function (x) {
      projection.geojson(projection.get(look.view.zone), x[0], function (c) { return c; }).then(function (g) {
        if (codeOf(look.view.zone) !== code) return;
        x[1].clear(); x[1].addFeatures(new ol.format.GeoJSON().readFeatures(g, { dataProjection: 'EPSG:4326', featureProjection: code }));
      }).catch(function () {});
    });
  }
  function showScale() {
    var res = map.getView().getResolution(); if (!res || !look.view) return;
    var n = res / PX, step = Math.pow(10, Math.floor(Math.log(n) / Math.LN10) - 1);
    set('nmap-zone', projection.get(look.view.zone).name + ' · 1:' + fmt(Math.round(n / step) * step));
  }
  function popupHtml(p) {
    if (p.review) return reviewPopup(p);
    var r = byLand[p.land] || {};
    if (p.parcel && byParcel[p.parcel]) {
      var q = byParcel[p.parcel];
      return '<strong>Parcel ' + esc(p.parcel) + '</strong><br>' + esc(q.county) + (q.office ? ' · ' + esc(q.office) : '') +
        '<br>' + fmt(q.acres) + ' acres in ' + fmt(q.lands) + (q.lands === 1 ? ' land' : ' lands') + (q.sale_date ? ' · sale ' + esc(niceDate(q.sale_date)) : '') +
        (p.alt ? '<br>BLM alternative: ' + esc(p.alt) : '') + '<br>' + esc(q.lld) + (q.lands > 1 ? ' and more' : '') +
        '<br><em>Shape from BLM&#39;s sale GIS file</em>';
    }
    return '<strong>' + esc(r.lld || p.land) + '</strong><br>' + esc(r.county || '') + (r.office ? ' · ' + esc(r.office) : '') +
      '<br>' + fmt(p.acres) + ' acres · ' + esc(p.status) + (r.reason ? ': ' + esc(r.reason) : '') +
      (r.filed ? '<br>Filed ' + esc(niceDate(r.filed)) : '') + (r.parcel ? '<br>Parcel ' + esc(r.parcel) + (r.sale_date ? ', sale ' + esc(niceDate(r.sale_date)) : '') : '') +
      (r.application ? '<br>Nomination ' + esc(r.application) : '') +
      (p.approx ? '<br><em>Approximate: whole section shown</em>' : '');
  }
  function loadMap() {
    if (mapReady) return mapReady;
    var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'https://unpkg.com/ol@' + OL_VER + '/ol.css'; document.head.appendChild(css);
    mapReady = loadScript('https://unpkg.com/proj4@' + PROJ4_VER + '/dist/proj4.js').then(function () {
      return Promise.all([loadScript('https://unpkg.com/ol@' + OL_VER + '/dist/ol.js'), projection.load()]);
    }).then(function () {
      baseMap.BASES.forEach(function (b, i) {
        bases[b[0]] = new ol.layer.Image({ visible: !i, source: new ol.source.ImageArcGISRest({ url: baseMap.TNM + b[2] + '/MapServer', ratio: 1.2, crossOrigin: 'anonymous',
          attributions: baseMap.CREDIT + ' Land shapes: BLM lease sale GIS files and PLSS CadNSDI.' }) });
      });
      var lands = new ol.layer.Tile({ visible: false, opacity: baseMap.LANDS.opacity, source: new ol.source.XYZ({ url: baseMap.LANDS.tiles, maxZoom: baseMap.LANDS.maxzoom, crossOrigin: 'anonymous' }) });
      statesSrc = new ol.source.Vector(); citiesSrc = new ol.source.Vector();
      var line = function (color, w) { return new ol.style.Style({ stroke: new ol.style.Stroke({ color: color, width: w }) }); };
      var over = [new ol.layer.Vector({ source: statesSrc, style: [line('rgba(255,255,255,.6)', 3.5), line('#3A3F47', 1.5)] }),
        new ol.layer.Vector({ source: citiesSrc, style: cityStyle, declutter: true })];
      vsrc = new ol.source.Vector();
      vlayer = new ol.layer.Vector({ source: vsrc, style: styleFor });
      lsrc = new ol.source.Vector();
      llayer = new ol.layer.Vector({ source: lsrc, style: labelStyle, declutter: true, maxResolution: LABEL_SCALE * PX });
      var box = document.createElement('div');
      box.className = 'ol-unselectable ol-control'; box.style.cssText = 'bottom:8px;left:8px;top:auto;right:auto;display:flex;align-items:center;background:none;font:600 12px Inter,system-ui,sans-serif';
      box.innerHTML = '<span id="nmap-zone" style="padding:0 8px;color:' + INK + ';background:rgba(255,255,255,.85);height:30px;line-height:30px;border-radius:4px"></span>';
      var key = baseMap.key(), keyBox = document.createElement('div');
      keyBox.className = 'ol-unselectable ol-control'; keyBox.style.cssText = 'bottom:36px;right:8px;top:auto;left:auto;background:none'; keyBox.appendChild(key);
      var bar = baseMap.bar(key, function (name) {
        Object.keys(bases).forEach(function (k) { bases[k].setVisible(k === name); });
        over.forEach(function (l) { l.setVisible(name !== 'topo'); });  // the topo map has its own
      }, function (on) { lands.setVisible(on); });
      var pop = document.createElement('div');
      pop.style.cssText = 'background:#FFFFFF;border:1px solid ' + LINE + ';border-radius:8px;padding:10px 28px 10px 12px;font-size:13px;line-height:1.45;max-width:300px;box-shadow:0 2px 10px rgba(0,0,0,.2);position:relative';
      overlay = new ol.Overlay({ element: pop, positioning: 'bottom-center', offset: [0, -10], autoPan: { animation: { duration: 200 }, margin: 40 } });
      map = new ol.Map({ target: 'nmap', layers: [bases.relief, bases.topo, bases.imagery, lands, vlayer].concat(over, llayer), overlays: [overlay],
        controls: ol.control.defaults.defaults({ rotate: false, attributionOptions: { collapsible: true } }).extend([new ol.control.Control({ element: box }), new ol.control.Control({ element: keyBox })]) });
      var full = document.createElement('div'); full.className = 'ol-unselectable ol-control'; full.style.cssText = 'top:8px;right:8px;left:auto;display:flex;flex-direction:column;align-items:flex-end;gap:6px;background:none';
      full.appendChild(mapFull($('nmap-wrap'), $('nmap'), function (k) {
        map.updateSize();
        var v = map.getView(); if (v.getResolution()) v.setResolution(v.getResolution() / k);
      }));
      full.appendChild(bar);
      map.addControl(new ol.control.Control({ element: full }));
      map.on('moveend', function () { follow(); showScale(); });
      map.on('singleclick', function (e) {
        var f = map.forEachFeatureAtPixel(e.pixel, function (x) { return x; }, { hitTolerance: 3, layerFilter: function (l) { return l === vlayer; } });
        if (!f) { overlay.setPosition(undefined); return; }
        pop.innerHTML = '<button type="button" aria-label="Close" style="position:absolute;top:2px;right:4px;border:none;background:none;font-size:18px;cursor:pointer">×</button>' + popupHtml(f.getProperties());
        pop.querySelector('button').onclick = function () { overlay.setPosition(undefined); };
        overlay.setPosition(e.coordinate);
      });
      map.on('pointermove', function (e) { if (!e.dragging) map.getTargetElement().style.cursor = map.hasFeatureAtPixel(e.pixel, { hitTolerance: 3, layerFilter: function (l) { return l === vlayer; } }) ? 'pointer' : ''; });
    });
    return mapReady;
  }
  function codeOf(zone) {
    var code = zone ? 'EPSG:' + (26900 + zone) : 'ESRI:102008';
    if (!ol.proj.get(code)) {
      proj4.defs(code, zone ? '+proj=utm +zone=' + zone + ' +datum=NAD83 +units=m +no_defs' : '+proj=aea +lat_0=40 +lon_0=-96 +lat_1=20 +lat_2=60 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs');
      ol.proj.proj4.register(proj4);
    }
    return code;
  }
  // Put the map in the projection of a view (projection.js), at the same place and scale
  function useView(view) {
    var code = codeOf(view.zone), old = look.view && map.getView(), same = look.view && look.view.zone === view.zone;
    look.view = view;
    if (same) return;
    overlay.setPosition(undefined);
    map.setView(new ol.View({ projection: code, center: old && old.getCenter() ? ol.proj.transform(old.getCenter(), old.getProjection(), code) : [0, 0],
      resolution: old && old.getResolution() || 2000, minResolution: 0.5, maxResolution: 20000 }));
    drawBase(code); drawFeatures();
  }
  function drawFeatures() {
    vsrc.clear(); lsrc.clear();
    if (!look.fc) return;
    vsrc.addFeatures(new ol.format.GeoJSON().readFeatures({ type: 'FeatureCollection', features: look.fc.features.filter(function (f) { return f.geometry && f.geometry.coordinates.length; }) },
      { dataProjection: 'EPSG:4326', featureProjection: codeOf(look.view.zone) }));
    llayer.setMaxResolution(look.fc.wide ? 600 : LABEL_SCALE * PX);
    drawLabels(vsrc.getFeatures());
  }
  function follow() {
    var v = map.getView(), size = map.getSize();
    if (!look.view || !v.getCenter() || !size) return;
    useView(projection.choose(look.view, ol.proj.toLonLat(v.getCenter(), v.getProjection()), v.getResolution(), size[0], size[1]));
  }
  function bounds(geoms) {
    var b = [180, 90, -180, -90];
    geoms.forEach(function (g) { g.coordinates.forEach(function (poly) { (poly[0] || []).forEach(function (c) {
      if (c[0] < b[0]) b[0] = c[0]; if (c[1] < b[1]) b[1] = c[1]; if (c[0] > b[2]) b[2] = c[0]; if (c[1] > b[3]) b[3] = c[1];
    }); }); });
    return b[0] <= b[2] ? b : null;
  }
  function fitBox(bb, pad, minRes) {
    if (!bb) return;
    var ext = ol.proj.transformExtent(bb, 'EPSG:4326', map.getView().getProjection(), 8);
    map.getView().fit(ext, { padding: [pad, pad, pad, pad], minResolution: minRes || 2, duration: 0 });
  }
  function drawShapes(fc, note, st) {
    $('nmap-wrap').style.display = '';
    return loadMap().then(function () {
      var zone = projection.ZONES[st], was = look.view && look.view.zone;
      map.updateSize();
      overlay.setPosition(undefined);
      look.hi = ''; look.focus = null; look.fc = fc;
      // a sale of BLM's Eastern States office can take in many states: that is a continental view until the map is on one of them
      useView(zone ? { zone: zone, st: st, held: true } : { zone: 0 });
      if (was === look.view.zone) drawFeatures();
      fitBox(bounds(fc.features.map(function (f) { return f.geometry; })), 30, 5);
      var ap = fc.features.filter(function (f) { return f.properties.approx; }).length;
      set('nmap-note', fmt(fc.features.length) + ' of ' + fmt(note) + ' lands drawn' + (ap ? ', ' + fmt(ap) + ' approximate' : '') + '.');
    }).catch(function (e) { if (window.console) console.error(e); set('nmap-note', 'The map could not load.'); });
  }
  function getShapes(st) {
    return shapeCache[st] ? Promise.resolve(shapeCache[st]) :
      getJSON('sale_data/nomination_shapes/' + st + '.geojson').then(function (fc) { shapeCache[st] = fc; return fc; });
  }
  function showShapes(st) {
    getShapes(st).then(function (fc) { if (noms.st === st) drawShapes(fc, noms.rows.length, st); })
      .catch(function () { $('nmap-wrap').style.display = 'none'; });
  }
  function fitTo(fs) {
    if (!map || !fs.length) return;
    fitBox(bounds(fs.map(function (f) { return f.geometry; })), 40, 8);
    $('nmap').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  // ---------- map of the lands on a state's scheduled sales (Upcoming sales page)
  // oil and gas sale lands: bright red outline, light red inside; geothermal in orange
  var SALE_STYLE = { 'Oil & Gas': ['#E3120B', '#F7A8A4'], Geothermal: ['#E07A10', '#F8CB94'] };
  var saleStyle = function (s) { return SALE_STYLE[s.type] || SALE_STYLE['Oil & Gas']; };
  var saleMap = { st: null, fc: null, focus: null }, byParcel = {}, saleIndex = null;
  function saleShapes(st, upcoming, focus) {
    if (!st) { $('nmap-wrap').style.display = 'none'; saleMap.st = null; return; }
    saleMap.focus = focus || null;
    if (saleMap.st === st && saleMap.fc) return showSale();
    saleMap.st = st; saleMap.fc = null;
    var mine = upcoming.filter(function (s) { return s.state === st; }).sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    var colorOf = {}; mine.forEach(function (s) { colorOf[s.id] = saleStyle(s); });
    var lands = nomCache[st] ? Promise.resolve(nomCache[st]) : getJSON('sale_data/nominations/' + st + '.json').then(function (j) { nomCache[st] = j; return j; });
    // BLM's own parcel shapes where its sale GIS file is posted; survey-grid shapes for the rest
    var idx = saleIndex ? Promise.resolve(saleIndex) : getJSON('sale_data/sale_shapes/index.json').then(function (j) { saleIndex = j.sales; return saleIndex; }).catch(function () { saleIndex = {}; return saleIndex; });
    Promise.all([lands, idx]).then(function (r) {
      var gisSales = mine.filter(function (s) { return r[1][s.id] && r[1][s.id].file; });
      var needGrid = gisSales.length < mine.length;
      return Promise.all([r[0], r[1], needGrid ? getShapes(st).catch(function () { return { features: [] }; }) : { features: [] }].concat(gisSales.map(function (s) {
        return getJSON('sale_data/sale_shapes/' + s.id + '.geojson').then(function (fc) { fc.sale = s.id; return fc; }).catch(function () { return null; });
      })));
    }).then(function (r) {
      if (saleMap.st !== st) return;
      var j = r[0], index = r[1], fc = r[2], parcelFcs = r.slice(3).filter(Boolean);
      var hasGis = {}; parcelFcs.forEach(function (p) { hasGis[p.sale] = true; });
      var saleOf = {}, total = {}, drawn = {};
      byLand = {}; byParcel = {};
      j.rows.forEach(function (a) {
        var o = {}; j.columns.forEach(function (c, i) { o[c] = a[i]; });
        if (!colorOf[o.sale]) return;
        byLand[o.land] = o; saleOf[o.land] = o.sale;
        if (o.parcel) {
          var q = byParcel[o.parcel];
          if (!q) {
            q = byParcel[o.parcel] = { sale: o.sale, sale_date: o.sale_date, county: o.county, office: o.office, lld: o.lld, acres: 0, lands: 0 };
            total[o.sale] = (total[o.sale] || 0) + (hasGis[o.sale] ? 1 : 0);
          }
          q.acres += o.acres || 0; q.lands += 1;
        }
        if (!hasGis[o.sale]) total[o.sale] = (total[o.sale] || 0) + 1;
      });
      var style = function (props, sid) {
        var p = {}; Object.keys(props).forEach(function (k) { p[k] = props[k]; }); p.c = colorOf[sid][0]; p.f = colorOf[sid][1]; p.sale = sid; return p;
      };
      var feats = [], seen = {};
      parcelFcs.forEach(function (pf) {
        pf.features.forEach(function (f) {
          if (!f.geometry || !f.geometry.coordinates.length) return;
          if (!seen[f.properties.parcel]) { seen[f.properties.parcel] = 1; drawn[pf.sale] = (drawn[pf.sale] || 0) + 1; }
          feats.push({ type: 'Feature', properties: style(f.properties, pf.sale), geometry: f.geometry });
        });
      });
      fc.features.forEach(function (f) {
        var sid = saleOf[f.properties.land]; if (!sid || hasGis[sid]) return;
        drawn[sid] = (drawn[sid] || 0) + 1;
        feats.push({ type: 'Feature', properties: style(f.properties, sid), geometry: f.geometry });
      });
      saleMap.fc = { type: 'FeatureCollection', features: feats };
      var anyGrid = mine.some(function (s) { return total[s.id] && !hasGis[s.id]; });
      $('nmap-legend').innerHTML = mine.map(function (s) {
        var unit = hasGis[s.id] ? ' parcels, BLM sale GIS' : ' lands, from survey grid';
        return '<span><span style="display:inline-block;width:14px;height:14px;box-sizing:border-box;border:2px solid ' + colorOf[s.id][0] + ';background:' + colorOf[s.id][1] + ';vertical-align:-3px"></span> ' +
          esc(s.type + ', ' + niceDate(s.date)) + (total[s.id] ? ' (' + fmt(drawn[s.id] || 0) + ' of ' + fmt(total[s.id]) + unit + ')' : ' (no lands listed yet)') + '</span>';
      }).join('') + (anyGrid ? '<span><span style="display:inline-block;width:14px;height:14px;border:2px dashed ' + INK + ';box-sizing:border-box;vertical-align:-3px"></span> Approximate: whole section shown</span>' : '');
      if (!feats.length) { $('nmap-wrap').style.display = 'none'; return; }
      var nd = 0, nt = 0; mine.forEach(function (s) { nd += drawn[s.id] || 0; nt += total[s.id] || 0; });
      saleMap.total = nt;
      saleMap.note = fmt(nd) + ' of ' + fmt(nt) + ' drawn. ' + (parcelFcs.length ? 'Parcel shapes are from BLM&#39;s own sale GIS files (ePlanning, or BLM&#39;s state GIS service)' + (anyGrid ? '; sales without one are drawn from BLM&#39;s survey grid.' : '.') : 'No BLM sale GIS file yet, so lands are drawn from BLM&#39;s survey grid.');
      showSale();
    }).catch(function (e) { if (window.console) console.error(e); $('nmap-wrap').style.display = 'none'; });
  }
  // draw the state's sale lands, then zoom to the sale picked with its Map button, or to all of them
  function showSale() {
    var id = saleMap.focus;
    drawShapes(saleMap.fc, saleMap.total, saleMap.st).then(function () {
      if (!map) return;
      $('nmap-note').innerHTML = saleMap.note || '';
      var fs = id ? saleMap.fc.features.filter(function (f) { return f.properties.sale === id; }) : saleMap.fc.features;
      // the sale picked stays bright; the state's other sales fade back
      look.focus = id || null; vlayer.changed(); llayer.changed();
      if (fs.length) fitTo(fs);
      else set('nmap-note', 'BLM has not listed lands with mappable descriptions for that sale yet.');
    });
  }
  function zoomTo(land) {
    var fc = shapeCache[noms.st]; if (!map || !fc) return;
    var f = fc.features.filter(function (x) { return x.properties.land === land; })[0];
    if (!f) { set('nmap-note', 'No shape for that land: its description is not by section, quarter-quarter or lot.'); return; }
    look.hi = land; vlayer.changed();
    fitBox(bounds([f.geometry]), 80, 4);
    $('nmap').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  var noms = { st: null, cols: [], rows: [], shown: [] }, nomCache = {};
  var NLIMIT = 300;
  function nomStatus(r) {
    if (r.sale && (r.sale_date || '') >= asOf) return chip('On ' + niceDate(r.sale_date) + ' sale', '#DCE7F2', '#1F4466');
    var bg = { Pending: '#EFEDE6', Submitted: '#FBE7CF', Filed: '#FBE7CF' }[r.status] || '#EFEDE6';
    return chip(r.status + (r.reason ? ': ' + r.reason : ''), bg, INK);
  }
  function loadNoms(st) {
    if (!st) { noms.rows = []; drawNoms(); return; }
    if (history.replaceState) history.replaceState(null, '', '#' + st);
    set('nt-sub', 'Open nominated lands in ' + st + ', largest first.');
    var go = function (j) {
      noms.st = st;
      noms.cols = j.columns;
      noms.rows = j.rows.map(function (a) { var o = {}; j.columns.forEach(function (c, i) { o[c] = a[i]; }); return o; });
      byLand = {}; noms.rows.forEach(function (r) { byLand[r.land] = r; });
      $('n-dl').disabled = false; drawNoms(); showShapes(st);
    };
    if (nomCache[st]) return go(nomCache[st]);
    $('nt').innerHTML = '<tr><td colspan="7" style="color:' + MUT + '">Loading ' + esc(st) + '...</td></tr>';
    getJSON('sale_data/nominations/' + st + '.json').then(function (j) { nomCache[st] = j; go(j); })
      .catch(function () { noms.rows = []; $('nt').innerHTML = '<tr><td colspan="7" style="color:' + MUT + '">No nominations file for ' + esc(st) + '.</td></tr>'; });
  }
  function drawNoms() {
    var q = ($('n-q').value || '').trim().toLowerCase(), f = $('n-status').value;
    var rows = noms.rows.filter(function (r) {
      if (f === 'On a scheduled sale') { if (!(r.sale && (r.sale_date || '') >= asOf)) return false; }
      else if (f && r.status !== f) return false;
      if (!q) return true;
      return [r.lld, r.county, r.office, r.parcel, r.application, r.land].join(' ').toLowerCase().indexOf(q) !== -1;
    }).sort(function (a, b) { return (b.acres || 0) - (a.acres || 0); });
    noms.shown = rows;
    $('nt').innerHTML = rows.slice(0, NLIMIT).map(function (r) {
      var ps = r.parcel ? esc(r.parcel) + (r.sale_date ? '<br><span style="color:' + MUT + '">Sale ' + esc(niceDate(r.sale_date)) + '</span>' : '') : '<span style="color:' + MUT + '">Not parceled yet</span>';
      return '<tr data-land="' + esc(r.land) + '" style="cursor:pointer" title="Show on the map"><th scope="row" style="font-weight:500">' + esc(r.lld) + '</th><td>' + esc(r.county) + '</td><td>' + esc(r.office) + '</td><td style="text-align:right">' +
        fmt(r.acres) + '</td><td>' + esc(r.filed) + '</td><td>' + nomStatus(r) + '</td><td>' + ps + '</td></tr>';
    }).join('') || (noms.st ? '<tr><td colspan="7" style="color:' + MUT + '">No nominated lands match.</td></tr>' : '<tr><td colspan="7" style="color:' + MUT + '">Choose a state above to load its nominated lands.</td></tr>');
    var acres = rows.reduce(function (t, r) { return t + (r.acres || 0); }, 0);
    set('nt-more', noms.st ? fmt(rows.length) + ' lands, ' + fmt(acres) + ' acres' + (rows.length > NLIMIT ? '. Showing the ' + NLIMIT + ' largest; download the CSV for all of them.' : '.') : '');
  }
  function downloadNoms() {
    var cell = function (v) { v = v == null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var lines = [noms.cols.join(',')].concat(noms.shown.map(function (r) { return noms.cols.map(function (c) { return cell(r[c]); }).join(','); }));
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv' }));
    a.download = 'nflss_nominations_' + noms.st + '.csv';
    document.body.appendChild(a); a.click(); a.remove();
  }

  // ---------- sale review
  function bySale(sales, results) {
    var map = {};
    sales.forEach(function (s) { if (HELD[s.status]) map[s.sf] = { s: s, rows: [] }; });
    results.forEach(function (r) { if (map[r.sale_id]) map[r.sale_id].rows.push(r); });
    return Object.keys(map).map(function (k) {
      var g = map[k], sold = g.rows.filter(function (r) { return r.sold; });
      var buyers = {};
      sold.forEach(function (r) { if (named(r)) buyers[r.lessee] = (buyers[r.lessee] || 0) + (r.acres || 0); });
      var top = Object.keys(buyers).sort(function (a, b) { return buyers[b] - buyers[a]; })[0];
      return {
        s: g.s, rows: g.rows, sold: sold.length, acres: sold.reduce(function (t, r) { return t + (r.acres || 0); }, 0),
        receipts: sold.reduce(function (t, r) { return t + (r.total || 0); }, 0), top: top,
        mlrs: g.rows.length && g.rows[0].source.indexOf('MLRS') === 0,
        results: (g.s.docs || []).filter(function (d) { return d.category === 'Sale Results Report'; })[0]
      };
    }).filter(function (g) { return g.rows.length || g.results; });
  }
  // ---------- map of one past sale (Sale review page): sold parcels in the sale colors, unsold ones in gray
  // sold leases are shaded by total paid per acre, on the same steps for every sale so that sales can be compared
  var ACRE_STEPS = [25, 100, 1000, 10000], EDGE = '#5E1014';
  function acreColor(v) { var i = 0; while (i < 4 && v >= ACRE_STEPS[i]) i++; return SCALE[i]; }
  function acreLabel(v) { return dollars(v, v < 100) + '/ac'; }
  var UNSOLD = ['#6B6F76', '#D5D6D8'], reviewIndex = null, reviewSale = null, reviewRow = {};
  function reviewPopup(p) {
    var r = reviewRow[p.parcel] || reviewRow[p.serial] || {}, sold = p.sold;
    return '<strong>Parcel ' + esc(p.parcel) + '</strong><br>' + (sold ? 'Sold' + (r.lessee ? ' to ' + esc(r.lessee) : '') : 'Offered, not sold') +
      (r.acres ? '<br>' + Number(r.acres).toLocaleString('en-US', { maximumFractionDigits: 2 }) + ' acres' : '') +
      (sold && r.total != null ? '<table style="margin:6px 0;border-collapse:collapse;font-size:13px">' + [['High bid per acre', dollars(r.bid_per_acre, true)], ['Advanced rental', dollars(r.rental)],
        ['Total bonus', dollars(r.bonus)], ['Admin fee', dollars(r.admin_fee)], ['Total', dollars(r.total)], ['Total per acre', p.ta == null ? '' : dollars(p.ta, true)]].map(function (x, i) {
        return '<tr' + (i > 3 ? ' style="font-weight:700"' : '') + '><td style="padding:1px 14px 1px 0">' + x[0] + '</td><td style="padding:1px 0;text-align:right">' + x[1] + '</td></tr>';
      }).join('') + '</table>' : '') +
      (sold && r.total == null ? '<br>Bid and buyer not posted by BLM' : '') +
      (p.serial ? (sold && r.total != null ? '' : '<br>') + 'Lease ' + esc(p.serial) : '') +
      '<br><em>' + (p.src === 'gis' ? 'Shape from BLM&#39;s sale GIS data' : p.approx ? 'Approximate: whole section shown' : 'Shape from BLM&#39;s survey grid') + '</em>';
  }
  function reviewMap(g) {
    reviewSale = g ? g.s.id : null;
    if (!g) { $('nmap-wrap').style.display = 'none'; return; }
    var id = g.s.id, idx = reviewIndex ? Promise.resolve(reviewIndex) : getJSON('sale_data/review_shapes/index.json').then(function (j) { reviewIndex = j.sales; return reviewIndex; });
    $('nmap-wrap').style.display = ''; $('nmap').style.display = 'none'; $('nmap-legend').innerHTML = ''; set('nmap-note', 'Loading the map...');
    idx.then(function (index) {
      var info = index[id];
      if (!info || !info.drawn) { if (reviewSale === id) set('nmap-note', 'BLM has not posted mappable parcel locations for this sale.'); return; }
      return getJSON('sale_data/review_shapes/' + id + '.geojson').then(function (fc) {
        if (reviewSale !== id) return;
        reviewRow = {};
        g.rows.forEach(function (r) { if (r.serial) reviewRow[r.serial] = r; if (r.parcel) reviewRow[r.parcel] = r; });
        var hue = saleStyle(g.s), n = {}, sold = {}, unsold = {}, approx = false, priced = 0;
        fc.features.forEach(function (f) {
          var p = f.properties, c = p.sold ? hue : UNSOLD;
          var r = p.sold && (reviewRow[p.parcel] || reviewRow[p.serial]);
          if (r && r.total != null && r.acres) { p.ta = r.total / r.acres; c = [EDGE, acreColor(p.ta)]; p.a = 0.8; priced++; }
          p.review = 1; p.c = c[0]; p.f = c[1]; if (p.approx) approx = true;
          (p.sold ? sold : unsold)[p.parcel] = 1;
          var st = p.parcel.slice(0, 2); n[st] = (n[st] || 0) + 1;
        });
        fc.wide = priced > 0;
        // leases in BLM's results that have no shape count toward the total too
        var has = {}; fc.features.forEach(function (f) { has[f.properties.parcel] = 1; if (f.properties.serial) has[f.properties.serial] = 1; });
        var parcels = Math.max(info.parcels, info.drawn + g.rows.filter(function (r) { return !has[r.parcel] && !has[r.serial]; }).length);
        // unsold parcels first, so sold ones sit on top where BLM's shapes overlap
        fc.features.sort(function (a, b) { return a.properties.sold - b.properties.sold; });
        // an office's sale can lie mostly in a neighboring state (Montana's in North Dakota): use the zone where its parcels are
        var st = Object.keys(n).sort(function (a, b) { return n[b] - n[a]; })[0];
        var key = function (c, label, dash) {
          return '<span style="display:inline-flex;align-items:center;gap:6px"><span style="width:14px;height:14px;box-sizing:border-box;border:2px ' + (dash ? 'dashed' : 'solid') + ' ' + c[0] + ';background:' + c[1] + ';border-radius:2px"></span>' + label + '</span>';
        };
        $('nmap').style.display = '';
        return drawShapes(fc, parcels, st).then(function () {
          if (reviewSale !== id || !map) return;
          var ns = Object.keys(sold).length, nu = Object.keys(unsold).length, grid = info.drawn - info.gis;
          $('nmap-legend').innerHTML = (!ns ? '' : priced ? '<span style="font-weight:600;color:' + INK + '">' + fmt(ns) + ' sold, total per acre:</span>' + SCALE.map(function (c, i) {
            return key([EDGE, c], !i ? 'Under $' + ACRE_STEPS[0] : i === 4 ? '$' + fmt(ACRE_STEPS[3]) + ' or more' : '$' + fmt(ACRE_STEPS[i - 1]) + ' to $' + fmt(ACRE_STEPS[i]));
          }).join('') : key(hue, fmt(ns) + ' sold, bids not posted by BLM')) + (nu ? key(UNSOLD, fmt(nu) + ' offered, not sold') : '') + (approx ? key([INK, 'transparent'], 'Approximate', true) : '');
          $('nmap-note').innerHTML = fmt(info.drawn) + ' of ' + fmt(parcels) + ' parcels drawn' +
            (info.gis ? ', ' + (grid ? fmt(info.gis) : 'all') + ' from BLM&#39;s sale GIS data' : '') + (grid ? ', ' + (info.gis ? fmt(grid) : 'all') + ' from BLM&#39;s survey grid' : '') + '. Click a parcel for its result.';
        });
      });
    }).catch(function () { if (reviewSale === id) { $('nmap').style.display = 'none'; set('nmap-note', 'The map for this sale could not load.'); } });
  }
  // the sale picked: totals by lessee, then every lease, in the columns of BLM's results report
  function saleSummary(g) {
    $('ls-wrap').style.display = g && g.sold ? '' : 'none';
    if (!g || !g.sold) return;
    var rows = g.rows.filter(function (r) { return r.sold; }), all = totals(rows), by = {};
    var who = function (r) { return !r.lessee || r.lessee === 'N/A' ? 'Not listed by BLM' : r.lessee; };
    var worth = function (a, b) { return b.t.total - a.t.total || b.t.acres - a.t.acres; };
    rows.forEach(function (r) { (by[who(r)] = by[who(r)] || []).push(r); });
    set('ls-sub', g.s.state + ', ' + niceDate(g.s.date) + ', ' + g.s.type + ': ' + fmt(all.n) + (all.n === 1 ? ' lease' : ' leases') + ' sold, ' + fmt(all.acres) + ' acres' +
      (all.bidN ? ', ' + dollars(all.total) + ' in all, ' + dollars(all.perAcre, true) + ' per acre.' : '. BLM has not posted bids or buyers for this sale.'));
    var sum = function (cells) { return '<tr class="total" style="background:#EFEDE6;font-weight:700"><th scope="row">Total</th>' + cells + moneyCells(all) + '</tr>'; };
    $('lb').innerHTML = Object.keys(by).map(function (k) { return { k: k, t: totals(by[k]) }; }).sort(worth).map(function (x) {
      return '<tr><th scope="row" style="font-weight:500">' + esc(x.k) + '</th><td style="text-align:right">' + fmt(x.t.n) + '</td>' + moneyCells(x.t) + '</tr>';
    }).join('') + sum('<td style="text-align:right">' + fmt(all.n) + '</td>');
    $('ls').innerHTML = rows.map(function (r) { return { r: r, t: totals([r]) }; }).sort(worth).map(function (x) {
      return '<tr><th scope="row" style="font-weight:500">' + esc(x.r.serial) + '</th><td class="nw">' + esc(x.r.parcel) + '</td><td>' + esc(who(x.r)) + '</td>' + moneyCells(x.t) + '</tr>';
    }).join('') + sum('<td></td><td></td>');
    set('ls-note', all.bidN ? 'Total is the bonus, advanced rental and admin fee together. Total per acre is that total divided by acres; for a lessee or the whole sale it is all their dollars over all their acres. High bid per acre on those rows is the highest single bid.' : '');
  }
  function reviewPage(sales, res) {
    set('r-asof', 'Updated weekly; data as of ' + niceDate(asOf) + '.');
    var groups = bySale(sales, res.rows);
    fill('r-state', uniq(groups.map(function (g) { return g.s.state; })));
    fill('r-year', uniq(groups.map(function (g) { return g.s.date.slice(0, 4); })).reverse());
    fill('r-type', uniq(groups.map(function (g) { return g.s.type; })));
    // the lease sale list follows the other three filters
    var matching = function () {
      var st = $('r-state').value, yr = $('r-year').value, ty = $('r-type').value;
      return groups.filter(function (g) { return (!st || g.s.state === st) && (!yr || g.s.date.slice(0, 4) === yr) && (!ty || g.s.type === ty); })
        .sort(function (a, b) { return a.s.date < b.s.date ? 1 : -1; });
    };
    var listSales = function () {
      var el = $('r-sale'), was = el.value;
      while (el.options.length > 1) el.remove(1);
      matching().forEach(function (g) {
        var o = document.createElement('option'); o.value = g.s.id;
        o.textContent = g.s.state + ', ' + niceDate(g.s.date) + ', ' + g.s.type; el.appendChild(o);
      });
      el.value = was; if (el.selectedIndex < 0) el.value = '';
    };
    var draw = function () {
      var one = $('r-sale').value, gs = matching().filter(function (g) { return !one || g.s.id === one; });
      if ((one || null) !== reviewSale) { reviewMap(one ? gs[0] : null); saleSummary(one ? gs[0] : null); }
      var offered = gs.reduce(function (t, g) { return t + (g.s.parcels || 0); }, 0);
      var sold = gs.reduce(function (t, g) { return t + g.sold; }, 0);
      var rows = [].concat.apply([], gs.map(function (g) { return g.rows; })).filter(function (r) { return r.sold; });
      set('k-sold', fmt(sold) + ' of ' + fmt(offered)); set('kn-sold', fmt(gs.length) + (gs.length === 1 ? ' sale, ' : ' sales, ') + fmt(rows.reduce(function (t, r) { return t + (r.acres || 0); }, 0)) + ' acres sold');
      var all = totals(rows), rc = all.total;
      set('k-tpa', all.perAcre == null ? 'n/a' : dollars(all.perAcre, true)); set('kn-tpa', all.perAcre == null ? 'No bids posted by BLM' : 'Total receipts divided by ' + fmt(all.bidAcres) + ' acres');
      var withBid = rows.filter(function (r) { return r.bid_per_acre != null; });
      set('k-rcpt', withBid.length ? usd(rc) : 'n/a'); set('kn-rcpt', withBid.length < rows.length ? 'From the ' + fmt(withBid.length) + ' leases with published bids' : 'Bonus bids, first-year rental and fees');
      var b = withBid.map(function (r) { return r.bid_per_acre; }).sort(function (x, y) { return x - y; });
      set('k-bpa', b.length ? '$' + (b.length % 2 ? b[(b.length - 1) / 2] : (b[b.length / 2 - 1] + b[b.length / 2]) / 2).toLocaleString('en-US', { maximumFractionDigits: 2 }) : 'n/a');
      set('kn-bpa', fmt(b.length) + ' leases with a published bid');
      var buyers = {};
      rows.forEach(function (r) {
        if (!named(r)) return;
        var x = buyers[r.lessee] = buyers[r.lessee] || { n: 0, acres: 0, paid: 0, bid: 0, bidAcres: 0 };
        x.n++; x.acres += r.acres || 0; x.paid += r.total || 0;
        if (r.bid_per_acre != null) { x.bid += r.bid_per_acre * (r.acres || 0); x.bidAcres += r.acres || 0; }
      });
      var names = Object.keys(buyers).sort(function (x, y) { return buyers[y].acres - buyers[x].acres; });
      var namedAcres = names.reduce(function (t, n) { return t + buyers[n].acres; }, 0);
      var top5 = names.slice(0, 5).reduce(function (t, n) { return t + buyers[n].acres; }, 0);
      set('k-top5', namedAcres ? Math.round(top5 / namedAcres * 100) + '%' : 'n/a'); set('kn-top5', 'Of ' + fmt(namedAcres) + ' acres sold with a buyer named');

      $('rs').innerHTML = gs.map(function (g) {
        var link = g.results ? ' <a href="' + esc(safeUrl(g.results.url)) + '" rel="noopener" title="BLM sale results">results</a>' : '';
        var top = g.top ? esc(g.top) : '<span style="color:' + MUT + '">' + (g.mlrs ? 'Not in BLM data' : (g.sold ? '' : 'No parcels sold')) + '</span>';
        return '<tr><th scope="row"><span class="nw">' + esc(niceDate(g.s.date)) + '</span>' + link + '</th><td>' + mapBtn(g.s) + '</td><td>' + esc(g.s.state) + '</td><td>' + esc(g.s.type) + '</td><td class="nw" style="text-align:right">' +
          fmt(g.sold) + (g.s.parcels ? ' of ' + fmt(g.s.parcels) : '') + '</td>' + moneyCells(totals(g.rows.filter(function (r) { return r.sold; }))) + '<td>' + top + '</td></tr>';
      }).join('') || '<tr><td colspan="13" style="color:' + MUT + '">No sales match.</td></tr>';
      set('rs-more', 'Where bids are not posted, BLM has no results file for that sale; the leases sold are those MLRS shows issued from it. High bid per acre is the highest single bid in the sale. ' + STATE_NOTE);

      var top12 = gs.filter(function (g) { return g.receipts > 0; }).sort(function (x, y) { return y.receipts - x.receipts; }).slice(0, 12);
      var mx = top12.length ? top12[0].receipts : 1;
      $('rb').innerHTML = top12.map(function (g) {
        return '<div style="display:flex;flex-direction:column;gap:4px"><span style="font-size:13px">' + esc(g.s.state + ', ' + niceDate(g.s.date)) + '</span><div style="display:flex;align-items:center;gap:12px"><div style="flex:1;height:22px"><div style="width:' +
          Math.max(0.6, g.receipts / mx * 100).toFixed(1) + '%;height:22px;border-radius:4px;background:' + RED + '"></div></div><span style="width:110px;text-align:right;font-size:13px;font-weight:600">' + esc(usd(g.receipts)) + '</span></div></div>';
      }).join('') || '<p style="margin:0;color:' + MUT + ';font-size:14px">No published bids in the selected period.</p>';

      $('rt').innerHTML = names.slice(0, 15).map(function (n, i) {
        var x = buyers[n];
        return '<tr><th scope="row">' + (i + 1) + '</th><td>' + esc(n) + '</td><td style="text-align:right">' + fmt(x.n) + '</td><td style="text-align:right">' + fmt(x.acres) +
          '</td><td style="text-align:right">' + esc(usd(x.paid)) + '</td><td style="text-align:right">' + (x.bidAcres ? '$' + (x.bid / x.bidAcres).toFixed(2) : '') + '</td></tr>';
      }).join('') || '<tr><td colspan="6" style="color:' + MUT + '">No buyers named in the selected period.</td></tr>';
      set('rt-note', names.length ? 'Showing ' + Math.min(15, names.length) + ' of ' + fmt(names.length) + ' buyers, as BLM lists them on its sale results.' : '');
    };
    ['r-state', 'r-year', 'r-type'].forEach(function (id) { $(id).addEventListener('change', function () { listSales(); draw(); }); });
    $('r-sale').addEventListener('change', draw);
    $('rs').addEventListener('click', function (e) {
      var b = e.target.closest('button.mapbtn'); if (!b) return;
      $('r-sale').value = b.getAttribute('data-sale'); draw();
      $('r-sale').scrollIntoView({ behavior: 'smooth' });
    });
    listSales(); draw();
  }

  // ---------- home page cards
  function homeCards(sales, results) {
    var next = sales.filter(function (s) { return !HELD[s.status] && s.status !== 'Postponed' && (s.date || '') >= asOf; })
      .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    if (next.length) {
      var n = next[0], same = next.filter(function (s) { return s.date === n.date; });
      set('h-next', fmt(next.length) + ' sales scheduled. Next: ' + same.map(function (s) { return s.state + ' ' + s.type.toLowerCase(); }).join(', ') +
        ' on ' + niceDate(n.date) + (n.parcels ? ', ' + fmt(same.reduce(function (t, s) { return t + (s.parcels || 0); }, 0)) + ' parcels' : '') + '.');
    }
    var gs = bySale(sales, results.rows).filter(function (g) { return !g.mlrs; }).sort(function (a, b) { return a.s.date < b.s.date ? 1 : -1; });
    if (!gs.length) return;
    var month = gs[0].s.date.slice(0, 7), recent = gs.filter(function (g) { return g.s.date.slice(0, 7) === month; });
    var dates = recent.map(function (g) { return g.s.date; }).sort();
    set('h-lr-when', uniq(recent.map(function (g) { return g.s.state; })).join(', ') + ', ' +
      (dates[0] === dates[dates.length - 1] ? niceDate(dates[0]) : niceDate(dates[0]) + ' to ' + niceDate(dates[dates.length - 1])));
    set('h-lr-amt', usd(recent.reduce(function (t, g) { return t + g.receipts; }, 0)));
    var none = recent.filter(function (g) { return !g.sold; }).map(function (g) { return g.s.state; });
    set('h-lr-note', fmt(recent.reduce(function (t, g) { return t + g.sold; }, 0)) + ' parcels sold · ' + fmt(recent.reduce(function (t, g) { return t + g.acres; }, 0)) + ' acres' +
      (none.length ? ' · no parcels sold in ' + none.join(', ') : ''));
  }

  var onSales = !!$('s-asof'), onNoms = !!$('nf'), onReview = !!$('r-asof'), onHome = !!$('h-next');
  // links to a state's nominations used to be sales.html#WY; send them to the nominations page
  if (onSales && /^#[A-Za-z]{2}$/.test(location.hash)) { location.replace('nominations.html' + location.hash); return; }
  if (!onSales && !onNoms && !onReview && !onHome) return;
  getJSON('sale_data/sales.json').then(function (sj) {
    asOf = sj.as_of;
    var sales = sj.rows;
    var tasks = [onNoms ? getJSON('sale_data/nominations_summary.json').catch(function () { return null; }) : null,
      onReview || onHome ? getJSON('sale_data/results.json').catch(function () { return { rows: [] }; }) : null];
    return Promise.all(tasks).then(function (r) {
      if (onSales) salesPage(sales);
      if (onNoms) nomsPage(r[0]);
      if (onReview) reviewPage(sales, r[1]);
      if (onHome) homeCards(sales, r[1]);
    });
  }).catch(function () { /* no sale data yet: leave the prototype content in place */ });
})();
