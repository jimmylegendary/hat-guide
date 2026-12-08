const $ = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const en = document.documentElement.lang === 'en';
const root = new URL(document.documentElement.dataset.root, location.href);
const menu = $('#menu'), shade = $('.shade'), sidebar = $('#sidebar');
function drawer(open) {
  document.body.classList.toggle('drawer', open);
  shade.hidden = !open;
  menu.setAttribute('aria-expanded', String(open));
  if (open) $('summary', sidebar).focus();
}
menu.onclick = () => drawer(shade.hidden);
shade.onclick = () => { drawer(false); menu.focus(); };
matchMedia('(min-width:721px)').addEventListener('change', e => { if(e.matches) drawer(false); });
const theme = $('#theme');
function applyTheme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  theme.setAttribute('aria-pressed', String(dark));
}
applyTheme(localStorage.getItem('hat-theme') === 'dark');
theme.onclick = () => {
  applyTheme(document.documentElement.dataset.theme !== 'dark');
  localStorage.setItem('hat-theme', document.documentElement.dataset.theme);
};
for (const panel of all('.code-panel')) {
  const tabs = all('[role=tab]', panel);
  function select(index) {
    tabs.forEach((tab,i) => {
      tab.setAttribute('aria-selected',String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = i !== index;
    });
  }
  select(0);
  tabs.forEach((tab,i) => {
    tab.onclick = () => select(i);
    tab.onkeydown = e => {
      if (!['ArrowRight','ArrowLeft','Home','End'].includes(e.key)) return;
      e.preventDefault();
      const n = e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
      select(n); tabs[n].focus();
    };
  });
  const copy = $('.copy', panel);
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText($('pre:not([hidden]) code', panel).textContent);
      copy.textContent = en ? 'Copied' : '복사됨';
    } catch { copy.textContent = en ? 'Select to copy' : '선택 후 복사'; }
  };
}
for (const node of all('[data-repo]')) {
  function activate() {
    all('[data-repo]').forEach(n => n.setAttribute('aria-pressed',String(n === node)));
    $('.graph-detail').textContent = node.dataset.repo + ' — ' + node.dataset.detail;
  }
  node.onclick = activate;
  node.onkeydown = e => { if (['Enter',' '].includes(e.key)) { e.preventDefault(); activate(); } };
}

const dialog = $('dialog'), query = $('#query'), results = $('#results');
let corpus;
function search() {
  if (!corpus) return;
  const q = query.value.trim().toLocaleLowerCase();
  results.replaceChildren();
  const seen = new Set();
  const rows = corpus.map(row => {
    const title = row.title.toLocaleLowerCase(), text = row.text.toLocaleLowerCase();
    const offset = text.indexOf(q);
    const anchor = row.anchor.toLocaleLowerCase();
    const score = title === q || anchor === q ? 5 : title.includes(q) ? 4 : offset >= 0 ? 2 : 0;
    return {row, offset, score};
  }).filter(x => q ? x.score : !x.row.anchor).sort((a,b) => b.score-a.score).filter(({row}) => {
    const key = JSON.stringify([row.path, row.anchor]);
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  }).slice(0,16);
  for (const {row, offset} of rows) {
    const a = document.createElement('a'), snippet = document.createElement('small');
    const target = new URL(row.path, root);
    target.hash = row.anchor;
    a.href = target.href;
    const crumb = document.createElement('small');
    crumb.className = 'result-crumb';
    crumb.textContent = row.section_label + ' › ' + row.page_title;
    a.append(crumb, document.createTextNode(row.title));
    snippet.textContent = row.text.slice(Math.max(0,offset-28),Math.max(0,offset)+110);
    a.append(snippet); results.append(a);
    a.addEventListener('click', () => dialog.close());
  }
  if (!rows.length) results.textContent = en ? 'No matching entries' : '검색 결과가 없습니다';
}
async function openSearch() {
  if (dialog.open) return;
  drawer(false); dialog.showModal(); query.value = ''; query.focus();
  if (!corpus) {
    results.textContent = en ? 'Loading…' : '불러오는 중…';
    try {
      const res = await fetch(new URL('assets/search-index.json',root));
      if (!res.ok) throw Error();
      corpus = (await res.json()).entries.filter(r => r.edition === document.documentElement.lang);
    } catch {
      results.textContent = en ? 'Search index unavailable. Reopen to retry.' : '검색 색인을 불러올 수 없습니다. 다시 열어 주세요.';
      return;
    }
  }
  search();
}
$('[data-docs-search]').onclick = openSearch;
query.oninput = search;
dialog.addEventListener('keydown', e => {
  const links = all('#results a');
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault();
    const i = links.indexOf(document.activeElement);
    links[Math.max(0,Math.min(links.length-1,i+(e.key==='ArrowDown'?1:-1)))]?.focus();
  } else if (e.key === 'Enter' && document.activeElement === query) {
    e.preventDefault(); links[0]?.click();
  }
});
document.addEventListener('keydown', e => {
  if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') ||
      (e.key === '/' && !e.target.closest('input,textarea,[contenteditable]'))) {
    e.preventDefault(); openSearch();
  } else if (e.key === 'Escape' && !shade.hidden) { drawer(false); menu.focus(); }
});
const toc = all('[data-docs-toc] a');
const observer = new IntersectionObserver(entries => {
  for (const entry of entries) if (entry.isIntersecting)
    toc.forEach(a => a.classList.toggle('active',a.hash === '#' + entry.target.id));
}, {rootMargin:'-65px 0px -64% 0px'});
all('main h2, main .subsection h3').forEach(h => observer.observe(h));

const domainToggle = $('.domain-toggle');
function closeDomains() {
  domainToggle.setAttribute('aria-expanded', 'false');
}
domainToggle.onclick = () => {
  domainToggle.setAttribute('aria-expanded', String(domainToggle.getAttribute('aria-expanded') !== 'true'));
};
document.addEventListener('click', e => {
  if (!e.target.closest('.domain-toggle, .top')) closeDomains();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && domainToggle.getAttribute('aria-expanded') === 'true') {
    closeDomains();
    domainToggle.focus();
  }
});

const controls = $('[data-explorer-controls]');
if (controls) {
  const query = $('[data-explorer-query]', controls);
  const type = $('[data-explorer-type]', controls);
  const repo = $('[data-explorer-repo]', controls);
  const records = all('[data-explorer-kind]').map(el => [el, el.textContent.toLocaleLowerCase()]);
  function filter() {
    const term = query.value.trim().toLocaleLowerCase();
    let count = 0;
    for (const [el, text] of records) {
      el.hidden = !(text.includes(term) && (type.value === 'all' || el.dataset.explorerKind === type.value)
        && (repo.value === 'all' || el.dataset.explorerSource === repo.value));
      if (!el.hidden) count++;
    }
    $('[data-explorer-count]', controls).textContent = en ? count + ' matches' : count + '개 항목';
  }
  function revealAnchor() {
    const id = location.hash.slice(1);
    const el = document.getElementById(id);
    if (el?.closest('[data-explorer-kind]')?.hidden) {
      query.value = '';
      type.value = repo.value = 'all';
      filter();
      el.scrollIntoView();
    }
  }
  controls.hidden = false;
  controls.addEventListener('input', filter);
  window.addEventListener('hashchange', revealAnchor);
  window.addEventListener('pageshow', revealAnchor);
  document.addEventListener('click', event => {
    const a = event.target.closest('a[href]');
    if (a?.href === location.href) revealAnchor();
  });
  filter();
  revealAnchor();
}
