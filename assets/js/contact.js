(() => {
  const hints = JSON.parse(document.getElementById('briefs').textContent);
  const service = document.getElementById('id_service');
  const message = document.getElementById('id_message');
  const original = message.value;
  const fromProduct = new URLSearchParams(location.search).get('product') === 'simorgh';
  function refresh() {
    document.getElementById('brief').textContent = hints[service.value] || hints.general;
    if (fromProduct && service.value !== 'simorgh' && message.value === original) message.value = '';
  }
  service.addEventListener('change', refresh);
  window.addEventListener('pageshow', refresh);
  const copy = document.getElementById('copy');
  copy.hidden = !navigator.clipboard;
  copy.addEventListener('click', async () => {
    const feedback = document.getElementById('feedback');
    try {
      await navigator.clipboard.writeText(document.getElementById('address').textContent.trim());
      feedback.textContent = 'نشانی کپی شد.';
    } catch {
      feedback.textContent = 'لطفاً متن نشانی را انتخاب و کپی کنید.';
    }
  });
})();
