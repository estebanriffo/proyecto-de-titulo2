'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('adaptations/static/adaptations/editor.js', 'utf8');
function editor(unsaved) {
  const formEvents = {}, windowEvents = {}, inputEvents = {};
  const status = {textContent: ''};
  const options = [{value: 'categoria', textContent: 'Categoría inicial'}, {value: 'otra', textContent: 'Otra'}];
  const input = {value: 'Categoría editada', dataset: {solutionLabel: 'categoria'},
    addEventListener: (name, fn) => { inputEvents[name] = fn; },
    closest: () => ({querySelectorAll: () => options})};
  let focused = false;
  const ids = {'draft-editor': {dataset: {unsaved}, addEventListener: (name, fn) => { formEvents[name] = fn; }, querySelectorAll: () => [input]},
    'save-status': status, 'editor-errors': unsaved === 'true' ? {focus: () => { focused = true; }} : null};
  vm.runInNewContext(source, {document: {getElementById: id => ids[id]}, window: {addEventListener: (name, fn) => { windowEvents[name] = fn; }}});
  const warns = () => { let prevented = false; windowEvents.beforeunload({preventDefault: () => { prevented = true; }}); return prevented; };
  return {formEvents, inputEvents, status, input, options, warns, focused};
}
const clean = editor('false');
assert.equal(clean.warns(), false);
clean.formEvents.input();
assert.equal(clean.warns(), true);
assert.equal(clean.status.textContent, 'Hay cambios sin guardar.');
clean.formEvents.submit();
assert.equal(clean.warns(), false);
clean.formEvents.change();
assert.equal(clean.warns(), true);
assert.equal(clean.options[0].textContent, 'Categoría editada');
clean.input.value = 'Texto nuevo'; clean.inputEvents.input();
assert.equal(clean.options[0].textContent, 'Texto nuevo');
assert.equal(clean.options[1].textContent, 'Otra');
const failed = editor('true');
assert.equal(failed.warns(), true);
assert.equal(failed.focused, true);
console.log('Editor: aviso de cambios, guardado, foco en errores y etiquetas de soluciones: OK');
