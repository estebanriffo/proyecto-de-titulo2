'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let handler, response, sends=0, prevented=0, stopped=0, notice, focused=0;
class Element {
 constructor(){this.children=[];this.dataset={};this.attrs={};}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];}
 getAttribute(k){return this.attrs[k]??null;}
 append(...items){this.children.push(...items);} replaceChildren(){this.children=[];}
 focus(){focused++;} remove(){notice=null;}
}
class Form extends Element {
 constructor(){super();this.method='post';this.token={value:'anterior'};}
 closest(){return true;}
 querySelector(s){return s.includes('csrfmiddlewaretoken')?this.token:notice;}
 prepend(box){notice=box;}
 requestSubmit(button){
  const event=eventFor(this);event.submitter=button;
  handler(event);sends++;
 }
}
const form=new Form(),submitter={name:'action',value:'publish'};
const eventFor=target=>({target,submitter,preventDefault(){prevented++;},stopImmediatePropagation(){stopped++;}});
vm.runInNewContext(fs.readFileSync('accounts/static/accounts/session-guard.js','utf8'),{
 HTMLFormElement:Form,WeakSet,
 document:{body:{dataset:{formUser:'misma',sessionStatusUrl:'/status',loginUrl:'/login'}},
  addEventListener:(name,fn)=>handler=fn,createElement:()=>new Element()},
 fetch:async()=>{if(response instanceof Error)throw response;return response;},
});
(async()=>{
 form.pending='contenido sin guardar';form.files={selected:true};
 response={status:401,ok:false};
 await handler(eventFor(form));
 assert.equal(sends,0);assert.equal(form.pending,'contenido sin guardar');assert.equal(form.files.selected,true);
 assert.match(notice.children[0].textContent,/sesión terminó/);
 assert.equal(notice.children[1].target,'_blank');
 response={status:200,ok:true,json:async()=>({state:'ready',user_scope:'otra',csrf_token:'A'.repeat(64)})};
 await handler(eventFor(form));assert.equal(sends,0,'Una cuenta diferente no envía el formulario');
 response=new Error('sin red');
 await handler(eventFor(form));assert.equal(sends,0);assert.equal(form.pending,'contenido sin guardar');
 response={status:200,ok:true,json:async()=>({state:'ready',user_scope:'misma',csrf_token:'B'.repeat(64)})};
 await handler(eventFor(form));
 assert.equal(sends,1);assert.equal(form.token.value,'B'.repeat(64));assert.equal(notice,null);
 assert.equal(form.attrs['aria-busy'],undefined);
 assert.equal(form.pending,'contenido sin guardar');
 assert.ok(prevented>=4&&stopped>=4);
 console.log('Sesión: contenido/archivos conservados, cuenta distinta bloqueada, fallo de red y CSRF renovado: OK');
})().catch(e=>{console.error(e);process.exitCode=1;});
