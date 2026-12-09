(() => {
  'use strict';
  const html = document.getElementById('html-activity');
  const godot = document.getElementById('godot-activity');
  const iframe = document.getElementById('godot-frame');
  const status = document.getElementById('protocol-status');
  const htmlButton = document.getElementById('show-html');
  const godotButton = document.getElementById('show-godot');
  const packet = JSON.parse(document.getElementById('activity-packet').textContent);
  const answerErrors = document.getElementById('answer-errors');
  if (answerErrors) answerErrors.focus();
  const nonce = Array.from(crypto.getRandomValues(new Uint8Array(24)), b => b.toString(16).padStart(2, '0')).join('');
  const show = engine => {
    html.hidden = engine; if (godot) godot.hidden = !engine;
    htmlButton.setAttribute('aria-pressed', String(!engine));
    if (godotButton) godotButton.setAttribute('aria-pressed', String(engine));
    if (engine && !iframe.src) iframe.src = iframe.dataset.src + '#nonce=' + nonce;
  };
  htmlButton.addEventListener('click', () => { show(false); if (iframe) iframe.removeAttribute('src'); });
  if (godotButton) godotButton.addEventListener('click', () => show(true));
  const send = (command, payload) => iframe.contentWindow.postMessage({protocol: 'aprendo.v1', nonce, command, payload}, '*');
  let busy = false;
  const config = document.getElementById('preview-config');
  const post = async (url, data) => {
    const response = await fetch(url, {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value},
      body: JSON.stringify(data)});
    if (!response.ok) throw new Error('request_failed');
    return response.json();
  };
  document.getElementById('repeat-instruction').addEventListener('click', () => {
    status.textContent = packet.item.prompt;
  });
  const retry = document.getElementById('retry-task');
  if (retry) retry.addEventListener('click', () => {
    document.getElementById('activity-form').reset();
    document.getElementById('html-feedback').textContent = '';
    if (iframe && iframe.src) send('content', packet);
    status.textContent = 'Puedes volver a intentar esta misma consigna.';
  });
  let hintIndex = 0;
  const hintIndices = new Map();
  const hintUnit = document.getElementById('hint-unit');
  const hint = document.getElementById('request-hint');
  if (hint) hint.addEventListener('click', async () => {
    hint.disabled = true;
    try {
      const unit = hintUnit ? hintUnit.value : packet.item.id;
      if (config.dataset.runsUrl) hintIndex = hintIndices.get(unit) || 0;
      const result = config.dataset.runsUrl ? await AprendoRuntime.hint(unit, hintIndex)
        : await post(config.dataset.hintUrl, {item_id: packet.item.id, hint_index: hintIndex});
      document.getElementById('hint-text').textContent = result.hint;
      hintIndex++; hintIndices.set(unit, hintIndex); hint.disabled = !result.has_more;
    } catch (_) { status.textContent = 'No se pudo obtener la pista. Puedes volver a intentarlo.'; hint.disabled = false; }
  });
  if (hintUnit) hintUnit.addEventListener('change', () => { hint.disabled = false; });
  if (config.dataset.runsUrl) window.addEventListener('aprendo:new-run', () => {
    hintIndex = 0; hintIndices.clear();
    if (hint) { hint.disabled = false; document.getElementById('hint-text').textContent = ''; }
    document.getElementById('activity-form').reset(); document.getElementById('html-feedback').textContent = '';
    if (iframe && iframe.src) send('content', packet);
  });
  if (config.dataset.runsUrl) document.getElementById('activity-form').addEventListener('submit', async event => {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    let answers;
    if (['relacionar', 'clasificar'].includes(packet.activity_type)) {
      answers = Array.from(form.entries()).filter(([key]) => key.startsWith('choice_')).map(([key, selection]) => ({item_id: packet.item.id, element_id: key.slice(7), selection}));
    } else if (packet.activity_type === 'elegir') answers = [{item_id: packet.item.id, selection: form.get('choice')}];
    else answers = [{item_id: packet.item.id, selection: Array.from(form.entries()).filter(([key]) => key.startsWith('position_')).map(([, value]) => value)}];
    busy = true;
    try {
      const results = await AprendoRuntime.answers(answers);
      document.getElementById('html-feedback').textContent = results.map(result => result.feedback).join(' ');
    } catch (error) { status.textContent = error.message; }
    finally { busy = false; }
  });
  const read = document.getElementById('read-instruction');
  if (read) {
    const voiceStatus = document.getElementById('voice-status');
    const speech = AprendoSpeech(window.speechSynthesis, window.SpeechSynthesisUtterance,
      text => { voiceStatus.textContent = text; }, () => window.AprendoPersonalization?.voiceVolume() ?? 1);
    read.addEventListener('click', () => speech.read(packet.item.prompt));
    document.getElementById('stop-reading').addEventListener('click', () => { speech.stop(); voiceStatus.textContent = 'Lectura detenida.'; });
    window.addEventListener('pagehide', speech.stop);
    window.addEventListener('aprendo:stop-speech', speech.stop);
  }
  window.addEventListener('message', async event => {
    if (!iframe || !AprendoProtocol.validMessage(event, iframe.contentWindow, nonce)) return;
    const data = event.data;
    if (data.command === 'ready') {
      document.getElementById('engine-status').textContent = 'Actividad preparada.';
      send('content', packet); return;
    }
    const answer = data.payload;
    if (busy || !AprendoProtocol.validAnswer(answer, packet.item.id)) return;
    busy = true;
    try {
      if (config.dataset.runsUrl) {
        const [result] = await AprendoRuntime.answers([answer]);
        status.textContent = result.feedback; send('result', {feedback: result.feedback, is_correct: result.is_correct});
        return;
      }
      const response = await fetch(document.getElementById('preview-config').dataset.answerUrl, {
        method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json', 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value},
        body: JSON.stringify(answer)
      });
      if (!response.ok) throw new Error('request_failed');
      const result = await response.json();
      status.textContent = result.feedback; send('result', {feedback: result.feedback, is_correct: result.is_correct});
    } catch (_) { status.textContent = 'No se pudo comprobar la respuesta. Revisa tu conexión o recarga la página.'; }
    finally { busy = false; }
  });
  document.querySelectorAll('[data-order]').forEach(button => button.addEventListener('click', () => {
    const rows = Array.from(document.querySelectorAll('.activity-field'));
    const index = rows.indexOf(button.closest('.activity-field'));
    const next = index + (button.dataset.order === 'up' ? -1 : 1);
    if (next < 0 || next >= rows.length) return;
    const current = rows[index].querySelector('select'), target = rows[next].querySelector('select');
    [current.value, target.value] = [target.value, current.value];
    rows[next].querySelector('[data-order="' + button.dataset.order + '"]').focus();
    status.textContent = 'Paso movido a la posición ' + (next + 1) + '.';
  }));
})();
