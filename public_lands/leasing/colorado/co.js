// Colorado pages: federal oil, gas and geothermal leases against Colorado Parks and Wildlife's species habitat.
// Everything shown comes from review_data/, built by the "Colorado wildlife review" workflow (.github/leasing-colorado/build.py) and kept only on the server, behind the login.
(function () {
  'use strict';
  var PAGE = document.body.getAttribute('data-page'), D = 'review_data/', LIMIT = 300;
  var STAGES = { historical: ['Historical', '#2A82C9'], current: ['Current', '#A3242A'], proposed: ['Proposed', '#C2701A'], nominated: ['Nominated', '#7A3FA8'], review: ['Offered at a held sale', '#A3242A'] };
  var ORDER = ['historical', 'nominated', 'proposed', 'current'];  // bottom to top on the map
  // share of a habitat under lease, and what the pages call it
  var LEVELS = [[30, 'Very high', '#7E171B', '#FFFFFF'], [15, 'High', '#B9342F', '#FFFFFF'], [5, 'Moderate', '#F2AFA7', '#1B1E23'], [1, 'Low', '#FBE3E0', '#1B1E23'], [0, 'Minimal', '#EFEDE6', '#1B1E23']];
  var KEY = '#1D6B3C', RANGE = '#7FB58F', MUT = '#565C65', LINE = '#DEDBD3';
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var $ = function (id) { return document.getElementById(id); };
  var set = function (id, t) { var e = $(id); if (e) e.textContent = t; };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US', { maximumFractionDigits: 0 }); };
  var many = function (n, one, more) { return fmt(n) + ' ' + (n === 1 ? one : more || one + 's'); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var day = function (iso) { var p = (iso || '').split('-'); return p.length === 3 ? Number(p[2]) + ' ' + MONTHS[p[1] - 1] + ' ' + p[0] : ''; };
  var A, map, mapReady = false;

  var basis = function (s) { return s.key || s.range; };
  var share = function (m, k) { return m.habitat ? m[k] / m.habitat * 100 : 0; };
  // a share of 0.02% must not read as none
  var pct = function (v) { return v === 0 ? '0%' : v < 0.1 ? '<0.1%' : v < 10 ? v.toFixed(1) + '%' : Math.round(v) + '%'; };
  var level = function (v) { return LEVELS.filter(function (l) { return v >= l[0]; })[0]; };
  var chip = function (v) { var l = level(v); return '<span class="lv" style="background:' + l[2] + ';color:' + l[3] + '">' + l[1] + '</span>'; };
  var get = function (name) { return fetch(D + name, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r.json(); }); };

  function csv(name, head, rows) {
    // a cell that starts like a formula is kept as text when a spreadsheet opens the file
    var cell = function (v) { v = String(v == null ? '' : v); if (/^[=+@]/.test(v)) v = "'" + v; return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([[head].concat(rows).map(function (r) { return r.map(cell).join(','); }).join('\n')], { type: 'text/csv' }));
    a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  // ---------- species picker, shared by every page: the choice travels in the address
  var picked = function () { var v = $('sp') ? $('sp').value : ''; return v === '' ? null : Number(v); };
  function pickers(first) {
    var sel = $('sp'); if (!sel) return;
    A.species.forEach(function (s, i) { var o = document.createElement('option'); o.value = i; o.textContent = s.name; sel.appendChild(o); });
    var want = decodeURIComponent(location.hash.slice(1)), at = A.species.findIndex(function (s) { return s.name === want; });
    if (at >= 0) sel.value = at; else if (first != null) sel.value = first;
  }
  function remember() {
    var n = picked(), h = n === null ? '' : '#' + encodeURIComponent(A.species[n].name);
    history.replaceState(null, '', location.pathname + h);
    document.querySelectorAll('nav a[data-page]').forEach(function (a) { a.href = a.getAttribute('href').split('#')[0] + h; });
  }

  // ---------- map
  function startMap(stages) {
    if (!$('cm')) return;
    caseMap.ready().then(function () {
      map = caseMap.create('cm', $('cm-wrap'), 'CO');
      map.once('load', function () {
        map.addSource('leases', { type: 'vector', url: tiles(A.tiles.leases) });
        ORDER.concat('review').filter(function (k) { return stages.indexOf(k) >= 0; }).forEach(function (k) {
          var c = STAGES[k][1], base = { source: 'leases', 'source-layer': k };
          map.addLayer(Object.assign({ id: k + '-fill', type: 'fill', paint: { 'fill-color': c, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 5, k === 'historical' ? 0.4 : 0.7, 10, k === 'historical' ? 0.15 : 0.35] } }, base));
          map.addLayer(Object.assign({ id: k + '-line', type: 'line', minzoom: 8, paint: { 'line-color': c, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.4, 12, 1.4] } }, base));
          map.addLayer(Object.assign({ id: k + '-label', type: 'symbol', minzoom: caseMap.LABEL, layout: { 'icon-image': ['concat', 'sn:', ['get', 's']], 'icon-padding': 4 } }, base));
        });
        mapReady = true; map.stages = stages;
        var layers = stages.map(function (k) { return k + '-fill'; });
        map.on('click', function (e) { popup(e, layers); });
        map.on('mousemove', function (e) { map.getCanvas().style.cursor = caseMap.at(map, layers, e.point).length ? 'pointer' : ''; });
        paintMap();
      });
      map.on('error', function (e) { if (e && e.sourceId && /^(leases|h\d+[a-f]?)$/.test(e.sourceId)) set('cm-note', 'Some shapes did not load. Reload the page to try again.'); });
    }).catch(function () { set('cm-note', 'The map could not be drawn in this browser.'); });
  }
  function tiles(name) { return 'pmtiles://' + new URL(D + 'tiles/' + name, location.href).href; }

  var listed = null;  // on the pages with a list, the places in the file of the records that match, or null for all of them
  function paintMap() {
    if (!mapReady) return;
    var n = picked(), keyOnly = $('hab') && $('hab').value === 'key';
    caseMap.closePopup();
    map.getStyle().layers.forEach(function (l) { if (/^h\d+[a-f]?-/.test(l.id)) map.removeLayer(l.id); });
    Object.keys(map.getStyle().sources).forEach(function (s) { if (/^h\d+[a-f]?$/.test(s)) map.removeSource(s); });
    if (n !== null) {
      var act = $('act') ? $('act').value : '', under = map.stages.length ? ORDER.concat('review').filter(function (k) { return map.getLayer(k + '-fill'); })[0] + '-fill' : undefined;
      A.species[n].layers.filter(function (l) { return act ? l.id === act : l.use === 'key' || !keyOnly && (l.use === 'range' || A.species[n].past); })
        .sort(function (a, b) { return (a.use === 'key') - (b.use === 'key'); }).forEach(function (l) {
          var c = l.use === 'key' ? KEY : RANGE, id = 'h' + l.id;
          map.addSource(id, { type: 'vector', url: tiles(A.tiles.habitat[l.id]) });
          map.addLayer({ id: id + '-fill', type: 'fill', source: id, 'source-layer': 'habitat', paint: { 'fill-color': c, 'fill-antialias': false, 'fill-opacity': l.use === 'key' ? 0.45 : 0.3 } }, under);
          map.addLayer({ id: id + '-line', type: 'line', source: id, 'source-layer': 'habitat', paint: { 'line-color': c, 'line-width': 0.8, 'line-opacity': 0.8 } }, under);
        });
    }
    map.stages.forEach(function (k) {
      var on = !$('st-' + k) || $('st-' + k).checked, f = !listed ? null : listed.length ? ['match', ['get', 'u'], listed, true, false] : ['==', 1, 0];
      ['fill', 'line', 'label'].forEach(function (t) { map.setFilter(k + '-' + t, f); map.setLayoutProperty(k + '-' + t, 'visibility', on ? 'visible' : 'none'); });
    });
    caseMap.lift(map);
    legend(n, keyOnly);
  }
  function swatch(c, o, text) { return '<span><span style="display:inline-block;width:14px;height:14px;background:' + c + ';opacity:' + o + ';vertical-align:-2px"></span> ' + esc(text) + '</span>'; }
  function legend(n, keyOnly) {
    var ls = n === null ? [] : A.species[n].layers, act = $('act') ? $('act').value : '';
    if (act) ls = ls.filter(function (l) { return l.id === act; });
    var has = function (u) { return ls.some(function (l) { return u === 'key' ? l.use === 'key' : l.use !== 'key' && (act || l.use === 'range' || A.species[n].past); }); };
    $('cm-legend').innerHTML = (has('key') ? swatch(KEY, 0.6, 'Key habitat') : '') + (has('range') && !keyOnly ? swatch(RANGE, 0.6, 'Range') : '') +
      ($('st-current') ? '' : map.stages.map(function (k) { return swatch(STAGES[k][1], 0.75, STAGES[k][0]); }).join(''));
  }
  function names(mark) { return (mark == null ? '' : String(mark)).split(' ').filter(Boolean).map(function (i) { return A.species[i].name; }); }
  function popup(e, layers) {
    var hits = caseMap.at(map, layers, e.point); if (!hits.length) return;
    if (map.getZoom() < caseMap.PICK) { map.easeTo({ center: e.lngLat, zoom: caseMap.PICK + 1 }); return; }
    var seen = {}, rows = [];
    hits.forEach(function (f) { var k = f.sourceLayer + f.properties.s; if (!seen[k]) { seen[k] = 1; rows.push(f); } });
    var line = function (k, v) { return v ? '<div><span style="color:' + MUT + '">' + k + '</span> ' + esc(v) + '</div>' : ''; };
    if (window.coPopup) window.coPopup.remove();
    window.coPopup = new maplibregl.Popup({ maxWidth: '340px' }).setLngLat(e.lngLat).setHTML('<div style="font-weight:600;padding-right:16px;margin-bottom:6px">' + many(rows.length, 'record') + ' here</div>' + rows.slice(0, 30).map(function (f) {
      var p = f.properties, st = STAGES[f.sourceLayer], key = names(p.k), range = p.r || 0;
      return '<div style="padding:8px 0;border-top:1px solid ' + LINE + '"><strong>' + esc(p.s) + '</strong> <span style="color:' + MUT + '">' + esc(p.l) + '</span><div>' + swatch(st[1], 0.8, st[0] + (p.d ? ': ' + p.d : '')) + '</div>' +
        line('Acres', p.a ? fmt(p.a) : '') + line(f.sourceLayer === 'nominated' ? 'Filed' : p.sale ? 'Sale' : 'Effective', day(p.e)) + line('Closed', day(p.c)) + line('Key habitat:', key.join(', ') || 'none mapped') + line('Range of', range ? many(range, 'more species', 'more species') : '') + '</div>';
    }).join('') + (rows.length > 30 ? '<div>The first 30 are listed.</div>' : '')).addTo(map);
  }

  // ---------- acres by decade
  function decades(svg, values, what) {
    var W = Math.max(300, svg.clientWidth || 600), H = 190, TOP = 22, NS = 'http://www.w3.org/2000/svg', max = Math.max.apply(null, values) || 1, step = W / values.length, bw = Math.min(56, step - 6);
    var el = function (t, a, text) { var e = document.createElementNS(NS, t); for (var k in a) e.setAttribute(k, a[k]); if (text != null) e.textContent = text; svg.appendChild(e); return e; };
    svg.textContent = ''; svg.setAttribute('viewBox', '0 0 ' + W + ' ' + (H + 22)); svg.style.height = H + 22 + 'px';
    var short = function (v) { return v >= 999500 ? (v / 1e6).toFixed(1) + 'M' : v >= 1000 ? Math.round(v / 1000) + 'k' : fmt(v); };
    values.forEach(function (v, i) {
      var h = v / max * (H - TOP), x = i * step + (step - bw) / 2, r = Math.min(4, h);
      if (v) el('path', { d: 'M' + x + ',' + H + 'v' + -(h - r) + 'q0,' + -r + ' ' + r + ',' + -r + 'h' + (bw - 2 * r) + 'q' + r + ',0 ' + r + ',' + r + 'v' + (h - r) + 'z', fill: STAGES.historical[1] });
      el('text', { x: x + bw / 2, y: H - h - 6, 'text-anchor': 'middle', 'font-size': 11, fill: '#1B1E23' }, short(v));
      el('text', { x: x + bw / 2, y: H + 16, 'text-anchor': 'middle', 'font-size': 11, fill: MUT }, step < 42 ? "'" + String(A.decades[i]).slice(2) : A.decades[i] + 's');
      var hit = el('rect', { x: i * step, y: 0, width: step, height: H, fill: 'transparent' });
      var t = document.createElementNS(NS, 'title'); t.textContent = A.decades[i] + 's: ' + fmt(v) + ' acres ' + what; hit.appendChild(t);
    });
    el('line', { x1: 0, x2: W, y1: H, y2: H, stroke: MUT });
    svg.setAttribute('aria-label', values.map(function (v, i) { return A.decades[i] + 's ' + fmt(v) + ' acres'; }).join(', '));
  }

  // ---------- Species Review, and the short list on Home
  function bar(v, color) {
    return '<td class="n"><div class="bv">' + pct(v) + '</div><div class="bt"><div style="width:' + Math.min(100, v) + '%;background:' + color + '"></div></div>' + chip(v) + '</td>';
  }
  function speciesRow(s, i) {
    var key = s.layers.filter(function (l) { return l.use === 'key'; }).sort(function (a, b) { return share(b.m, 'current') - share(a.m, 'current'); });
    var m = basis(s), up = share(m, 'future') - share(m, 'current');
    return '<tr data-i="' + i + '"><th scope="row"><a href="species.html#' + encodeURIComponent(s.name) + '">' + esc(s.name) + '</a><div class="sub">' + (s.key ? 'Key habitat' : s.past ? 'Historic range' : 'Range') + ', ' + fmt(m.habitat) + ' acres</div>' + (key.length > 1 && share(key[0].m, 'current') ? '<div class="sub">Most leased now: ' + esc(key[0].activity) + ', ' + pct(share(key[0].m, 'current')) + '</div>' : '') + '</th>' +
      bar(share(m, 'historical'), STAGES.historical[1]) + bar(share(m, 'current'), STAGES.current[1]) + bar(share(m, 'future'), STAGES.proposed[1]) +
      '<td class="n">' + (up ? (up < 0.1 ? '&lt;0.1' : '+' + up.toFixed(1)) + ' pts' : 'None') + '<div class="sub">' + fmt(m.added) + ' acres</div></td></tr>';
  }
  function speciesTable(limit) {
    var by = $('sort') ? $('sort').value : 'current', use = $('use') ? $('use').value : 'key', grp = $('grp') ? $('grp').value : '', q = $('sq') ? $('sq').value.trim().toLowerCase() : '';
    var val = function (s) { var m = basis(s); return by === 'name' ? 0 : by === 'added' ? m.added / (m.habitat || 1) : by === 'acres' ? m.current : share(m, by); };
    var rows = A.species.map(function (s, i) { return [s, i]; }).filter(function (r) { return (!use || (use === 'key') === !!r[0].key) && (!grp || r[0].group === grp) && r[0].name.toLowerCase().indexOf(q) >= 0; })
      .sort(function (a, b) { return val(b[0]) - val(a[0]) || a[0].name.localeCompare(b[0].name); });
    $('spt').innerHTML = rows.slice(0, limit || rows.length).map(function (r) { return speciesRow(r[0], r[1]); }).join('') || '<tr><td colspan="5">No species match.</td></tr>';
    set('spt-more', limit ? '' : many(rows.length, 'species', 'species') + ' shown.');
    return rows;
  }
  function detail() {
    var s = A.species[picked()], m = basis(s), what = s.key ? 'key habitat' : s.past ? 'historic range' : 'mapped range', l = function (k) { return level(share(m, k))[1].toLowerCase(); };
    set('d-name', s.name);
    set('d-text', 'About ' + pct(share(m, 'current')) + ' of the ' + what + ' of ' + s.name + ' is under a federal lease today (' + l('current') + '). ' +
      pct(share(m, 'historical')) + ' has been under a lease that is now closed (' + l('historical') + '). ' +
      (m.added ? 'If every proposed and nominated parcel were leased, and no current lease ended, the share would reach ' + pct(share(m, 'future')) + ' (' + l('future') + '), with ' + fmt(m.added) + ' acres more than now' +
        (m.first_time >= 1 ? ', ' + fmt(m.first_time) + ' of them never leased before.' : ', all of it leased at some time before.') : 'No proposed or nominated parcel would add to that.'));
    var row = function (name, m, strong) {
      return '<tr' + (strong ? ' class="all"' : '') + '><th scope="row">' + name + '</th><td class="n">' + fmt(m.habitat) + '</td>' + ['historical', 'current', 'proposed', 'nominated', 'future'].map(function (k) {
        return '<td class="n">' + fmt(m[k]) + '<div class="sub">' + pct(share(m, k)) + '</div></td>'; }).join('') + '<td class="n">' + fmt(m.first_time) + '</td></tr>';
    };
    $('dt').innerHTML = (s.key ? row('All key habitat', s.key, true) : '') + row('All mapped habitat', s.range, true) + s.layers.map(function (x) {
      return row(esc(x.activity) + '<div class="sub">' + (x.use === 'key' ? 'Key habitat' : x.use === 'past' ? 'Historic, not in the totals' : 'Range') + '</div>', x.m); }).join('');
    set('dd-sub', 'Acres of ' + s.name + ' ' + what + ' under leases issued in each decade.');
    decades($('dd'), s.decades, 'of ' + what + ' under leases issued then');
    var act = $('act'); act.innerHTML = '<option value="">All mapped habitat</option>' + s.layers.map(function (x) { return '<option value="' + x.id + '">' + esc(x.activity) + '</option>'; }).join('');
    paintMap();
  }

  // ---------- the pages that list records
  var spCell = function (k, r) {
    var few = k.slice(0, 4).map(function (i) { return esc(A.species[i].name); }).join(', ');
    return (k.length ? '<strong>' + many(k.length, 'species', 'species') + '</strong><div class="sub">' + few + (k.length > 4 ? ' and ' + (k.length - 4) + ' more' : '') + '</div>' : '<span class="sub">None mapped</span>') + (r.length ? '<div class="sub">Range of ' + r.length + ' more</div>' : '');
  };
  var n0 = function (v) { return v === '' || v == null ? '' : fmt(v); }, usd = function (v) { return v === '' || v == null ? '' : '$' + fmt(v); };
  var LISTS = {
    Leases: { file: 'current', sort: 'acres', show: [['Serial', 'serial'], ['LR2000 serial', 'legacy'], ['County', 'county'], ['Field office', 'office'], ['Acres', 'acres', n0], ['Effective', 'effective', day], ['Status', 'status']], unit: 'lease' },
    History: { file: 'historical', sort: 'effective', show: [['Serial', 'serial'], ['LR2000 serial', 'legacy'], ['Lease type', 'type'], ['Acres', 'acres', n0], ['Effective', 'effective', day], ['Closed', 'closed', day]], unit: 'closed lease' },
    Sales: { file: 'proposed', sort: 'acres', show: [['Parcel', 'parcel'], ['Sale date', 'date', day], ['Stage', 'stage'], ['Lease serial', 'serial'], ['Acres on the map', 'acres', n0]], unit: 'parcel' },
    Noms: { file: 'nominated', sort: 'acres', show: [['Legal land description', 'legal'], ['County', 'county'], ['Field office', 'office'], ['Acres', 'acres', n0], ['Filed', 'filed', day], ['Status', 'status']], unit: 'nomination' },
    Review: { file: 'review', sort: 'total', show: [['Parcel', 'parcel'], ['Lease serial', 'serial'], ['Sale date', 'date', day], ['Lessee', 'lessee'], ['Acres', 'acres', n0], ['Bid per acre', 'bid', usd], ['Total', 'total', usd]], unit: 'parcel' }
  };
  function list(cfg, data) {
    var col = {}, rows = data.rows; rows.forEach(function (r, i) { r.at = i; }); data.columns.forEach(function (c, i) { col[c] = i; });
    var text = data.columns.map(function (c, i) { return i; }).slice(0, -2);
    var found = [];
    function draw() {
      var n = picked(), keyOnly = $('hab').value === 'key', q = $('q2').value.trim().toLowerCase(), by = $('order').value, sale = $('sale') ? $('sale').value : '', dec = $('dec') ? $('dec').value : '';
      found = rows.filter(function (r) {
        if (n !== null ? !(r[col.key].indexOf(n) >= 0 || !keyOnly && r[col.range].indexOf(n) >= 0) : keyOnly && !r[col.key].length) return false;
        if (sale && r[col.sale] !== sale) return false;
        if (dec && (dec === 'none' ? r[col.effective] : String(r[col.effective]).slice(0, 3) !== dec.slice(0, 3))) return false;
        return !q || text.map(function (i) { return r[i]; }).join(' ').toLowerCase().indexOf(q) >= 0;
      });
      found.sort(by === 'species' ? function (a, b) { return b[col.key].length - a[col.key].length || b[col.range].length - a[col.range].length; } :
        cfg.sort === 'effective' ? function (a, b) { return String(b[col.effective]).localeCompare(String(a[col.effective])); } : function (a, b) { return (b[col[cfg.sort]] || 0) - (a[col[cfg.sort]] || 0); });
      $('lt').innerHTML = found.slice(0, LIMIT).map(function (r) {
        return '<tr>' + cfg.show.map(function (c, i) { var v = c[2] ? c[2](r[col[c[1]]]) : r[col[c[1]]]; return (i ? '<td' : '<th scope="row"') + (c[2] === n0 || c[2] === usd ? ' class="n"' : '') + '>' + esc(v) + (i ? '</td>' : '</th>'); }).join('') + '<td>' + spCell(r[col.key], r[col.range]) + '</td></tr>';
      }).join('') || '<tr><td colspan="' + (cfg.show.length + 1) + '">Nothing matches.</td></tr>';
      set('lt-more', many(found.length, cfg.unit) + (found.length > LIMIT ? '. The first ' + LIMIT + ' are listed; download the CSV for all of them.' : '.'));
      numbers(n, keyOnly);
      listed = found.length === rows.length ? null : found.map(function (r) { return r.at; });
      paintMap();
    }
    function numbers(n, keyOnly) {
      var withKey = found.filter(function (r) { return r[col.key].length; }).length;
      set('k-found', fmt(found.length)); set('kn-found', n === null ? 'Shown in the list and on the map' : 'In ' + (keyOnly ? 'key habitat' : 'habitat') + ' of ' + A.species[n].name);
      set('k-withkey', found.length ? pct(withKey / found.length * 100) : '0%'); set('kn-withkey', fmt(withKey) + ' touch key habitat of at least one species');
      var hosts = {}; found.forEach(function (r) { r[col.key].forEach(function (i) { hosts[i] = (hosts[i] || 0) + 1; }); });
      var top = Object.keys(hosts).sort(function (a, b) { return hosts[b] - hosts[a]; });
      set('k-species', fmt(top.length)); set('kn-species', 'With key habitat on this ground');
      var box = $('top'); if (!box) return;
      var most = top.length ? hosts[top[0]] : 1;
      box.innerHTML = top.slice(0, 10).map(function (i) {
        return '<div class="tb"><span>' + esc(A.species[i].name) + '</span><div class="bt"><div style="width:' + hosts[i] / most * 100 + '%;background:' + STAGES[cfg.file][1] + '"></div></div><span class="n">' + fmt(hosts[i]) + '</span></div>'; }).join('') || '<p class="sub">None of these touch mapped key habitat.</p>';
      var s = n === null ? null : A.species[n], m = s && (keyOnly && s.key || s.range), k = cfg.file;
      set('hab-note', !s ? 'Pick a species to see how much of its habitat these cover.' : k === 'review' ? '' : m ? (keyOnly && !s.key ? 'CPW maps no key habitat for ' + s.name + '. ' : '') + 'All ' + STAGES[k][0].toLowerCase() + (k === 'nominated' || k === 'proposed' ? ' parcels' : ' leases') + ' cover ' + fmt(m[k]) + ' acres, or ' + pct(share(m, k)) + ', of the ' +
        (keyOnly && s.key ? 'key habitat' : 'mapped habitat') + ' of ' + s.name + ' (' + level(share(m, k))[1].toLowerCase() + ').' : '');
    }
    $('lh').innerHTML = cfg.show.map(function (c) { return '<th scope="col"' + (c[2] === n0 || c[2] === usd ? ' class="n"' : '') + '>' + c[0] + '</th>'; }).join('') + '<th scope="col">Key habitat</th>';
    if ($('sale')) {
      var sales = {}; rows.forEach(function (r) { sales[r[col.sale]] = r[col.date]; });
      Object.keys(sales).sort(function (a, b) { return sales[b].localeCompare(sales[a]); }).forEach(function (s) { var o = document.createElement('option'); o.value = s; o.textContent = day(sales[s]); $('sale').appendChild(o); });
    }
    if ($('dec')) { A.decades.forEach(function (d) { var o = document.createElement('option'); o.value = d; o.textContent = d + 's'; $('dec').appendChild(o); }); $('dec').insertAdjacentHTML('beforeend', '<option value="none">No date recorded</option>'); }
    ['sp', 'hab', 'order', 'sale', 'dec'].forEach(function (id) { if ($(id)) $(id).addEventListener('change', function () { remember(); draw(); }); });
    $('q2').addEventListener('input', draw);
    $('dl').addEventListener('click', function () {
      csv('colorado_' + cfg.file + '_habitat.csv', data.columns.slice(0, -2).concat('species with key habitat', 'species with range only'), found.map(function (r) {
        var nm = function (ns) { return ns.map(function (i) { return A.species[i].name; }).join('; '); };
        return r.slice(0, -2).concat(nm(r[col.key]), nm(r[col.range]));
      }));
    });
    remember(); draw();
  }

  function apply() {
    var t = A.totals, d = A.as_of;
    set('banner', 'Colorado review, by login only. Leases from BLM MLRS (' + day(d.leases) + '), sales and nominations from BLM (' + day(d.sales) + '), habitat from Colorado Parks and Wildlife (downloaded ' + day(d.habitat) + ').');
    ['historical', 'current', 'proposed', 'nominated'].forEach(function (k) {
      set('k-' + k, fmt(t[k].acres)); set('kn-' + k, many(k === 'nominated' ? t[k].listed : t[k].records, k === 'historical' ? 'closed lease' : k === 'current' ? 'lease' : k === 'proposed' ? 'parcel' : 'nomination') + ', ' + pct(t[k].acres / A.state_acres * 100) + ' of Colorado'); });
    set('skipped', A.skipped.length ? 'CPW layers not measured: ' + A.skipped.map(function (s) { return s.name + ' (' + s.why + ')'; }).join(', ') + '.' : '');
    set('undated', fmt(t.historical.records - t.historical.dated) + ' of ' + fmt(t.historical.records) + ' closed leases have no usable effective date in BLM\'s data and are not in this chart. BLM records a closing date for only ' + fmt(t.historical.closing_dated) + ' of them, so the years a closed lease was in force are not known.');
    if (PAGE === 'Main') { speciesTable(10); }
    if ($('sd')) decades($('sd'), A.decade_acres, 'under leases issued then');
    if (PAGE === 'Species') {
      var first = speciesTable()[0];
      pickers(first ? first[1] : 0); A.species.map(function (s) { return s.group; }).filter(function (g, i, all) { return all.indexOf(g) === i; }).sort().forEach(function (g) { $('grp').add(new Option(g, g)); }); remember(); detail();
      ['sort', 'use', 'grp'].forEach(function (i) { $(i).addEventListener('change', function () { speciesTable(); }); });
      $('sq').addEventListener('input', function () { speciesTable(); });
      $('sp').addEventListener('change', function () { remember(); detail(); });
      $('act').addEventListener('change', paintMap);
      ['historical', 'current', 'proposed', 'nominated'].forEach(function (k) { $('st-' + k).addEventListener('change', paintMap); });
      $('spt').addEventListener('click', function (e) {
        var a = e.target.closest('a'); if (!a) return;
        e.preventDefault(); $('sp').value = a.closest('tr').getAttribute('data-i'); remember(); detail(); $('detail').scrollIntoView({ behavior: 'smooth' });
      });
      $('dl').addEventListener('click', function () {
        var K = ['habitat', 'historical', 'current', 'proposed', 'nominated', 'added', 'future', 'first_time'], rows = [];
        A.species.forEach(function (s) {
          var add = function (what, use, m) { rows.push([s.name, what, use].concat(K.map(function (k) { return Math.round(m[k]); }), ['historical', 'current', 'future'].map(function (k) { return share(m, k).toFixed(2); }), ['historical', 'current', 'future'].map(function (k) { return level(share(m, k))[1]; }))); };
          if (s.key) add('All key habitat', 'key', s.key); add('All mapped habitat', 'all', s.range); s.layers.forEach(function (l) { add(l.activity, l.use, l.m); });
        });
        csv('colorado_species_lease_review.csv', ['species', 'habitat', 'use', 'habitat acres', 'historical acres', 'current acres', 'proposed acres', 'nominated acres', 'added acres', 'future acres', 'never leased before acres', 'historical %', 'current %', 'future %', 'historical level', 'current level', 'future level'], rows);
      });
      startMap(['historical', 'current', 'proposed', 'nominated']);
    }
    if (PAGE === 'Sales') $('sch').innerHTML = A.sales.map(function (s) { return '<tr><th scope="row">' + day(s.date) + '</th><td>' + esc(s.type) + '</td><td class="n">' + fmt(s.parcels) + '</td><td class="n">' + fmt(s.acres) + '</td><td>' + esc(s.stage) + '</td><td>' + day(s.protest_end) + '</td></tr>'; }).join('') || '<tr><td colspan="6">No sale in Colorado is scheduled with mapped parcels.</td></tr>';
    if (LISTS[PAGE]) {
      pickers();
      startMap([LISTS[PAGE].file]);
      get(LISTS[PAGE].file + '.json').then(function (d) { list(LISTS[PAGE], d); }).catch(function (e) { set('lt-more', 'The list did not load. Reload the page to try again.'); if (window.console) console.error(e); });
    }
  }
  get('assess.json').then(function (d) { A = d; apply(); }).catch(function (e) {
    set('banner', e && e.status === 404 ? 'The Colorado data has not been built yet.' : 'The Colorado data did not load. Reload the page to try again.'); if (window.console) console.error(e);
  });
})();
