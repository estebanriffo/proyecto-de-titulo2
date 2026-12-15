(() => {
  'use strict';
  const raw=document.getElementById('visual-catalog');
  const catalog=raw?JSON.parse(raw.textContent):{};
  let nextId=0;
  const el=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
  const defaults=()=>({kind:'tokens',count:3,shape:'circle',layout:'row',rows:1,columns:16,positions:[],fill:'#164F89',description:'Grupo de fichas circulares.'});
  const urls=Object.fromEntries(Object.entries(catalog).map(([key,v])=>[key,v.url]));
  function field(parent,label,type,value,change,choices){
    const wrap=el('div'), id='visual-control-'+(++nextId), lab=el('label',label);lab.htmlFor=id;
    const input=el(type==='select'?'select':'input');input.id=id;
    if(type==='select'){for(const [val,text] of choices){const option=el('option',text);option.value=val;input.append(option);}}
    else input.type=type;
    input.value=value??'';
    if(type==='number'){input.min='0';input.max='64';input.step='1';}
    input.addEventListener('change',()=>change(type==='number'?Number(input.value):input.value));
    wrap.append(lab,input);
    const hints={'Cantidad de fichas':'Entre 0 y 64; en fila, hasta 16. En celdas se calcula al colocarlas.',
      'Filas de la cuadrícula':'Entre 1 y 16 filas. Conserva espacio para todas las fichas.',
      'Columnas de la cuadrícula':'Entre 1 y 16 columnas. Las fichas no pueden quedar fuera.',
      'Distribución':'Fila, cuadrícula o celdas individuales para conservar huecos y formas.',
      'Descripción accesible (sin revelar la solución)':'Describe lo observable, sin indicar la opción correcta ni la figura futura.'};
    if(hints[label]){const help=el('p',hints[label]);help.id=id+'-help';input.setAttribute('aria-describedby',help.id);wrap.append(help);}
    parent.append(wrap);return input;
  }
  function controls(parent,get,set,sequenceAllowed=true){
    const v=get();
    const choices=[['none','Sin figura'],['tokens','Fichas y figuras'],['image','Imagen del material']];
    if(sequenceAllowed)choices.push(['sequence','Secuencia de figuras']);
    field(parent,'Tipo de apoyo visual','select',v?.kind||'none',kind=>{
      let value=null;
      if(kind==='tokens')value=defaults();
      if(kind==='image')value={kind,resource_key:Object.keys(catalog)[0]||'',description:'Imagen del material.'};
      if(kind==='sequence')value={kind,description:'Secuencia de grupos de fichas.',frames:[1,2,3].map(i=>({label:'Figura '+i,visual:{...defaults(),count:i}}))};
      set(value,true);
    },choices);
    if(!v)return;
    field(parent,'Descripción accesible (sin revelar la solución)','text',v.description,value=>{v.description=value;set(v);});
    if(v.kind==='tokens'){
      const count=field(parent,'Cantidad de fichas','number',v.count,value=>{v.count=value;set(v);});
      if(v.layout==='positions')count.disabled=true;
      field(parent,'Forma','select',v.shape,value=>{v.shape=value;set(v);},[['circle','Círculo'],['square','Cuadrado'],['triangle','Triángulo']]);
      field(parent,'Color de las fichas','color',v.fill,value=>{v.fill=value;set(v);});
      field(parent,'Distribución','select',v.layout,value=>{v.layout=value;v.positions=[];if(value==='positions')v.count=0;set(v,true);},[['row','Fila'],['grid','Cuadrícula'],['positions','Colocar en celdas']]);
      if(v.layout!=='row'){
        for(const [key,label] of [['rows','Filas de la cuadrícula'],['columns','Columnas de la cuadrícula']]){
          const n=field(parent,label,'number',v[key],value=>{v[key]=value;set(v,true);});n.min='1';n.max='16';
        }
      }
      if(v.layout==='positions'){
        const scroll=el('div');scroll.className='visual-cell-scroll';scroll.tabIndex=0;scroll.setAttribute('aria-label','Cuadrícula de fichas, desplazable');
        const grid=el('div');grid.className='visual-cell-grid';grid.style.gridTemplateColumns=`repeat(${Math.min(16,Math.max(1,v.columns))},44px)`;
        for(let row=0;row<Math.min(16,v.rows);row++)for(let column=0;column<Math.min(16,v.columns);column++){
          const button=el('button',v.positions.some(p=>p.row===row&&p.column===column)?'●':'·');button.type='button';
          button.setAttribute('aria-label',`Fila ${row+1}, columna ${column+1}`);button.setAttribute('aria-pressed',String(button.textContent==='●'));
          button.onclick=()=>{const found=v.positions.findIndex(p=>p.row===row&&p.column===column);if(found>=0)v.positions.splice(found,1);else if(v.positions.length<64)v.positions.push({row,column});v.count=v.positions.length;set(v,true);};grid.append(button);
        }scroll.append(grid);parent.append(scroll,el('p','Conteo calculado: '+v.count));
      }
    }else if(v.kind==='image'){
      field(parent,'Imagen autorizada','select',v.resource_key,value=>{v.resource_key=value;set(v);},[['','Selecciona una imagen'],...Object.entries(catalog).map(([key,value])=>[key,value.description])]);
      if(!Object.keys(catalog).length)parent.append(el('p','Carga o selecciona imágenes en el paso Material y guarda antes de volver al editor.'));
    }else{
      v.frames.forEach((frame,index)=>{const section=el('fieldset');section.append(el('legend','Etapa '+(index+1)));
        field(section,'Nombre de la etapa','text',frame.label,value=>{frame.label=value;set(v);});
        controls(section,()=>frame.visual,(value,rebuild)=>{if(!value)return;frame.visual=value;set(v,rebuild);},false);
        if(v.frames.length>2){const remove=el('button','Quitar etapa '+(index+1));remove.type='button';remove.onclick=()=>{v.frames.splice(index,1);set(v,true);};section.append(remove);}parent.append(section);
      });
      if(v.frames.length<6){const add=el('button','Añadir etapa');add.type='button';add.onclick=()=>{v.frames.push({label:'Figura '+(v.frames.length+1),visual:defaults()});set(v,true);};parent.append(add);}
    }
  }
  for(const root of document.querySelectorAll('.visual-editor')){
    const hidden=root.querySelector('input[type=hidden]'),ui=root.querySelector('.visual-editor-controls'),preview=root.querySelector('.visual-editor-preview');
    let value;try{value=JSON.parse(hidden.value||'null');}catch{value=null;}
    const paint=()=>{preview.replaceChildren();if(value)preview.append(AprendoVisuals.render(value,urls));};
    const build=()=>{ui.replaceChildren();controls(ui,()=>value,(newValue,rebuild)=>{
      const active=document.activeElement;const activeIndex=Array.from(ui.querySelectorAll('input,select,button')).indexOf(active);
      value=newValue;hidden.value=JSON.stringify(value);hidden.dispatchEvent(new Event('input',{bubbles:true}));paint();
      if(rebuild){build();const target=ui.querySelectorAll('input,select,button')[Math.max(0,activeIndex)]||ui.querySelector('select');target?.focus();}
    });};build();paint();
  }
})();
