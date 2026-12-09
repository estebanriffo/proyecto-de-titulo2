'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const listeners = {};
const element = () => ({hidden:false, listeners:{}, addEventListener(name, fn){this.listeners[name]=fn;}, focus(){this.focused=true;}});
const start=element(), stop=element(), frame=element(), status={};
frame.dataset={src:'/actividad-firmada'}; frame.contentWindow={};
frame.removeAttribute=name=>{delete frame[name];};
const elements={'start-game':start,'stop-game':stop,'game-status':status};
vm.runInNewContext(fs.readFileSync('accounts/static/accounts/accessibility.js','utf8'), {
 window:{addEventListener:(name,fn)=>listeners[name]=fn},
 document:{querySelector:s=>s==='[data-controlled-game]'?frame:null,
  querySelectorAll:s=>s.startsWith('iframe.')?[frame]:[],
  getElementById:id=>elements[id]||null}
});
start.listeners.click();
assert.equal(frame.src,'/actividad-firmada');
assert.equal(frame.hidden,false); assert.equal(stop.focused,true);
stop.focused=false;
listeners.message({source:{},data:{type:'aamr:leave-activity'}});
assert.equal(stop.focused,false,'Un mensaje de otra ventana no mueve el foco');
listeners.message({source:frame.contentWindow,data:{type:'aamr:leave-activity'}});
assert.equal(stop.focused,true);
stop.listeners.click();
assert.equal(frame.src,undefined); assert.equal(frame.hidden,true);
assert.equal(start.hidden,false); assert.equal(start.focused,true);
assert.match(status.textContent,/desde el principio/);
console.log('Actividad: carga a petición, descarga, retorno del foco y rechazo de emisor ajeno: OK');
