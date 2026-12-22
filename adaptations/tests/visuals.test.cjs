const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node{constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.dataset={};this.classList={add:()=>{}};}append(...nodes){this.children.push(...nodes);}setAttribute(k,v){this.attrs[k]=v;}addEventListener(){}}
const context={window:{},document:{createElement:tag=>new Node(tag),createElementNS:(_,tag)=>new Node(tag),getElementById:()=>null},Set,Array,Object};
vm.createContext(context);vm.runInContext(fs.readFileSync('adaptations/static/adaptations/visual-renderer.js','utf8'),context);
const {render,cells}=context.window.AprendoVisuals;
const count=node=>(Object.hasOwn(node.attrs||{},'data-token')?1:0)+(node.children||[]).reduce((n,child)=>n+count(child),0);
const tokens={kind:'tokens',count:3,shape:'circle',layout:'row',rows:1,columns:16,fill:'#164F89',description:'Fichas.'};
assert.equal(count(render(tokens,{},false)),3);
assert.equal(count(render({...tokens,count:0},{},false)),0);
const positions=[];for(let row=0;row<3;row++)for(let column=0;column<3;column++)if(row!==1||column!==1)positions.push({row,column});
assert.equal(count(render({...tokens,count:8,layout:'positions',rows:3,columns:3,positions},{},false)),8);
assert.equal(count(render({kind:'sequence',description:'Secuencia.',frames:[1,2,3].map(i=>({label:'Figura '+i,visual:{...tokens,count:i}}))},{},false)),6);
// Al recorrer solo los botones, cada ampliación identifica la figura que abre.
const buttons=node=>[...(node.tag==='button'?[node]:[]),...node.children.flatMap(buttons)];
const namedSequence=render({kind:'sequence',description:'Secuencia de una a tres fichas.',frames:[1,2,3].map(i=>({label:'Figura '+i,visual:{...tokens,count:i,description:`Grupo de ${i} fichas.`}}))});
const zoomNames=buttons(namedSequence).map(button=>button.attrs['aria-label']||button.textContent);
assert.equal(new Set(zoomNames).size,4,'Las ampliaciones de una secuencia deben poder distinguirse por su nombre accesible.');
assert.ok(zoomNames.every(name=>name.startsWith('Ampliar figura')),'El nombre accesible incluye el texto visible del botón.');
assert.ok(zoomNames.some(name=>name.includes('Grupo de 2 fichas.')),'La cantidad se identifica antes de abrir la figura.');
assert.ok(buttons(render({kind:'image',resource_key:'imagen',description:'Tablero con el centro vacío.'}))[0].attrs['aria-label'].includes('Tablero con el centro vacío.'));
// La anchura crece con las columnas; una figura pequeña no se estira hasta
// ocupar el mismo ancho que otra con más fichas.
const drawing=node=>node.tag==='svg'?node:node.children.map(drawing).find(Boolean);
const scale=visual=>{
  const attrs=drawing(render(visual,{},false)).attrs;
  const width=Number(attrs.style?.match(/([\d.]+)em/)?.[1]);
  const viewWidth=Number(attrs.viewBox.split(' ')[2]);
  assert.ok(Number.isFinite(width)&&width>0);
  return width/viewWidth;
};
const scales=[1,2,3].map(n=>scale({...tokens,count:n}));
assert.equal(new Set(scales).size,1,'El diámetro debe ser igual en las tres etapas.');
assert.equal(scale({...tokens,count:6,layout:'grid',rows:2,columns:3}),scales[0],
  'La misma ficha mantiene su escala al pasar de una fila a una cuadrícula.');
assert.deepEqual(JSON.parse(JSON.stringify(cells({...tokens,count:4,layout:'grid',columns:2}))),[{row:0,column:0},{row:0,column:1},{row:1,column:0},{row:1,column:1}]);
console.log('Figuras HTML: conteo, cero, cuadrícula, secuencia y centro vacío: OK');
