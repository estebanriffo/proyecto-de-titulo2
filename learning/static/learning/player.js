/* Identificadores locales; las selecciones solo viven en memoria hasta la respuesta. */
(() => {
  'use strict';
  const config = document.getElementById('preview-config').dataset;
  let requestKey;
  try { requestKey = sessionStorage.getItem(config.storageKey); } catch (_) {}
  const resuming = Boolean(requestKey);
  const setKey = () => { requestKey = crypto.randomUUID(); try { sessionStorage.setItem(config.storageKey, requestKey); } catch (_) {} };
  if (!requestKey) setKey();
  let run = null, starting = null, lastState = null, generation = 0;
  const pending = new Map();
  const status = document.getElementById('run-status');
  const finish = document.getElementById('finish-run'), again = document.getElementById('new-run');
  const request = async (url, data) => {
    let response;
    try {
      response = await fetch(url, {method:data === undefined ? 'GET' : 'POST', credentials:'same-origin', cache:'no-store',
        headers:{'Content-Type':'application/json', 'X-CSRFToken':document.querySelector('[name=csrfmiddlewaretoken]').value},
        ...(data === undefined ? {} : {body:JSON.stringify(data)})});
    } catch (_) { throw new Error('No se pudo consultar el resultado. Puedes volver a enviar sin duplicarlo.'); }
    let result;
    try { result = await response.json(); } catch (_) { throw new Error('No se pudo consultar el resultado. Puedes volver a enviar sin duplicarlo.'); }
    if (!response.ok) {
      const error = new Error(result.error || 'No se pudo guardar. Revisa tu sesión y conexión.');
      error.status = response.status;
      throw error;
    }
    return result;
  };
  const notify = state => window.dispatchEvent(new CustomEvent('aprendo:hint-state', {detail:state}));
  const acceptState = (state, epoch) => {
    if (epoch !== generation || !state || state.run_id !== run?.run_id) return;
    if (lastState && (state.sequence < lastState.sequence ||
      (lastState.status !== 'in_progress' && state.status === 'in_progress'))) return;
    lastState = state; run.status = state.status;
    again.hidden = state.status !== 'completed';
    notify(state);
  };
  const ensureRun = async (allowClosed = false) => {
    const epoch = generation;
    if (!run) {
      if (!starting) starting = request(config.runsUrl, {request_key:requestKey}).then(result => {
        if (epoch === generation) { run = result; acceptState(result.hint_state, epoch); }
        return result;
      }).finally(() => { if (epoch === generation) starting = null; });
      await starting;
    }
    if (epoch !== generation) throw new Error('La práctica cambió. Vuelve a intentarlo.');
    if (!allowClosed && run.status !== 'in_progress') {
      again.hidden = run.status !== 'completed';
      throw new Error('Esta ejecución ya finalizó. Pulsa Volver a practicar para comenzar otra.');
    }
    return run;
  };
  const event = async (url, data) => {
    const current = await ensureRun();
    const epoch = generation;
    const signature = JSON.stringify({url, ...data});
    if (!pending.has(signature)) pending.set(signature, crypto.randomUUID());
    let result;
    try {
      result = await request(url, {run_id:current.run_id, event_id:pending.get(signature), ...data});
    } catch (error) {
      if (epoch === generation && error.status >= 400 && error.status < 500) pending.delete(signature);
      throw error;
    }
    if (epoch !== generation) throw new Error('La práctica cambió. Vuelve a intentarlo.');
    acceptState(result.hint_state, epoch);
    return {result, signature};
  };
  const refreshHints = async () => {
    const epoch = generation;
    try {
      const current = await ensureRun(true);
      const state = await request(config.runsUrl + current.run_id + '/hints/');
      acceptState(state, epoch);
      return state;
    } catch (error) {
      if (epoch === generation) notify(null);
      throw error;
    }
  };
  globalThis.AprendoRuntime = {
    refreshHints,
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
    const epoch = generation;
    finish.disabled = true;
    try {
      const current = await ensureRun();
      const result = await request(config.runsUrl + current.run_id + '/finish/', {});
      if (epoch !== generation) return;
      run.status = 'completed'; status.textContent = result.message; again.hidden = false;
      if (lastState) { lastState = {...lastState, status:'completed'}; notify(lastState); }
      status.textContent += ' Unidades respondidas: ' + result.metrics.units_answered + ' de ' + result.metrics.units_expected + '.';
    } catch (error) { status.textContent = error.message; }
    finally { finish.disabled = false; }
  });
  again.addEventListener('click', () => {
    generation++; setKey(); run = null; starting = null; lastState = null; pending.clear();
    again.hidden = true; status.textContent = 'Puedes comenzar una nueva práctica.';
    window.dispatchEvent(new Event('aprendo:new-run'));
  });
  const recover = () => {
    if (run || resuming) refreshHints().catch(error => { status.textContent = error.message; });
  };
  window.addEventListener('focus', recover);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) recover(); });
  if (resuming) recover();
})();
