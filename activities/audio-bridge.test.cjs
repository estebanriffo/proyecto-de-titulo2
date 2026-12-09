'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const listeners = {}, connections = [], gains = [];
class AudioNode {
  constructor(context) { this.context = context; }
  connect(destination) { connections.push([this, destination]); return destination; }
  disconnect(destination) { this.disconnected = destination; }
}
const context = {currentTime: 1, destination: {destination: true}, createGain() {
  const gain = new AudioNode(this);
  gain.gain = {value: 1, setTargetAtTime(value) { this.value = value; }};
  gains.push(gain); return gain;
}};
const posted = [];
const parent = {postMessage: message => { posted.push(message); }};
const window = {AudioNode, parent, addEventListener: (name, callback) => { listeners[name] = callback; }};
vm.runInNewContext(fs.readFileSync('activities/static/activities/audio-bridge.js', 'utf8'), {
  window, document: {querySelectorAll: () => [], addEventListener() {}}, HTMLMediaElement: class {},
});
assert.equal(posted[0].type, 'aamr:audio-ready');
listeners.keydown({key: 'Tab'});
assert.equal(posted.length, 1);
listeners.keydown({key: 'Escape'});
assert.equal(posted.at(-1).type, 'aamr:leave-activity', 'Escape permite salir del recuadro');
const first = new AudioNode(context), second = new AudioNode(context);
first.connect(context.destination); second.connect(context.destination);
assert.equal(gains.length, 1, 'Una salida maestra por contexto');
assert.equal(connections[0][1], context.destination);
assert.equal(connections[1][1], gains[0]);
listeners.message({source: {}, data: {type:'aamr:set-volume', volume:0}});
assert.equal(gains[0].gain.value, 0.8, 'Un emisor ajeno no controla el volumen');
for (const volume of [-1, 2, NaN, '0']) {
  listeners.message({source:parent, data:{type:'aamr:set-volume', volume}});
  assert.equal(gains[0].gain.value, 0.8);
}
listeners.message({source:parent, data:{type:'aamr:set-volume', volume:0}});
assert.equal(gains[0].gain.value, 0, 'Cero silencia la salida');
first.disconnect(context.destination);
assert.equal(first.disconnected, gains[0]);
listeners.message({source:parent, data:{type:'aamr:set-volume', volume:0.4}});
assert.equal(gains[0].gain.value, 0.4);
console.log('Puente de audio: origen, límites, volumen cero y salida compartida: OK');
