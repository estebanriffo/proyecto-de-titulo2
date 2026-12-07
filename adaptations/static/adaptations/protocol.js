/* Validación pura del protocolo, compartida con sus pruebas sin navegador. */
(() => {
  'use strict';
  const localId = value => typeof value === 'string' && value === value.trim() && /^[a-z][a-z0-9_]{0,39}$/.test(value);
  const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const validAnswer = (data, itemId) => object(data) && data.item_id === itemId && localId(data.item_id)
    && Object.keys(data).every(key => ['item_id', 'element_id', 'selection'].includes(key))
    && (data.element_id == null || localId(data.element_id))
    && (localId(data.selection) || (Array.isArray(data.selection) && data.selection.length >= 3
      && data.selection.length <= 6 && data.selection.every(localId)));
  const validMessage = (event, source, nonce) => {
    const data = event.data;
    if (event.source !== source || !object(data) || data.protocol !== 'aprendo.v1' || data.nonce !== nonce
        || typeof nonce !== 'string' || nonce.length !== 48 || !['ready', 'answer'].includes(data.command)
        || Object.keys(data).some(key => !['protocol', 'nonce', 'command', 'payload'].includes(key))
        || !object(data.payload)) return false;
    try { return JSON.stringify(data).length <= 8192 && (data.command !== 'ready' || Object.keys(data.payload).length === 0); }
    catch (_) { return false; }
  };
  globalThis.AprendoProtocol = Object.freeze({validMessage, validAnswer});
})();
