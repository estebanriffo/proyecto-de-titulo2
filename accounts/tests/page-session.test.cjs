'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('accounts/static/accounts/page-session.js','utf8');
const ready=scope=>({status:200,ok:true,json:async()=>({state:'ready',page_scope:scope})});
const flush=()=>new Promise(resolve=>setImmediate(resolve));
function page({scope='teacher-scope',storageUnavailable=false}={}) {
    const events={},documentEvents={},elements=[],requests=[],stored=new Map(),intervals=[],focusTimers=[];
    let response=ready(scope),document;
    class Element {
        constructor(tag){this.tag=tag;this.children=[];this.attributes={};this.handlers={};this.hidden=false;this.isConnected=true;elements.push(this);}
        append(...items){this.children.push(...items);}
        setAttribute(k,v){this.attributes[k]=v;}
        removeAttribute(k){delete this.attributes[k];}
        addEventListener(k,fn){this.handlers[k]=fn;}
        focus(){document.activeElement=this;}
    }
    const root=new Element('html'),body=new Element('body'),input=new Element('input');
    input.value='trabajo sin guardar';input.files={name:'portada.png',bytes:'archivo intacto'};
    document={documentElement:root,body,hidden:false,activeElement:input,
        getElementById:()=>({dataset:{pageScope:scope,sessionStatusUrl:'/status',loginUrl:'/login',homeUrl:'/'}}),
        createElement:tag=>new Element(tag),querySelectorAll:()=>[],addEventListener:(k,fn)=>{documentEvents[k]=fn;}};
    vm.runInNewContext(source,{document,AbortController,
        localStorage:{getItem:k=>{if(storageUnavailable)throw Error('storage bloqueado');return stored.get(k);},setItem:(k,v)=>stored.set(k,v)},
        window:{addEventListener:(k,fn)=>{events[k]=fn;},setInterval:fn=>intervals.push(fn),setTimeout:(fn,ms)=>{if(ms===0)focusTimers.push(fn);return 1;},clearTimeout:()=>{}},
        fetch:async(url,options)=>{requests.push({url,options});const value=typeof response==='function'?response():response;if(value instanceof Error)throw value;return value;}
    });
    return {root,document,events,documentEvents,requests,stored,intervals,input,
        runFocusTimers:()=>{while(focusTimers.length)focusTimers.shift()();},
        setResponse:value=>{response=value;},
        locked:()=>Object.hasOwn(root.attributes,'data-session-page-locked'),
        element:tag=>elements.find(e=>e.tag===tag),
        lock:()=>elements.find(e=>e.id==='session-page-lock')};
}
(async()=>{
    const game=page();await flush();
    let completeCheck;
    game.setResponse(()=>new Promise(resolve=>{completeCheck=resolve;}));
    const frame=game.document.createElement('iframe'),returnButton=game.document.createElement('button');
    game.document.activeElement=frame;
    game.events.focus();
    assert.equal(game.locked(),false,'El regreso del iframe debe terminar de enfocar antes de ocultar la página');
    game.document.activeElement=returnButton;
    game.runFocusTimers();
    assert.equal(game.locked(),true,'El retorno del juego sigue comprobando y protegiendo la sesión');
    completeCheck(ready('teacher-scope'));await flush();
    assert.equal(game.locked(),false);
    assert.equal(game.document.activeElement,returnButton,'Se recupera el botón de salida, no el iframe');

    const p=page();await flush();
    assert.equal(p.locked(),false);assert.equal(p.stored.get('aamr-page-session-v1'),'teacher-scope');
    assert.equal(p.requests[0].options.cache,'no-store');assert.equal(p.requests[0].options.credentials,'same-origin');
    p.document.hidden=true;p.documentEvents.visibilitychange();assert.equal(p.locked(),true,'Ocultar antes de suspender la pestaña');
    const count=p.requests.length;p.intervals[0]();assert.equal(p.requests.length,count,'Sin consultas periódicas en segundo plano');
    p.setResponse(ready('student-scope'));p.document.hidden=false;p.documentEvents.visibilitychange();await flush();
    assert.equal(p.locked(),true);assert.match(p.element('h1').textContent,/permisos cambiaron/);
    assert.equal(p.lock().hidden,false);assert.equal(p.document.activeElement,p.element('h1'));
    assert.equal(p.input.value,'trabajo sin guardar');assert.equal(p.input.files.bytes,'archivo intacto');
    p.setResponse(ready('teacher-scope'));p.element('button').handlers.click();await flush();
    assert.equal(p.locked(),false);assert.equal(p.document.activeElement,p.input);

    p.setResponse(ready('same-user-new-permissions'));p.intervals[0]();await flush();assert.equal(p.locked(),true);
    for(const status of [401,403]){
        p.setResponse({status,ok:false});p.events.focus();p.runFocusTimers();await flush();assert.equal(p.locked(),true);
        assert.match(p.element('h1').textContent,/no está disponible/);
    }
    p.setResponse(new Error('sin red'));p.events.online();await flush();assert.equal(p.locked(),true);
    assert.match(p.element('h1').textContent,/No se pudo comprobar/);
    p.setResponse(ready('teacher-scope'));p.element('button').handlers.click();await flush();assert.equal(p.locked(),false);
    p.events.pagehide();assert.equal(p.locked(),true);
    p.events.pageshow({persisted:true});await flush();assert.equal(p.locked(),false);

    let release;
    p.setResponse(()=>new Promise(resolve=>{release=resolve;}));p.events.focus();p.runFocusTimers();
    p.setResponse(ready('student-scope'));p.events.storage({key:'aamr-page-session-v1',newValue:'no-confiar-en-storage'});await flush();
    assert.equal(p.locked(),true);release(ready('teacher-scope'));await flush();
    assert.equal(p.locked(),true,'Una respuesta anterior no desbloquea la página de otro usuario');
    assert.equal(p.input.value,'trabajo sin guardar');

    const offlineStorage=page({storageUnavailable:true});await flush();
    offlineStorage.setResponse(ready('student-scope'));offlineStorage.events.focus();offlineStorage.runFocusTimers();await flush();assert.equal(offlineStorage.locked(),true);
    const publicPage=page({scope:''});await flush();
    assert.equal(publicPage.requests.length,0);assert.equal(publicPage.stored.get('aamr-page-session-v1'),'signed_out');
    assert.equal(publicPage.locked(),false,'El acceso público y la verificación de correo siguen disponibles');
    console.log('Página y sesión: cambio de cuenta/rol, pestañas, caché, expiración, red, carreras y conservación de formularios: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});
