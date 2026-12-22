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
    if (document.getElementById('preview-config').dataset.runsUrl) {
      AprendoRuntime.refreshHints().catch(error => { status.textContent = error.message; });
    }
  };
  htmlButton.addEventListener('click', () => { show(false); if (iframe) iframe.removeAttribute('src'); });
  if (godotButton) godotButton.addEventListener('click', () => show(true));
  const send = (command, payload) => iframe.contentWindow.postMessage({protocol: 'aprendo.v1', nonce, command, payload}, '*');
  const resizeGame = () => {
    if (!iframe?.src || godot.hidden) return;
    send('viewport', {width: Math.round(iframe.clientWidth), height: Math.round(iframe.clientHeight)});
  };
  if (iframe && window.ResizeObserver) new ResizeObserver(resizeGame).observe(iframe);
  window.addEventListener('resize', resizeGame);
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
  const hintUnit = document.getElementById('hint-unit');
  const hint = document.getElementById('request-hint');
  const hintText = document.getElementById('hint-text');
  const hintStatus = document.getElementById('hint-status');
  const readHints = document.getElementById('read-hints');
  const isRuntime = Boolean(config.dataset.runsUrl);
  let hintState = null, hintBusy = false;
  const currentUnit = () => hintUnit ? hintUnit.value : packet.item.id;
  const selectedHintState = () => hintState?.units.find(unit => unit.unit_key === currentUnit());
  const renderHints = () => {
    if (!hint || !isRuntime) return;
    const state = selectedHintState();
    const available = Boolean(state?.unlocked && hintState.status === 'in_progress');
    hint.hidden = !available;
    hint.disabled = !available || hintBusy || state.exhausted;
    const texts = state?.requested_hints || [];
    if (readHints) readHints.hidden = texts.length === 0;
    const textKey = JSON.stringify([currentUnit(), texts]);
    if (hintText.dataset.hintKey !== textKey) {
      hintText.replaceChildren(...texts.map(text => {
        const paragraph = document.createElement('p'); paragraph.textContent = text; return paragraph;
      }));
      hintText.dataset.hintKey = textKey;
    }
    let message = '';
    if (state?.exhausted && texts.length) message = 'Ya consultaste todas las pistas de este ejercicio.';
    else if (available && !texts.length) message = 'Ya puedes pedir una pista para este ejercicio.';
    if (hintStatus.textContent !== message) hintStatus.textContent = message;
  };
  if (isRuntime) window.addEventListener('aprendo:hint-state', event => {
    hintState = event.detail; renderHints();
  });
  if (hint) hint.addEventListener('click', async () => {
    if (hintBusy) return;
    const state = selectedHintState();
    if (isRuntime && (!state?.unlocked || state.exhausted || hintState.status !== 'in_progress')) return;
    hintBusy = true;
    hint.disabled = true;
    try {
      const unit = currentUnit();
      const result = isRuntime ? await AprendoRuntime.hint(unit, state.next_hint_index)
        : await post(config.dataset.hintUrl, {item_id: packet.item.id, hint_index: hintIndex});
      if (!isRuntime) {
        hintText.textContent = result.hint; hintIndex++; hint.disabled = !result.has_more;
        if (readHints) readHints.hidden = false;
      }
    } catch (_) {
      status.textContent = 'No se pudo obtener la pista. Puedes volver a intentarlo.';
      if (isRuntime) {
        try { await AprendoRuntime.refreshHints(); } catch (_) { hintState = null; }
      } else hint.disabled = false;
    } finally { hintBusy = false; renderHints(); }
  });
  if (hintUnit) hintUnit.addEventListener('change', () => {
    if (isRuntime) renderHints();
    else { hintIndex = 0; hint.disabled = false; hintText.textContent = ''; }
  });
  if (isRuntime) window.addEventListener('aprendo:new-run', () => {
    hintState = null; hintIndex = 0; renderHints();
    document.getElementById('activity-form').reset(); document.getElementById('html-feedback').textContent = '';
    if (iframe && iframe.src) send('content', packet);
  });
  if (isRuntime) document.getElementById('activity-form').addEventListener('submit', async event => {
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
    const startReading = text => {
      // Invalida también los fragmentos pendientes del lector general.
      window.dispatchEvent(new Event('aprendo:stop-speech'));
      return speech.read(text);
    };
    read.addEventListener('click', () => startReading(packet.item.prompt));
    if (readHints) readHints.addEventListener('click', () => {
      if (startReading(hintText.innerText || hintText.textContent)) voiceStatus.textContent = 'Leyendo las pistas.';
    });
    document.getElementById('stop-reading').addEventListener('click', () => { speech.stop(); voiceStatus.textContent = 'Lectura detenida.'; });
    window.addEventListener('pagehide', speech.stop);
    window.addEventListener('aprendo:stop-speech', speech.stop);
  }
  let preparingVisuals=false;
  window.addEventListener('message', async event => {
    if (!iframe || !AprendoProtocol.validMessage(event, iframe.contentWindow, nonce)) return;
    const data = event.data;
    if (data.command === 'ready') {
      resizeGame();
      if(preparingVisuals)return;
      if(packet.schema_version===2){preparingVisuals=true;
        try{const resources=await AprendoVisuals.resources(packet);if(event.source!==iframe.contentWindow||!iframe.src)return;
          for(const resource of resources)send('visual_resource',resource);
        }catch(error){document.getElementById('engine-status').textContent=error.message;return;}
        finally{preparingVisuals=false;}
      }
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
