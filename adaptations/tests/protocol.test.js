globalThis.runAprendoProtocolTests = protocol => {
  let count = 0;
  const check = (value, expected, description) => { count++; if (value !== expected) throw new Error(description); };
  const source = {}, nonce = 'a'.repeat(48);
  const packet = {protocol:'aprendo.v1',nonce,command:'ready',payload:{}};
  const event = {source,data:packet};
  check(protocol.validMessage(event,source,nonce),true,'ready válido');
  check(protocol.validMessage({...event,source:{}},source,nonce),false,'ventana ajena');
  for (const change of [{nonce:'b'.repeat(48)},{protocol:'otro'},{command:'navigate'},{url:'https://example.org'},
      {payload:null},{payload:{url:'otro'}},{payload:[]},{nonce:null}]) {
    check(protocol.validMessage({source,data:{...packet,...change}},source,nonce),false,'sobre inválido');
  }
  const cyclic = {protocol:'aprendo.v1',nonce,command:'answer',payload:{}};
  cyclic.payload.loop = cyclic;
  check(protocol.validMessage({source,data:cyclic},source,nonce),false,'ciclo');
  check(protocol.validMessage({source,data:{...packet,command:'answer',payload:{x:'x'.repeat(9000)}}},source,nonce),false,'tamaño');
  const answer = {item_id:'item_1',element_id:'oveja',selection:'animales'};
  check(protocol.validAnswer(answer,'item_1'),true,'selección válida');
  for (const change of [{item_id:'otro'},{selection:'../archivo'},{selection:2},{selection:['id_a','id_a']},
      {url:'otro'},{is_correct:true},{element_id:17},{selection:null},{selection:'animales\n'}]) {
    check(protocol.validAnswer({...answer,...change},'item_1'),false,'selección inválida');
  }
  check(protocol.validAnswer({item_id:'item_1',selection:['a','b','c'],element_id:null},'item_1'),true,'secuencia válida');
  return {tests:count,result:'ok'};
};
