/* La voz solo se inicia por una acción explícita y vive fuera del iframe. */
(() => {
  'use strict';
  globalThis.AprendoSpeech = (synthesis, Utterance, announce) => {
    const stop = () => { if (synthesis) synthesis.cancel(); };
    const read = text => {
      stop();
      const voice = synthesis && synthesis.getVoices().find(v => /^es(?:-|_|$)/i.test(v.lang));
      if (!voice || !Utterance) {
        announce('No hay una voz en español disponible. Puedes continuar con el texto.');
        return false;
      }
      const utterance = new Utterance(text);
      utterance.voice = voice; utterance.lang = voice.lang;
      utterance.onerror = () => announce('No se pudo reproducir la voz. Puedes continuar con el texto.');
      utterance.onend = () => announce('Lectura finalizada.');
      synthesis.speak(utterance); announce('Leyendo la consigna.'); return true;
    };
    return {read, stop};
  };
})();
