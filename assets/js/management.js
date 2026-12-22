document.querySelectorAll('.board time').forEach(el => {
  const today = el.hasAttribute('data-today');
  const options = (today || el.dateTime.length === 10) ? {dateStyle:'full'} : {dateStyle:'medium',timeStyle:'short'};
  options.timeZone = 'Asia/Tehran';
  el.textContent = new Intl.DateTimeFormat('fa-IR', options).format(today ? new Date() : new Date(el.dateTime));
});
