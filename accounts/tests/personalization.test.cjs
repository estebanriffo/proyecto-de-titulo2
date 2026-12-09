'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const control=(name,type='text')=>({name,type,value:'',dataset:{},attrs:{},listeners:{},
 addEventListener(name,fn){this.listeners[name]=fn;},setAttribute(n,v){this.attrs[n]=v;},removeAttribute(n){delete this.attrs[n];}});
const controls=Object.fromEntries(['font','textSize','palette','headerColor','bodyColor','footerColor','voiceVolume','activityVolume','textColor','customText','readingSpacing','reduceMotion','simplePresentation'].map(k=>[k,control(k)]));
for(const key of ['customText','readingSpacing','reduceMotion','simplePresentation']) controls[key].type='checkbox';
const hex=Object.fromEntries(['headerColor','bodyColor','footerColor','textColor'].map(k=>[k,Object.assign(control(k+'Hex'),{dataset:{colorKey:k}})]));
const form={elements:{namedItem:k=>controls[k]},listeners:{},querySelectorAll:()=>Object.values(hex),addEventListener(n,fn){this.listeners[n]=fn;}};
const css={}, root={dataset:{},style:{setProperty:(k,v)=>css[k]=v}};
const close=control('close'), panel={dataset:{preferencesScope:'test'},addEventListener(){},querySelector:()=>close};
const ids={'settings-panel':panel,'preferences-form':form};
for(const name of ['speech-feedback','preferences-status','contrast-status','text-size-value','voice-volume-value','activity-volume-value','reset-preferences','stop-all-reading']) ids[name]=control(name);
let saved;
vm.runInNewContext(fs.readFileSync('accounts/static/accounts/personalization.js','utf8'),{
 window:{matchMedia:()=>({matches:false}),addEventListener(){},dispatchEvent(){}},
 document:{documentElement:root,getElementById:k=>ids[k],querySelectorAll:()=>[],addEventListener(){}},
 sessionStorage:{getItem:()=>null,setItem:(k,v)=>saved=JSON.parse(v)},Event:class{},
});
hex.textColor.value='#eef4f8';form.listeners.input({target:hex.textColor});
controls.customText.checked=true;form.listeners.input({target:controls.customText});
assert.equal(css['--personal-body-text'],'#000000','Un color ilegible se sustituye');
assert.match(ids['contrast-status'].textContent,/no alcanza/);
hex.headerColor.value='#193f70';form.listeners.change({target:hex.headerColor});
assert.equal(css['--personal-header-text'],'#ffffff');
assert.equal(saved.headerColor,'#193f70');
hex.headerColor.value='#zzzzzz';form.listeners.focusout({target:hex.headerColor});
assert.equal(hex.headerColor.attrs['aria-invalid'],'true');
assert.equal(saved.headerColor,'#193f70','El código inválido no se guarda');
ids['reset-preferences'].listeners.click();
assert.equal(hex.headerColor.value,'#ffffff');
assert.equal(hex.headerColor.attrs['aria-invalid'],undefined);
assert.equal(root.style.fontSize,'100%');
controls.simplePresentation.checked=true;form.listeners.input({target:controls.simplePresentation});
assert.equal(root.dataset.simplePresentation,'true');
assert.equal(saved.simplePresentation,true);
console.log('Preferencias: código de color, contraste, entrada inválida, reinicio y persistencia: OK');

let closed=0, reported=0, valid=false;
panel.close=()=>closed++;
form.checkValidity=()=>valid;form.reportValidity=()=>reported++;
form.listeners.submit({preventDefault(){}});
assert.equal(closed,0);assert.equal(reported,1,'Un color inválido impide cerrar desde Listo');
valid=true;form.listeners.submit({preventDefault(){}});
assert.equal(closed,1,'Listo permite cerrar un panel válido');
