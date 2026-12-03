/* The paper test (see paper.css). /new-paper/ switches it on; this shows a chip that flips it,
   and the P key does the same, so the two looks can be compared on the same page. */
(() => {
  const root = document.documentElement, chip = document.getElementById('paper-toggle');
  let saved = null;
  try { saved = localStorage.getItem('mc-paper'); } catch {}
  if (saved == null || !chip) return;                       // never visited /new-paper/: no chip, no key
  const paint = () => { const on = root.classList.contains('paper'); chip.textContent = on ? 'paper: on' : 'paper: off'; chip.setAttribute('aria-pressed', on); };
  const flip = () => { const on = root.classList.toggle('paper'); try { localStorage.setItem('mc-paper', on ? '1' : '0'); } catch {} paint(); };
  chip.hidden = false; paint();
  chip.addEventListener('click', flip);
  addEventListener('keydown', e => {
    if (e.key !== 'p' && e.key !== 'P' || e.metaKey || e.ctrlKey || e.altKey) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || !document.getElementById('menu').hidden) return;   // typing, or searching the menu
    flip();
  });
})();
