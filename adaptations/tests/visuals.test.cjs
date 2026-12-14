const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node{constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.classList={add:()=>{}};}append(...nodes){this.children.push(...nodes);}setAttribute(k,v){this.attrs[k]=v;}addEventListener(){}}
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
assert.deepEqual(JSON.parse(JSON.stringify(cells({...tokens,count:4,layout:'grid',columns:2}))),[{row:0,column:0},{row:0,column:1},{row:1,column:0},{row:1,column:1}]);
console.log('Figuras HTML: conteo, cero, cuadrícula, secuencia y centro vacío: OK');
