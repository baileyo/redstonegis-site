// Public Lands Lease Explorer: fills the pages from lease_data/ (built weekly on
// Aurelius1 by mlrs_site.py from the MLRS harvest). If lease_data/ is missing, the
// pages keep their prototype content.
(function () {
  'use strict';
  var SCALE = ['#FBE3E0', '#F2AFA7', '#DE6E64', '#B9342F', '#7E171B'];
  var INK = '#1B1E23', MUT = '#565C65', RED = '#A3242A', BLUE = '#2E5E80';
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US'); };
  var $ = function (id) { return document.getElementById(id); };
  var set = function (id, text) { var el = $(id); if (el) el.textContent = text; };
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var niceDate = function (iso) {
    if (!iso) return '';
    var p = iso.split('-');
    return Number(p[2]) + ' ' + MONTHS[Number(p[1]) - 1] + ' ' + p[0];
  };
  var NS = 'http://www.w3.org/2000/svg';
  var svgEl = function (tag, attrs) {
    var el = document.createElementNS(NS, tag);
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  };

  function shadeMap(byState) {
    var vals = Object.keys(byState).map(function (k) { return byState[k].leases; }).sort(function (a, b) { return a - b; });
    if (!vals.length) return;
    // quintile breaks so the five shades each hold about the same number of states
    var breaks = [1, 2, 3, 4].map(function (i) { return vals[Math.floor(vals.length * i / 5)]; });
    document.querySelectorAll('rect.tm').forEach(function (rect) {
      var st = rect.getAttribute('data-st');
      var d = byState[st];
      var n = d ? d.leases : 0;
      var cls = 0;
      while (cls < 4 && n >= breaks[cls]) cls++;
      if (!n) cls = 0;
      rect.setAttribute('fill', n ? SCALE[cls] : '#F2F0EA');
      var t = svgEl('title', {});
      t.textContent = st + ': ' + fmt(n) + ' leases' + (d ? ', ' + fmt(Math.round(d.acres)) + ' acres' : '');
      rect.appendChild(t);
      var label = document.querySelector('text.tmt[data-st="' + st + '"]');
      if (label) label.setAttribute('fill', cls >= 3 ? '#FFFFFF' : INK);
      rect.style.cursor = 'pointer';
      rect.addEventListener('click', function () {
        if ($('f-state')) { $('f-state').value = st; loadState(st); $('lf').scrollIntoView({ behavior: 'smooth' }); }
        else { location.href = 'leases.html#' + st; }
      });
    });
    document.querySelectorAll('.tmnote').forEach(function (el) { el.textContent = 'Hover a state for its count, click to list its leases'; });
  }

  function drawPerYear(rows) {
    var svg = $('py');
    if (!svg || !rows || !rows.length) return;
    var lastYr = asOf ? Number(asOf.slice(0, 4)) : 9999;
    rows = rows.filter(function (r) { return r.year >= 1900 && r.year <= lastYr; }).sort(function (a, b) { return a.year - b.year; });
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    // drawn at the width it is shown, so the labels keep their size
    var W = Math.max(280, svg.clientWidth || 600), H = 200, y0 = rows[0].year, y1 = rows[rows.length - 1].year;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + (H + 20));
    var max = Math.max.apply(null, rows.map(function (r) { return Math.max(r.issued, r.closed); })) || 1;
    var step = W / (y1 - y0 + 1), bw = Math.max(1, step / 2 - 0.5);
    rows.forEach(function (r) {
      var x = (r.year - y0) * step;
      var hi = r.issued / max * (H - 10), hc = r.closed / max * (H - 10);
      var a = svgEl('rect', { x: x, y: H - hi, width: bw, height: hi, fill: RED });
      var b = svgEl('rect', { x: x + bw, y: H - hc, width: bw, height: hc, fill: BLUE });
      var t = svgEl('title', {}); t.textContent = r.year + ': ' + fmt(r.issued) + ' issued, ' + fmt(r.closed) + ' closed';
      var t2 = t.cloneNode(true);
      a.appendChild(t); b.appendChild(t2);
      svg.appendChild(a); svg.appendChild(b);
    });
    svg.appendChild(svgEl('line', { x1: 0, y1: H, x2: W, y2: H, stroke: MUT }));
    [y0, Math.round((y0 + y1) / 2), y1].forEach(function (yr, i) {
      var tx = svgEl('text', { x: (yr - y0) * step, y: H + 16, 'font-size': 12, fill: MUT, 'text-anchor': ['start', 'middle', 'end'][i] });
      if (i === 2) tx.setAttribute('x', W);
      tx.textContent = yr; svg.appendChild(tx);
    });
    var mx = svgEl('text', { x: 4, y: 12, 'font-size': 12, fill: MUT }); mx.textContent = fmt(max) + ' cases';
    svg.appendChild(mx);
    set('py-note', 'All federal oil and gas cases by year. Closing dates are missing for most closed cases, so closures are undercounted. Hover a bar for its counts.');
    var leg = $('py-leg');
    if (leg) leg.innerHTML = '<span><span style="display:inline-block;width:12px;height:12px;background:' + RED + ';vertical-align:-2px"></span> Issued</span>' +
      '<span><span style="display:inline-block;width:12px;height:12px;background:' + BLUE + ';vertical-align:-2px"></span> Closed or expired</span>';
  }

  // ---------- lease table
  var cache = {}, current = [], asOf = null;
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  function daysUntil(iso) {
    if (!iso || !asOf) return null;
    return (Date.parse(iso) - Date.parse(asOf)) / 864e5;
  }
  function chip(r) {
    var d = daysUntil(r.x);
    var txt = r.d || 'Authorized', bg = '#DCEBDD', fg = '#1F5130';
    if (r.p) { txt = 'Producing'; bg = '#DCE7F2'; fg = '#1F4466'; }
    else if (d !== null && d >= 0 && d <= 365) { txt = 'Expires ' + niceDate(r.x); bg = '#FBE7CF'; fg = '#7A4410'; }
    return '<span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;background:' + bg + ';color:' + fg + '">' + esc(txt) + '</span>';
  }
  var LIMIT = 300;
  function render() {
    var tb = $('lt'); if (!tb) return;
    var q = ($('f-q').value || '').trim().toLowerCase();
    var exp = Number($('f-exp').value || 0);
    var rows = current.filter(function (r) {
      if (exp) { var d = daysUntil(r.x); if (d === null || d < 0 || d > exp) return false; }
      if (!q) return true;
      return [r.s, r.l, r.n, r.co, r.fo].join(' ').toLowerCase().indexOf(q) !== -1;
    });
    rows.sort(function (a, b) { return (b.a || 0) - (a.a || 0); });
    tb.innerHTML = rows.slice(0, LIMIT).map(function (r) {
      return '<tr><th scope="row">' + esc(r.s) + '</th><td>' + esc(r.l) + '</td><td>' + esc(r.co) + '</td><td>' + esc(r.fo) +
        '</td><td>' + (r.n ? esc(r.n) : '<span style="color:' + MUT + '">Not listed</span>') + '</td><td style="text-align:right">' + fmt(r.a) + '</td><td>' + esc(r.e || '') + '</td><td>' + chip(r) + '</td></tr>';
    }).join('') || '<tr><td colspan="8" style="color:' + MUT + '">No leases match.</td></tr>';
    var acres = rows.reduce(function (t, r) { return t + (r.a || 0); }, 0);
    set('lt-more', fmt(rows.length) + ' leases, ' + fmt(Math.round(acres)) + ' acres' +
      (rows.length > LIMIT ? '. Showing the ' + LIMIT + ' largest; download the CSV for all of them.' : '.'));
  }
  function loadState(st) {
    var dl = $('dl');
    if (!st) { current = []; render(); return; }
    if (history.replaceState) history.replaceState(null, '', '#' + st);
    dl.href = 'lease_data/leases/' + st + '.csv'; dl.setAttribute('download', 'mlrs_leases_' + st + '.csv'); dl.removeAttribute('aria-disabled');
    set('lt-sub', 'Authorized leases in ' + st + ', largest first.');
    var go = function (rows) { current = rows; render(); };
    if (cache[st]) return go(cache[st]);
    $('lt').innerHTML = '<tr><td colspan="8" style="color:' + MUT + '">Loading ' + st + '...</td></tr>';
    fetch('lease_data/leases/' + st + '.json').then(function (r) { if (!r.ok) throw r; return r.json(); })
      .then(function (rows) { cache[st] = rows; go(rows); })
      .catch(function () { current = []; $('lt').innerHTML = '<tr><td colspan="8" style="color:' + MUT + '">No lease file for ' + st + '.</td></tr>'; set('lt-more', ''); });
  }

  function apply(s) {
    asOf = s.as_of;
    var when = niceDate(s.as_of);
    set('k-auth', fmt(s.fluid_authorized)); set('kn-auth', 'From BLM MLRS, ' + when);
    set('k-closed', fmt(s.fluid_closed));
    set('k-pend', fmt(s.fluid_pending));
    set('k-mine', fmt(s.mining_active)); set('kn-mine', 'Of ' + fmt(s.mining_total) + ' on record' + (s.mining_as_of && s.mining_as_of !== s.as_of ? ', ' + niceDate(s.mining_as_of) : ''));
    if (s.changes) {
      set('ch-added', fmt(s.changes.added)); set('ch-closed', fmt(s.changes.closed)); set('ch-lessee', fmt(s.changes.lessee_changed));
      if (s.changes.since) set('ch-since', ' (' + niceDate(s.changes.since) + ')');
    }
    set('asof', 'Updated weekly from BLM MLRS; data as of ' + when + '.');
    var b = $('banner');
    if (b) b.textContent = 'Live data, updated weekly: leases from BLM MLRS (as of ' + when + '), sales, nominations and results from BLM\'s lease sale system. This site is a preview.';
    // the sales page shades its map by nominated acres instead (sales.js)
    if (s.by_state && !$('s-asof')) shadeMap(s.by_state);
    var sel = $('f-state');
    if (sel && s.by_state) {
      Array.prototype.slice.call(sel.options, 1).forEach(function (o) { sel.removeChild(o); });
      Object.keys(s.by_state).sort().forEach(function (st) {
        var o = document.createElement('option'); o.value = st; o.textContent = st + ' (' + fmt(s.by_state[st].leases) + ')'; sel.appendChild(o);
      });
    }
    drawPerYear(s.per_year);
  }

  fetch('lease_data/summary.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw r; return r.json(); })
    .then(function (s) {
      apply(s);
      if ($('f-state')) {
        $('f-state').addEventListener('change', function () { loadState(this.value); });
        $('f-q').addEventListener('input', render);
        $('f-exp').addEventListener('change', render);
        var h = (location.hash || '').slice(1).toUpperCase();
        // #NM/TX, from the Home page: the New Mexico office's leases that are in Texas, whose serials start TXNM
        var part = h.split('/');
        if (part[1]) $('f-q').value = part[1] + part[0];
        if (h) { $('f-state').value = part[0]; loadState(part[0]); if (part[1]) $('lf').scrollIntoView(); }
      }
    })
    .catch(function () { /* no data yet: leave the prototype content in place */ });
})();
