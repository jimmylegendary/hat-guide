const chapters = [...document.querySelectorAll('.chapter')];
const filters = [...document.querySelectorAll('[data-filter]')];
function show(level) {
  chapters.forEach(chapter => chapter.hidden = level !== 'all' && chapter.dataset.zoom !== level);
  filters.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === level)));
}
filters.forEach(button => button.addEventListener('click', () => show(button.dataset.filter)));
function revealHash(hash) {
  const chapter = document.getElementById(hash.slice(1))?.closest('.chapter');
  if (chapter?.hidden) show(chapter.dataset.zoom);
}
document.querySelectorAll('a[href^="#"]').forEach(a => a.addEventListener('click', () => revealHash(a.hash)));
window.addEventListener('hashchange', () => revealHash(location.hash));
const nodes = [...document.querySelectorAll('[data-repo]')];
function selectNode(node) {
  nodes.forEach(n => n.setAttribute('aria-pressed', String(n === node)));
  document.querySelector('.graph-detail').textContent = node.dataset.repo + ' — ' + node.dataset.detail;
}
nodes.forEach(node => {
  node.addEventListener('click', () => selectNode(node));
  node.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') {e.preventDefault(); selectNode(node);}
  });
});
const themeButton = document.getElementById('theme');
const preference = matchMedia('(prefers-color-scheme: dark)');
function theme(value) {
  document.documentElement.dataset.theme = value;
  themeButton?.setAttribute('aria-pressed', String(value === 'dark'));
}
let stored;
try {stored = localStorage.getItem('hat-theme');} catch {}
theme(stored || (preference.matches ? 'dark' : 'light'));
themeButton?.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  theme(next);
  try {localStorage.setItem('hat-theme', next);} catch {}
});
preference.addEventListener('change', e => { if (!localStorage.getItem('hat-theme')) theme(e.matches ? 'dark' : 'light'); });

const explorer = document.getElementById('explorer');
if (explorer) {
  const search = explorer.querySelector('input');
  const kind = explorer.querySelector('select');
  const rows = [...explorer.querySelectorAll('[data-kind]')];
  function filterEvidence() {
    const query = search.value.trim().toLowerCase();
    let matches = 0;
    for (const row of rows) {
      row.hidden = (kind.value !== 'all' && row.dataset.kind !== kind.value) ||
        !row.textContent.toLowerCase().includes(query);
      if (!row.hidden) matches++;
    }
    explorer.querySelector('output').value = String(matches);
  }
  search.addEventListener('input', filterEvidence);
  kind.addEventListener('change', filterEvidence);
}
