/* Shared "All maps" menu for every page under /usa_lands/.
   To add, rename or move a page, edit MENU below; every page picks it up.
   A page opts in with, in its header:
     <a class="glo-menu" href="index.html">All maps</a>   (works as a plain link without JS)
     <script defer src="nav.js"></script>                 (../nav.js from usa_lands/states/) */
(() => {
  const MENU = [
    ['Who got the land', [
      ['index.html', 'Main map, all patents'],
      ['parcels.html', 'Patent parcels'],
      ['women.html', 'Women'],
      ['holders.html', 'Large holders'],
      ['veterans.html', 'Veterans’ bounty land'],
      ['territories.html', 'U.S. territories']]],
    ['How the country grew', [
      ['acquisitions.html', 'Acquisitions'],
      ['treaties.html', 'Treaties and cessions'],
      ['states.html', 'State boundaries'],
      ['counties.html', 'County boundaries']]],
    ['How the land was sold', [
      ['landoffices.html', 'Land offices'],
      ['landprice.html', 'Land price'],
      ['landquality.html', 'Land quality']]],
    ['Public and protected land', [
      ['federal.html', 'Federal lands'],
      ['grants.html', 'Grants to states'],
      ['protected.html', 'Protected lands'],
      ['private.html', 'Private protected lands'],
      ['wilderness.html', 'Wilderness'],
      ['reacquired.html', 'Reacquired land']]],
    ['Below ground, water and sea', [
      ['subsurface.html', 'Subsurface'],
      ['water.html', 'Western water rights'],
      ['offshore.html', 'Offshore']]],
    ['Towns and tracts up close', [
      ['firelands.html', 'Connecticut Fire Lands'],
      ['de-tracts.html', 'Delaware creek surveys'],
      ['ma-lots.html', 'Massachusetts town lots'],
      ['nh-lots.html', 'New Hampshire town lots'],
      ['nj-tracts.html', 'New Jersey tracts'],
      ['tx-trees-austin.html', 'Texas bearing trees']]],
    ['About the project', [
      ['progress.html', 'Progress and methods']]]
  ];
  const STATES = 'al Alabama|ak Alaska|as American Samoa|az Arizona|ar Arkansas|ca California|co Colorado|ct Connecticut|de Delaware|dc District of Columbia|fl Florida|ga Georgia|gu Guam|hi Hawaii|id Idaho|il Illinois|in Indiana|ia Iowa|ks Kansas|ky Kentucky|la Louisiana|me Maine|md Maryland|ma Massachusetts|mi Michigan|mn Minnesota|ms Mississippi|mo Missouri|mt Montana|ne Nebraska|nv Nevada|nh New Hampshire|nj New Jersey|nm New Mexico|ny New York|nc North Carolina|nd North Dakota|mp Northern Mariana Islands|oh Ohio|ok Oklahoma|or Oregon|pa Pennsylvania|pr Puerto Rico|ri Rhode Island|sc South Carolina|sd South Dakota|tn Tennessee|tx Texas|vi U.S. Virgin Islands|ut Utah|vt Vermont|va Virginia|wa Washington|wv West Virginia|wi Wisconsin|wy Wyoming'
    .split('|').map(s => [s.slice(0, 2), s.slice(3)]);

  const base = new URL('.', document.currentScript.src).href;
  const here = location.href.split(/[?#]/)[0].replace(/\/$/, '/index.html');
  const place = here.startsWith(base) ? here.slice(base.length) : '';
  // A single town's page counts as part of its state's list page.
  const section = place.replace(/^((?:ma|nh)-lots|nj-tracts)-.*/, '$1.html');

  const css = `
.glo-menu{font:500 14px/1.2 "IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif;color:var(--ink,#e4e8e2);background:var(--panel,#141a19);
  border:1px solid var(--border,#47554f);border-radius:3px;padding:0 12px;min-height:36px;display:inline-flex;align-items:center;gap:8px;white-space:nowrap;cursor:pointer;text-decoration:none;flex:none}
.glo-menu:hover,.glo-menu[aria-expanded=true]{border-color:var(--accent,#e9a24a)}
.glo-menu::after{content:"";width:6px;height:6px;border:solid var(--accent,#e9a24a);border-width:0 2px 2px 0;transform:translateY(-2px) rotate(45deg)}
.glo-menu[aria-expanded=true]::after{transform:translateY(2px) rotate(225deg)}
.glo-menu:focus-visible,.glo-panel a:focus-visible,.glo-panel select:focus-visible{outline:2px solid var(--accent,#e9a24a);outline-offset:2px}
header>.glo-menu{margin-bottom:8px;order:3}
header:not(:has(>nav))>.glo-menu{margin-left:auto}
p>.glo-menu{float:right;margin:-8px 0 0 12px}
.glo-panel{position:fixed;z-index:10000;box-sizing:border-box;overflow:auto;overscroll-behavior:contain;width:min(860px,calc(100vw - 16px));padding:18px 20px;
  background:var(--panel,#141a19);color:var(--ink,#e4e8e2);border:1px solid var(--border,#47554f);border-radius:3px;box-shadow:0 12px 32px rgb(0 0 0/.45);
  font:15px/1.3 "IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif}
.glo-cols{columns:3 220px;column-gap:28px}
.glo-panel[hidden]{display:none!important}
.glo-panel section{break-inside:avoid;margin:0 0 16px;padding:0}
.glo-panel h2{font:500 13px/1.3 "IBM Plex Sans Condensed","Arial Narrow",system-ui,sans-serif;color:var(--muted,#94a19a);letter-spacing:normal;text-transform:none;margin:0 0 4px;padding:0 0 4px;border-bottom:1px solid var(--rule,#2d3835)}
.glo-panel ul{list-style:none;margin:0;padding:0}
.glo-panel li{margin:0;padding:0}
.glo-panel a{display:block;padding:6px 0;color:inherit;text-decoration:none;border:0}
.glo-panel a:hover{color:var(--accent,#e9a24a)}
.glo-panel a[aria-current]{color:var(--accent,#e9a24a);font-weight:600}
.glo-panel label{display:block;margin-top:6px;font-size:13px;color:var(--muted,#94a19a)}
.glo-panel select{display:block;width:100%;min-height:40px;margin-top:4px;padding:0 8px;font:inherit;font-size:16px;color:var(--ink,#e4e8e2);background:var(--bg,#0c100f);border:1px solid var(--border,#47554f);border-radius:3px}
header:has(>.glo-menu)>.brand{flex:1 1 380px;min-width:0}
@media (max-width:820px){
  header>.glo-menu{order:0;margin-left:auto}
  header:has(>.glo-menu)>:is(.brand,h1){flex:1 1 0;min-width:0}
  header:has(>.glo-menu)>:is(nav,.sub){order:1;flex:0 0 100%;margin-left:0}
  .glo-menu{min-height:44px}
  .glo-cols{columns:auto;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 20px;align-items:start}
  .glo-panel{padding:16px}
  .glo-panel a{padding:10px 0}
}`;

  const el = (tag, props = {}, ...kids) => {
    const n = Object.assign(document.createElement(tag), props);
    n.append(...kids);
    return n;
  };

  const link = document.querySelector('a.glo-menu');
  if (!link) return;
  document.head.append(el('style', { textContent: css }));

  const btn = el('button', { type: 'button', className: 'glo-menu', textContent: link.textContent });
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-controls', 'glo-panel');
  link.replaceWith(btn);

  // A div, not <nav>: the pages style every nav element in their own headers.
  const cols = el('div', { className: 'glo-cols' });
  const panel = el('div', { id: 'glo-panel', className: 'glo-panel', hidden: true }, cols);
  panel.setAttribute('role', 'navigation');
  panel.setAttribute('aria-label', 'All maps');
  for (const [title, pages] of MENU) {
    const list = el('ul');
    for (const [file, name] of pages) {
      const a = el('a', { href: base + file, textContent: name });
      if (file === section) a.setAttribute('aria-current', file === place ? 'page' : 'true');
      list.append(el('li', {}, a));
    }
    cols.append(el('section', {}, el('h2', { textContent: title }), list));
  }
  const pick = el('select', {}, el('option', { value: '', textContent: 'Choose a state' }));
  for (const [ab, name] of STATES) pick.append(el('option', { value: ab, textContent: name }));
  const current = (place.match(/^states\/(\w\w)\.html$/) || [])[1] || '';
  pick.value = current;
  pick.addEventListener('change', () => { if (pick.value) location.href = `${base}states/${pick.value}.html`; });
  cols.lastElementChild.append(el('label', {}, 'Methods and sources by state', pick));
  document.body.append(panel);

  const fit = () => {
    const r = btn.getBoundingClientRect(), gap = 8;
    const top = Math.max(gap, Math.min(r.bottom + 6, innerHeight - 200));
    panel.style.top = top + 'px';
    panel.style.maxHeight = innerHeight - top - gap + 'px';
    const w = panel.offsetWidth, vw = document.documentElement.clientWidth;
    panel.style.left = Math.max(gap, Math.min(r.right - w, vw - w - gap)) + 'px';
  };
  const show = open => {
    panel.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (open) fit();
  };
  btn.addEventListener('click', () => {
    show(panel.hidden);
    if (!panel.hidden) panel.querySelector('a').focus({ preventScroll: true, focusVisible: false });
  });
  document.addEventListener('pointerdown', e => { if (!panel.hidden && !panel.contains(e.target) && !btn.contains(e.target)) show(false); }, true);
  // Capture phase, so the maps' own arrow, space and Escape keys don't fire from inside the menu.
  addEventListener('keydown', e => {
    if (panel.hidden) return;
    if (e.key === 'Escape') { e.stopPropagation(); show(false); btn.focus(); }
    else if (panel.contains(e.target)) e.stopPropagation();
  }, true);
  document.addEventListener('focusin', e => { if (!panel.hidden && !panel.contains(e.target) && e.target !== btn) show(false); });
  addEventListener('resize', () => { if (!panel.hidden) fit(); });
  addEventListener('scroll', e => { if (!panel.hidden && !panel.contains(e.target)) fit(); }, { capture: true, passive: true });
  // Back button can restore a page with the menu open or the state picker changed.
  addEventListener('pageshow', () => { show(false); pick.value = current; });
})();
