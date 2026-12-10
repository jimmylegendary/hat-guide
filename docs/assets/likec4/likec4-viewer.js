/* HAT Architecture Atlas — static C4 viewer.
 * Renders the layouted model that `likec4 export json` produced and compile_viewer.py
 * normalized into likec4-views.json. No dependencies, no network except that one file.
 *
 * URL:  ?view=<id>&step=<n>&node=<id>&lang=ko|en&theme=light|dark
 * Host: window.postMessage({type:'hat-guide:theme', theme}) | 'hat-guide:lang' | 'hat-guide:view'
 * Out:  'hat-guide:ready' once, 'hat-guide:state' after every change.
 */
(function () {
  'use strict';

  var NS = ['http:', '', 'www.w3.org', '2000', 'svg'].join('/');
  var DATA_URL = 'likec4-views.json';
  var MSG = 'hat-guide:';
  var LANGS = ['ko', 'en'];
  var THEMES = ['light', 'dark'];
  var EMBEDDED = (function () { try { return window.parent !== window; } catch (e) { return true; } })();
  var REDUCED = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  var UI = {
    en: {
      brand: 'HAT Architecture Atlas', views: 'Architecture views', dynamic: 'steps',
      fit: 'Fit', zoomIn: 'Zoom in', zoomOut: 'Zoom out', actual: '100%', back: 'Back',
      prev: 'Prev', next: 'Next', play: 'Play', pause: 'Pause', follow: 'Follow',
      step: 'Step', of: 'of', overview: 'Overview', details: 'Details',
      none: 'Select an element or a connection to read its details.',
      kind: 'Kind', tech: 'Technology', repo: 'Repository', code: 'Code anchors', drill: 'Drill down',
      conns: 'Connections', incoming: 'In', outgoing: 'Out', steps: 'Steps', tags: 'Tags',
      legend: 'Legend', mirror: 'Mirror pairing', produces: 'Produces', consumes: 'Consumes', flow: 'Call or data flow',
      roadmap: 'Roadmap', roadmapNote: 'Design contract only. The backend is not executable yet.',
      oracle: 'Oracle', oracleNote: 'A separate profile. Never mixed with realizable results.',
      witness: 'Witness', witnessNote: 'Independent evidence, not an execution path.',
      theme: 'Theme', light: 'Light', dark: 'Dark', language: 'Language',
      loadError: 'The view data could not be loaded. Serve this folder over HTTP.',
      loading: 'Loading…', hint: 'Drag to pan · wheel to zoom · double-click to drill down',
      hintEmb: 'Drag to pan · Ctrl + wheel to zoom · double-click to drill down',
      edge: 'Connection', from: 'From', to: 'To', drillBadge: 'Drill down'
    },
    ko: {
      brand: 'HAT 아키텍처 아틀라스', views: '아키텍처 뷰', dynamic: '단계',
      fit: '맞춤', zoomIn: '확대', zoomOut: '축소', actual: '100%', back: '뒤로',
      prev: '이전', next: '다음', play: '재생', pause: '일시정지', follow: '따라가기',
      step: '단계', of: '/', overview: '전체 보기', details: '상세',
      none: '요소나 연결을 선택하면 상세 내용이 여기에 나타난다.',
      kind: '종류', tech: '기술', repo: '저장소', code: '코드 근거', drill: '드릴다운',
      conns: '연결', incoming: '들어옴', outgoing: '나감', steps: '단계', tags: '태그',
      legend: '범례', mirror: '미러 대응', produces: '산출', consumes: '소비', flow: '호출·데이터 흐름',
      roadmap: '로드맵', roadmapNote: '설계 계약일 뿐이며 백엔드는 아직 실행할 수 없다.',
      oracle: 'Oracle', oracleNote: '별도 프로파일이며 실현 가능한 결과와 섞지 않는다.',
      witness: 'Witness', witnessNote: '독립 증거이며 실행 경로가 아니다.',
      theme: '테마', light: '라이트', dark: '다크', language: '언어',
      loadError: '뷰 데이터를 불러오지 못했다. 이 폴더를 HTTP로 서빙해야 한다.',
      loading: '불러오는 중…', hint: '드래그로 이동 · 휠로 확대 · 더블클릭으로 드릴다운',
      hintEmb: '드래그로 이동 · Ctrl + 휠로 확대 · 더블클릭으로 드릴다운',
      edge: '연결', from: '출발', to: '도착', drillBadge: '드릴다운'
    }
  };

  var state = {
    doc: null, lang: 'ko', theme: null, themeExplicit: false,
    viewId: null, step: 0, sel: null, stack: [],
    scale: 1, tx: 0, ty: 0, autoFit: true, follow: true,
    playing: false, timer: null
  };
  var el = {};          // cached DOM
  var cur = null;       // derived data of the current view
  var measure = document.createElement('canvas').getContext('2d');
  var FONT = { sans: 'sans-serif', mono: 'monospace' };

  // ── helpers ──────────────────────────────────────────────────────────
  function t(key) { var tab = UI[state.lang] || UI.en; return tab[key] !== undefined ? tab[key] : (UI.en[key] || key); }
  function pick(pair) { if (!pair) return ''; return pair[state.lang] || pair.en || ''; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function setAttrs(node, attrs) {
    if (!attrs) return node;
    Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === 'text') node.textContent = v;
      else node.setAttribute(k, v === true ? '' : String(v));
    });
    return node;
  }
  function append(node, kids) {
    (kids || []).forEach(function (c) { if (c) node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return node;
  }
  function h(tag, attrs, kids) { return append(setAttrs(document.createElement(tag), attrs), kids); }
  function s(tag, attrs, kids) { return append(setAttrs(document.createElementNS(NS, tag), attrs), kids); }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function num(v) { return Math.round(v * 100) / 100; }

  function textWidth(str, font) { measure.font = font; return measure.measureText(str).width; }
  function ellipsize(str, font, maxW) {
    if (textWidth(str, font) <= maxW) return str;
    var lo = 0, hi = str.length;
    while (lo < hi) {
      var mid = (lo + hi + 1) >> 1;
      if (textWidth(str.slice(0, mid) + '…', font) <= maxW) lo = mid; else hi = mid - 1;
    }
    return str.slice(0, lo).replace(/\s+$/, '') + '…';
  }
  function wrap(str, font, maxW, maxLines) {
    var words = String(str).split(/\s+/).filter(Boolean), lines = [], line = '';
    words.forEach(function (w) {
      var test = line ? line + ' ' + w : w;
      if (textWidth(test, font) <= maxW) { line = test; return; }
      if (line) { lines.push(line); line = ''; }
      if (textWidth(w, font) <= maxW) { line = w; return; }
      var piece = '';
      Array.from(w).forEach(function (ch) {
        if (textWidth(piece + ch, font) <= maxW) piece += ch; else { lines.push(piece); piece = ch; }
      });
      line = piece;
    });
    if (line) lines.push(line);
    var truncated = false;
    if (maxLines && lines.length > maxLines) {
      lines = lines.slice(0, maxLines); truncated = true;
      lines[maxLines - 1] = ellipsize(lines[maxLines - 1] + '…', font, maxW);
    }
    return { lines: lines, truncated: truncated };
  }

  // ── params, theme, language ──────────────────────────────────────────
  function readParams() {
    var p = new URLSearchParams(location.search);
    var lang = p.get('lang');
    if (LANGS.indexOf(lang) < 0) lang = (navigator.language || '').toLowerCase().indexOf('ko') === 0 ? 'ko' : (/^en/i.test(navigator.language || '') ? 'en' : 'ko');
    var theme = p.get('theme');
    return {
      lang: lang,
      theme: THEMES.indexOf(theme) >= 0 ? theme : null,
      view: p.get('view'),
      step: parseInt(p.get('step'), 10) || 0,
      node: p.get('node')
    };
  }
  function resolvedTheme() {
    if (state.theme) return state.theme;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function setTheme(theme, explicit) {
    state.theme = theme; state.themeExplicit = !!explicit || state.themeExplicit;
    document.documentElement.setAttribute('data-theme', theme);
    if (!state.doc || !el.tabs) return;   // host message arrived before the data did
    refreshChrome(); syncUrl(); postState();
  }
  function setLang(lang) {
    if (LANGS.indexOf(lang) < 0) return;
    state.lang = lang; document.documentElement.lang = lang;
    if (!state.doc || !cur) return;       // boot() will render with the new language
    renderAll(); syncUrl(); postState();
  }

  function syncUrl() {
    if (!window.history || !history.replaceState) return;
    var p = new URLSearchParams();
    if (state.viewId) p.set('view', state.viewId);
    if (state.step > 0) p.set('step', String(state.step));
    if (state.sel && state.sel.type === 'node') p.set('node', state.sel.id);
    p.set('lang', state.lang);
    if (state.themeExplicit && state.theme) p.set('theme', state.theme);
    try { history.replaceState(null, '', location.pathname + '?' + p.toString()); } catch (e) { /* sandboxed frame */ }
  }
  function post(msg) { try { window.parent.postMessage(msg, location.origin === 'null' || location.protocol === 'file:' ? '*' : location.origin); } catch (e) { /* no parent */ } }
  function postState() {
    if (!EMBEDDED) return;
    post({ type: MSG + 'state', id: 'likec4', view: state.viewId, step: state.step, lang: state.lang, theme: resolvedTheme() });
  }

  // ── data ─────────────────────────────────────────────────────────────
  function viewById(id) { return state.doc.views.filter(function (v) { return v.id === id; })[0] || null; }

  function derive(view) {
    var nodes = {}, edges = {}, edgeByStep = {}, stepByEdge = {};
    view.nodes.forEach(function (n) { nodes[n.id] = n; });
    view.edges.forEach(function (e) { edges[e.id] = e; });
    (view.steps || []).forEach(function (st) { edgeByStep[st.n] = st.edge; stepByEdge[st.edge] = st.n; });
    return { view: view, nodes: nodes, edges: edges, edgeByStep: edgeByStep, stepByEdge: stepByEdge, nSteps: (view.steps || []).length };
  }

  // ── skeleton ─────────────────────────────────────────────────────────
  function buildSkeleton() {
    var app = document.getElementById('app'); clear(app);
    el.tabs = h('nav', { class: 'tabs', role: 'tablist' });
    el.brand = h('h1', { class: 'brand' });
    el.langSeg = h('div', { class: 'seg', role: 'group' });
    el.themeSeg = h('div', { class: 'seg', role: 'group' });
    LANGS.forEach(function (l) {
      var b = h('button', { type: 'button', 'data-lang': l, text: l.toUpperCase() });
      b.addEventListener('click', function () { setLang(l); });
      el.langSeg.appendChild(b);
    });
    THEMES.forEach(function (th) {
      var b = h('button', { type: 'button', 'data-theme-btn': th });
      b.addEventListener('click', function () { setTheme(th, true); });
      el.themeSeg.appendChild(b);
    });
    var bar = h('header', { class: 'bar' }, [el.brand, el.tabs, h('div', { class: 'bar-end' }, [el.langSeg, el.themeSeg])]);

    el.vtitle = h('h2'); el.vdesc = h('p');
    var vhead = h('div', { class: 'vhead' }, [el.vtitle, el.vdesc]);

    el.btnBack = h('button', { type: 'button', class: 'tb' });
    el.btnFit = h('button', { type: 'button', class: 'tb' });
    el.btnOut = h('button', { type: 'button', class: 'tb', text: '−' });
    el.btnIn = h('button', { type: 'button', class: 'tb', text: '+' });
    el.btnActual = h('button', { type: 'button', class: 'tb' });
    el.btnPrev = h('button', { type: 'button', class: 'tb' });
    el.btnPlay = h('button', { type: 'button', class: 'tb' });
    el.btnNext = h('button', { type: 'button', class: 'tb' });
    el.btnFollow = h('button', { type: 'button', class: 'tb', 'aria-pressed': 'true' });
    el.stepInfo = h('span', { class: 'stepinfo', 'aria-live': 'polite' });
    el.hint = h('span', { class: 'hint' });
    el.stepGroup = h('div', { class: 'toolbar-steps', role: 'group', style: null });
    el.stepGroup.style.display = 'contents';
    append(el.stepGroup, [h('span', { class: 'tb-sep', 'aria-hidden': 'true' }), el.btnPrev, el.btnPlay, el.btnNext, el.btnFollow, el.stepInfo]);
    el.toolbar = h('div', { class: 'toolbar', role: 'toolbar' }, [el.btnBack, el.btnFit, el.btnOut, el.btnIn, el.btnActual, el.stepGroup, el.hint]);

    el.svg = s('svg', { class: 'diagram', role: 'group', preserveAspectRatio: 'xMidYMid meet' });
    el.defs = s('defs');
    el.vp = s('g', { class: 'vp' });
    el.gEdges = s('g', { class: 'edges' });
    el.gNodes = s('g', { class: 'nodes' });
    append(el.vp, [el.gEdges, el.gNodes]);
    append(el.svg, [el.defs, el.vp]);
    el.status = h('div', { class: 'loading', text: '' });
    el.canvas = h('div', { class: 'canvas', tabindex: '0', role: 'region' }, [el.svg, el.status]);
    el.legend = h('div', { class: 'legend' });
    var stage = h('section', { class: 'stage' }, [vhead, el.toolbar, el.canvas, el.legend]);

    el.inspector = h('aside', { class: 'inspector', 'aria-live': 'polite' });
    var layout = h('main', { class: 'layout' }, [stage, el.inspector]);
    append(app, [bar, layout]);
    buildMarkers();

    el.btnBack.addEventListener('click', goBack);
    el.btnFit.addEventListener('click', function () { fit(true, true); });
    el.btnIn.addEventListener('click', function () { zoomBy(1.25); });
    el.btnOut.addEventListener('click', function () { zoomBy(0.8); });
    el.btnActual.addEventListener('click', function () { zoomTo(1); });
    el.btnPrev.addEventListener('click', function () { gotoStep(state.step - 1); });
    el.btnNext.addEventListener('click', function () { gotoStep(state.step + 1); });
    el.btnPlay.addEventListener('click', togglePlay);
    el.btnFollow.addEventListener('click', function () {
      state.follow = !state.follow; el.btnFollow.setAttribute('aria-pressed', String(state.follow));
      if (state.follow && state.step > 0) followStep(); else if (!state.follow) fit(true);
    });
    bindCanvas();
    window.addEventListener('resize', onResize);
    if (window.ResizeObserver) new ResizeObserver(onResize).observe(el.canvas);
  }

  function buildMarkers() {
    var arrow = s('marker', { id: 'm-arrow', viewBox: '0 0 12 12', refX: '10', refY: '6', markerWidth: '12', markerHeight: '12', markerUnits: 'userSpaceOnUse', orient: 'auto' });
    arrow.appendChild(s('path', { d: 'M1,1.5 L10.5,6 L1,10.5 Z', class: 'marker-fill', style: null }));
    var open = s('marker', { id: 'm-open', viewBox: '0 0 12 12', refX: '10', refY: '6', markerWidth: '12', markerHeight: '12', markerUnits: 'userSpaceOnUse', orient: 'auto' });
    open.appendChild(s('path', { d: 'M1.5,1.5 L10,6 L1.5,10.5', fill: 'none', stroke: 'context-stroke', 'stroke-width': '1.8', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
    el.defs.appendChild(arrow); el.defs.appendChild(open);
  }

  // ── chrome (tabs, buttons, labels) ───────────────────────────────────
  function refreshChrome() {
    document.documentElement.lang = state.lang;
    document.title = t('brand');
    el.brand.textContent = t('brand');
    el.tabs.setAttribute('aria-label', t('views'));
    clear(el.tabs);
    state.doc.views.forEach(function (v) {
      var tab = h('button', { type: 'button', class: 'tab', role: 'tab', 'aria-selected': String(v.id === state.viewId), tabindex: v.id === state.viewId ? '0' : '-1', 'data-view': v.id });
      tab.appendChild(document.createTextNode(pick(v.title)));
      if (v.type === 'dynamic') tab.appendChild(h('span', { class: 'tag-dyn', text: (v.steps || []).length + ' ' + t('dynamic') }));
      tab.addEventListener('click', function () { state.stack = []; gotoView(v.id, 0); });
      tab.addEventListener('keydown', onTabKey);
      el.tabs.appendChild(tab);
    });
    el.langSeg.setAttribute('aria-label', t('language'));
    el.themeSeg.setAttribute('aria-label', t('theme'));
    Array.prototype.forEach.call(el.langSeg.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-lang') === state.lang)); });
    var rt = resolvedTheme();
    Array.prototype.forEach.call(el.themeSeg.children, function (b) {
      var th = b.getAttribute('data-theme-btn');
      b.textContent = t(th); b.setAttribute('aria-pressed', String(th === rt));
    });
    el.btnBack.textContent = '← ' + t('back');
    el.btnFit.textContent = t('fit'); el.btnFit.setAttribute('aria-label', t('fit'));
    el.btnIn.setAttribute('aria-label', t('zoomIn')); el.btnOut.setAttribute('aria-label', t('zoomOut'));
    el.btnActual.textContent = t('actual');
    el.btnPrev.textContent = '◂ ' + t('prev'); el.btnNext.textContent = t('next') + ' ▸';
    el.btnPlay.textContent = state.playing ? '❚❚ ' + t('pause') : '▶ ' + t('play');
    el.btnFollow.textContent = t('follow');
    el.hint.textContent = EMBEDDED ? t('hintEmb') : t('hint');
    el.canvas.setAttribute('aria-label', cur ? pick(cur.view.title) : t('views'));
  }
  function onTabKey(ev) {
    var tabs = Array.prototype.slice.call(el.tabs.querySelectorAll('.tab')), i = tabs.indexOf(ev.currentTarget), j = i;
    if (ev.key === 'ArrowRight') j = (i + 1) % tabs.length;
    else if (ev.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
    else if (ev.key === 'Home') j = 0;
    else if (ev.key === 'End') j = tabs.length - 1;
    else return;
    ev.preventDefault(); tabs[j].focus(); tabs[j].click();
    var again = el.tabs.querySelectorAll('.tab')[j]; if (again) again.focus();
  }

  // ── navigation ───────────────────────────────────────────────────────
  function gotoView(id, step, keepSel) {
    var v = viewById(id); if (!v) return;
    stopPlay();
    state.viewId = id; cur = derive(v);
    state.step = clamp(step || 0, 0, cur.nSteps);
    if (!keepSel) state.sel = null;
    state.autoFit = true;
    renderAll();
    fit(false);
    if (state.step > 0 && state.follow) followStep(true);
    syncUrl(); postState();
  }
  function drill(nodeId) {
    var n = cur.nodes[nodeId]; if (!n || !n.navigateTo || !viewById(n.navigateTo)) return;
    state.stack.push({ view: state.viewId, step: state.step });
    gotoView(n.navigateTo, 0);
  }
  function goBack() {
    var prev = state.stack.pop(); if (!prev) return;
    gotoView(prev.view, prev.step);
  }
  function gotoStep(n) {
    if (!cur || cur.nSteps === 0) return;
    state.step = clamp(n, 0, cur.nSteps);
    applyStepState(); renderInspector(); refreshToolbar();
    if (state.step > 0 && state.follow) followStep(); else if (state.step === 0) fit(true);
    syncUrl(); postState();
  }
  function togglePlay() { if (state.playing) stopPlay(); else startPlay(); refreshChrome(); }
  function startPlay() {
    if (!cur || cur.nSteps === 0) return;
    state.playing = true;
    if (state.step >= cur.nSteps) gotoStep(0);
    state.timer = setInterval(function () {
      if (state.step >= cur.nSteps) { stopPlay(); refreshChrome(); return; }
      gotoStep(state.step + 1);
    }, 2400);
    gotoStep(state.step + 1);
  }
  function stopPlay() { state.playing = false; if (state.timer) { clearInterval(state.timer); state.timer = null; } }

  // ── rendering ────────────────────────────────────────────────────────
  function renderAll() {
    if (!cur) return;
    refreshChrome();
    el.vtitle.textContent = pick(cur.view.title);
    el.vdesc.textContent = pick(cur.view.desc);
    renderDiagram();
    applyStepState();
    refreshToolbar();
    renderLegend();
    renderInspector();
    refreshSelection();
  }

  function refreshToolbar() {
    var dyn = cur.nSteps > 0;
    el.stepGroup.style.display = dyn ? 'contents' : 'none';
    el.btnBack.disabled = state.stack.length === 0;
    el.btnPrev.disabled = !dyn || state.step <= 0;
    el.btnNext.disabled = !dyn || state.step >= cur.nSteps;
    el.stepInfo.textContent = dyn ? (state.step === 0 ? t('overview') + ' · ' + cur.nSteps + ' ' + t('dynamic') : t('step') + ' ' + state.step + ' ' + t('of') + ' ' + cur.nSteps) : '';
    el.btnPlay.textContent = state.playing ? '❚❚ ' + t('pause') : '▶ ' + t('play');
    el.btnActual.textContent = Math.round(state.scale * 100) + '%';
  }

  function renderDiagram() {
    var v = cur.view;
    el.svg.setAttribute('aria-label', pick(v.title));
    clear(el.gEdges); clear(el.gNodes);
    el.status.style.display = 'none';
    // compounds first so children paint above them
    var order = v.nodes.slice().sort(function (a, b) { return (a.level || 0) - (b.level || 0); });
    // edges below nodes
    v.edges.forEach(function (e) { el.gEdges.appendChild(drawEdge(e)); });
    order.forEach(function (n) { el.gNodes.appendChild(drawNode(n)); });
  }

  function bodyShape(n) {
    var w = n.w, hh = n.h, r = 12, g = [];
    if (n.children && n.children.length) { g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: r })); return g; }
    switch (n.shape) {
      case 'cylinder': case 'storage': {
        var ry = Math.min(16, hh / 6);
        g.push(s('path', { class: 'body', d: 'M0,' + ry + ' A' + w / 2 + ',' + ry + ' 0 0 1 ' + w + ',' + ry + ' V' + (hh - ry) + ' A' + w / 2 + ',' + ry + ' 0 0 1 0,' + (hh - ry) + ' Z' }));
        g.push(s('path', { class: 'fold', d: 'M0,' + ry + ' A' + w / 2 + ',' + ry + ' 0 0 0 ' + w + ',' + ry }));
        break;
      }
      case 'queue': g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: Math.min(hh / 2, 34) })); break;
      case 'document': {
        var f = 22;
        g.push(s('path', { class: 'body', d: 'M' + r + ',0 H' + (w - f) + ' L' + w + ',' + f + ' V' + (hh - r) + ' Q' + w + ',' + hh + ' ' + (w - r) + ',' + hh + ' H' + r + ' Q0,' + hh + ' 0,' + (hh - r) + ' V' + r + ' Q0,0 ' + r + ',0 Z' }));
        g.push(s('path', { class: 'fold', d: 'M' + (w - f) + ',0 V' + f + ' H' + w }));
        break;
      }
      case 'person':
        g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: r }));
        g.push(s('circle', { class: 'fold', cx: w - 22, cy: 16, r: 5 }));
        g.push(s('path', { class: 'fold', d: 'M' + (w - 32) + ',32 q10,-12 20,0' }));
        break;
      case 'component':
        g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: r }));
        g.push(s('rect', { class: 'fold', x: -6, y: 18, width: 12, height: 8, rx: 2 }));
        g.push(s('rect', { class: 'fold', x: -6, y: 34, width: 12, height: 8, rx: 2 }));
        break;
      case 'browser':
        g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: r }));
        g.push(s('path', { class: 'fold', d: 'M0,22 H' + w }));
        break;
      case 'mobile': g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: Math.min(24, hh / 4) })); break;
      default: g.push(s('rect', { class: 'body', x: 0, y: 0, width: w, height: hh, rx: r }));
    }
    return g;
  }

  function tagList(n) { return (n.tags || []); }

  function drawNode(n) {
    var cls = 'node c-' + n.color + ' k-' + n.kind;
    tagList(n).forEach(function (tg) { cls += ' t-' + tg; });
    if (n.children && n.children.length) cls += ' compound';
    var title = pick(n.title);
    var kindName = pick(((state.doc.kinds[n.kind] || {}).notation) || { en: n.kind, ko: n.kind });
    var label = title + ' — ' + kindName;
    if (n.navigateTo) label += ' — ' + t('drillBadge');
    var g = s('g', { class: cls, transform: 'translate(' + num(n.x) + ' ' + num(n.y) + ')', tabindex: '0', role: 'button', 'aria-label': label, 'data-id': n.id });
    bodyShape(n).forEach(function (p) { g.appendChild(p); });

    var padX = 12, innerW = n.w - padX * 2, sans = FONT.sans, mono = FONT.mono;
    var fTitle = '650 16px ' + sans, fTech = '400 11.5px ' + mono, fDesc = '400 12.5px ' + sans, fEye = '650 10px ' + sans, fBadge = '650 9.5px ' + sans;
    var cornerRoom = (n.shape === 'person' || n.shape === 'document') ? 26 : 0;

    // badges sit on the top row, right aligned
    var badges = tagList(n).filter(function (tg) { return tg === 'roadmap' || tg === 'oracle' || tg === 'witness'; });
    var bx = n.w - padX - cornerRoom, badgeW = 0;
    badges.slice().reverse().forEach(function (tg) {
      var lab = t(tg), w = Math.ceil(textWidth(lab.toUpperCase(), fBadge)) + 12;
      bx -= w; badgeW += w + 4;
      g.appendChild(s('rect', { class: 'badge-bg', x: bx, y: 6, width: w, height: 16, rx: 8 }));
      g.appendChild(s('text', { class: 'badge-tx', x: bx + 6, y: 17, text: lab }));
      bx -= 4;
    });

    var kindLine = n.owner ? pick(n.owner) : kindName;   // parts show the module that owns them
    g.appendChild(s('text', { class: 'eyebrow', x: padX, y: 17, text: ellipsize(kindLine.toUpperCase(), fEye, innerW - cornerRoom - badgeW) }));

    var bottom = n.h - 9, y = 40;
    // shrink the title (16 → 13px) when its longest single word would otherwise be cut mid-word
    var tSize = 16;
    while (tSize > 13 && title.split(/\s+/).some(function (w) { return textWidth(w, '650 ' + tSize + 'px ' + sans) > innerW; })) tSize -= 1;
    var tl = wrap(title, '650 ' + tSize + 'px ' + sans, innerW, n.h >= 130 ? 3 : 2);
    tl.lines.forEach(function (ln, i) {
      if (i > 0 && y + 19 > bottom) return;
      if (i > 0) y += 19;
      var tn = s('text', { class: 'title', x: padX, y: y, text: ln });
      if (tSize !== 16) tn.style.fontSize = tSize + 'px';
      g.appendChild(tn);
    });
    var narrow = n.navigateTo ? 24 : 0;     // keep text clear of the drill icon
    if (n.tech && y + 17 <= bottom) {
      y += 17; g.appendChild(s('text', { class: 'tech', x: padX, y: y, text: ellipsize(n.tech, fTech, innerW - (y > n.h - 30 ? narrow : 0)) }));
    }
    var desc = pick(n.desc);
    if (desc) {
      var room = Math.floor((bottom - y - 4) / 16);
      if (room >= 1) {
        var dl = wrap(desc, fDesc, innerW - narrow, Math.min(room, 4));
        y += 4;
        dl.lines.forEach(function (ln) { y += 16; g.appendChild(s('text', { class: 'desc', x: padX, y: y, text: ln })); });
      }
    }
    if (n.navigateTo) {
      var dg = s('g', { class: 'drill', transform: 'translate(' + (n.w - 16) + ' ' + (n.h - 16) + ')', 'aria-hidden': 'true' });
      dg.appendChild(s('circle', { class: 'drill-bg', r: 9 }));
      dg.appendChild(s('path', { class: 'drill-ar', d: 'M-3.5,3.5 L3.5,-3.5 M-2.5,-3.5 H3.5 V2.5' }));
      g.appendChild(dg);
    }
    g.appendChild(s('title', { text: title }));
    g.addEventListener('click', function (ev) { ev.stopPropagation(); select({ type: 'node', id: n.id }); });
    g.addEventListener('dblclick', function (ev) { ev.stopPropagation(); drill(n.id); });
    g.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select({ type: 'node', id: n.id }); }
      else if ((ev.key === 'd' || ev.key === 'D') && n.navigateTo) { ev.preventDefault(); drill(n.id); }
    });
    return g;
  }

  function distToRect(p, n) {
    var dx = Math.max(n.x - p[0], 0, p[0] - (n.x + n.w)), dy = Math.max(n.y - p[1], 0, p[1] - (n.y + n.h));
    return Math.hypot(dx, dy);
  }
  function edgePath(pts) {
    if (pts.length >= 4 && (pts.length - 1) % 3 === 0) {
      var d = 'M' + num(pts[0][0]) + ' ' + num(pts[0][1]);
      for (var i = 1; i < pts.length; i += 3) {
        d += ' C' + num(pts[i][0]) + ' ' + num(pts[i][1]) + ', ' + num(pts[i + 1][0]) + ' ' + num(pts[i + 1][1]) + ', ' + num(pts[i + 2][0]) + ' ' + num(pts[i + 2][1]);
      }
      return d;
    }
    return 'M' + pts.map(function (p) { return num(p[0]) + ' ' + num(p[1]); }).join(' L');
  }

  function drawEdge(e) {
    var src = cur.nodes[e.source], dst = cur.nodes[e.target], pts = e.points.slice();
    if (src && dst && pts.length > 1 && distToRect(pts[0], dst) < distToRect(pts[pts.length - 1], dst)) pts.reverse();
    var stepN = cur.stepByEdge[e.id];
    var cls = 'edge ln-' + (e.line || 'dashed') + ' e-' + (e.color === 'green' || e.color === 'slate' ? e.color : 'gray');
    var label = pick(e.label);
    var g = s('g', { class: cls, 'data-id': e.id, tabindex: '0', role: 'button', 'aria-label': (stepN ? t('step') + ' ' + stepN + ': ' : '') + (label || t('edge')) });
    var d = edgePath(pts);
    g.appendChild(s('path', { class: 'hit', d: d }));
    var line = s('path', { class: 'line', d: d });
    if (e.head === 'normal' || e.head === 'vee' || e.head === 'dot' || !e.head) line.setAttribute('marker-end', 'url(#m-arrow)');
    else if (e.head === 'open') line.setAttribute('marker-end', 'url(#m-open)');
    g.appendChild(line);
    var cx, cy;
    if (e.labelBox) { cx = e.labelBox.x + e.labelBox.w / 2; cy = e.labelBox.y + e.labelBox.h / 2; }
    else { var m = pts[Math.floor(pts.length / 2)]; cx = m[0]; cy = m[1] - 10; }
    var lw = label ? Math.ceil(textWidth(label, '500 13px ' + FONT.sans)) : 0;
    if (label) g.appendChild(s('text', { class: 'elabel', x: num(stepN ? cx + 10 : cx), y: num(cy), 'text-anchor': 'middle', 'dominant-baseline': 'central', text: label }));
    if (stepN) {
      var bxp = label ? cx + 10 - lw / 2 - 12 : cx;
      var bg = s('g', { class: 'sb', transform: 'translate(' + num(bxp) + ' ' + num(cy) + ')' });
      bg.appendChild(s('circle', { class: 'sbadge', r: 10 }));
      bg.appendChild(s('text', { class: 'snum', x: 0, y: 0, text: String(stepN) }));
      g.appendChild(bg);
    }
    g.addEventListener('click', function (ev) { ev.stopPropagation(); select({ type: 'edge', id: e.id }); if (stepN) { /* keep step */ } });
    g.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select({ type: 'edge', id: e.id }); } });
    return g;
  }

  // step state: classes on edges and nodes
  function applyStepState() {
    var active = state.step > 0 ? cur.edgeByStep[state.step] : null;
    var involved = {};
    if (active) { var ae = cur.edges[active]; involved[ae.source] = true; involved[ae.target] = true; }
    Array.prototype.forEach.call(el.gEdges.children, function (g) {
      var id = g.getAttribute('data-id'), n = cur.stepByEdge[id];
      g.classList.toggle('active', !!active && id === active);
      g.classList.toggle('future', !!active && n !== undefined && n > state.step);
      g.classList.toggle('dim', !!active && n === undefined);
    });
    Array.prototype.forEach.call(el.gNodes.children, function (g) {
      var id = g.getAttribute('data-id');
      g.classList.toggle('hl', !!active && !!involved[id]);
      g.classList.toggle('dim', !!active && !involved[id]);
    });
  }

  function refreshSelection() {
    Array.prototype.forEach.call(el.gNodes.children, function (g) {
      g.classList.toggle('sel', !!state.sel && state.sel.type === 'node' && state.sel.id === g.getAttribute('data-id'));
    });
    Array.prototype.forEach.call(el.gEdges.children, function (g) {
      g.classList.toggle('sel', !!state.sel && state.sel.type === 'edge' && state.sel.id === g.getAttribute('data-id'));
    });
  }
  function select(sel) {
    state.sel = sel; refreshSelection(); renderInspector(); syncUrl();
  }

  // ── legend ───────────────────────────────────────────────────────────
  function renderLegend() {
    var v = cur.view, lg = el.legend; clear(lg);
    lg.appendChild(h('h3', { text: t('legend') }));
    var seen = {};
    v.nodes.forEach(function (n) {
      if (seen[n.kind]) return; seen[n.kind] = true;
      var k = state.doc.kinds[n.kind] || {};
      lg.appendChild(h('span', { class: 'it' }, [h('span', { class: 'sw c-' + n.color }), pick(k.notation) || n.kind]));
    });
    var tagSeen = {};
    v.nodes.forEach(function (n) {
      tagList(n).forEach(function (tg) {
        if (tagSeen[tg] || (tg !== 'roadmap' && tg !== 'oracle' && tg !== 'witness')) return; tagSeen[tg] = true;
        lg.appendChild(h('span', { class: 'it' }, [h('span', { class: 'sw dash c-gray' }), t(tg) + ': ' + t(tg + 'Note')]));
      });
    });
    var ek = {};
    v.edges.forEach(function (e) {
      var key = (e.kind || 'flow'); if (ek[key]) return; ek[key] = true;
      var name = e.kind && state.doc.relKinds[e.kind] ? pick(state.doc.relKinds[e.kind]) : t('flow');
      lg.appendChild(h('span', { class: 'it' }, [h('span', { class: 'ln ' + (e.line || 'dashed') + ' e-' + (e.color === 'green' || e.color === 'slate' ? e.color : 'gray') }), name]));
    });
  }

  // ── inspector ────────────────────────────────────────────────────────
  function addList(parent, title, items, cls) {
    if (!items || !items.length) return;
    parent.appendChild(h('h4', { text: title }));
    var ul = h('ul', { class: cls });
    items.forEach(function (i) { ul.appendChild(typeof i === 'string' ? h('li', { text: i }) : h('li', null, [i])); });
    parent.appendChild(ul);
  }
  function renderInspector() {
    var box = el.inspector; clear(box);
    box.appendChild(h('h3', { text: t('details') }));
    if (state.step > 0 && cur.nSteps) {
      var st = cur.view.steps[state.step - 1];
      var card = h('div', { class: 'stepcard' }, [
        h('p', { class: 'sn', text: t('step') + ' ' + state.step + ' ' + t('of') + ' ' + cur.nSteps }),
        h('p', { class: 'st', text: pick(st.title) })
      ]);
      if (pick(st.desc)) card.appendChild(h('p', { class: 'sd', text: pick(st.desc) }));
      if (st.code && st.code.length) { var cu = h('ul', { class: 'codes' }); st.code.forEach(function (c) { cu.appendChild(h('li', { text: c })); }); card.appendChild(cu); }
      box.appendChild(card);
    }
    if (!state.sel) {
      if (!(state.step > 0)) box.appendChild(h('p', { class: 'empty', text: t('none') }));
    } else if (state.sel.type === 'node') renderNodeDetail(box, cur.nodes[state.sel.id]);
    else renderEdgeDetail(box, cur.edges[state.sel.id]);
    if (cur.nSteps) {
      box.appendChild(h('h4', { text: t('steps') }));
      var ol = h('ol', { class: 'steplist' });
      cur.view.steps.forEach(function (st) {
        var b = h('button', { type: 'button', 'aria-current': st.n === state.step ? 'step' : null }, [h('span', { class: 'n', text: String(st.n) }), h('span', { text: pick(st.title) })]);
        b.addEventListener('click', function () { gotoStep(st.n); });
        ol.appendChild(h('li', null, [b]));
      });
      box.appendChild(ol);
    }
  }
  function renderNodeDetail(box, n) {
    if (!n) return;
    var k = state.doc.kinds[n.kind] || {};
    box.appendChild(h('p', { class: 'pill', text: pick(k.notation) || n.kind }));
    tagList(n).forEach(function (tg) { box.appendChild(h('span', { class: 'pill warn', text: t(tg) })); });
    box.appendChild(h('p', { class: 'ititle', text: pick(n.title) }));
    if (n.tech) box.appendChild(h('p', { class: 'itech', text: n.tech }));
    if (pick(n.desc)) box.appendChild(h('p', { class: 'idesc', text: pick(n.desc) }));
    tagList(n).forEach(function (tg) { if (tg === 'roadmap' || tg === 'oracle' || tg === 'witness') box.appendChild(h('p', { class: 'note', text: t(tg + 'Note') })); });
    if (n.repo) { box.appendChild(h('h4', { text: t('repo') })); box.appendChild(h('p', { class: 'itech', text: n.repo })); }
    addList(box, t('code'), n.code, 'codes');
    var conns = [];
    cur.view.edges.forEach(function (e) {
      var other, dir;
      if (e.source === n.id) { other = cur.nodes[e.target]; dir = t('outgoing'); }
      else if (e.target === n.id) { other = cur.nodes[e.source]; dir = t('incoming'); }
      else return;
      if (!other) return;
      var stepN = cur.stepByEdge[e.id];
      var b = h('button', { type: 'button' }, [
        h('span', { class: 'dir', text: dir + (stepN ? ' · ' + t('step') + ' ' + stepN : '') }), h('br'),
        h('span', { text: pick(other.title) }), h('br'), h('span', { class: 'lbl', text: pick(e.label) })
      ]);
      b.addEventListener('click', function () { if (stepN) gotoStep(stepN); select({ type: 'node', id: other.id }); });
      conns.push(b);
    });
    addList(box, t('conns'), conns, 'conns');
    if (n.navigateTo && viewById(n.navigateTo)) {
      var tv = viewById(n.navigateTo);
      var btn = h('button', { type: 'button', class: 'primary', text: t('drill') + ' → ' + pick(tv.title) });
      btn.addEventListener('click', function () { drill(n.id); });
      box.appendChild(btn);
    }
  }
  function renderEdgeDetail(box, e) {
    if (!e) return;
    var a = cur.nodes[e.source], b = cur.nodes[e.target], stepN = cur.stepByEdge[e.id];
    box.appendChild(h('p', { class: 'pill', text: t('edge') + (stepN ? ' · ' + t('step') + ' ' + stepN : '') }));
    box.appendChild(h('p', { class: 'ititle', text: pick(e.label) || t('edge') }));
    box.appendChild(h('p', { class: 'itech', text: t('from') + ': ' + (a ? pick(a.title) : e.source) }));
    box.appendChild(h('p', { class: 'itech', text: t('to') + ': ' + (b ? pick(b.title) : e.target) }));
    if (pick(e.desc)) box.appendChild(h('p', { class: 'idesc', text: pick(e.desc) }));
    addList(box, t('code'), e.code, 'codes');
  }

  // ── pan / zoom ───────────────────────────────────────────────────────
  function applyTransform() {
    el.vp.setAttribute('transform', 'translate(' + num(state.tx) + ' ' + num(state.ty) + ') scale(' + num(state.scale * 1000) / 1000 + ')');
    el.btnActual.textContent = Math.round(state.scale * 100) + '%';
  }
  function canvasSize() { var r = el.canvas.getBoundingClientRect(); return { w: Math.max(r.width, 1), h: Math.max(r.height, 1) }; }
  function fitFor(b, pad) {
    var c = canvasSize();
    var sc = clamp(Math.min((c.w - pad * 2) / b.width, (c.h - pad * 2) / b.height), 0.05, 1.25);
    return { scale: sc, tx: (c.w - b.width * sc) / 2 - b.x * sc, ty: (c.h - b.height * sc) / 2 - b.y * sc };
  }
  var anim = null;
  function setView(tr, animate) {
    if (anim) { cancelAnimationFrame(anim); anim = null; }
    if (!animate || REDUCED) { state.scale = tr.scale; state.tx = tr.tx; state.ty = tr.ty; applyTransform(); return; }
    var from = { scale: state.scale, tx: state.tx, ty: state.ty }, t0 = performance.now(), dur = 320;
    (function stepAnim(now) {
      var k = clamp((now - t0) / dur, 0, 1), e = 1 - Math.pow(1 - k, 3);
      state.scale = from.scale + (tr.scale - from.scale) * e;
      state.tx = from.tx + (tr.tx - from.tx) * e; state.ty = from.ty + (tr.ty - from.ty) * e;
      applyTransform();
      if (k < 1) anim = requestAnimationFrame(stepAnim); else anim = null;
    })(t0);
  }
  // On a narrow screen the whole diagram would be unreadably small, so start at a legible scale anchored at the
  // top-left and let the Fit button (exact = true) show the whole diagram.
  var MIN_READABLE = 0.5;
  function startView() {
    var b = cur.view.bounds, tr = fitFor(b, 24);
    if (canvasSize().w < 640 && tr.scale < MIN_READABLE) tr = { scale: MIN_READABLE, tx: 16 - b.x * MIN_READABLE, ty: 16 - b.y * MIN_READABLE };
    return tr;
  }
  function fit(animate, exact) { state.autoFit = true; setView(exact ? fitFor(cur.view.bounds, 24) : startView(), animate); }
  function zoomAt(cx, cy, factor) {
    var ns = clamp(state.scale * factor, 0.05, 3), k = ns / state.scale;
    state.autoFit = false;
    setView({ scale: ns, tx: cx - (cx - state.tx) * k, ty: cy - (cy - state.ty) * k }, false);
  }
  function zoomBy(f) { var c = canvasSize(); zoomAt(c.w / 2, c.h / 2, f); }
  function zoomTo(scale) { var c = canvasSize(); zoomAt(c.w / 2, c.h / 2, scale / state.scale); }
  function followStep(immediate) {
    var id = cur.edgeByStep[state.step]; if (!id) return;
    var e = cur.edges[id], a = cur.nodes[e.source], b = cur.nodes[e.target]; if (!a || !b) return;
    var x0 = Math.min(a.x, b.x), y0 = Math.min(a.y, b.y), x1 = Math.max(a.x + a.w, b.x + b.w), y1 = Math.max(a.y + a.h, b.y + b.h);
    var tr = fitFor({ x: x0, y: y0, width: x1 - x0, height: y1 - y0 }, 56);
    tr.scale = Math.min(tr.scale, 0.9);
    var c = canvasSize(), cxw = (x0 + x1) / 2, cyw = (y0 + y1) / 2;
    tr.tx = c.w / 2 - cxw * tr.scale; tr.ty = c.h / 2 - cyw * tr.scale;
    state.autoFit = false; setView(tr, !immediate);
  }
  function onResize() { if (cur && state.autoFit) setView(startView(), false); }

  function bindCanvas() {
    var pointers = {}, startDist = 0, startScale = 1, panStart = null, moved = false;
    el.canvas.addEventListener('pointerdown', function (ev) {
      if (ev.target.closest && ev.target.closest('.node, .edge')) return;
      pointers[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
      try { el.canvas.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic */ }
      var ids = Object.keys(pointers);
      if (ids.length === 1) { panStart = { x: ev.clientX, y: ev.clientY, tx: state.tx, ty: state.ty }; moved = false; el.canvas.classList.add('panning'); }
      else if (ids.length === 2) {
        var a = pointers[ids[0]], b = pointers[ids[1]]; startDist = Math.hypot(a.x - b.x, a.y - b.y); startScale = state.scale; panStart = null;
      }
    });
    el.canvas.addEventListener('pointermove', function (ev) {
      if (!pointers[ev.pointerId]) return;
      pointers[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
      var ids = Object.keys(pointers);
      if (ids.length === 2 && startDist) {
        var a = pointers[ids[0]], b = pointers[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y);
        var r = el.canvas.getBoundingClientRect();
        zoomAt((a.x + b.x) / 2 - r.left, (a.y + b.y) / 2 - r.top, (startScale * d / startDist) / state.scale);
      } else if (panStart) {
        var dx = ev.clientX - panStart.x, dy = ev.clientY - panStart.y;
        if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
        state.autoFit = false; state.tx = panStart.tx + dx; state.ty = panStart.ty + dy; applyTransform();
      }
    });
    function end(ev) {
      if (!pointers[ev.pointerId]) return;
      delete pointers[ev.pointerId]; startDist = 0; el.canvas.classList.remove('panning');
      if (panStart && !moved && ev.type === 'pointerup') select(null);
      panStart = null;
      var ids = Object.keys(pointers);
      if (ids.length === 1) { var p = pointers[ids[0]]; panStart = { x: p.x, y: p.y, tx: state.tx, ty: state.ty }; moved = true; }
    }
    el.canvas.addEventListener('pointerup', end);
    el.canvas.addEventListener('pointercancel', end);
    el.canvas.addEventListener('wheel', function (ev) {
      if (EMBEDDED && !(ev.ctrlKey || ev.metaKey)) return;
      ev.preventDefault();
      var r = el.canvas.getBoundingClientRect();
      zoomAt(ev.clientX - r.left, ev.clientY - r.top, Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0015)));
    }, { passive: false });
    el.canvas.addEventListener('keydown', function (ev) {
      if (ev.target !== el.canvas) return;
      var step = 48, used = true;
      if (ev.key === '+' || ev.key === '=') zoomBy(1.25);
      else if (ev.key === '-' || ev.key === '_') zoomBy(0.8);
      else if (ev.key === '0') fit(true, true);
      else if (ev.key === 'ArrowLeft') { state.tx += step; state.autoFit = false; applyTransform(); }
      else if (ev.key === 'ArrowRight') { state.tx -= step; state.autoFit = false; applyTransform(); }
      else if (ev.key === 'ArrowUp') { state.ty += step; state.autoFit = false; applyTransform(); }
      else if (ev.key === 'ArrowDown') { state.ty -= step; state.autoFit = false; applyTransform(); }
      else if (ev.key === 'Escape') select(null);
      else used = false;
      if (used) ev.preventDefault();
    });
  }

  // ── host messages ────────────────────────────────────────────────────
  window.addEventListener('message', function (ev) {
    if (ev.source !== window.parent) return;
    var d = ev.data;
    if (!d || typeof d !== 'object' || typeof d.type !== 'string' || d.type.indexOf(MSG) !== 0) return;
    if (d.type === MSG + 'theme' && THEMES.indexOf(d.theme) >= 0) setTheme(d.theme, true);
    else if (d.type === MSG + 'lang' && LANGS.indexOf(d.lang) >= 0) setLang(d.lang);
    else if (d.type === MSG + 'view' && typeof d.view === 'string' && viewById(d.view)) { state.stack = []; gotoView(d.view, parseInt(d.step, 10) || 0); }
  });
  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onScheme = function () { if (!state.theme && state.doc) refreshChrome(); };
    if (mq.addEventListener) mq.addEventListener('change', onScheme);
  }

  // ── boot ─────────────────────────────────────────────────────────────
  function boot() {
    var cs = getComputedStyle(document.documentElement);
    FONT.sans = (cs.getPropertyValue('--font-sans') || 'sans-serif').trim();
    FONT.mono = (cs.getPropertyValue('--font-mono') || 'monospace').trim();
    var p = readParams();
    state.lang = p.lang; document.documentElement.lang = p.lang;
    if (p.theme) { state.theme = p.theme; state.themeExplicit = true; document.documentElement.setAttribute('data-theme', p.theme); }
    var app = document.getElementById('app');
    app.appendChild(h('p', { class: 'loading', text: t('loading') }));
    var req = fetch(DATA_URL, { credentials: 'same-origin' });
    req.then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (data) {
        state.doc = data;
        buildSkeleton();
        var first = (p.view && viewById(p.view)) ? p.view : data.views[0].id;
        state.viewId = first; cur = derive(viewById(first));
        state.step = clamp(p.step, 0, cur.nSteps);
        if (p.node && cur.nodes[p.node]) state.sel = { type: 'node', id: p.node };
        renderAll();
        fit(false);
        if (state.step > 0 && state.follow) followStep(true);
        syncUrl();
        post({ type: MSG + 'ready', id: 'likec4', views: data.views.map(function (v) { return v.id; }) });
        postState();
      })
      .catch(function () {
        var app2 = document.getElementById('app'); clear(app2);
        app2.appendChild(h('p', { class: 'error', text: t('loadError') }));
      });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
