/* HAT Guide portal behaviour: theme, navigation, search, code tabs, embedded
   drawings and widgets, and the canonical-data explorers. No dependencies. */
(function () {
  "use strict";

  var doc = document.documentElement;
  var lang = doc.getAttribute("lang") === "en" ? "en" : "ko";
  var root = doc.getAttribute("data-root") || "./";
  var THEME_KEY = "hat-guide-theme";
  var T = {
    ko: {
      searchEmpty: "일치하는 문서가 없습니다.", searchOffline: "검색 색인을 불러오지 못했습니다. 웹 서버로 열어 주세요.",
      searchHint: "검색어를 입력하세요. ↑↓로 이동, Enter로 열기.", copied: "복사됨", copy: "복사",
      rows: "행", all: "전체", filter: "검색어로 거르기", view: "보기", hw: "하드웨어", status: "상태",
      valid: "유효", excluded: "배제", combined: "통합", prefill_only: "프리필", decode_only: "디코드",
      noData: "정준 데이터 번들을 찾지 못했습니다.", frontier: "프런티어", yes: "예", no: "아니오",
      xAxis: "사용자당 토큰/s (로그)", yAxis: "토큰/s/W (로그)"
    },
    en: {
      searchEmpty: "No matching documents.", searchOffline: "The search index could not be loaded. Open the guide through a web server.",
      searchHint: "Type to search. Use ↑↓ to move and Enter to open.", copied: "Copied", copy: "Copy",
      rows: "rows", all: "All", filter: "Filter rows", view: "View", hw: "Hardware", status: "Status",
      valid: "Valid", excluded: "Excluded", combined: "Combined", prefill_only: "Prefill", decode_only: "Decode",
      noData: "The canonical data bundle is not available.", frontier: "Frontier", yes: "yes", no: "no",
      xAxis: "Tokens/s per user (log)", yAxis: "Tokens/s/W (log)"
    }
  }[lang];

  function $(sel, scope) { return (scope || document).querySelector(sel); }
  function $$(sel, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(sel)); }
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (k === "text") { node.textContent = attrs[k]; }
        else if (k === "html") { node.innerHTML = attrs[k]; }
        else { node.setAttribute(k, attrs[k]); }
      });
    }
    (children || []).forEach(function (c) { if (c) { node.appendChild(typeof c === "string" ? document.createTextNode(c) : c); } });
    return node;
  }

  /* ------------------------------------------------------------------ theme */
  function currentTheme() {
    var explicit = doc.getAttribute("data-theme");
    if (explicit === "light" || explicit === "dark") { return explicit; }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function syncEmbeds() {
    var theme = currentTheme();
    $$("object[data-theme-sync]").forEach(function (obj) {
      try {
        var d = obj.contentDocument;
        if (d && d.documentElement) { d.documentElement.setAttribute("data-theme", theme); }
      } catch (e) { /* cross-origin drawings keep their own scheme */ }
    });
    /* Embeds listen on the hat-guide: channel (theme and lang are separate messages);
       the combined hat:theme message stays for embeds that read both from one message. */
    var messages = [
      { type: "hat-guide:theme", theme: theme },
      { type: "hat-guide:lang", lang: lang },
      { type: "hat:theme", theme: theme, lang: lang }
    ];
    $$("iframe[data-widget]").forEach(function (frame) {
      var target = frame.contentWindow;
      if (!target) { return; }
      messages.forEach(function (message) {
        try { target.postMessage(message, "*"); } catch (e) { /* not ready */ }
      });
    });
    var toggle = $(".theme-toggle");
    if (toggle) { toggle.setAttribute("aria-pressed", String(theme === "dark")); }
  }
  function setTheme(theme) {
    doc.setAttribute("data-theme", theme);
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* private mode */ }
    syncEmbeds();
  }

  /* ------------------------------------------------------------------ navigation */
  function initNavigation() {
    var toggle = $(".theme-toggle");
    if (toggle) { toggle.addEventListener("click", function () { setTheme(currentTheme() === "dark" ? "light" : "dark"); }); }
    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      if (mq.addEventListener) { mq.addEventListener("change", syncEmbeds); }
    }
    var menu = $(".menu-toggle");
    var scrim = $(".scrim");
    function setNav(open) {
      document.body.classList.toggle("nav-open", open);
      if (menu) { menu.setAttribute("aria-expanded", String(open)); }
      if (scrim) { scrim.hidden = !open; }
    }
    if (menu) { menu.addEventListener("click", function () { setNav(!document.body.classList.contains("nav-open")); }); }
    if (scrim) { scrim.addEventListener("click", function () { setNav(false); }); }
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") { setNav(false); } });
    var switcher = $("[data-docs-lang-switch]");
    if (switcher) {
      switcher.addEventListener("click", function () {
        if (location.hash && switcher.getAttribute("href").indexOf("#") < 0) {
          switcher.setAttribute("href", switcher.getAttribute("href") + location.hash);
        }
      });
    }
    /* Centre the current entry inside the sidebar only. scrollIntoView would also scroll the page
       itself (the sidebar is sticky), so a freshly opened document would not start at the top. */
    var current = $(".sidebar a[aria-current='page']");
    var side = $(".sidebar");
    if (current && side) {
      var sideBox = side.getBoundingClientRect(), linkBox = current.getBoundingClientRect();
      side.scrollTop = Math.max(0, side.scrollTop + (linkBox.top - sideBox.top) - (side.clientHeight - linkBox.height) / 2);
    }
  }

  function initToc() {
    var links = $$("[data-docs-toc] a[href^='#']");
    if (!links.length || !("IntersectionObserver" in window)) { return; }
    var byId = {};
    links.forEach(function (a) { byId[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
    var visible = {};
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { visible[entry.target.id] = entry.isIntersecting ? entry.boundingClientRect.top : null; });
      var best = null, bestTop = Infinity;
      Object.keys(visible).forEach(function (id) {
        if (visible[id] !== null && visible[id] < bestTop) { bestTop = visible[id]; best = id; }
      });
      if (best) {
        links.forEach(function (a) { a.classList.remove("is-active"); });
        byId[best].classList.add("is-active");
      }
    }, { rootMargin: "-64px 0px -60% 0px" });
    Object.keys(byId).forEach(function (id) {
      var target = document.getElementById(id);
      if (target) { observer.observe(target); }
    });
  }

  /* ------------------------------------------------------------------ code panels */
  function initCode() {
    $$(".code-panel").forEach(function (panel) {
      var tabs = $$("[role='tab']", panel);
      function select(tab) {
        tabs.forEach(function (t) {
          var on = t === tab;
          t.setAttribute("aria-selected", String(on));
          t.tabIndex = on ? 0 : -1;
          var p = document.getElementById(t.getAttribute("aria-controls"));
          if (p) { p.hidden = !on; }
        });
      }
      tabs.forEach(function (tab, i) {
        tab.addEventListener("click", function () { select(tab); });
        tab.addEventListener("keydown", function (e) {
          var step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
          if (step) { var next = tabs[(i + step + tabs.length) % tabs.length]; select(next); next.focus(); e.preventDefault(); }
        });
      });
      var copy = $(".copy", panel);
      if (copy) {
        copy.addEventListener("click", function () {
          var shown = $$("pre[role='tabpanel']", panel).filter(function (p) { return !p.hidden; })[0];
          if (!shown || !navigator.clipboard) { return; }
          navigator.clipboard.writeText(shown.textContent).then(function () {
            copy.textContent = T.copied;
            setTimeout(function () { copy.textContent = T.copy; }, 1400);
          });
        });
      }
    });
  }

  /* ------------------------------------------------------------------ drawings and widgets */
  function initEmbeds() {
    var theme = currentTheme();
    $$("iframe[data-widget]").forEach(function (frame) {
      var base = frame.getAttribute("data-widget-src");
      var wanted = base + "?lang=" + lang + "&theme=" + theme;
      if (frame.getAttribute("src") !== wanted) { frame.setAttribute("src", wanted); }
      frame.addEventListener("load", syncEmbeds);
    });
    $$("object[data-theme-sync]").forEach(function (obj) { obj.addEventListener("load", syncEmbeds); });
    window.addEventListener("message", function (event) {
      var data = event.data;
      if (!data || typeof data !== "object" || typeof data.type !== "string") { return; }
      var frame = $$("iframe[data-widget]").filter(function (f) { return f.contentWindow === event.source; })[0];
      if (!frame) { return; }
      if (data.type === "hat-guide:ready") {
        /* A lazily loaded embed is ready only after its first paint: send theme and language again. */
        syncEmbeds();
        return;
      }
      /* Widgets measure their own document (no viewport-height layout, so no feedback loop). The ceiling
         only guards against a runaway embed: the tallest widget state at a 320px phone is about 4,800px. */
      if ((data.type === "hat-guide:height" || data.type === "hat:height") &&
          typeof data.height === "number" && isFinite(data.height)) {
        frame.style.height = Math.max(240, Math.min(6400, Math.ceil(data.height))) + "px";
      }
    });
    syncEmbeds();
  }

  /* ------------------------------------------------------------------ search */
  function initSearch() {
    var dialog = $("#search-dialog");
    var input = $("#search-input");
    var list = $("#search-results");
    var buttons = $$("[data-docs-search]");
    if (!dialog || !input || !list) { return; }
    var index = null, loading = null, selected = -1;

    function load() {
      if (index || loading) { return loading; }
      loading = fetch(root + "assets/v5/search-index.json").then(function (r) {
        if (!r.ok) { throw new Error("index"); }
        return r.json();
      }).then(function (data) {
        index = data.entries.filter(function (e) { return e.edition === lang; }).map(function (e) {
          e._title = (e.title || "").toLowerCase();
          e._text = (e.text || "").toLowerCase();
          e._page = (e.page_title || "").toLowerCase();
          return e;
        });
        render();
      }).catch(function () {
        list.innerHTML = "";
        list.appendChild(el("li", { "class": "search-empty", text: T.searchOffline }));
      });
      return loading;
    }
    function open() {
      if (typeof dialog.showModal === "function") { dialog.showModal(); } else { dialog.setAttribute("open", ""); }
      input.focus();
      input.select();
      load();
      render();
    }
    function highlight(text, terms) {
      var safe = text.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
      terms.forEach(function (term) {
        if (term.length < 2) { return; }
        var escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        safe = safe.replace(new RegExp("(" + escaped + ")", "ig"), "<mark>$1</mark>");
      });
      return safe;
    }
    function render() {
      list.innerHTML = "";
      selected = -1;
      var q = input.value.trim().toLowerCase();
      if (!index) { return; }
      if (!q) { list.appendChild(el("li", { "class": "search-empty", text: T.searchHint })); return; }
      var terms = q.split(/\s+/).filter(Boolean);
      var scored = [];
      index.forEach(function (e) {
        var score = 0;
        for (var i = 0; i < terms.length; i++) {
          var t = terms[i], s = 0;
          if (e._title.indexOf(t) >= 0) { s += e._title === t ? 12 : 6; }
          if (e._page.indexOf(t) >= 0) { s += 2; }
          if (e._text.indexOf(t) >= 0) { s += 1; }
          if (!s) { return; }
          score += s;
        }
        if (!e.anchor) { score += 1; }
        scored.push([score, e]);
      });
      scored.sort(function (a, b) { return b[0] - a[0]; });
      if (!scored.length) { list.appendChild(el("li", { "class": "search-empty", text: T.searchEmpty })); return; }
      scored.slice(0, 40).forEach(function (pair) {
        var e = pair[1];
        var a = el("a", { href: root + e.path + (e.anchor ? "#" + e.anchor : ""), role: "option" });
        a.appendChild(el("div", { "class": "r-title", html: highlight(e.title, terms) }));
        if (e.anchor) { a.appendChild(el("div", { "class": "r-page", text: e.page_title })); }
        a.appendChild(el("div", { "class": "r-text", html: highlight(e.text, terms) }));
        a.addEventListener("click", function () { dialog.close && dialog.close(); });
        list.appendChild(el("li", null, [a]));
      });
    }
    function move(step) {
      var items = $$("a", list);
      if (!items.length) { return; }
      selected = (selected + step + items.length) % items.length;
      items.forEach(function (a, i) { a.setAttribute("aria-selected", String(i === selected)); });
      items[selected].scrollIntoView({ block: "nearest" });
    }
    buttons.forEach(function (b) { b.addEventListener("click", open); });
    input.addEventListener("input", render);
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { move(1); e.preventDefault(); }
      else if (e.key === "ArrowUp") { move(-1); e.preventDefault(); }
      else if (e.key === "Enter") {
        var items = $$("a", list);
        var target = items[selected >= 0 ? selected : 0];
        if (target) { e.preventDefault(); location.href = target.href; if (dialog.close) { dialog.close(); } }
      }
    });
    document.addEventListener("keydown", function (e) {
      var typing = /input|textarea|select/i.test((e.target && e.target.tagName) || "");
      if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) { e.preventDefault(); open(); }
      else if (e.key === "/" && !typing) { e.preventDefault(); open(); }
    });
  }

  /* ------------------------------------------------------------------ explorers */
  var NF = new Intl.NumberFormat(lang === "ko" ? "ko-KR" : "en-US", { maximumFractionDigits: 2 });
  function num(v, digits) {
    if (v === null || v === undefined || v === "") { return "–"; }
    if (typeof v !== "number") { return String(v); }
    if (digits !== undefined) { return v.toFixed(digits); }
    return NF.format(v);
  }
  function chip(text, kind) { return el("span", { "class": "chip" + (kind ? " " + kind : ""), text: text }); }
  function L(pair) { return typeof pair === "string" ? pair : pair[lang]; }

  function table(mount, columns, rows, options) {
    options = options || {};
    var state = { query: "", sort: null, dir: 1, filters: {} };
    var controls = el("div", { "class": "explorer-controls" });
    var search = el("input", { type: "search", placeholder: T.filter, "aria-label": T.filter });
    controls.appendChild(search);
    (options.filters || []).forEach(function (f) {
      var select = el("select", { "aria-label": L(f.label) });
      select.appendChild(el("option", { value: "", text: L(f.label) + ": " + T.all }));
      f.values.forEach(function (v) { select.appendChild(el("option", { value: v.value, text: v.label })); });
      select.addEventListener("change", function () { state.filters[f.key] = select.value; draw(); });
      controls.appendChild(select);
    });
    var count = el("span", { "class": "explorer-count" });
    controls.appendChild(count);
    var wrap = el("div", { "class": "table-wrap", tabindex: "0", role: "region", "aria-label": options.label || "table" });
    var tbl = el("table");
    var thead = el("thead"), tbody = el("tbody");
    var tr = el("tr");
    columns.forEach(function (c, i) {
      var th = el("th", { scope: "col", "class": c.num ? "num" : "", text: L(c.label), tabindex: "0" });
      function sortBy() {
        state.dir = state.sort === i ? -state.dir : 1;
        state.sort = i;
        $$("th", tr).forEach(function (h) { h.removeAttribute("aria-sort"); });
        th.setAttribute("aria-sort", state.dir > 0 ? "ascending" : "descending");
        draw();
      }
      th.addEventListener("click", sortBy);
      th.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sortBy(); } });
      tr.appendChild(th);
    });
    thead.appendChild(tr);
    tbl.appendChild(thead);
    tbl.appendChild(tbody);
    wrap.appendChild(tbl);
    search.addEventListener("input", function () { state.query = search.value.trim().toLowerCase(); draw(); });
    function cellValue(c, r) { return c.value ? c.value(r) : r[c.key]; }
    function draw() {
      var shown = rows.filter(function (r) {
        for (var k in state.filters) {
          if (state.filters[k] && String(options.filterValue ? options.filterValue(k, r) : r[k]) !== state.filters[k]) { return false; }
        }
        if (!state.query) { return true; }
        return columns.some(function (c) { return String(cellValue(c, r)).toLowerCase().indexOf(state.query) >= 0; });
      });
      if (state.sort !== null) {
        var c = columns[state.sort];
        shown.sort(function (a, b) {
          var x = cellValue(c, a), y = cellValue(c, b);
          if (typeof x === "number" && typeof y === "number") { return (x - y) * state.dir; }
          return String(x).localeCompare(String(y)) * state.dir;
        });
      }
      tbody.innerHTML = "";
      shown.forEach(function (r) {
        var row = el("tr");
        columns.forEach(function (c) {
          var td = el("td", { "class": c.num ? "num" : "" });
          var out = c.render ? c.render(r) : (c.num ? num(cellValue(c, r), c.digits) : String(cellValue(c, r) === undefined ? "–" : cellValue(c, r)));
          if (out && out.nodeType) { td.appendChild(out); } else { td.textContent = out; }
          row.appendChild(td);
        });
        tbody.appendChild(row);
      });
      count.textContent = shown.length + " / " + rows.length + " " + T.rows;
      if (options.onDraw) { options.onDraw(shown); }
    }
    mount.innerHTML = "";
    mount.appendChild(controls);
    if (options.before) { mount.appendChild(options.before); }
    mount.appendChild(wrap);
    draw();
    return { redraw: draw };
  }

  function unique(rows, key) {
    var seen = {};
    rows.forEach(function (r) { seen[r[key]] = true; });
    return Object.keys(seen).sort().map(function (v) { return { value: v, label: v }; });
  }

  var VIEWS = {
    "a100": function (mount, data) {
      var d = data.a100_pass1;
      var rows = d.host6_cohorts.map(function (c) {
        return { cohort: L(c.label), cases: c.cases, host6: c.host6_wmape_pct, extra: c.scheduler_wmape_pct || c.nonlaunch_wmape_pct };
      });
      d.regime_cohorts.forEach(function (r) {
        rows.push({ cohort: [r.partition, r.execution_mode, r.kv_key, "c" + r.concurrency].join(" · "), cases: null,
          host6: null, extra: r.makespan_mape_pct });
      });
      table(mount, [
        { key: "cohort", label: { ko: "코호트·조건", en: "Cohort or regime" } },
        { key: "cases", label: { ko: "건수", en: "Cases" }, num: true },
        { key: "host6", label: { ko: "Host6 WMAPE %", en: "Host6 WMAPE %" }, num: true, digits: 2 },
        { key: "extra", label: { ko: "부가 지표 %", en: "Secondary %" }, num: true, digits: 2 }
      ], rows, { label: "A100" });
    },
    "ncu": function (mount, data) {
      var rows = data.kernel_anchors.ncu.anchors.map(function (a) {
        var top = Object.keys(a.subunit_weights).sort(function (x, y) { return a.subunit_weights[y] - a.subunit_weights[x]; })
          .slice(0, 3).map(function (k) { return k + " " + (100 * a.subunit_weights[k]).toFixed(1) + "%"; }).join(", ");
        return { kernel: a.kernel, phase: a.phase, samples: a.sample_count, top: top };
      });
      table(mount, [
        { key: "kernel", label: { ko: "커널", en: "Kernel" } },
        { key: "phase", label: { ko: "단계", en: "Phase" } },
        { key: "samples", label: { ko: "표본", en: "Samples" }, num: true },
        { key: "top", label: { ko: "상위 PMU 컴포넌트", en: "Top PMU components" } }
      ], rows, { filters: [{ key: "phase", label: { ko: "단계", en: "Phase" }, values: unique(rows, "phase") }], label: "NCU" });
    },
    "zigzag": function (mount, data) {
      var rows = data.kernel_anchors.zigzag.tests.map(function (t) { return { test: t.test, group: t.group, kase: t.case || "–" }; });
      table(mount, [
        { key: "test", label: { ko: "시험", en: "Test" } },
        { key: "group", label: { ko: "묶음", en: "Group" } },
        { key: "kase", label: { ko: "사례", en: "Case" } }
      ], rows, { label: "ZigZag" });
    },
    "trend-curves": function (mount, data) {
      var rows = data.kernel_anchors.trend_curves.curves.map(function (c) {
        return { id: c.id, family: c.family, sweep: c.sweep || "–", checks: (c.trend_checks || []).join(", "),
          points: (c.measured || []).length };
      });
      table(mount, [
        { key: "id", label: { ko: "곡선", en: "Curve" } },
        { key: "family", label: { ko: "계열", en: "Family" } },
        { key: "sweep", label: { ko: "변화 변수", en: "Sweep" } },
        { key: "checks", label: { ko: "트렌드 판정", en: "Trend checks" } },
        { key: "points", label: { ko: "실측 점", en: "Points" }, num: true }
      ], rows, { filters: [{ key: "family", label: { ko: "계열", en: "Family" }, values: unique(rows, "family") }], label: "Trend" });
    },
    "stage-b": function (mount, data) {
      var rows = data.stage_b.cases.map(function (c) {
        return { assembly: c.assembly, lineage: c.lineage, model: c.model_id.split("/").pop(), mode: c.mode, kv: c.kv,
          seqs: c.max_num_seqs, makespan: c.errors.makespan_err_pct, ttft: c.errors.ttft_err_pct, tpot: c.errors.tpot_err_pct,
          dev12: c.errors.dev12_wmape_pct, host6: c.errors.host_6stage_wmape_pct, hbm: c.errors.live_hbm_err_pct,
          cancel: c.host6.sign_cancellation_detected };
      });
      table(mount, [
        { key: "assembly", label: { ko: "GPU 조립", en: "Assembly" } },
        { key: "lineage", label: { ko: "계보", en: "Lineage" } },
        { key: "model", label: { ko: "모델", en: "Model" } },
        { key: "mode", label: { ko: "모드", en: "Mode" } },
        { key: "kv", label: "KV" },
        { key: "seqs", label: { ko: "동시", en: "Seqs" }, num: true },
        { key: "makespan", label: "Makespan %", num: true, digits: 2 },
        { key: "ttft", label: "TTFT %", num: true, digits: 2 },
        { key: "tpot", label: "TPOT %", num: true, digits: 2 },
        { key: "dev12", label: "Dev12 %", num: true, digits: 2 },
        { key: "host6", label: "Host6 %", num: true, digits: 2 },
        { key: "hbm", label: "HBM %", num: true, digits: 2 },
        { key: "cancel", label: { ko: "부호 상쇄", en: "Sign cancel" },
          render: function (r) { return r.cancel ? chip(T.yes, "warn") : chip(T.no); } }
      ], rows, { filters: [
        { key: "assembly", label: { ko: "GPU 조립", en: "Assembly" }, values: unique(rows, "assembly") },
        { key: "lineage", label: { ko: "계보", en: "Lineage" }, values: unique(rows, "lineage") },
        { key: "mode", label: { ko: "모드", en: "Mode" }, values: unique(rows, "mode") }
      ], label: "Stage B" });
    },
    "pcie": function (mount, data) {
      var rows = data.pcie.directions.map(function (d) {
        return { assembly: d.assembly, direction: d.direction, blocks: d.blocks, mib: d.total_bytes / 1048576,
          observed: d.observed_ns / 1000, predicted: d.predicted_ns / 1000, err: d.error_pct, cardmax: d.card_max_error_pct };
      });
      table(mount, [
        { key: "assembly", label: { ko: "GPU 조립", en: "Assembly" } },
        { key: "direction", label: { ko: "방향", en: "Direction" } },
        { key: "blocks", label: { ko: "블록", en: "Blocks" }, num: true },
        { key: "mib", label: "MiB", num: true, digits: 0 },
        { key: "observed", label: { ko: "실측 µs", en: "Observed µs" }, num: true, digits: 1 },
        { key: "predicted", label: { ko: "예측 µs", en: "Predicted µs" }, num: true, digits: 1 },
        { key: "err", label: { ko: "오차 %", en: "Error %" }, num: true, digits: 2 },
        { key: "cardmax", label: { ko: "카드 최대치 가정 %", en: "Card-max case %" }, num: true, digits: 2 }
      ], rows, { filters: [{ key: "direction", label: { ko: "방향", en: "Direction" }, values: unique(rows, "direction") }], label: "PCIe" });
    },
    "dse": function (mount, data) {
      var rows = data.dse192.points.map(function (p) {
        return { hw: p.hw_label, benchmark: p.benchmark_label, kv: p.kv, mode: p.mode, seqs: p.max_num_seqs,
          makespan: p.makespan_ns / 1e9, ttft: p.ttft_ns / 1e6, tpot: p.tpot_ns / 1e6, decode: p.decode_tps,
          hbm: p.active_live_hbm_bytes / 1073741824, tier: p.evidence_tier };
      });
      table(mount, [
        { key: "hw", label: { ko: "설계", en: "Design" } },
        { key: "benchmark", label: { ko: "워크로드", en: "Workload" } },
        { key: "kv", label: "KV" },
        { key: "mode", label: { ko: "모드", en: "Mode" } },
        { key: "seqs", label: { ko: "동시", en: "Seqs" }, num: true },
        { key: "makespan", label: "Makespan s", num: true, digits: 1 },
        { key: "ttft", label: "TTFT ms", num: true, digits: 1 },
        { key: "tpot", label: "TPOT ms", num: true, digits: 2 },
        { key: "decode", label: { ko: "디코드 tok/s", en: "Decode tok/s" }, num: true, digits: 1 },
        { key: "hbm", label: "Live HBM GiB", num: true, digits: 1 },
        { key: "tier", label: { ko: "근거 등급", en: "Evidence grade" },
          render: function (r) { return chip(r.tier, r.tier.indexOf("analytical") === 0 ? "warn" : "ok"); } }
      ], rows, { filters: [
        { key: "hw", label: { ko: "설계", en: "Design" }, values: unique(rows, "hw") },
        { key: "benchmark", label: { ko: "워크로드", en: "Workload" }, values: unique(rows, "benchmark") },
        { key: "tier", label: { ko: "근거 등급", en: "Evidence grade" }, values: unique(rows, "tier") }
      ], label: "DSE" });
    },
    "power-pareto": function (mount, data) {
      var pp = data.power_pareto;
      var labels = {}, colors = {};
      var palette = ["#2b59c3", "#1d7348", "#b5520c", "#6a42b8", "#b3261e", "#0f7c8c"];
      pp.hardware.forEach(function (h, i) { labels[h.slug] = h.label; colors[h.slug] = palette[i % palette.length]; });
      var view = "combined";
      var rows = pp.valid_points.map(function (p) {
        return { status: "valid", hw: p.hw, label: labels[p.hw], par: "tp" + p.tp + " ep" + p.ep + " dp" + p.dp + " pp" + p.pp,
          pd: p.pd_ratio, tier: p.tier, sharding: p.sharding, p: p };
      }).concat(pp.excluded_points.map(function (p) {
        return { status: "excluded", hw: p.hw, label: labels[p.hw], par: "tp" + p.tp + " ep" + p.ep + " dp" + p.dp + " pp" + p.pp,
          pd: p.pd_ratio, tier: p.tier, sharding: p.sharding, reason: p.reason_code };
      }));
      function metric(r, key) { return r.p ? r.p.views[view][key] : null; }
      var svgNS = "http://www.w3.org/2000/svg";
      var plot = document.createElementNS(svgNS, "svg");
      plot.setAttribute("class", "scatter");
      plot.setAttribute("viewBox", "0 0 720 344");
      plot.setAttribute("role", "img");
      plot.setAttribute("aria-label", T.xAxis + " / " + T.yAxis);
      var legend = el("div", { "class": "legend" });
      pp.hardware.forEach(function (h) {
        var s = el("span", { text: h.label });
        s.style.setProperty("--dot", colors[h.slug]);
        legend.appendChild(s);
      });
      var fleg = el("span", { text: T.frontier });
      fleg.style.setProperty("--dot", "var(--ink-strong)");
      legend.appendChild(fleg);
      var holder = el("div", null, [legend]);
      holder.appendChild(plot);
      function drawPlot(shown) {
        while (plot.firstChild) { plot.removeChild(plot.firstChild); }
        var pts = shown.filter(function (r) { return r.p; });
        if (!pts.length) { return; }
        var xs = pts.map(function (r) { return Math.log10(metric(r, "tokens_per_s_per_user")); });
        var ys = pts.map(function (r) { return Math.log10(metric(r, "tokens_per_s_per_w")); });
        var x0 = Math.floor(Math.min.apply(null, xs)), x1 = Math.ceil(Math.max.apply(null, xs));
        var y0 = Math.floor(Math.min.apply(null, ys)), y1 = Math.ceil(Math.max.apply(null, ys));
        if (x1 === x0) { x1 += 1; }
        if (y1 === y0) { y1 += 1; }
        function sx(v) { return 68 + (v - x0) / (x1 - x0) * 628; }
        function sy(v) { return 290 - (v - y0) / (y1 - y0) * 268; }
        function line(a, b, c, d, cls) {
          var l = document.createElementNS(svgNS, "line");
          l.setAttribute("x1", a); l.setAttribute("y1", b); l.setAttribute("x2", c); l.setAttribute("y2", d);
          l.setAttribute("class", cls); plot.appendChild(l);
        }
        function label(x, y, text, anchor) {
          var t = document.createElementNS(svgNS, "text");
          t.setAttribute("x", x); t.setAttribute("y", y); t.setAttribute("text-anchor", anchor || "middle");
          t.textContent = text; plot.appendChild(t);
        }
        for (var gx = x0; gx <= x1; gx++) { line(sx(gx), 22, sx(gx), 290, "grid"); label(sx(gx), 306, "1e" + gx); }
        for (var gy = y0; gy <= y1; gy++) { line(68, sy(gy), 696, sy(gy), "grid"); label(62, sy(gy) + 4, "1e" + gy, "end"); }
        line(68, 290, 696, 290, "axis");
        line(68, 22, 68, 290, "axis");
        label(382, 332, T.xAxis, "middle");
        var yt = document.createElementNS(svgNS, "text");
        yt.setAttribute("x", 16); yt.setAttribute("y", 156); yt.setAttribute("text-anchor", "middle");
        yt.setAttribute("transform", "rotate(-90 16 156)");
        yt.textContent = T.yAxis; plot.appendChild(yt);
        pts.forEach(function (r, i) {
          var c = document.createElementNS(svgNS, "circle");
          c.setAttribute("cx", sx(xs[i]).toFixed(1));
          c.setAttribute("cy", sy(ys[i]).toFixed(1));
          c.setAttribute("r", r.p.global_frontier.indexOf(view) >= 0 ? 5 : 3);
          c.setAttribute("class", "pt");
          c.setAttribute("fill", colors[r.hw]);
          var tip = document.createElementNS(svgNS, "title");
          tip.textContent = r.label + " · " + r.par + " · " + r.pd + " · " + r.tier;
          c.appendChild(tip);
          plot.appendChild(c);
        });
        var front = pts.filter(function (r) { return r.p.global_frontier.indexOf(view) >= 0; })
          .map(function (r) { return [sx(Math.log10(metric(r, "tokens_per_s_per_user"))), sy(Math.log10(metric(r, "tokens_per_s_per_w")))]; })
          .sort(function (a, b) { return a[0] - b[0]; });
        if (front.length > 1) {
          var path = document.createElementNS(svgNS, "polyline");
          path.setAttribute("points", front.map(function (p) { return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" "));
          path.setAttribute("class", "front");
          plot.appendChild(path);
        }
      }
      var viewSelect = el("select", { "aria-label": T.view });
      pp.views.forEach(function (v) { viewSelect.appendChild(el("option", { value: v, text: T.view + ": " + T[v] })); });
      var api = table(mount, [
        { key: "label", label: { ko: "차세대 HW", en: "System" } },
        { key: "status", label: { ko: "상태", en: "Status" },
          render: function (r) { return r.status === "valid" ? chip(T.valid, "ok") : chip(T.excluded + " · " + r.reason, "bad"); } },
        { key: "par", label: { ko: "병렬화", en: "Parallelism" } },
        { key: "pd", label: "P:D" },
        { key: "tier", label: { ko: "티어 배치", en: "Tier placement" } },
        { key: "sharding", label: { ko: "샤딩", en: "Sharding" } },
        { key: "tpu", label: { ko: "사용자당 tok/s", en: "Tok/s per user" }, num: true, digits: 1,
          value: function (r) { return metric(r, "tokens_per_s_per_user"); } },
        { key: "tpw", label: { ko: "tok/s/W", en: "Tok/s/W" }, num: true, digits: 3,
          value: function (r) { return metric(r, "tokens_per_s_per_w"); } },
        { key: "kw", label: { ko: "전력 kW", en: "Power kW" }, num: true, digits: 1,
          value: function (r) { var w = metric(r, "total_power_w"); return w === null ? null : w / 1000; } },
        { key: "front", label: T.frontier,
          render: function (r) { return r.p && r.p.global_frontier.indexOf(view) >= 0 ? chip("★", "ok") : el("span", { text: "" }); } }
      ], rows, {
        label: "Power-Pareto", before: holder, onDraw: drawPlot,
        filters: [
          { key: "hw", label: T.hw, values: pp.hardware.map(function (h) { return { value: h.slug, label: h.label }; }) },
          { key: "status", label: T.status, values: [{ value: "valid", label: T.valid }, { value: "excluded", label: T.excluded }] }
        ]
      });
      viewSelect.addEventListener("change", function () { view = viewSelect.value; api.redraw(); });
      $(".explorer-controls", mount).insertBefore(viewSelect, $(".explorer-count", mount));
    },
    "experiments": function (mount, data) {
      var rows = data.experiments.items.map(function (e) {
        return { id: e.id, title: e.title[lang], status: e.status, tiers: e.evidence_tiers.join(", "), refs: e.reference_count };
      });
      table(mount, [
        { key: "id", label: "ID" },
        { key: "title", label: { ko: "실험", en: "Experiment" } },
        { key: "status", label: { ko: "상태", en: "Status" } },
        { key: "tiers", label: { ko: "근거 등급", en: "Evidence tiers" } },
        { key: "refs", label: { ko: "참조 파일", en: "References" }, num: true }
      ], rows, { label: "Experiments" });
    }
  };

  function initExplorers() {
    var mounts = $$("[data-explorer]");
    if (!mounts.length) { return; }
    var data = window.HAT_CANONICAL_DATA;
    mounts.forEach(function (figure) {
      var mount = $(".explorer-mount", figure);
      var view = VIEWS[figure.getAttribute("data-explorer")];
      if (!data || !view) { mount.innerHTML = ""; mount.appendChild(el("p", { "class": "explorer-fallback", text: T.noData })); return; }
      try { view(mount, data); } catch (e) { mount.textContent = T.noData; }
    });
  }

  function start() {
    initNavigation();
    initToc();
    initCode();
    initEmbeds();
    initSearch();
    initExplorers();
  }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", start); } else { start(); }
})();
