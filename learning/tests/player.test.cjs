'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const events = [], requests = [], storage = new Map(), accepted = new Set();
let counter = 0, loseSecond = true, loseFinish = true;
const control = () => ({hidden:true, disabled:false, listeners:{}, addEventListener(name, fn) {this.listeners[name] = fn;}});
const ids = {'preview-config':{dataset:{storageKey:'test-activity', runsUrl:'/runs/', answerUrl:'/attempt/', hintUrl:'/hint/'}},
  'run-status':{textContent:''}, 'finish-run':control(), 'new-run':control()};
const context = {document:{getElementById:id => ids[id], querySelector:() => ({value:'csrf'}), addEventListener:() => {}},
  crypto:{randomUUID:() => 'event-' + (++counter)}, sessionStorage:{getItem:key => storage.get(key), setItem:(key,value) => storage.set(key,value)},
  window:{dispatchEvent:event => events.push(event.type), addEventListener:() => {}},
  CustomEvent:class {constructor(type, options) {this.type=type; this.detail=options.detail;}},
  Event:class {constructor(type) {this.type=type;}},
  fetch:async (url, options) => {
    const data = JSON.parse(options.body); requests.push({url, data});
    if (url === '/runs/') return {ok:true, json:async () => ({run_id:'run-one', status:'in_progress'})};
    if (url.endsWith('/finish/')) {
      if (loseFinish) { loseFinish = false; throw new Error('network'); }
      return {ok:true, json:async () => ({message:'Actividad finalizada.', metrics:{units_answered:2, units_expected:2}})};
    }
    accepted.add(data.event_id);
    if (data.element_id === 'second' && loseSecond) {loseSecond=false; throw new Error('network');}
    return {ok:true, json:async () => ({feedback:'Registrado', is_correct:true})};
  }};
vm.runInNewContext(fs.readFileSync('learning/static/learning/player.js','utf8'), context);
(async () => {
  const batch = [{item_id:'item', element_id:'first', selection:'target'}, {item_id:'item', element_id:'second', selection:'target'}];
  await assert.rejects(context.AprendoRuntime.answers(batch), /sin duplicarlo/);
  await context.AprendoRuntime.answers(batch);
  const answers = requests.filter(request => request.url === '/attempt/');
  assert.equal(answers[0].data.event_id, answers[2].data.event_id, 'El lote conserva el UUID del primer evento aceptado tras una respuesta perdida');
  assert.equal(answers[1].data.event_id, answers[3].data.event_id);
  assert.equal(accepted.size, 2);
  assert.equal(requests.filter(request => request.url === '/runs/').length, 1);
  assert.equal(storage.size, 1, 'Solo persiste una clave de inicio, sin selecciones');
  assert.ok(!Array.from(storage.values()).join('').includes('target'));
  await ids['finish-run'].listeners.click();
  assert.match(ids['run-status'].textContent, /sin duplicarlo/);
  await ids['finish-run'].listeners.click();
  assert.equal(ids['new-run'].hidden, false);
  assert.match(ids['run-status'].textContent, /Actividad finalizada/);
  await assert.rejects(context.AprendoRuntime.answers(batch), /ya finalizó/);
  ids['new-run'].listeners.click();
  assert.equal(events.at(-1), 'aprendo:new-run');
  assert.equal(ids['new-run'].hidden, true);
  console.log('Ejecución: reenvío de lote/eventos, cierre idempotente, almacenamiento mínimo y nueva práctica: OK');
})().catch(error => {console.error(error); process.exitCode=1;});
