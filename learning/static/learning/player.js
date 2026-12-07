/* Identificadores locales; las selecciones solo viven en memoria hasta la respuesta. */
(() => {
  'use strict';
  const config = document.getElementById('preview-config').dataset;
  let requestKey;
  try { requestKey = sessionStorage.getItem(config.storageKey); } catch (_) {}
  const setKey = () => { requestKey = crypto.randomUUID(); try { sessionStorage.setItem(config.storageKey, requestKey); } catch (_) {} };
  if (!requestKey) setKey();
  let run = null, starting = null;
  const pending = new Map();
  const status = document.getElementById('run-status');
  const finish = document.getElementById('finish-run'), again = document.getElementById('new-run');
  const post = async (url, data) => {
    let response;
    try {
      response = await fetch(url, {method:'POST', credentials:'same-origin',
        headers:{'Content-Type':'application/json', 'X-CSRFToken':document.querySelector('[name=csrfmiddlewaretoken]').value}, body:JSON.stringify(data)});
    } catch (_) { throw new Error('No se pudo consultar el resultado. Puedes volver a enviar sin duplicarlo.'); }
    let result;
    try { result = await response.json(); } catch (_) { throw new Error('No se pudo consultar el resultado. Puedes volver a enviar sin duplicarlo.'); }
    if (!response.ok) throw new Error(result.error || 'No se pudo guardar. Revisa tu sesión y conexión.');
    return result;
  };
  const ensureRun = async () => {
    if (!run) {
      if (!starting) starting = post(config.runsUrl, {request_key:requestKey}).then(result => { run = result; return result; }).finally(() => { starting = null; });
      await starting;
    }
    if (run.status === 'completed') {
      again.hidden = false;
      throw new Error('Esta ejecución ya finalizó. Pulsa Volver a practicar para comenzar otra.');
    }
    return run;
  };
  const event = async (url, data) => {
    const current = await ensureRun();
    const signature = JSON.stringify({url, ...data});
    if (!pending.has(signature)) pending.set(signature, crypto.randomUUID());
    const result = await post(url, {run_id:current.run_id, event_id:pending.get(signature), ...data});
    return {result, signature};
  };
  globalThis.AprendoRuntime = {
    async answers(answers) {
      const responses = [];
      for (const answer of answers) responses.push(await event(config.answerUrl, answer));
      responses.forEach(response => pending.delete(response.signature));
      return responses.map(response => response.result);
    },
    async hint(unit_key, hint_index) {
      const response = await event(config.hintUrl, {unit_key, hint_index});
      pending.delete(response.signature); return response.result;
    }
  };
  finish.addEventListener('click', async () => {
    finish.disabled = true;
    try {
      const current = await ensureRun();
      const result = await post(config.runsUrl + current.run_id + '/finish/', {});
      run.status = 'completed'; status.textContent = result.message; again.hidden = false;
      status.textContent += ' Unidades respondidas: ' + result.metrics.units_answered + ' de ' + result.metrics.units_expected + '.';
    } catch (error) { status.textContent = error.message; }
    finally { finish.disabled = false; }
  });
  again.addEventListener('click', () => { setKey(); run = null; pending.clear(); again.hidden = true; status.textContent = 'Puedes comenzar una nueva práctica.'; window.dispatchEvent(new Event('aprendo:new-run')); });
})();
