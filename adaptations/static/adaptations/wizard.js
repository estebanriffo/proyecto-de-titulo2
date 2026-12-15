(() => {
  'use strict';
  let dirty=false;
  for(const form of document.querySelectorAll('[data-preparation-form]')){
    form.addEventListener('input',()=>{dirty=true;});
    form.addEventListener('change',()=>{dirty=true;});
    form.addEventListener('submit',()=>{dirty=false;});
  }
  window.addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue='';}});
  const form=document.querySelector('[data-generation-form]');
  if(form){
    form.addEventListener('submit',event=>{
      if(form.getAttribute('aria-busy')==='true'){event.preventDefault();return;}
      form.setAttribute('aria-busy','true');
      // Conservar el botón activo en el POST: su nombre identifica la acción.
      for(const button of form.querySelectorAll('button'))button.setAttribute('aria-disabled','true');
      const status=document.getElementById('generation-status');
      if(status)status.textContent='Solicitud en curso. Se conservará el resultado para esta preparación; espera antes de volver a generar.';
    });
    window.addEventListener('pageshow',()=>{form.removeAttribute('aria-busy');for(const b of form.querySelectorAll('button'))b.removeAttribute('aria-disabled');});
  }
})();
