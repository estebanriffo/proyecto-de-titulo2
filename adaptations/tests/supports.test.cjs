'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
require('../static/adaptations/speech.js');
let voices = [], spoken = [], cancellations = 0, announcement = '';
const synth = {getVoices: () => voices, cancel: () => cancellations++, speak: value => spoken.push(value)};
class Utterance { constructor(text) { this.text = text; } }
const voice = AprendoSpeech(synth, Utterance, text => { announcement = text; });
assert.equal(spoken.length, 0, 'No reproduce al cargar');
assert.equal(voice.read('Consigna uno'), false);
assert.match(announcement, /No hay una voz/);
voices = [{lang: 'en-US'}, {lang: 'es-CL'}];
assert.equal(voice.read('Consigna uno'), true, 'Recarga las voces al pulsar, aunque hayan llegado tarde');
assert.equal(spoken[0].text, 'Consigna uno');
assert.equal(spoken[0].lang, 'es-CL');
voice.stop();
assert.equal(cancellations, 3);
spoken[0].onerror();
assert.equal(announcement, 'Lectura detenida.', 'Un error tardío de la voz detenida no cambia el estado');
assert.equal(AprendoSpeech(null, null, () => {}).read('texto'), false);
let selectedVolume = 0;
const sharedVoice = AprendoSpeech(synth, Utterance, text => { announcement = text; }, () => selectedVolume);
const beforeMuted = spoken.length;
assert.equal(sharedVoice.read('Consigna silenciada'), false);
assert.equal(spoken.length, beforeMuted, 'El volumen cero también silencia la voz de la SPEC 04');
assert.match(announcement, /volumen de lectura está en cero/);
selectedVolume = 0.35;
assert.equal(sharedVoice.read('Consigna con volumen'), true);
assert.equal(spoken.at(-1).volume, 0.35, 'El volumen vigente se consulta al iniciar cada lectura');
sharedVoice.stop();

const element = extra => ({hidden: false, dataset: {}, textContent: '', listeners: {}, attributes: {},
  addEventListener(name, callback) { this.listeners[name] = callback; },
  setAttribute(name, value) { this.attributes[name] = value; },
  removeAttribute(name) { delete this.attributes[name]; if (name === 'src') this.src = ''; }, ...extra});
const packet = {title: 'Dos consignas', activity_type: 'elegir', item: {id: 'segunda', prompt: 'Segunda consigna', options: []}};
const sent = [];
let resets = 0;
const ids = Object.fromEntries(['html-activity', 'godot-activity', 'protocol-status', 'show-html', 'show-godot',
  'engine-status', 'repeat-instruction', 'retry-task', 'request-hint', 'hint-text', 'html-feedback',
  'read-instruction', 'read-hints', 'stop-reading', 'voice-status'].map(id => [id, element()]));
ids['godot-frame'] = element({src: '', clientWidth:206, clientHeight:597, dataset: {src: '/controlado'}, contentWindow: {postMessage: data => sent.push(data)}});
ids['activity-packet'] = element({textContent: JSON.stringify(packet)});
ids['preview-config'] = element({dataset: {hintUrl: '/hint', answerUrl: '/answer'}});
ids['activity-form'] = element({reset: () => resets++});
const windowEvents = {};
const sharedStops = [];
const context = {document: {getElementById: id => ids[id] || null, querySelectorAll: () => [],
  querySelector: () => ({value: 'csrf-test'})},
  window: {addEventListener: (name, fn) => { windowEvents[name] = fn; },
    speechSynthesis:synth, SpeechSynthesisUtterance:Utterance,
    dispatchEvent:event=>{sharedStops.push(event.type);windowEvents[event.type]?.(event);}},
  Event, AprendoSpeech,
  crypto: require('node:crypto').webcrypto, AprendoProtocol: {validMessage: () => true, validAnswer: () => false},
  fetch: async () => ({ok: true, json: async () => ({hint: 'Observa el criterio', has_more: false})})};
vm.runInNewContext(fs.readFileSync('adaptations/static/adaptations/preview.js', 'utf8'), context);
(async () => {
  ids['read-instruction'].listeners.click();
  assert.equal(sharedStops.at(-1),'aprendo:stop-speech','Leer una consigna invalida la cola pendiente del lector general');
  assert.equal(spoken.at(-1).text,'Segunda consigna');
  ids['hint-text'].textContent='Observa el criterio de la pista';
  ids['read-hints'].listeners.click();
  assert.equal(sharedStops.length,2,'Leer las pistas también detiene las otras lecturas');
  assert.equal(spoken.at(-1).text,'Observa el criterio de la pista');
  ids['stop-reading'].listeners.click();
  assert.equal(ids['voice-status'].textContent,'Lectura detenida.');
  ids['show-godot'].listeners.click();
  const firstSrc = ids['godot-frame'].src;
  await windowEvents.message({data: {command: 'ready'}});
  assert.equal(sent.find(message=>message.command==='content').payload.item.id, 'segunda');
  assert.equal(JSON.stringify(sent.find(message=>message.command==='viewport').payload),JSON.stringify({width:206,height:597}), 'El juego recibe el tamaño interior real del marco');
  ids['godot-frame'].clientWidth=480;
  windowEvents.resize();
  assert.equal(sent.at(-1).payload.width,480,'Redimensionar actualiza el área del juego');
  ids['show-html'].listeners.click();
  assert.equal(ids['godot-frame'].src, '', 'Volver a HTML detiene Godot y su sonido');
  ids['show-godot'].listeners.click();
  assert.equal(ids['godot-frame'].src, firstSrc, 'Reiniciar Godot conserva el identificador de pregunta y el canal');
  ids['repeat-instruction'].listeners.click();
  assert.equal(ids['protocol-status'].textContent, 'Segunda consigna');
  await ids['request-hint'].listeners.click();
  assert.equal(ids['hint-text'].textContent, 'Observa el criterio');
  assert.equal(ids['request-hint'].disabled, true);
  ids['retry-task'].listeners.click();
  assert.equal(resets, 1);
  assert.equal(sent.at(-1).payload.item.id, 'segunda', 'Repetir mantiene la misma pregunta');
  console.log('Apoyos, voz ausente/disponible, alternancia y repetición: OK');
})().catch(error => { console.error(error); process.exitCode = 1; });
