(() => {
  const root = document.documentElement;
  const BASE = root.dataset.base, HOME_TITLE = root.dataset.homeTitle;     // every page of the site lives under BASE
  const holder = document.getElementById('branches');
  let SITE = null;                                                         // the list of every page, fetched for the star map
  const page = document.getElementById('page');
  const rocket = document.getElementById('rocket');
  const turner = rocket.firstElementChild, shake = turner.firstElementChild;
  const flames = document.getElementById('flames');
  const frames = [...flames.querySelectorAll('img')];
  const note = document.getElementById('note');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const state = { dir: 'up', flame: 'boil' };

  /* stars: marker dots like the ones on the cup, placed by a seeded RNG so they don't move between loads */
  let seed = 20261202;
  const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const scatter = box => {
    for (let i = 0; i < +box.dataset.n; i++) {
      const s = document.createElement('i');
      const y = rnd(), size = 2.5 + rnd() * rnd() * 9;
      const r = () => 38 + rnd() * 24;
      s.style.cssText = `left:${(rnd() * 100).toFixed(2)}%;top:${(y * 100).toFixed(2)}%;width:${size.toFixed(1)}px;height:${(size * (.8 + rnd() * .5)).toFixed(1)}px;` +
        `border-radius:${r()}% ${r()}% ${r()}% ${r()}% / ${r()}% ${r()}% ${r()}% ${r()}%;transform:rotate(${(rnd() * 180) | 0}deg);opacity:${(.45 + rnd() * .5).toFixed(2)}`;
      if (box.dataset.fade) s.dataset.y = y;
      box.append(s);
    }
  };
  document.querySelectorAll('.map .stars').forEach(scatter);
  /* the main column gets its stars and foam once it is on the page: at load on the home page, later on any other */
  function dressTrunk() {
    page.querySelectorAll('.stars').forEach(scatter);
    /* foam: bubbles, thick near the pad and thinning out on the way up */
    for (const box of page.querySelectorAll('.foam')) {
      for (let i = 0; i < +box.dataset.n; i++) {
        const b = document.createElement('i'), size = 8 + rnd() * rnd() * 46;
        b.style.cssText = `left:${(rnd() * 100).toFixed(2)}%;top:${(rnd() * 100).toFixed(2)}%;width:${size.toFixed(0)}px;height:${(size * (.9 + rnd() * .15)).toFixed(0)}px`;
        box.append(b);
      }
    }
    fadeStars(); clearText(); placeSky();
  }
  /* in the atmosphere band, stars only show on the dark end of the gradient */
  const fadeStars = () => document.querySelectorAll('.stars[data-fade] i').forEach(s => {
    const dark = state.dir === 'up' ? 1 - s.dataset.y : +s.dataset.y;
    s.style.display = dark > .68 ? '' : 'none';
  });

  const maxScroll = () => Math.max(1, root.scrollHeight - innerHeight);
  const toStart = () => scrollTo({ top: state.dir === 'up' ? root.scrollHeight : 0, behavior: 'instant' });

  let touched = false;
  addEventListener('wheel', () => touched = true, { passive: true, once: true });
  addEventListener('touchstart', () => touched = true, { passive: true, once: true });
  addEventListener('keydown', () => touched = true, { once: true });
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  let trunkReady = !!page.firstElementChild;
  /* a reload keeps your place on the main column; a fresh visit starts on the pad */
  addEventListener('pagehide', () => { try { sessionStorage.setItem('rocket-y', JSON.stringify([location.pathname, scrollY])); } catch {} });
  let kept = null;
  try { const [p, y] = JSON.parse(sessionStorage.getItem('rocket-y') || '[]'); if (p === BASE && location.pathname === BASE && performance.getEntriesByType('navigation')[0]?.type === 'reload') kept = y; } catch {}
  const settle = () => { if (touched) return; if (kept != null) scrollTo({ top: kept, behavior: 'instant' }); else toStart(); };
  if (trunkReady) { settle(); addEventListener('load', settle); document.fonts?.ready.then(settle); }

  /* keep the stars off the words */
  function clearText() {
    for (const sec of document.querySelectorAll('.page section, .branch__sky')) {
      const o = sec.getBoundingClientRect();
      const boxes = [...sec.querySelectorAll('.inner > :not(.skygap)')].map(e => e.getBoundingClientRect());
      for (const s of sec.querySelectorAll('.stars > i, .foam i')) {
        const x = o.left + parseFloat(s.style.left) / 100 * o.width, y = o.top + parseFloat(s.style.top) / 100 * o.height, m = 14 + parseFloat(s.style.width);
        s.hidden = boxes.some(b => x > b.left - m && x < b.right + 14 && y > b.top - m && y < b.bottom + 12);
      }
    }
  }
  addEventListener('resize', clearText); addEventListener('load', clearText); document.fonts?.ready.then(clearText);

  /* ── constellations: J2000 right ascension (hours) and declination (degrees), north up, east left,
        the way each one looks from the ground. [name, RA, Dec, magnitude] ── */
  const SKY = {
    orion: { label: 'Orion · winter evenings, looking south', stars: [['Betelgeuse', 5.919, 7.41, .5], ['Rigel', 5.242, -8.20, .1], ['Bellatrix', 5.419, 6.35, 1.6], ['Saiph', 5.796, -9.67, 2.1], ['Alnitak', 5.679, -1.94, 1.8], ['Alnilam', 5.604, -1.20, 1.7], ['Mintaka', 5.533, -.30, 2.2], ['Meissa', 5.585, 9.93, 3.4]],
      lines: [[0, 2], [0, 4], [2, 6], [4, 5], [5, 6], [4, 3], [6, 1], [3, 1], [7, 0], [7, 2]], name: [0, 1] },
    dipper: { label: 'Big Dipper · northern sky, highest on spring evenings', stars: [['Dubhe', 11.062, 61.75, 1.8], ['Merak', 11.031, 56.38, 2.4], ['Phecda', 11.897, 53.69, 2.4], ['Megrez', 12.257, 57.03, 3.3], ['Alioth', 12.900, 55.96, 1.8], ['Mizar', 13.399, 54.93, 2.2], ['Alkaid', 13.792, 49.31, 1.9]],
      lines: [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4], [4, 5], [5, 6]], name: [0, 5] },
    cassiopeia: { label: 'Cassiopeia · northern sky, highest on autumn evenings', stars: [['Caph', .153, 59.15, 2.3], ['Schedar', .675, 56.54, 2.2], ['Navi', .945, 60.72, 2.2], ['Ruchbah', 1.430, 60.24, 2.7], ['Segin', 1.907, 63.67, 3.4]],
      lines: [[0, 1], [1, 2], [2, 3], [3, 4]], name: [1] },
    cygnus: { label: 'Cygnus, the Northern Cross · overhead on summer evenings', stars: [['Deneb', 20.690, 45.28, 1.25], ['Sadr', 20.370, 40.26, 2.2], ['Albireo', 19.512, 27.96, 3.1], ['Gienah', 20.770, 33.97, 2.5], ['Fawaris', 19.750, 45.13, 2.9]],
      lines: [[0, 1], [1, 2], [3, 1], [1, 4]], name: [0, 2] },
  };
  function placeSky() {
    for (const layer of document.querySelectorAll('.stars[data-sky]')) {
      const c = SKY[layer.dataset.sky], rad = Math.PI / 180, gap = layer.parentElement.querySelector('.skygap');
      if (!gap || !layer.offsetWidth) continue;
      const ra0 = c.stars.reduce((a, s) => a + s[1], 0) / c.stars.length, de0 = c.stars.reduce((a, s) => a + s[2], 0) / c.stars.length;
      const pts = c.stars.map(s => [-(s[1] - ra0) * 15 * Math.cos(de0 * rad), -(s[2] - de0)]);          // degrees on the sky
      const x0 = Math.min(...pts.map(p => p[0])), y0 = Math.min(...pts.map(p => p[1]));
      const w = Math.max(...pts.map(p => p[0])) - x0, h = Math.max(...pts.map(p => p[1])) - y0;
      const o = layer.getBoundingClientRect(), g = gap.getBoundingClientRect();
      const k = Math.min(g.width * .78 / w, g.height * 1.5 / h);                                           // px per degree
      let box = layer.querySelector('.const');
      if (!box) {
        box = document.createElement('div'); box.className = 'const';
        c.stars.forEach(s => { const i = document.createElement('i'), r = () => 40 + rnd() * 20; i.dataset.m = s[3];
          i.style.borderRadius = `${r()}% ${r()}% ${r()}% ${r()}% / ${r()}% ${r()}% ${r()}% ${r()}%`; i.style.opacity = (.78 + rnd() * .2).toFixed(2); box.append(i); });
        layer.append(box);
      }
      box.style.left = (g.left - o.left + (g.width - w * k) * .3) + 'px';
      box.style.top = (g.top - o.top + (g.height - h * k) / 2) + 'px';
      [...box.children].forEach((i, n) => { const d = 4.6 + (3.6 - +i.dataset.m) * 1.5;
        i.style.cssText += `;left:${((pts[n][0] - x0) * k - d / 2).toFixed(1)}px;top:${((pts[n][1] - y0) * k - d / 2).toFixed(1)}px;width:${d.toFixed(1)}px;height:${(d * .92).toFixed(1)}px`; });
    }
  }
  addEventListener('resize', placeSky); addEventListener('load', placeSky); document.fonts?.ready.then(placeSky);
  if (trunkReady) dressTrunk();

  /* ── branches: the frame slides right to a page and back again. Every branch is a real page
        at its own address; a click fetches that page, lifts its <article> out and slides it in. ── */
  const branches = new Map();                                              // path -> <article>
  const adopt = el => { branches.set(el.dataset.url, el); return el; };
  holder.querySelectorAll('.branch').forEach(adopt);
  const mapEl = document.getElementById('map'), dock = document.getElementById('dock'), dockBtn = document.getElementById('dock-toggle');
  let open = null, lastLink = null, boost = 0, turnTimer = 0, turnEnd = 0, forced = false, forcedAt = 0, dockH = 48, routing = 0, trunkLoading = null;
  /* the head travels with the page (issue #25): its description, canonical, share tags, feed link and
     data are kept from each fetched page and swapped in when it slides in, so the head always matches
     a direct load of that address. The page we landed on keeps its own. */
  const HEAD = 'meta[name="description"],link[rel="canonical"],meta[property^="og:"],meta[name^="twitter:"],link[rel="alternate"],script[type="application/ld+json"]';
  const heads = new Map([[location.pathname, [...document.head.querySelectorAll(HEAD)]]]);   // path -> its head nodes
  const keepHead = (path, doc) => heads.has(path) || heads.set(path, [...doc.head.querySelectorAll(HEAD)].map(n => document.adoptNode(n)));
  function showHead(path) {
    const h = heads.get(path); if (!h) return;
    document.head.querySelectorAll(HEAD).forEach(n => n.remove()); document.head.append(...h);
  }
  async function fetchDoc(path) {
    const r = await fetch(path); if (!r.ok) throw new Error(path + ' ' + r.status);
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    keepHead(path, doc); return doc;
  }
  async function getBranch(path) {
    if (branches.has(path)) return branches.get(path);
    const el = (await fetchDoc(path)).querySelector('#branches .branch'); if (!el) throw new Error(path + ' is not a page of this site');
    el.classList.remove('is-open'); el.hidden = true; el.inert = true;
    holder.append(document.adoptNode(el)); return adopt(el);
  }
  function loadTrunk() {                                                   // only needed after landing on an inner page
    if (trunkReady) return Promise.resolve();
    return trunkLoading ||= fetchDoc(BASE).then(doc => {
      page.innerHTML = doc.getElementById('page').innerHTML; trunkReady = true; dressTrunk(); measure();
      if (open) document.getElementById(open.dataset.from)?.scrollIntoView({ block: 'center', behavior: 'instant' });
    });
  }
  function turn(deg) {
    if (calm.matches) return;
    turner.style.setProperty('--turn', deg + 'deg'); boost = 1; turnEnd = performance.now() + 700;
    clearTimeout(turnTimer); turnTimer = setTimeout(() => turner.style.setProperty('--turn', '0deg'), 700);
  }
  function dress(b) {            // a page gets its stars the first time it is visited
    if (b.dataset.dressed) return; b.dataset.dressed = 1;
    scatter(b.querySelector('.stars')); placeSky(); clearText();
    const copy = b.querySelector('#copy-prompt'); if (copy) copy.hidden = false;
  }
  async function route(animate = true) {
    const path = location.pathname, hash = location.hash, token = ++routing, wasOpen = !!open, was = open;
    let next = null;
    try { if (path === BASE) await loadTrunk(); else next = await getBranch(path); }
    catch { location.reload(); return; }                                   // not something we can slide to: let the browser load it
    if (token !== routing) return;                                         // a newer click overtook this one
    if (next !== open) {
      if (!animate) root.classList.add('no-anim');
      const prev = open;
      rocket.classList.remove('nose-down');                                // every slide starts nose up, so the sideways turn points the way the page moves
      if (prev) {
        prev.classList.remove('is-open'); prev.inert = true; if (next) prev.classList.add('gone-left');
        setTimeout(() => { if (open !== prev) { prev.hidden = true; prev.classList.remove('gone-left'); } }, animate ? 900 : 0);
      }
      if (next) {
        next.hidden = false; next.classList.remove('gone-left'); dress(next); next.scrollTop = 0; next.inert = false;
        void next.offsetWidth; next.classList.add('is-open'); root.classList.add('away');
        if (animate) turn(90);
        next.querySelector('.back').focus({ preventScroll: true });
      } else {
        root.classList.remove('away'); if (animate) turn(-90);
        lastLink?.focus({ preventScroll: true });
      }
      open = next; page.inert = !!next; lastS = scroller(); forced = false;
      document.title = next ? next.dataset.title : HOME_TITLE; showHead(next ? path : BASE);
      if (!animate) requestAnimationFrame(() => root.classList.remove('no-anim'));
    }
    if (!next && hash.length > 1) document.getElementById(hash.slice(1))?.scrollIntoView(wasOpen ? { block: 'center', behavior: 'instant' } : { behavior: calm.matches ? 'instant' : 'smooth' });
    /* a #link inside the page already open (Speak's "the prompt above"): scroll that page to it and
       focus it. Only when staying on the same page, so it never fights the slide-in. */
    else if (next && next === was && hash.length > 1) {
      const t = next.querySelector('#' + CSS.escape(hash.slice(1)));
      if (t) { t.scrollIntoView({ block: 'start', behavior: calm.matches ? 'instant' : 'smooth' }); if (t.tabIndex >= 0) t.focus({ preventScroll: true }); }
    }
    markNav();
  }
  const scroller = () => open ? open.scrollTop : scrollY;
  /* where the visitor is right now, as a place name */
  const SECTIONS = ['pad', 'about', 'mondays', 'speak-teaser', 'orbit'];
  function whereAmI() {
    if (open) return open.dataset.url;
    let at = 'pad', best = 1e9;
    if (trunkReady) for (const id of SECTIONS) { const r = document.getElementById(id).getBoundingClientRect(), d = Math.abs((r.top + r.bottom) / 2 - innerHeight / 2); if (d < best) { best = d; at = id; } }
    return at;
  }
  /* one tap on the hint or on the cup flies to the next stop; from orbit it comes back down to the pad */
  function nextStop() {
    if (open) { open.scrollBy({ top: open.clientHeight * .8 }); return; }          // on a side trip: read on
    if (!trunkReady) return;
    const id = SECTIONS[(SECTIONS.indexOf(whereAmI()) + 1) % SECTIONS.length];
    if (id === 'pad') scrollTo({ top: state.dir === 'up' ? root.scrollHeight : 0 }); else document.getElementById(id).scrollIntoView({ block: 'center' });
  }
  document.addEventListener('click', e => {
    if (e.target.closest('[data-map]')) { openMap(); return; }
    if (e.target.closest('[data-next], .rocket__body')) { nextStop(); return; }
    const copy = e.target.closest('#copy-prompt'); if (copy) { copyPrompt(copy); return; }
    const a = e.target.closest('a[href]'); if (!a) return;
    /* issue #28: "Skip to content" moves focus into <main> without scrolling or routing (as a #link it would scroll the
       home page to its top, which is orbit); the next Tab lands on the page open now: the pad's first link, or a side trip's "back" */
    if (a.classList.contains('skip')) { e.preventDefault(); const m = document.getElementById('main'); m.tabIndex = -1; m.focus({ preventScroll: true }); m.addEventListener('blur', () => m.removeAttribute('tabindex'), { once: true }); return; }
    if (a.classList.contains('star') && tapSelect(a, e)) return;
    /* only ordinary clicks on this site's own pages slide; everything else is left to the browser */
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target || a.origin !== location.origin) return;
    const path = a.pathname;
    if (!path.startsWith(BASE) || /\.[a-z0-9]+$/i.test(path)) return;
    e.preventDefault();
    if (mapEl.open) mapEl.close();
    forced = false;
    if (a.classList.contains('back') && history.state?.app) { history.back(); return; }   // we came from inside: retrace
    if (path === location.pathname && a.hash === location.hash && !a.hash) return;
    if (path !== BASE && !open) lastLink = a;
    history.pushState({ app: true }, '', path + a.hash);
    route();
  });
  addEventListener('popstate', () => route());

  /* the launch pad */
  const measureDock = () => { dockH = dock.offsetHeight; root.style.setProperty('--ground', dockH + 'px'); };
  /* how big the cup stands on the pad, and where: as tall as the screen allows, capped */
  let padScale = 1, padDx = 0, big = 1;
  const phone = matchMedia('(max-width: 700px)');
  const sizePad = () => {
    const rw = rocket.offsetWidth, rh = rw * 1.8, right = parseFloat(getComputedStyle(rocket).right) || 0;
    const room = innerHeight - dockH;
    padScale = Math.max(1, Math.min(phone.matches ? 2 : 1.7, room * (phone.matches ? .36 : .76) / rh, innerWidth * (phone.matches ? .42 : .3) / rw));
    const cupW = rw * padScale, towerW = 0;                                     // no tower yet; it was cupW * .84
    padDx = phone.matches ? -((innerWidth - cupW - towerW) / 2 - right) : 0;       // centre the cup (and the tower, when there is one)
    root.style.setProperty('--ps', padScale.toFixed(3));
    root.style.setProperty('--cup-right', (right - padDx).toFixed(1) + 'px');
    root.style.setProperty('--cup-h', (rh * padScale).toFixed(1) + 'px');
    root.style.setProperty('--pad-reserve', (right + cupW + towerW + 28).toFixed(1) + 'px');
  };
  const measure = () => { measureDock(); sizePad(); };
  measure(); addEventListener('resize', measure); document.fonts?.ready.then(measure);
  function markNav() {
    const key = open ? open.dataset.nav : { 'speak-teaser': 'speak' }[whereAmI()] || whereAmI();
    dock.querySelectorAll('[data-nav]').forEach(a => a.dataset.nav === key ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current'));
  }
  /* the menu: the patch opens a panel with search on top and nine places laid out like a number pad */
  const menu = document.getElementById('menu'), menuQ = document.getElementById('menu-q'), menuHits = document.getElementById('menu-hits'),
    menuKeys = document.getElementById('menu-keys'), scrim = document.getElementById('menu-scrim'), coarse = matchMedia('(pointer: coarse)');
  /* issue #28: the page arrives with the menu as a native popover, so it opens without scripts. From here the script runs
     it, as it always has: no popover, shut, and the patch says so. */
  menu.removeAttribute('popover'); dockBtn.removeAttribute('popovertarget'); menu.hidden = true; dockBtn.setAttribute('aria-expanded', 'false');
  let pool = null;
  function setMenu(on) {
    if (on === !menu.hidden) return;
    menu.hidden = scrim.hidden = !on; dock.classList.toggle('has-menu', on); dockBtn.setAttribute('aria-expanded', on);
    if (on) { markNav(); menuQ.value = ''; search(); loadSite(); (coarse.matches ? menu : menuQ).focus({ preventScroll: true }); }   // no keyboard on a phone until the field is tapped
    else if (menu.contains(document.activeElement)) dockBtn.focus({ preventScroll: true });
  }
  function search() {
    const q = menuQ.value.trim().toLowerCase();
    menuHits.hidden = !q; menuKeys.hidden = !!q;
    if (!q) return;
    if (!SITE) { menuHits.innerHTML = '<p>Looking…</p>'; loadSite().then(search); return; }
    pool ||= [
      ...[...menuKeys.children].map(el => ({ t: el.lastChild.textContent.trim(), sub: 'page', u: el.getAttribute('href'), el })),
      ...(SITE.prereads || []).map(p => ({ t: p.t, sub: ['pre-read', p.s, p.w].filter(Boolean).join(' · '), u: p.u })),   // issue #29: before the Mondays, so a title they share finds the full text first
      ...SITE.mondays.map(m => ({ t: m.t, sub: [m.s, m.w].filter(Boolean).join(' · '), u: m.u, more: m.u })),
      ...SITE.people.map(m => ({ t: m.n, sub: m.w, u: m.u })),
    ].map(x => ({ ...x, hay: [x.t, x.sub, x.more].join(' ').toLowerCase() }));
    const words = q.split(/\s+/), hits = pool.filter(x => words.every(w => x.hay.includes(w)))
      .sort((a, b) => b.t.toLowerCase().startsWith(q) - a.t.toLowerCase().startsWith(q)).slice(0, 7);
    menuHits.textContent = '';
    if (!hits.length) { const p = document.createElement('p'); p.textContent = 'Nothing by that name. The star map shows everything.'; menuHits.append(p); return; }
    for (const x of hits) {
      const a = document.createElement(x.u ? 'a' : 'button'), b = document.createElement('b'), s = document.createElement('span');
      if (x.u) a.href = x.u; else { a.type = 'button'; a.dataset.map = ''; a.className = 'linkish'; }
      b.textContent = x.t; s.textContent = x.sub; a.append(b, s); menuHits.append(a);
    }
  }
  menuQ.addEventListener('input', search);
  dockBtn.addEventListener('click', () => setMenu(menu.hidden));
  document.addEventListener('click', e => {      // a choice closes the menu, and so does a click anywhere else
    if (!menu.hidden && (e.target.closest('#menu a, #menu [data-map]') || !e.target.closest('#menu, #dock-toggle'))) setMenu(false);
  }, true);
  addEventListener('popstate', () => setMenu(false));
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { forced = false; if (!menu.hidden) { e.preventDefault(); setMenu(false); } return; }
    if (e.metaKey || e.ctrlKey || e.altKey || mapEl.open) return;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;
    if (menu.hidden) { if (!typing && /^[mM/]$/.test(e.key)) { e.preventDefault(); setMenu(true); } return; }
    if (/^[1-9]$/.test(e.key) && !menuQ.value) { const t = menuKeys.querySelector(`[data-key="${e.key}"]`); if (t) { e.preventDefault(); t.click(); } return; }   // a number jumps, until you start typing
    if (e.key === 'Enter' && e.target === menuQ) { const a = menuHits.querySelector('a, button'); if (a) { e.preventDefault(); a.click(); } return; }
    if (e.key.length === 1 && e.key !== ' ' && !typing) menuQ.focus();    // any letter starts the search
  });
  markNav();

  /* ── the star map: the launch pad at the bottom centre, every page a star ── */
  const chart = document.getElementById('chart'), pick = document.getElementById('pick'), space = document.getElementById('space');
  const PLACES = [  // id, label, x, y (percent), size
    ['pad', 'launch pad', 50, 97, 15], ['get-involved', 'get involved', 31, 88, 11], ['faq', 'FAQ', 69, 89, 11], ['about-page', 'about', 39, 72, 11],
    ['mondays', 'recent Mondays', 50, 62, 9], ['speak', 'speak', 43, 36, 12], ['members', 'everyone', 20, 44, 12], ['orbit', 'orbit', 50, 6, 9],
  ];
  const stars = {}, idOf = {};   // id -> {x, y, title, sub, links, href}; a page's id is its address
  let siteLoading = null;
  const loadSite = () => siteLoading ||= fetch(BASE + 'site.json').then(r => r.json()).then(d => { SITE = d; plot(); });
  function plot() {
    PLACES.forEach(([id, label, x, y, d]) => { const pl = SITE.places[id];
      stars[id] = { x, y, d, label, title: label, sub: pl?.sub || '', links: [], named: true, href: pl ? pl.u : BASE + '#' + id };
      if (pl) idOf[pl.u] = id; });
    // Mondays: a band that sweeps out to the right and up, newest nearest the pad
    const n = SITE.mondays.length, P = [[59, 65], [99, 62], [86, 4]];
    SITE.mondays.forEach((m, i) => {
      const t = n > 1 ? i / (n - 1) : 0, u = 1 - t, j = (rnd() - .5) * 7, k = (rnd() - .5) * 5;
      stars[m.u] = { x: u * u * P[0][0] + 2 * u * t * P[1][0] + t * t * P[2][0] + j * u, y: u * u * P[0][1] + 2 * u * t * P[1][1] + t * t * P[2][1] + k, d: 9 - t * 4, title: m.s + ' · ' + m.t, sub: m.w, links: m.m, o: .95 - t * .3, href: m.u };
      m.m.forEach(p => (stars[p] ||= { links: [] }).links.push(m.u));
    });
    // people: a loose cluster on the left
    const placed = [];
    SITE.people.forEach(p => {
      let x, y, tries = 0;
      do { const a = rnd() * 6.283, r = Math.sqrt(rnd()); x = 20 + Math.cos(a) * r * 15; y = 44 + Math.sin(a) * r * 27; }
      while (++tries < 60 && (placed.some(q => Math.hypot(q[0] - x, (q[1] - y) * 1.4) < 5.4) || Math.hypot(x - 20, y - 44) < 5));
      placed.push([x, y]);
      Object.assign(stars[p.u] ||= { links: [] }, { x, y, d: 5 + (stars[p.u]?.links.length ? 2.5 : 0) + rnd() * 1.5, title: p.n, sub: p.w, o: .8, href: p.u });
    });
    // pre-reads (issue #29): a small star beside the Monday it was for, or beside its speaker while it has no Monday
    (SITE.prereads || []).forEach((p, i) => {
      const by = stars[p.m] || stars[p.p[0]], a = i * 2.4; if (by?.x == null) return;
      stars[p.u] = { x: by.x + Math.cos(a) * 2.4, y: by.y + Math.sin(a) * 3, d: 3.5, title: 'pre-read · ' + p.t, sub: [p.s, p.w].filter(Boolean).join(' · '), links: [p.m, ...p.p].filter(Boolean), o: .7, href: p.u };
      [p.m, ...p.p].forEach(q => stars[q]?.links.push(p.u));
    });
  }
  let picked = null, lastPointer = 'mouse';
  addEventListener('pointerdown', e => lastPointer = e.pointerType, true);
  function show(id) {
    const s = stars[id]; picked = id;
    chart.querySelectorAll('.star.lit').forEach(e => e.classList.remove('lit'));
    let d = '';
    for (const l of s.links) { if (stars[l]?.x == null) continue; chart.querySelector(`.star[data-id="${CSS.escape(l)}"]`)?.classList.add('lit'); d += `M${s.x} ${s.y}L${stars[l].x} ${stars[l].y}`; }
    chart.querySelector('#links').setAttribute('d', d);
    pick.innerHTML = `<p><b>${esc(s.title)}</b>${esc(s.sub || '')}</p><a href="${s.href}">fly there →</a>`;
  }
  function tapSelect(a, e) {       // on a touch screen the first tap names the star, the button flies there
    const id = a.dataset.id;
    if (lastPointer === 'touch' && picked !== id) { e.preventDefault(); show(id); return true; }
    return false;
  }
  const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  async function openMap() {
    try { await loadSite(); } catch { return; }
    const at = idOf[whereAmI()] || whereAmI(), here = stars[at]?.x != null ? at : at === 'about' ? 'about-page' : at === 'speak-teaser' ? 'speak' : 'pad';
    const line = ids => ids.map((id, i) => (i ? 'L' : 'M') + stars[id].x.toFixed(1) + ' ' + stars[id].y.toFixed(1)).join('');
    let h = `<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><g fill="none" stroke="#f5f0e8" stroke-linecap="round">
      <path d="M50 97L50 6" stroke-width="2.5" stroke-dasharray="1 11" opacity=".5" vector-effect="non-scaling-stroke"/>
      <path d="${line(SITE.mondays.map(m => m.u))}" stroke-width="1" opacity=".22" vector-effect="non-scaling-stroke"/>
      <path d="M50 97L31 88M50 97L69 89M50 62L39 72M50 62L${stars[SITE.mondays[0].u].x.toFixed(1)} ${stars[SITE.mondays[0].u].y.toFixed(1)}M50 36L43 36M39 72L20 44" stroke-width="1" stroke-dasharray="1 6" opacity=".4" vector-effect="non-scaling-stroke"/>
      <path id="links" d="" stroke="#f0745c" stroke-width="1.5" stroke-dasharray="1 5" vector-effect="non-scaling-stroke"/></g></svg>
      <span class="tag region" style="--x:84%;--y:30%;--r:-62deg">Mondays</span><span class="tag region" style="--x:20%;--y:12%">people</span>`;
    for (const [id, s] of Object.entries(stars)) {
      if (s.x == null) continue;
      h += `<a class="star${s.named ? ' named' : ''}" href="${s.href}" data-id="${esc(id)}"${id === here ? ' aria-current="location"' : ''} aria-label="${esc(s.title + (s.sub ? ', ' + s.sub : ''))}" style="--x:${s.x.toFixed(2)}%;--y:${s.y.toFixed(2)}%;--d:${s.d.toFixed(1)}px;--o:${s.o || 1}"></a>`;
      if (s.named) h += `<span class="tag" style="--x:${s.x}%;--y:${s.y}%">${s.label}</span>`;
    }
    h += `<img class="here" src="${BASE}img/rocket/rocket-body.webp" alt="" style="--x:${stars[here].x.toFixed(2)}%;--y:${stars[here].y.toFixed(2)}%">`;
    chart.innerHTML = h; picked = null;
    pick.innerHTML = '<p><b>you are at the red star</b>Point at a star to see what it is. Every Monday, pre-read and person has one.</p>';
    forced = false; mapEl.showModal();
  }
  chart.addEventListener('pointerover', e => { const a = e.target.closest('.star'); if (a && e.pointerType !== 'touch') show(a.dataset.id); });
  chart.addEventListener('focusin', e => { const a = e.target.closest('.star'); if (a) show(a.dataset.id); });
  space.addEventListener('pointermove', e => { if (calm.matches || e.pointerType === 'touch') return; space.style.setProperty('--px', ((e.clientX / innerWidth - .5) * -22).toFixed(1) + 'px'); space.style.setProperty('--py', ((e.clientY / innerHeight - .5) * -16).toFixed(1) + 'px'); });
  document.getElementById('map-close').addEventListener('click', () => mapEl.close());

  /* copy the speaker prompt. The live page does this with static/js/copy-prompt.js, but a page
     slid in by fetch never runs its scripts, so /new/ does it here; the words match that file's.
     They go in the page's role="status" line so a screen reader hears them. */
  async function copyPrompt(btn) {
    const b = btn.closest('.branch'), t = b.querySelector('#speaker-prompt'), status = b.querySelector('#copy-status');
    try { await navigator.clipboard.writeText(t.textContent); status.textContent = 'Prompt copied.'; }
    catch { getSelection().selectAllChildren(t); status.textContent = 'Prompt selected. Copy with Ctrl+C, Command+C, or your device’s Copy menu.'; }
  }

  /* arriving: on an inner page its article is already in place, and the main column is fetched behind it */
  let lastS = 0;
  const first = holder.querySelector('.branch');
  if (first) {
    open = first; touched = true; page.inert = true; dress(first); markNav();
    requestAnimationFrame(() => root.classList.remove('no-anim'));
    (window.requestIdleCallback || setTimeout)(() => loadTrunk().catch(() => {}));
  } else if (location.hash.length > 1 && document.getElementById(location.hash.slice(1))) { touched = true; document.getElementById(location.hash.slice(1)).scrollIntoView({ behavior: 'instant' }); }

  /* flight */
  let lastY = scrollY, lastT = performance.now(), thrust = 0, lift = 40, tick = 0;
  const NOTES = [[.004, 'on the pad'], [.12, 'liftoff!'], [.5, 'climbing'], [.72, 'leaving the atmosphere'], [.93, 'almost there'], [2, 'orbit']];

  /* issue #31: the loop rests when nothing moves. While the page or the cup is moving it runs every frame,
     exactly as before. Once everything has settled it either sleeps (on the pad, where the flames are out,
     or with reduced motion, where nothing bobs or flickers) or cruises: one frame per flame redraw, about
     nine a second, which is all the stop-motion flames and the slow bob need. Anything that can set the cup
     moving wakes it: a scroll anywhere (the page or a side trip), a resize, a slide, a tab coming back. */
  let raf = 0, nap = 0, cruising = false, resumed = true, frameDt = 1000 / 60;
  function wake() {
    clearTimeout(nap); nap = 0;
    if (raf && !cruising) return;                                          // already running every frame
    cruising = false; resumed = true; raf ||= requestAnimationFrame(loop);
  }
  function loop(now) {
    raf = 0;
    /* after a rest, count the first frame as one ordinary frame, so a scroll that wakes the cup pushes it as hard as before */
    const dt = resumed ? frameDt : Math.max(1, now - lastT); lastT = now;
    if (!resumed && !cruising) frameDt = Math.min(50, Math.max(4, dt));
    const n = cruising ? dt / frameDt : 1, ease = a => n === 1 ? a : 1 - Math.pow(1 - a, n);   // a cruise step stands in for n frames
    resumed = false;
    const y = scrollY, s = scroller(), v = (s - lastS) / dt * 1000; lastS = s; lastY = y;   // px per second
    const p = state.dir === 'up' ? 1 - y / maxScroll() : y / maxScroll(); // 0 at the pad
    const away = state.dir === 'up' ? v < 0 : v > 0;                     // travelling away from the pad
    boost *= Math.pow(.965, n);
    const want = Math.max(boost, Math.min(1, Math.abs(v) / 1600) * (away || open ? 1 : .35));
    thrust += (want - thrust) * ease(want > thrust ? .35 : .06);

    const onPad = state.dir === 'up' && p < .004 && !open && boost < .05;
    const still = calm.matches || state.flame === 'still';
    const bob = onPad || calm.matches ? 0 : Math.sin(now / 900) * 5;
    const target = onPad ? dockH - 9 : innerHeight * (.15 + thrust * .05) + bob;
    lift += (target - lift) * ease(.12);
    const wantBig = state.dir === 'up' && !open ? Math.max(0, 1 - p / .06) : 0;   // full size on the pad, lane size once away
    big += (wantBig - big) * (calm.matches ? 1 : ease(.1));
    /* settled: no scroll this frame, the boost spent, the cup where it is heading (give or take the bob), no turn playing */
    const settled = v === 0 && boost < .002 && Math.abs(want - thrust) < .002 && Math.abs(wantBig - big) < .001 && now > turnEnd && Math.abs(target - lift) < (bob ? 1 : .05);
    const sleepy = settled && bob === 0 && (onPad || still);              // nothing on screen will change until something wakes it
    if (sleepy) { lift = target; big = wantBig; tick = 0; }               // land exactly, and draw this last frame in full
    rocket.style.setProperty('--grow', (1 + (padScale - 1) * big).toFixed(3));
    rocket.style.setProperty('--dx', (padDx * big).toFixed(1) + 'px');
    rocket.style.setProperty('--lift', lift.toFixed(1) + 'px');
    /* on a side trip the page is read downwards, so the cup's nose follows the reader (issue #18): it turns
       nose down while they scroll down and back up when they scroll up, and keeps its last heading when they
       stop. Not while a slide's sideways turn is still playing, not on the main column, not with reduced motion. */
    if (!open || calm.matches) rocket.classList.remove('nose-down');
    else if (now > turnEnd && Math.abs(v) > 60) rocket.classList.toggle('nose-down', v > 0);

    /* the flames stay tucked into the cup and swing from there; the swing is redrawn
       about nine times a second so it still moves like stop-motion */
    if (now - tick > 110) {
      tick = now;
      const fy = onPad ? 0 : 1.55 + thrust * 1.5, fx = onPad ? 0 : 1.1 - thrust * .12;
      frames.forEach((f, i) => {
        const swing = still ? 0 : Math.sin(now / (300 - thrust * 120) + i * 2.1) * (6 + thrust * 7) + (Math.random() - .5) * 3;
        f.style.setProperty('--a', swing.toFixed(1) + 'deg');
        f.style.setProperty('--fx', fx.toFixed(3));
        f.style.setProperty('--fy', (fy * (still ? 1 : .94 + Math.random() * .12)).toFixed(3));
      });
      const amp = still || onPad ? 0 : thrust * 1.6;
      shake.style.setProperty('--sx', ((Math.random() - .5) * amp).toFixed(1) + 'px');
      shake.style.setProperty('--sy', ((Math.random() - .5) * amp).toFixed(1) + 'px');
      shake.style.setProperty('--rot', ((Math.random() - .5) * amp * .5).toFixed(2) + 'deg');
      /* the ground under the patch is there at the pad and drops away once you leave */
      if (forced && Math.abs(s - forcedAt) > 60) forced = false;
      const wantOpen = state.dir === 'up' && p < .02 && !open;       // the ground shows only at the pad
      if (wantOpen === dock.classList.contains('is-min')) dock.classList.toggle('is-min', !wantOpen);
      const label = boost > .3 ? 'whoosh' : open ? 'side trip' : state.dir === 'up' ? NOTES.find(n => p < n[0])[1] : (Math.abs(v) > 60 ? 'whoosh' : 'hovering');
      if (note.textContent !== label) note.textContent = label;
    }
    if (sleepy) return;                                                    // asleep until wake()
    if (settled) { cruising = true; nap = setTimeout(() => { nap = 0; raf = requestAnimationFrame(loop); }, Math.max(0, 112 - (now - tick))); return; }
    cruising = false; raf = requestAnimationFrame(loop);
  }
  addEventListener('scroll', wake, { capture: true, passive: true });     // capture: a side trip's own scrolling counts too
  addEventListener('resize', wake); addEventListener('pageshow', wake); document.fonts?.ready.then(wake);
  document.addEventListener('visibilitychange', wake); calm.addEventListener?.('change', wake);
  new MutationObserver(wake).observe(root, { attributes: true, attributeFilter: ['class'] });   // a slide in or out ("away") changes the note and the cup's size
  wake();
})();
