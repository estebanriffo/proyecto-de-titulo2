(() => {
  'use strict';
  const data=document.getElementById('editor-preview-content');if(!data)return;
  const content=JSON.parse(data.textContent),root=document.getElementById('editor-live-preview'),selector=document.getElementById('preview-exercise');
  const assets=JSON.parse(document.getElementById('visual-catalog').textContent),urls=Object.fromEntries(Object.entries(assets).map(([k,v])=>[k,v.url]));
  const form=document.getElementById('draft-editor');
  const text=(tag,value)=>{const e=document.createElement(tag);e.textContent=value;return e;};
  const value=(name,initial)=>form.elements.namedItem(name)?.value??initial;
  const visual=(name,initial)=>{try{return JSON.parse(value(name,JSON.stringify(initial??null)));}catch{return initial;}};
  function update(){const i=Number(selector.value);const item=content.items[i];root.replaceChildren();
    root.append(text('h3',value('title',content.title)),text('p',value(`item_${i}_prompt`,item.prompt)));
    const main=visual(`item_${i}_visual`,item.visual);if(main)root.append(AprendoVisuals.render(main,urls));
    for(const collection of ['left','right','elements','categories','options'])for(const [n,entry] of (item[collection]||[]).entries()){
      const card=document.createElement('article');card.className='visual-card';card.append(text('h4',value(`item_${i}_${collection}_${n}`,entry.label)));
      const image=visual(`item_${i}_${collection}_${n}_visual`,entry.visual);if(image)card.append(AprendoVisuals.render(image,urls));root.append(card);
    }
  }
  selector.addEventListener('change',update);form.addEventListener('input',update);form.addEventListener('change',update);update();
})();
