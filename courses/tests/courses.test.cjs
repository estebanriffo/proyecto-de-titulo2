'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const events = {};
function makeForm(edit) {
  return {dataset:{}, attrs:{}, handlers:{}, button:{disabled:false,textContent:'Guardar curso',dataset:{}},
    hasAttribute:()=>edit, addEventListener(name, callback){this.handlers[name]=callback;},
    setAttribute(name,value){this.attrs[name]=value;}, removeAttribute(name){delete this.attrs[name];},
    querySelector(){return this.button;}};
}
const edit = makeForm(true), action = makeForm(false);
vm.runInNewContext(fs.readFileSync('courses/static/courses/courses.js', 'utf8'), {
  document:{querySelectorAll:()=>[edit,action]},
  window:{addEventListener(name, callback){events[name]=callback;}}
});
let warned=0, duplicate=0;
edit.handlers.input();
events.beforeunload({preventDefault(){warned++;}});
assert.equal(warned,1,'Los cambios pendientes activan el aviso de salida.');
edit.handlers.submit({preventDefault(){duplicate++;}});
assert.equal(edit.button.disabled,true);
assert.equal(edit.attrs['aria-busy'],'true');
assert.equal(edit.button.textContent,'Procesando…');
edit.handlers.submit({preventDefault(){duplicate++;}});
assert.equal(duplicate,1,'Un segundo envío se detiene.');
events.beforeunload({preventDefault(){warned++;}});
assert.equal(warned,1,'El envío nativo no dispara el aviso de salida.');
events.pageshow({persisted:true});
assert.equal(edit.button.disabled,false);
assert.equal(edit.button.textContent,'Guardar curso');
assert.equal(edit.attrs['aria-busy'],undefined);
assert.equal(edit.dataset.submitting,undefined);
action.handlers.submit({preventDefault(){}});
assert.equal(action.button.disabled,true);
console.log('Cursos: aviso de cambios, envío único y recuperación desde caché: OK');
