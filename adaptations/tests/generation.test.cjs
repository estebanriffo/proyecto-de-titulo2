'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const tick = () => new Promise(resolve => setImmediate(resolve));
let guard, generate, finishGeneration, fetches = [];
const status = {textContent:'', children:[], append(node) {this.children.push(node);}};
const token = {value:'old-token'};
class Form {
  constructor() {this.method='post'; this.attrs={}; this.dataset={sourceId:'source', generateUrl:'/generate/'};}
  closest() {return true;}
  setAttribute(key,value) {this.attrs[key]=value;}
  getAttribute(key) {return this.attrs[key] ?? null;}
  removeAttribute(key) {delete this.attrs[key];}
  querySelector(selector) {return selector.includes('csrfmiddlewaretoken') ? token : null;}
  addEventListener(name, callback) {generate=callback;}
  requestSubmit(submitter) {
    const event = eventFor(submitter);
    guard(event);
    if (!event.stopped) generate(event);
  }
}
const form = new Form(), submitter = {value:'simulate'};
const eventFor = button => ({target:form, submitter:button, stopped:false,
  preventDefault() {}, stopImmediatePropagation() {this.stopped=true;}});
const context = {HTMLFormElement:Form, WeakSet, document:{
  body:{dataset:{formUser:'same-user', sessionStatusUrl:'/session/', loginUrl:'/login/'}},
  getElementById:id => id === 'generation-form' ? form : id === 'generation-status' ? status : null,
  addEventListener:(name,callback) => {guard=callback;}, createElement:tag => ({tag,children:[],append(node){this.children.push(node);}})},
  FormData:class {
    get(name) {return name === 'csrfmiddlewaretoken' ? token.value : 'fictitious';}
    getAll() {return ['graded_hints'];}
  },
  fetch:async (url, options) => {
    fetches.push({url, options});
    if (url === '/session/') return {ok:true, status:200, json:async () => ({state:'ready',user_scope:'same-user',csrf_token:'B'.repeat(64)})};
    return new Promise(resolve => {finishGeneration=resolve;});
  }};
vm.createContext(context);
vm.runInContext(fs.readFileSync('accounts/static/accounts/session-guard.js','utf8'),context);
vm.runInContext(fs.readFileSync('adaptations/static/adaptations/generation.js','utf8'),context);
(async () => {
  await guard(eventFor(submitter));
  assert.equal(fetches.filter(call=>call.url === '/generate/').length,1,'La guardia entrega el formulario a la generación');
  const request = fetches.find(call=>call.url === '/generate/');
  assert.equal(request.options.headers['X-CSRFToken'],'B'.repeat(64));
  assert.equal(JSON.parse(request.options.body).simulated,true);
  assert.equal(form.getAttribute('aria-busy'),'true','La guardia conserva el estado ocupado del generador');
  await guard(eventFor(submitter));
  assert.equal(fetches.filter(call=>call.url === '/generate/').length,1,'Un segundo envío no duplica la generación en curso');
  finishGeneration({ok:true,json:async () => ({preview_url:'/draft/preview/'})}); await tick();
  assert.equal(form.getAttribute('aria-busy'),'false');
  assert.match(status.textContent,/propuesta está lista/);
  assert.equal(status.children[0].href,'/draft/preview/');
  assert.equal(status.children[0].textContent,'Abrir la propuesta generada');
  status.children=[];
  await guard(eventFor(submitter));
  finishGeneration({ok:true,json:async () => ({message:'La propuesta no es válida.',
    validation_diagnostics:[{path:'private-provider-text'}],
    validation_messages:['Ejercicio 1: Revisa las figuras de la secuencia.'],retry_url:'/source/?retry=failed'})});
  await tick();
  assert.equal(status.textContent,'La propuesta no es válida.');
  assert.equal(status.children[0].tag,'ul');
  assert.equal(status.children[0].children[0].textContent,'Ejercicio 1: Revisa las figuras de la secuencia.');
  assert.equal(status.children[1].textContent,'Preparar reintento explícito');
  assert.equal(status.children[1].href,'/source/?retry=failed');
  assert.ok(!JSON.stringify(status).includes('private-provider-text'),'No mostrar rutas o contenido técnico del proveedor.');
  assert.equal(fetches.filter(call=>call.url === '/generate/').length,2,'El enlace no inicia automáticamente otro intento.');
  console.log('Generación y sesión: CSRF renovado, relevo de estado ocupado, sin duplicados y enlace sin redirección: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});
