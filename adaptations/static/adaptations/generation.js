(() => {
  'use strict';
  const form = document.getElementById('generation-form');
  form.addEventListener('submit', async event => {
    if (event.submitter && ['generate', 'simulate'].includes(event.submitter.value)) {
      event.preventDefault();
      if (form.getAttribute('aria-busy') === 'true') return;
      const status = document.getElementById('generation-status');
      const fields = new FormData(form);
      const data = Object.fromEntries(['request_key', 'parent_id', 'reviewed_text', 'learning_objective', 'educational_level', 'activity_type'].map(name => [name, fields.get(name)]));
      data.supports = fields.getAll('supports'); data.source_id = form.dataset.sourceId;
      data.simulated = event.submitter.value === 'simulate';
      document.getElementById('generation-status').textContent = 'Generando adaptación. Conserva esta página hasta recibir el resultado.';
      form.setAttribute('aria-busy', 'true');
      try {
        const response = await fetch(form.dataset.generateUrl, {method: 'POST', credentials: 'same-origin',
          headers: {'Content-Type': 'application/json', 'X-CSRFToken': fields.get('csrfmiddlewaretoken')}, body: JSON.stringify(data)});
        const result = await response.json();
        if (!response.ok) { status.textContent = result.error || 'No se pudo generar. Revisa tu sesión y los campos.'; return; }
        if (result.preview_url) { window.location.assign(result.preview_url); return; }
        status.textContent = result.message;
      } catch (_) { status.textContent = 'No se pudo consultar el resultado. Conserva el formulario y vuelve a enviar para consultar la misma solicitud sin duplicarla.'; }
      finally { form.setAttribute('aria-busy', 'false'); }
    }
  });
})();
