(() => {
  const button = document.querySelector('.k-toggle');
  const menu = document.querySelector('#k-menu');
  if (!button || !menu) return;
  const groups = menu.querySelectorAll('details');
  function collapse(except) {
    groups.forEach(item => {
      if (item !== except) item.open = false;
    });
  }
  function close() {
    collapse();
    menu.classList.remove('open');
    button.setAttribute('aria-expanded', 'false');
  }
  button.addEventListener('click', () => {
    if (menu.classList.contains('open')) return close();
    menu.classList.add('open');
    button.setAttribute('aria-expanded', 'true');
  });
  document.addEventListener('click', e => {
    if (button.contains(e.target)) return;
    if (!menu.contains(e.target) || e.target.closest('a')) close();
    else collapse(e.target.closest('details'));
  });
  document.addEventListener('focusin', e => {
    if (!menu.contains(e.target) && !button.contains(e.target)) close();
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const group = menu.querySelector('details[open]');
    if (group) {
      group.open = false;
      group.querySelector('summary').focus();
    } else if (menu.classList.contains('open')) {
      close();
      button.focus();
    }
  });
  matchMedia('(max-width: 1050px)').addEventListener('change', close);
})();
