(() => {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const counter = document.getElementById('counter');
  const progress = document.querySelector('#progress span');
  const progressBar = document.getElementById('progress');
  const notesPanel = document.getElementById('notes-panel');
  const notesContent = document.getElementById('notes-content');
  const overviewPanel = document.getElementById('overview-panel');
  let index = 0;

  function fillNotes() {
    const note = slides[index].querySelector('.notes');
    notesContent.innerHTML = note ? note.innerHTML : '';
  }
  function show(next) {
    index = Math.max(0, Math.min(slides.length - 1, next));
    slides.forEach((slide, i) => {
      slide.classList.toggle('active', i === index);
      slide.setAttribute('aria-hidden', i === index ? 'false' : 'true');
    });
    counter.textContent = String(index + 1).padStart(2, '0') + ' / ' + slides.length;
    progress.style.width = ((index + 1) / slides.length * 100) + '%';
    progressBar.setAttribute('aria-valuenow', String(index + 1));
    history.replaceState(null, '', '#slide-' + (index + 1));
    if (!notesPanel.hidden) fillNotes();
  }
  function notes(open) {
    const next = typeof open === 'boolean' ? open : notesPanel.hidden;
    notesPanel.hidden = !next;
    document.getElementById('notes-toggle').setAttribute('aria-pressed', String(next));
    if (next) fillNotes();
  }
  function overview(open) {
    const next = typeof open === 'boolean' ? open : overviewPanel.hidden;
    overviewPanel.hidden = !next;
    document.getElementById('overview-toggle').setAttribute('aria-pressed', String(next));
  }
  document.getElementById('prev').addEventListener('click', () => show(index - 1));
  document.getElementById('next').addEventListener('click', () => show(index + 1));
  document.getElementById('notes-toggle').addEventListener('click', () => notes());
  document.getElementById('notes-close').addEventListener('click', () => notes(false));
  document.getElementById('overview-toggle').addEventListener('click', () => overview());
  document.getElementById('overview-close').addEventListener('click', () => overview(false));
  document.getElementById('theme-toggle').addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme !== 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    document.getElementById('theme-toggle').setAttribute('aria-pressed', String(dark));
  });
  document.getElementById('fullscreen').addEventListener('click', () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  });
  document.querySelectorAll('[data-go]').forEach(button => button.addEventListener('click', () => {
    show(Number(button.dataset.go) - 1);
    overview(false);
  }));
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.target.closest('button,a,input,textarea,select') && !['ArrowRight','ArrowLeft','Escape'].includes(event.key)) return;
    if (event.key === 'ArrowRight' || event.key === 'PageDown' || event.key === ' ') { event.preventDefault(); show(index + 1); }
    else if (event.key === 'ArrowLeft' || event.key === 'PageUp') { event.preventDefault(); show(index - 1); }
    else if (event.key === 'Home') show(0);
    else if (event.key === 'End') show(slides.length - 1);
    else if (event.key.toLowerCase() === 'n' || event.key.toLowerCase() === 's') notes();
    else if (event.key.toLowerCase() === 'o') overview();
    else if (event.key.toLowerCase() === 't') document.getElementById('theme-toggle').click();
    else if (event.key.toLowerCase() === 'f') document.getElementById('fullscreen').click();
    else if (event.key === 'Escape') { notes(false); overview(false); }
  });
  let startX = null;
  document.addEventListener('touchstart', event => { startX = event.changedTouches[0].clientX; }, {passive:true});
  document.addEventListener('touchend', event => {
    if (startX === null) return;
    const delta = event.changedTouches[0].clientX - startX;
    if (Math.abs(delta) > 60) show(index + (delta < 0 ? 1 : -1));
    startX = null;
  }, {passive:true});
  const initial = location.hash.match(/slide-(\d+)/);
  if (initial) index = Number(initial[1]) - 1;
  show(index);
})();
