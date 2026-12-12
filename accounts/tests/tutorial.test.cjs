"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
let focus=null,stopped=0,modal=false;
const documentListeners={};
const element=()=>({style:{values:{},setProperty(k,v){this.values[k]=v;}},getBoundingClientRect(){return {top:400,height:200};},hidden:true,attrs:{},listeners:{},addEventListener(n,fn){this.listeners[n]=fn;},setAttribute(n,v){this.attrs[n]=v;},focus(){focus=this;},scrollIntoView(){this.scrolled=true;}});
const triggers=[element(),element()],close=element(),heading=element();
const panel=Object.assign(element(),{querySelector:()=>close});
const root={dataset:{}};
vm.runInNewContext(fs.readFileSync("accounts/static/accounts/tutorial.js","utf8"),{
 document:{documentElement:root,querySelector:()=>modal,addEventListener:(n,fn)=>documentListeners[n]=fn,getElementById:id=>({"tutorial-panel":panel,"tutorial-title":heading})[id],querySelectorAll:()=>triggers},
 window:{innerHeight:900,addEventListener(){},dispatchEvent:event=>{assert.equal(event.type,"aprendo:stop-speech");stopped++;}},Event:class{constructor(type){this.type=type;}}
});
assert.equal(panel.hidden,true,"No se abre automáticamente");assert.equal(focus,null,"No se roba foco al cargar");
assert.ok(triggers.every(x=>!x.hidden));
triggers[1].listeners.click();assert.equal(panel.hidden,false);assert.equal(focus,heading);assert.equal(panel.style.values["--tutorial-top"],"400px");assert.equal(panel.style.values["--tutorial-tail"],"100px");assert.equal(heading.scrolled,undefined,"Abrir el globo no desplaza la página");
assert.ok(triggers.every(x=>x.attrs["aria-expanded"]==="true"));
assert.equal(documentListeners.click,undefined,"No se instala un cierre por pulsaciones fuera");
root.dataset.speechSelecting="true";documentListeners.keydown({key:"Escape",preventDefault(){throw new Error("La lectura tiene prioridad en Escape");}});assert.equal(panel.hidden,false);
root.dataset.speechSelecting="false";modal=true;documentListeners.keydown({key:"Escape",preventDefault(){throw new Error("El diálogo tiene prioridad");}});assert.equal(panel.hidden,false);
modal=false;let prevented=false;documentListeners.keydown({key:"Escape",preventDefault(){prevented=true;}});assert.equal(panel.hidden,true);assert.equal(focus,triggers[1]);assert.equal(prevented,true);
triggers[0].listeners.click();assert.equal(panel.hidden,false);close.listeners.click();assert.equal(panel.hidden,true);assert.equal(focus,triggers[0]);assert.ok(stopped>=2);
console.log("Guía breve: apertura, foco, permanencia, prioridad de voz/diálogos y cierre explícito: OK");
