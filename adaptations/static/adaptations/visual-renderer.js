/* Figuras deterministas: datos validados, sin HTML/SVG recibido del usuario. */
(() => {
  'use strict';
  const ns='http://www.w3.org/2000/svg';
  const element=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
  const svg=(tag,attrs)=>{const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));return e;};
  const cells=v=>v.layout==='positions'?v.positions:Array.from({length:v.count},(_,i)=>({row:v.layout==='row'?0:Math.floor(i/v.columns),column:v.layout==='row'?i:i%v.columns}));
  const render=(v,urls={},enlarge=true)=>{
    const figure=element('figure');figure.className='visual-figure';
    if(!v)return figure;
    if(v.kind==='sequence'){
      const frames=element('ol');frames.className='visual-sequence';
      for(const frame of v.frames){const li=element('li');li.append(element('p',frame.label),render(frame.visual,urls,enlarge));frames.append(li);}figure.append(frames);
    }else if(v.kind==='tokens'){
      const positions=cells(v), cols=v.layout==='row'?Math.max(1,v.count):v.columns;
      const rows=v.layout==='row'?1:v.rows;
      const drawing=svg('svg',{viewBox:`0 0 ${cols*32} ${rows*32}`,role:'img','aria-label':v.description});
      // La celda conserva su tamaño entre etapas: cambia la cantidad de
      // fichas, no su diámetro. El CSS reduce solo si falta espacio.
      drawing.setAttribute('style',`--visual-width: ${cols*3}em`);
      drawing.classList.add('visual-tokens');
      for(const cell of positions){const x=cell.column*32+16,y=cell.row*32+16;
        const attrs={fill:v.fill||'#164F89',stroke:'currentColor','stroke-width':1.5};
        const token=v.shape==='square'?svg('rect',{...attrs,x:x-11,y:y-11,width:22,height:22}):v.shape==='triangle'?
          svg('polygon',{...attrs,points:`${x},${y-12} ${x+12},${y+11} ${x-12},${y+11}`}):svg('circle',{...attrs,cx:x,cy:y,r:11});
        token.setAttribute('data-token','');drawing.append(token);
      }figure.append(drawing);
      if(v.count===0)figure.append(element('p','Sin fichas.'));
    }else if(v.kind==='image'){
      const image=element('img');image.alt=v.description;image.loading='lazy';image.decoding='async';image.className='visual-image';
      const url=urls[v.resource_key];
      if(url){image.src=url;image.addEventListener('error',()=>{image.dataset.failed='true';figure.append(element('p','No se pudo cargar la imagen. Actualiza la página antes de responder.'));document.dispatchEvent(new Event('aprendo:visual-error'));});}
      else{image.alt='Recurso no disponible. '+v.description;image.dataset.failed='true';}
      figure.append(image);
    }
    const caption=element('figcaption',v.description);figure.append(caption);
    if(enlarge){const button=element('button','Ampliar figura');button.type='button';
      button.setAttribute('aria-label',`Ampliar figura: ${v.description}`);
      button.addEventListener('click',()=>{
      const dialog=element('dialog');dialog.className='visual-dialog';dialog.setAttribute('aria-label','Figura ampliada');const close=element('button','Cerrar figura');close.type='button';
      dialog.append(close,render(v,urls,false));document.body.append(dialog);close.onclick=()=>dialog.close();
      dialog.addEventListener('close',()=>{dialog.remove();button.focus();});dialog.showModal();close.focus();
    });figure.append(button);}
    return figure;
  };
  const refs=(item)=>{const result=new Set();const scan=v=>{if(!v)return;if(v.kind==='image')result.add(v.resource_key);if(v.kind==='sequence')v.frames.forEach(f=>scan(f.visual));};
    scan(item.visual);for(const key of ['left','right','elements','categories','options'])(item[key]||[]).forEach(e=>scan(e.visual));return result;};
  const resources=async packet=>{const result=[];let total=0;
    for(const key of refs(packet.item)){const url=packet.visual_urls[key],meta=packet.visual_assets[key];if(!url||!meta)throw Error('Imagen no autorizada.');
      const response=await fetch(url,{credentials:'same-origin'});if(!response.ok)throw Error('No se pudo cargar una imagen.');
      const data=new Uint8Array(await response.arrayBuffer());total+=data.length;
      if(data.length>524288||total>4194304)throw Error('El ejercicio supera el presupuesto de imágenes.');
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),x=>x.toString(16).padStart(2,'0')).join('');
      if(hash!==meta.sha256)throw Error('La imagen no coincide con la revisión.');
      let binary='';for(let i=0;i<data.length;i+=8192)binary+=String.fromCharCode(...data.subarray(i,i+8192));
      result.push({version:1,resource_key:key,sha256:hash,data:btoa(binary)});
    }return result;
  };
  window.AprendoVisuals=Object.freeze({render,cells,resources});
  const packetElement=document.getElementById('activity-packet');
  if(packetElement){const packet=JSON.parse(packetElement.textContent);
    if(packet.schema_version===2){const board=element('section');board.className='visual-board';board.setAttribute('aria-label','Figuras del ejercicio');
      const example=document.getElementById('worked-example');if(example&&packet.worked_example_visual)example.after(render(packet.worked_example_visual,packet.visual_urls));
      if(packet.item.visual)board.append(render(packet.item.visual,packet.visual_urls));
      for(const key of ['left','right','elements','categories','options']){
        const collection=packet.item[key]||[];if(!collection.some(e=>e.visual))continue;
        const list=element('div');list.className='visual-card-list';
        const cards=new Map();
        for(const item of collection){const card=element('article');card.className='visual-card'+(item.visual?.kind==='sequence'?' visual-card-sequence':'');card.append(element('h3',item.label));if(item.visual)card.append(render(item.visual,packet.visual_urls));list.append(card);cards.set(item.id,card);}board.append(list);
        if(packet.activity_type==='ordenar'&&collection.length){const reorder=()=>{const ids=Array.from(document.querySelectorAll('#activity-form select')).map(select=>select.value);
          if(ids.length===cards.size&&new Set(ids).size===ids.length&&ids.every(id=>cards.has(id)))list.replaceChildren(...ids.map(id=>cards.get(id)));};
          document.getElementById('activity-form').addEventListener('change',reorder);document.addEventListener('click',event=>{if(event.target.closest('[data-order]'))queueMicrotask(reorder);});
        }
      }document.getElementById('activity-form').before(board);
      const submit=document.querySelector('#activity-form button[type="submit"]');
      const images=Array.from(board.querySelectorAll('img'));
      const ready=()=>{const waiting=images.some(image=>!image.complete||image.naturalWidth===0||image.dataset.failed);
        if(waiting){submit.disabled=true;submit.dataset.visualBlocked='true';}
        else if(submit.dataset.visualBlocked==='true'){submit.disabled=false;delete submit.dataset.visualBlocked;}
      };
      for(const image of images){image.loading='eager';image.addEventListener('load',ready);image.addEventListener('error',ready);}ready();
      document.getElementById('activity-form').addEventListener('submit',event=>{
        if(images.some(image=>!image.complete||image.naturalWidth===0||image.dataset.failed)){
          event.preventDefault();event.stopImmediatePropagation();document.getElementById('protocol-status').textContent='Espera a que se carguen las figuras o actualiza la página antes de responder.';
        }
      },true);
      document.addEventListener('aprendo:visual-error',()=>{document.querySelector('#activity-form button[type="submit"]').disabled=true;});
    }
  }
})();
