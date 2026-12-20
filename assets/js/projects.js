const records = document.querySelectorAll('.records article');
const controls = document.querySelectorAll('.cities a, .map a');

function selectCity(hash) {
  const active = [...records].find(item => '#' + item.id === hash) || records[0];
  records.forEach(item => item.hidden = item !== active);
  controls.forEach(link => {
    if (link.hash === '#' + active.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
}

controls.forEach(link => link.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  history.replaceState(null, '', link.hash);
  selectCity(link.hash);
  const panel = document.querySelector('.records');
  if (panel.getBoundingClientRect().top < 80) panel.scrollIntoView({block: 'center'});
}));
window.addEventListener('hashchange', () => selectCity(location.hash));
selectCity(location.hash);
