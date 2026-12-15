'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const events={},formEvents={},generationEvents={},attributes={};
const button={setAttribute:(key,value)=>{attributes['button:'+key]=value;},removeAttribute:key=>{delete attributes['button:'+key];}};
const generation={addEventListener:(name,fn)=>{generationEvents[name]=fn;},getAttribute:key=>attributes[key],
  setAttribute:(key,value)=>{attributes[key]=value;},removeAttribute:key=>{delete attributes[key];},querySelectorAll:()=>[button]};
const status={textContent:''};
vm.runInNewContext(fs.readFileSync('adaptations/static/adaptations/wizard.js','utf8'),{
  document:{querySelectorAll:()=>[{addEventListener:(name,fn)=>{formEvents[name]=fn;}}],querySelector:()=>generation,getElementById:()=>status},
  window:{addEventListener:(name,fn)=>{events[name]=fn;}}
});
let prevented=false;
formEvents.input();events.beforeunload({preventDefault:()=>{prevented=true;}});assert.ok(prevented);
formEvents.submit();prevented=false;events.beforeunload({preventDefault:()=>{prevented=true;}});assert.equal(prevented,false);
generationEvents.submit({preventDefault:()=>{throw Error('Primer envío bloqueado');}});
assert.equal(attributes['aria-busy'],'true');assert.equal(attributes['button:aria-disabled'],'true');
assert.ok(!('button:disabled' in attributes));assert.ok(status.textContent.includes('Solicitud en curso'));
generationEvents.submit({preventDefault:()=>{prevented=true;}});assert.ok(prevented);
events.pageshow();assert.equal(attributes['aria-busy'],undefined);assert.equal(attributes['button:aria-disabled'],undefined);
console.log('Preparación: cambios pendientes, envío único y recuperación de navegación: OK');
