/* Puente del iframe: sin cookies, rutas de API, CSRF o soluciones. */
(() => {
  'use strict';
  const nonce = new URLSearchParams(location.hash.slice(1)).get('nonce');
  let callback = null;
  let readyTimer = null;
  const send = (command, payload) => parent.postMessage({protocol: 'aprendo.v1', nonce, command, payload}, '*');
  window.AprendoBridge = Object.freeze({
    bind(fn) { callback = fn; send('ready', {}); readyTimer = setInterval(() => send('ready', {}), 1000); },
    answer(json) { const payload = JSON.parse(json); send('answer', payload); }
  });
  window.addEventListener('message', event => {
    const data = event.data;
    if (event.source !== parent || !data || data.protocol !== 'aprendo.v1' || data.nonce !== nonce
        || !['content', 'result','visual_resource','viewport'].includes(data.command) || JSON.stringify(data).length > (data.command==='visual_resource'?819200:270000)) return;
    if(data.command==='viewport'){
      const p=data.payload;
      if(!p||!Number.isInteger(p.width)||!Number.isInteger(p.height)||p.width<1||p.height<1||p.width>8192||p.height>8192)return;
      const canvas=document.getElementById('canvas');
      if(!canvas)return;
      const scale=Math.min(window.devicePixelRatio||1,3);
      canvas.style.width=p.width+'px';canvas.style.height=p.height+'px';
      canvas.width=Math.round(p.width*scale);canvas.height=Math.round(p.height*scale);
      return;
    }
    if(data.command==='visual_resource'){
      const p=data.payload;
      if(!p||p.version!==1||typeof p.resource_key!=='string'||!/^[a-z][a-z0-9_]{0,39}$/.test(p.resource_key)
        ||typeof p.sha256!=='string'||!/^[a-f0-9]{64}$/.test(p.sha256)||typeof p.data!=='string'||p.data.length>700000||!/^[A-Za-z0-9+/]*={0,2}$/.test(p.data))return;
    }
    if (data.command === 'content') clearInterval(readyTimer);
    if (callback) callback(JSON.stringify(data));
  });
})();
