/* Puente del iframe: sin cookies, rutas de API, CSRF o soluciones. */
(() => {
  'use strict';
  const nonce = new URLSearchParams(location.hash.slice(1)).get('nonce');
  let callback = null;
  let readyTimer = null;
  const send = (command, payload) => parent.postMessage({protocol: 'aprendo.v1', nonce, command, payload}, '*');
  window.AprendoBridge = Object.freeze({
    bind(fn) { callback = fn; send('ready', {}); readyTimer = setInterval(() => send('ready', {}), 1000); },
    answer(json) { const payload = JSON.parse(json); send('answer', payload); }
  });
  window.addEventListener('message', event => {
    const data = event.data;
    if (event.source !== parent || !data || data.protocol !== 'aprendo.v1' || data.nonce !== nonce
        || !['content', 'result'].includes(data.command) || JSON.stringify(data).length > 100000) return;
    if (data.command === 'content') clearInterval(readyTimer);
    if (callback) callback(JSON.stringify(data));
  });
})();
