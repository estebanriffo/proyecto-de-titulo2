/* La voz solo se inicia por una acción explícita y vive fuera del iframe. */
(() => {
  'use strict';
  globalThis.AprendoSpeech = (synthesis, Utterance, announce, getVolume = () => 1) => {
    const stop = () => { if (synthesis) synthesis.cancel(); };
    const read = text => {
      stop();
      const volume = Math.min(1, Math.max(0, Number(getVolume()) || 0));
      if (!volume) {
        announce('El volumen de lectura está en cero. Puedes aumentarlo en Configuración.');
        return false;
      }
      const voice = synthesis && synthesis.getVoices().find(v => /^es(?:-|_|$)/i.test(v.lang));
      if (!voice || !Utterance) {
        announce('No hay una voz en español disponible. Puedes continuar con el texto.');
        return false;
      }
      const utterance = new Utterance(text);
      utterance.voice = voice; utterance.lang = voice.lang; utterance.volume = volume;
      utterance.onerror = () => announce('No se pudo reproducir la voz. Puedes continuar con el texto.');
      utterance.onend = () => announce('Lectura finalizada.');
      synthesis.speak(utterance); announce('Leyendo la consigna.'); return true;
    };
    return {read, stop};
  };
})();
