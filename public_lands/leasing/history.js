// Historical Leases page: leases issued or closed per year, one small chart per type, from lease_data/history.json (mlrs_site.py).
(function () {
  'use strict';
  var RED = '#A3242A', BLUE = '#2E5E80', MUT = '#565C65', GRID = '#E7E4DC', INK = '#1B1E23';
  var W = 360, H = 130, TOP = 14, NS = 'http://www.w3.org/2000/svg';
  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US'); };
  var data, last, charts = [];
  if (!$('hs')) return;
  var el = function (tag, a, text) {
    var e = document.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); if (text != null) e.textContent = text; return e;
  };

  function years(s) {
    var by = s[$('hs-what').value], st = $('hs-state').value, out = {};
    (st ? [st] : Object.keys(by)).forEach(function (k) { Object.keys(by[k] || {}).forEach(function (y) { out[y] = (out[y] || 0) + by[k][y]; }); });
    return out;
  }
  function nice(m) {
    var p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return Math.max(2, (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p);
  }

  function hover(year) {
    charts.forEach(function (c) {
      c.out.textContent = year ? year + ': ' + fmt(c.by[year]) : fmt(c.total) + ' in all';
      c.mark.setAttribute('visibility', year ? 'visible' : 'hidden');
      if (year) c.mark.setAttribute('x', (year - c.from) * c.step);
    });
  }

  function draw() {
    var what = $('hs-what').value, from = Number($('hs-from').value), color = what === 'issued' ? RED : BLUE;
    var step = W / (last - from + 1), box = $('hs');
    box.textContent = ''; charts = [];
    data.series.forEach(function (s) {
      var all = years(s), by = {}, total = 0, max = 0;
      for (var y = from; y <= last; y++) { var n = all[y] || 0; by[y] = n; total += n; max = Math.max(max, n); }
      var fig = document.createElement('figure'); fig.style.margin = 0;
      var cap = document.createElement('figcaption'); cap.style.cssText = 'display:flex;justify-content:space-between;gap:12px;font-size:14px;margin-bottom:6px';
      var name = document.createElement('strong'); name.textContent = s.name;
      var out = document.createElement('span'); out.style.cssText = 'color:' + MUT + ';font-variant-numeric:tabular-nums;white-space:nowrap';
      cap.appendChild(name); cap.appendChild(out); fig.appendChild(cap);
      var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + (H + 18), role: 'img', 'aria-label': s.name + ', leases ' + what + ' per year, ' + from + ' to ' + last + ', ' + fmt(total) + ' in all' });
      svg.style.cssText = 'width:100%;height:auto;display:block;touch-action:pan-y';
      var mark = el('rect', { y: TOP, width: Math.max(step, 2), height: H - TOP, fill: '#1B1E23', opacity: 0.12, visibility: 'hidden' });
      if (max) {
        var topv = nice(max), sy = (H - TOP) / topv;
        [topv, topv / 2].forEach(function (v) {
          svg.appendChild(el('line', { x1: 0, x2: W, y1: H - v * sy, y2: H - v * sy, stroke: GRID }));
          svg.appendChild(el('text', { x: 0, y: H - v * sy - 3, 'font-size': 10, fill: MUT }, fmt(v)));
        });
        for (y = from; y <= last; y++) if (by[y]) svg.appendChild(el('rect', { x: (y - from) * step + 0.3, y: H - by[y] * sy, width: Math.max(1, step - 0.8), height: by[y] * sy, fill: color }));
      } else svg.appendChild(el('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle', 'font-size': 12, fill: MUT }, 'None recorded'));
      svg.appendChild(mark);
      svg.appendChild(el('line', { x1: 0, x2: W, y1: H, y2: H, stroke: MUT }));
      var gap = last - from > 60 ? 20 : last - from > 30 ? 10 : 5;
      for (y = Math.ceil(from / gap) * gap; y <= last - 2; y += gap)
        svg.appendChild(el('text', { x: (y - from + 0.5) * step, y: H + 13, 'font-size': 10, fill: MUT, 'text-anchor': y === from ? 'start' : 'middle' }, y));
      var move = function (e) {
        var r = svg.getBoundingClientRect(), yr = from + Math.floor((e.clientX - r.left) / r.width * (last - from + 1));
        hover(Math.min(last, Math.max(from, yr)));
      };
      svg.addEventListener('pointermove', move); svg.addEventListener('pointerdown', move); svg.addEventListener('pointerleave', function () { hover(0); });
      fig.appendChild(svg); box.appendChild(fig);
      charts.push({ by: by, total: total, out: out, mark: mark, from: from, step: step, name: s.name });
    });
    hover(0);
    var sum = function (k) { return data.series.reduce(function (t, s) { return t + s[k]; }, 0); };
    $('hs-note').textContent = what === 'issued'
      ? 'Counted by the effective date BLM carries today. ' + fmt(sum('no_issue_date')) + ' of ' + fmt(sum('leases')) + ' lease records have no effective date and are left out. ' +
        'BLM sometimes replaces the effective date when it closes a lease, so some older leases are counted in the year they closed, mostly from 2020 on. Land use leases carry no effective date in MLRS.'
      : 'BLM\'s data has a closing date for only ' + fmt(sum('closed_leases') - sum('no_close_date')) + ' of ' + fmt(sum('closed_leases')) + ' closed leases, so these charts show a small part of all closings.';
    table();
  }

  function grid() {
    var rows = [];
    if (charts.length) for (var y = last; y >= charts[0].from; y--) rows.push([y].concat(charts.map(function (c) { return c.by[y]; })));
    return rows;
  }
  function table() {
    var row = function (cells, head) {
      var tr = document.createElement('tr');
      cells.forEach(function (c, i) {
        var t = document.createElement(head || !i ? 'th' : 'td'); t.textContent = i && !head ? fmt(c) : c; t.style.textAlign = i ? 'right' : 'left';
        t.scope = head ? 'col' : 'row'; tr.appendChild(t);
      });
      return tr;
    };
    $('hs-th').textContent = ''; $('hs-tb').textContent = '';
    $('hs-th').appendChild(row(['Year'].concat(charts.map(function (c) { return c.name; })), true));
    grid().forEach(function (r) { $('hs-tb').appendChild(row(r)); });
  }
  function download() {
    var lines = [['year'].concat(charts.map(function (c) { return '"' + c.name + '"'; }))].concat(grid().reverse());
    var a = document.createElement('a'), st = $('hs-state').value;
    a.href = URL.createObjectURL(new Blob([lines.map(function (r) { return r.join(','); }).join('\n') + '\n'], { type: 'text/csv' }));
    a.download = 'mlrs_leases_' + $('hs-what').value + '_by_type' + (st ? '_' + st : '') + '.csv'; a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  fetch('lease_data/history.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw r; return r.json(); })
    .then(function (d) {
      data = d; last = Number(d.as_of.slice(0, 4));
      var states = {};
      d.series.forEach(function (s) { Object.keys(s.issued).concat(Object.keys(s.closed)).forEach(function (k) { states[k] = 1; }); });
      Object.keys(states).sort().forEach(function (k) { var o = document.createElement('option'); o.value = o.textContent = k; $('hs-state').appendChild(o); });
      ['hs-what', 'hs-state', 'hs-from'].forEach(function (id) { $(id).addEventListener('change', draw); });
      $('hs-dl').disabled = false; $('hs-dl').addEventListener('click', download);
      draw();
    })
    .catch(function () { $('hs-note').textContent = 'The figures by type have not been published yet.'; });
})();
