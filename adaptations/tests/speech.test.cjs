'use strict';
const assert = require('node:assert/strict');
require('../static/adaptations/speech.js');
const spoken = [], messages = [];
const synthesis = {getVoices: () => [{lang:'es-CL',localService:true}],
  cancel() {}, speak(utterance) { spoken.push(utterance); }};
class Utterance { constructor(text) { this.text=text; } }
const voice = AprendoSpeech(synthesis, Utterance, text => messages.push(text));

voice.read('Primera consigna');
const first=spoken.at(-1);
voice.read('Segunda consigna');
const second=spoken.at(-1), afterSecond=messages.length;
first.onerror({error:'interrupted'});
first.onend();
assert.equal(messages.length,afterSecond,'Los eventos de la lectura anterior no cambian el estado de la nueva');
assert.equal(messages.at(-1),'Leyendo la consigna.');
voice.stop();
assert.equal(messages.at(-1),'Lectura detenida.','Detener desde otro apoyo actualiza el estado de voz');
const afterStop=messages.length;
second.onend();
second.onerror({error:'canceled'});
assert.equal(messages.length,afterStop,'Una lectura detenida no termina después como éxito o error');

voice.read('Lectura con un fallo real');
spoken.at(-1).onerror({error:'synthesis-failed'});
assert.match(messages.at(-1),/No se pudo reproducir/);
voice.read('Lectura completa');
spoken.at(-1).onend();
assert.equal(messages.at(-1),'Lectura finalizada.');
console.log('Voz de actividad: sustitución, detención compartida, eventos tardíos, fallo y finalización: OK');
