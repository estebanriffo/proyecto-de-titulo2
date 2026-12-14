'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const tick = () => new Promise(resolve => setImmediate(resolve));
let serial = 0;
const state = (errors = 0) => ({run_id:'run-1', status:'in_progress', sequence:errors, units:[
  {unit_key:'exercise:sheep', failed_attempts:errors, hints_available:2, unlocked:errors >= 3,
    next_hint_index:0, exhausted:false, requested_hints:[]},
  {unit_key:'exercise:apple', failed_attempts:0, hints_available:2, unlocked:false,
    next_hint_index:0, exhausted:false, requested_hints:[]}
]});
const copy = value => JSON.parse(JSON.stringify(value));
function server() {
  return {state:state(2), events:new Map(), requests:[], lostHint:false, rejectRead:false,
    async fetch(url, options) {
      const data = options.body ? JSON.parse(options.body) : null;
      this.requests.push({url, data, method:options.method});
      if (url.endsWith('/hints/')) return this.rejectRead
        ? {ok:false, status:404, json:async () => ({error:'Sin acceso.'})}
        : {ok:true, json:async () => copy(this.state)};
      if (url === '/runs/') {
        if (this.state.status === 'completed' && data.request_key !== 'saved-key') {
          this.state = state(); this.state.run_id = 'run-2'; this.events.clear();
        }
        return {ok:true, json:async () => ({run_id:this.state.run_id, status:this.state.status, hint_state:copy(this.state)})};
      }
      if (url.endsWith('/finish/')) {
        this.state.status = 'completed';
        return {ok:true, json:async () => ({message:'Actividad finalizada.', metrics:{units_answered:1, units_expected:2}})};
      }
      if (!this.events.has(data.event_id)) {
        const unit = this.state.units.find(unit => unit.unit_key === (data.unit_key || 'exercise:' + data.element_id));
        if (url === '/hint/') {
          unit.requested_hints.push('Pista docente ' + (data.hint_index + 1));
          unit.next_hint_index++; unit.exhausted = unit.next_hint_index === 2;
        } else { unit.failed_attempts++; unit.unlocked = unit.failed_attempts >= 3; }
        this.state.sequence++;
        this.events.set(data.event_id, true);
      }
      if (url === '/hint/' && this.lostHint) { this.lostHint = false; throw new Error('Respuesta perdida'); }
      return {ok:true, json:async () => ({feedback:'Vuelve a intentarlo.', is_correct:false, hint_state:copy(this.state)})};
    }};
}
function browser(backend, storage = new Map([['activity-key', 'saved-key']])) {
  const listeners = {}, announcements = [], sent = [];
  const spoken = [];
  let focusCalls = 0, voiceVolume = 0, cancellations = 0;
  const node = () => ({hidden:false, disabled:false, textContent:'', dataset:{}, listeners:{}, children:[],
    addEventListener(name, callback) { this.listeners[name] = callback; },
    setAttribute() {}, replaceChildren(...children) {this.children=children;}, reset() {},
    focus() {focusCalls++;},
    get innerText() {return this.children.length ? this.children.map(child => child.textContent).join('\n') : this.textContent;}});
  const ids = Object.fromEntries(['html-activity','godot-activity','protocol-status','show-html','show-godot',
    'repeat-instruction','request-hint','hint-text','hint-status','hint-unit','activity-form','html-feedback',
    'run-status','finish-run','new-run','engine-status','read-instruction','stop-reading','voice-status','read-hints'].map(id => [id,node()]));
  ids['request-hint'].hidden = true; ids['request-hint'].disabled = true; ids['new-run'].hidden = true;
  ids['hint-unit'].value = 'exercise:sheep';
  ids['godot-frame'] = {...node(), src:'', dataset:{src:'/game/'},
    removeAttribute(name) {if (name === 'src') this.src='';},
    contentWindow:{postMessage:message => sent.push(message)}};
  ids['activity-packet'] = {textContent:JSON.stringify({activity_type:'clasificar', item:{id:'exercise', prompt:'Agrupa los elementos.'}})};
  ids['preview-config'] = {dataset:{storageKey:'activity-key', runsUrl:'/runs/', answerUrl:'/attempt/', hintUrl:'/hint/'}};
  const context = {document:{getElementById:id => ids[id] || null, querySelector:() => ({value:'csrf'}),
    querySelectorAll:() => [], createElement:node, addEventListener:(name, callback) => {listeners[name]=callback;}},
    window:{addEventListener:(name, callback) => {(listeners[name] ||= []).push(callback);},
      AprendoPersonalization:{voiceVolume:() => voiceVolume},
      speechSynthesis:{cancel:() => {cancellations++;}, getVoices:() => [{lang:'es-CL'}], speak:item => spoken.push(item)},
      SpeechSynthesisUtterance:class {constructor(text) {this.text=text;}},
      dispatchEvent(event) {announcements.push(event); for (const callback of listeners[event.type] || []) callback(event);}},
    Event:class {constructor(type) {this.type=type;}},
    CustomEvent:class {constructor(type, options) {this.type=type; this.detail=options.detail;}},
    FormData:class {entries() {return [['choice_sheep', 'fruit']][Symbol.iterator]();}},
    crypto:{getRandomValues:array => array, randomUUID:() => 'uuid-' + (++serial)},
    sessionStorage:{getItem:key => storage.get(key), setItem:(key, value) => storage.set(key,value)},
    AprendoProtocol:{validMessage:() => true, validAnswer:() => true},
    fetch:(...args) => backend.fetch(...args)};
  vm.createContext(context);
  vm.runInContext(fs.readFileSync('adaptations/static/adaptations/speech.js','utf8'), context);
  vm.runInContext(fs.readFileSync('learning/static/learning/player.js','utf8'), context);
  vm.runInContext(fs.readFileSync('adaptations/static/adaptations/preview.js','utf8'), context);
  return {context, ids, listeners, storage, sent, announcements, spoken, setVoiceVolume:value => {voiceVolume=value;},
    cancellations:() => cancellations, focusCalls:() => focusCalls,
    async answerHtml() {await ids['activity-form'].listeners.submit({preventDefault(){}, currentTarget:{}});},
    async answerGodot() {for (const callback of listeners.message) await callback({data:{command:'answer',
      payload:{item_id:'exercise', element_id:'sheep', selection:'fruit'}}});},
    async focus() {for (const callback of listeners.focus) callback(); await tick();}};
}
(async () => {
  const backend = server(), page = browser(backend);
  assert.equal(page.ids['request-hint'].hidden, true, 'Oculto antes de recuperar estado');
  await tick();
  assert.equal(page.ids['request-hint'].hidden, true, 'Dos errores no desbloquean');
  await page.answerHtml();
  assert.equal(page.ids['request-hint'].hidden, false, 'El tercer error HTML desbloquea');
  assert.equal(page.ids['request-hint'].disabled, false);
  assert.match(page.ids['hint-status'].textContent, /puedes pedir/);
  assert.equal(page.focusCalls(), 0, 'La aparición no roba el foco');
  page.ids['hint-unit'].value = 'exercise:apple'; page.ids['hint-unit'].listeners.change();
  assert.equal(page.ids['request-hint'].hidden, true, 'Otro elemento no hereda el umbral');
  page.ids['hint-unit'].value = 'exercise:sheep'; page.ids['hint-unit'].listeners.change();
  backend.lostHint = true;
  await page.ids['request-hint'].listeners.click();
  assert.equal(page.ids['hint-text'].children[0].textContent, 'Pista docente 1', 'GET recupera la pista tras respuesta perdida');
  assert.equal(page.ids['read-hints'].hidden, false);
  assert.equal(page.spoken.length, 0, 'No hay lectura automática');
  page.ids['read-hints'].listeners.click();
  assert.equal(page.spoken.length, 0, 'El volumen cero evita la lectura de pistas');
  assert.match(page.ids['voice-status'].textContent, /volumen de lectura está en cero/);
  page.setVoiceVolume(0.4); page.ids['read-hints'].listeners.click();
  assert.equal(page.spoken.at(-1).text, 'Pista docente 1');
  assert.equal(page.spoken.at(-1).volume, 0.4);
  assert.equal(page.ids['voice-status'].textContent, 'Leyendo las pistas.');
  const cancellations = page.cancellations(); page.ids['stop-reading'].listeners.click();
  assert.equal(page.cancellations(), cancellations + 1);
  const canonical = copy(backend.state);
  backend.state = state(1); await page.focus();
  assert.equal(page.ids['request-hint'].hidden, false, 'Una respuesta antigua no vuelve a bloquear la ayuda');
  assert.equal(page.ids['hint-text'].children[0].textContent, 'Pista docente 1');
  backend.state = canonical;
  const secondTab = browser(backend, page.storage); await tick();
  assert.equal(secondTab.ids['hint-text'].children[0].textContent, 'Pista docente 1', 'Recargar conserva la pista');
  await secondTab.ids['request-hint'].listeners.click();
  assert.equal(secondTab.ids['hint-text'].children.length, 2);
  assert.equal(secondTab.ids['request-hint'].disabled, true);
  assert.match(secondTab.ids['hint-status'].textContent, /todas las pistas/);
  await page.focus();
  assert.equal(page.ids['request-hint'].disabled, true, 'Otra pestaña actualiza el agotamiento al recuperar foco');
  assert.equal(backend.requests.filter(request => request.url === '/hint/').length, 2);
  await secondTab.ids['finish-run'].listeners.click();
  assert.equal(secondTab.ids['request-hint'].hidden, true);
  assert.equal(secondTab.ids['hint-text'].children.length, 2, 'Cerrar conserva el texto solicitado');
  backend.state.status = 'in_progress'; await secondTab.focus();
  assert.equal(secondTab.ids['request-hint'].hidden, true, 'Una respuesta atrasada no reabre la ejecución cerrada');
  backend.state.status = 'completed';
  secondTab.ids['new-run'].listeners.click();
  assert.equal(secondTab.ids['hint-text'].children.length, 0);
  assert.equal(secondTab.ids['request-hint'].hidden, true);
  await secondTab.answerGodot();
  assert.equal(backend.state.run_id, 'run-2');
  assert.equal(backend.state.units[0].failed_attempts, 1);
  await secondTab.answerGodot(); await secondTab.answerGodot();
  assert.equal(secondTab.ids['request-hint'].hidden, false, 'Tres errores Godot usan el mismo umbral');
  secondTab.ids['show-godot'].listeners.click(); await tick();
  secondTab.ids['show-html'].listeners.click(); await tick();
  assert.equal(secondTab.ids['godot-frame'].src, '', 'Volver a HTML descarga Godot sin borrar los eventos');
  assert.equal(secondTab.ids['request-hint'].hidden, false, 'Alternar no reinicia');
  backend.rejectRead = true; await secondTab.focus();
  assert.equal(secondTab.ids['request-hint'].hidden, true, 'La pérdida de autorización oculta el control');
  assert.ok([...page.storage.values()].every(value => !value.includes('Pista')), 'El navegador no persiste textos de pistas');
  console.log('Pistas: umbral HTML/Godot, unidades, pérdida de respuesta, recarga, pestañas, agotamiento, cierre, reinicio y revocación: OK');
})().catch(error => {console.error(error); process.exitCode=1;});
