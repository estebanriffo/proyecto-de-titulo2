(() => {
  'use strict';
  const form = document.getElementById('draft-editor');
  const status = document.getElementById('save-status');
  let dirty = form.dataset.unsaved === 'true';
  const change = () => { dirty = true; status.textContent = 'Hay cambios sin guardar.'; };
  form.addEventListener('input', change);
  form.addEventListener('change', change);
  form.querySelectorAll('[data-solution-label]').forEach(input => {
    const update = () => {
      input.closest('fieldset').querySelectorAll('select option').forEach(option => {
        if (option.value === input.dataset.solutionLabel) option.textContent = input.value;
      });
    };
    input.addEventListener('input', update);
    update();
  });
  form.addEventListener('submit', () => { dirty = false; status.textContent = 'Guardando borrador…'; });
  window.addEventListener('beforeunload', event => {
    if (!dirty) return;
    event.preventDefault(); event.returnValue = '';
  });
  const errors = document.getElementById('editor-errors');
  if (errors) errors.focus();
})();
