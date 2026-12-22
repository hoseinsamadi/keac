const formatter = new Intl.DateTimeFormat('fa-IR', {dateStyle:'long', timeZone:'Asia/Tehran'});
document.querySelectorAll('main time').forEach(time => {
  time.textContent = formatter.format(new Date(time.dateTime));
});
