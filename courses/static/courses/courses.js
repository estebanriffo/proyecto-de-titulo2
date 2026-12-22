(() => {
  "use strict";
  const forms = document.querySelectorAll('.courses-page form');
  let dirty = false;
  forms.forEach(form => {
    if (form.hasAttribute('data-course-edit')) form.addEventListener('input', () => { dirty = true; });
    form.addEventListener('submit', event => {
      if (form.dataset.submitting) { event.preventDefault(); return; }
      dirty = false;
      form.setAttribute('aria-busy', 'true');
      form.dataset.submitting = 'true';
      const button = form.querySelector('button[type=submit]');
      if (button) { button.dataset.originalLabel = button.textContent; button.disabled = true; button.textContent = 'Procesando…'; }
    });
  });
  window.addEventListener('beforeunload', event => { if (dirty) { event.preventDefault(); event.returnValue = ''; } });
  window.addEventListener('pageshow', event => { if (event.persisted) forms.forEach(form => {
    delete form.dataset.submitting; form.removeAttribute('aria-busy');
    const button = form.querySelector('button[type=submit]');
    if (button?.dataset.originalLabel) { button.disabled = false; button.textContent = button.dataset.originalLabel; }
  }); });
})();
