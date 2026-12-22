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
      data.input_mode = fields.get('input_mode') || 'text';
      data.visual_mode = fields.get('visual_mode') || 'text';
      data.representation_id = fields.get('representation_id');
      data.representation_reviewed = fields.get('representation_reviewed') === 'on';
      document.getElementById('generation-status').textContent = 'Generando adaptación. Conserva esta página hasta recibir el resultado.';
      form.setAttribute('aria-busy', 'true');
      try {
        const response = await fetch(form.dataset.generateUrl, {method: 'POST', credentials: 'same-origin',
          headers: {'Content-Type': 'application/json', 'X-CSRFToken': fields.get('csrfmiddlewaretoken')}, body: JSON.stringify(data)});
        const result = await response.json();
        if (!response.ok) { status.textContent = result.error || 'No se pudo generar. Revisa tu sesión y los campos.'; return; }
        if (result.preview_url) {
          const link = document.createElement("a");
          link.href = result.preview_url; link.textContent = "Abrir la propuesta generada";
          status.textContent = "La propuesta está lista. Puedes abrirla cuando quieras. ";
          status.append(link); return;
        }
        status.textContent = result.message;
        if (Array.isArray(result.validation_messages) && result.validation_messages.length) {
          const list = document.createElement('ul');
          for (const message of result.validation_messages) {
            const item = document.createElement('li'); item.textContent = message; list.append(item);
          }
          status.append(list);
        }
        if (result.retry_url) {
          const link = document.createElement('a');
          link.className = 'action-link';
          link.href = result.retry_url; link.textContent = 'Preparar reintento explícito';
          status.append(link);
        }
      } catch (_) { status.textContent = 'No se pudo consultar el resultado. Conserva el formulario y vuelve a enviar para consultar la misma solicitud sin duplicarla.'; }
      finally { form.setAttribute('aria-busy', 'false'); }
    }
  });
})();
