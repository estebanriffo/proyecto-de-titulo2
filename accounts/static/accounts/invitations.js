(() => {
  'use strict';
  const form = document.getElementById('invitation-form');
  if (!form) return;
  form.addEventListener('submit', event => {
    if (form.getAttribute('aria-busy') === 'true') { event.preventDefault(); return; }
    form.setAttribute('aria-busy', 'true');
    for (const button of form.querySelectorAll('button[type="submit"]')) button.disabled = true;
  });
  window.addEventListener('pageshow', () => {
    form.removeAttribute('aria-busy');
    for (const button of form.querySelectorAll('button[type="submit"]')) button.disabled = false;
  });
})();
