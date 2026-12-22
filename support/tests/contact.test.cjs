'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');

async function invalidSubmission(labelText, {initialMessage='    ',initialCategory=''}={}) {
  const nodes = {}, windowEvents = {};
  const doc = {activeElement:null};
  function element(tag) {
    return {tagName:tag, dataset:{}, attrs:{}, children:[], handlers:{}, hidden:false, textContent:'',
      addEventListener(name,fn){this.handlers[name]=fn;},
      setAttribute(name,value){this.attrs[name]=value;}, getAttribute(name){return this.attrs[name]||null;},
      removeAttribute(name){delete this.attrs[name];},
      append(child){this.children.push(child);}, prepend(child){this.children.unshift(child);},
      focus(){doc.activeElement=this;}, after(child){nodes[child.id]=child;}};
  }
  for (const id of ['support-contact-form','support-submit','support-check','support-live','id_image','support-preview','support-success','id_request_token','support-remove-image','support-close']) nodes[id]=element('div');
  const form=nodes['support-contact-form'], field=element('textarea'), category=element('select');
  category.value=initialCategory; nodes.id_image.files=[]; nodes['support-check'].hidden=true;
  field.id='id_message'; field.type='textarea'; field.value=initialMessage;
  field.setAttribute('aria-describedby','id_message_helptext');
  nodes[field.id]=field; nodes.id_message_helptext=element('p');
  form.action='/accounts/support/'; form.elements={namedItem:name=>name==='message'?field:name==='category'?category:null};
  form.reset=()=>{field.value='';category.value='';nodes.id_image.files=[];};
  nodes['support-preview'].querySelector=()=>element('img');
  form.querySelectorAll=()=>[];
  form.querySelector=()=>({textContent:labelText});
  doc.getElementById=id=>nodes[id]||null; doc.createElement=element;
  let calls=0;
  let reply=()=>({errors:{message:[{message:'Completa el mensaje.'}]}});
  const fetch=async()=>{calls++;return {headers:{get:()=> 'application/json'},json:async()=>reply()};};
  vm.runInNewContext(fs.readFileSync('support/static/support/contact.js','utf8'),{
    document:doc,window:{fetch,FormData:class {},addEventListener(name,fn){windowEvents[name]=fn;}},fetch,FormData:class {},location:{href:form.action}
  });
  await form.handlers.submit({preventDefault(){}});
  const summary=form.children[0], link=summary.children[1].children[0].children[0];
  assert.equal(link.textContent,'Tu mensaje: Completa el mensaje.');
  assert.equal(link.href,'#id_message');
  assert.equal(summary.attrs.role,'alert');
  assert.equal(doc.activeElement,summary,'El foco debe quedar en el resumen de errores.');
  assert.equal(field.attrs['aria-invalid'],'true');
  assert.equal(field.attrs['aria-describedby'],'id_message_helptext id_message_client_error');
  assert.equal(field.value,initialMessage,'La validación no borra el texto enviado.');
  assert.equal(nodes['support-submit'].disabled,false,'El formulario vuelve a estar disponible.');
  assert.equal(form.attrs['aria-busy'],'false');
  assert.equal(calls,1);
  return {form,field,category,nodes,windowEvents,setReply:value=>{reply=value;}};
}
(async()=>{
  await invalidSubmission('  Tu mensaje:  ');
  await invalidSubmission('Tu mensaje');
  const prefilled=await invalidSubmission('Tu mensaje:',{initialMessage:'Consulta devuelta por validación',initialCategory:'technical'});
  const initialExit={preventDefault(){this.prevented=true;}};prefilled.windowEvents.beforeunload(initialExit);
  assert.equal(initialExit.prevented,true,'También se protege el contenido devuelto por una validación del servidor.');
  const state=await invalidSubmission('Tu mensaje:');
  const warns=()=>{const event={preventDefault(){this.prevented=true;}};state.windowEvents.beforeunload(event);return !!event.prevented;};
  state.field.value='Consulta ficticia sin enviar';state.category.value='technical';state.form.handlers.input();
  assert.equal(warns(),true,'Salir con una consulta sin enviar debe advertir.');
  state.field.value='';
  assert.equal(warns(),true,'El tema seleccionado todavía cuenta como trabajo sin enviar.');
  state.category.value='';state.form.handlers.input();
  assert.equal(warns(),false,'Volver a dejar el formulario vacío debe permitir salir o cerrar sesión.');
  state.field.value='   ';
  assert.equal(warns(),false,'Los espacios por sí solos no constituyen un mensaje pendiente.');
  state.nodes.id_image.files=[{name:'ejemplo.png'}];
  assert.equal(warns(),true,'Una imagen sin enviar conserva la advertencia.');
  state.nodes.id_image.files=[];
  assert.equal(warns(),false,'Retirar la última imagen permite salir si no queda contenido.');
  state.nodes['support-check'].hidden=false;
  assert.equal(warns(),true,'Un envío sin confirmar debe protegerse aunque se borren los campos.');
  state.nodes['support-check'].hidden=true;
  state.field.value='Consulta aceptada de prueba';state.category.value='technical';state.form.handlers.input();
  let resolveReply;
  state.setReply(()=>new Promise(resolve=>{resolveReply=resolve;}));
  const pending=state.form.handlers.submit({preventDefault(){}});
  await new Promise(resolve=>setImmediate(resolve));
  state.field.value='';state.category.value='';
  assert.equal(warns(),true,'No se abandona silenciosamente un envío en curso.');
  resolveReply({ok:true,status:'accepted',message:'Envío de prueba aceptado.'});await pending;
  assert.equal(warns(),false,'Un envío aceptado ya no debe disparar la advertencia.');
  console.log('Soporte: errores, foco, borrador vacío y protección de envíos pendientes: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});
