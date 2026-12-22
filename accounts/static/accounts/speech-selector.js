(() => {
    "use strict";
    const tools = document.getElementById("speech-tools");
    if (!tools) return;
    const toggle = document.getElementById("speech-toggle");
    const picker = document.getElementById("speech-picker");
    const choice = document.getElementById("speech-choice");
    const read = document.getElementById("speech-read");
    const close = document.getElementById("speech-close");
    const stop = document.getElementById("speech-stop");
    const feedback = document.getElementById("speech-feedback");
    const root = document.documentElement;
    const synthesis = window.speechSynthesis;
    const selector = "main h1, main h2, main h3, main h4, main h5, main h6, main p, main li, main dt, main dd, main blockquote, main figcaption, main label, main legend, main .helptext, footer p, footer .footer-brand, #tutorial-intro h2, #tutorial-intro p";
    const excluded = "[data-no-speech], .messages, .account-summary, .role-label, .availability, [hidden], [aria-hidden='true'], [inert], [contenteditable], a, button";
    let enabled = false, targets = [], selected = null, run = 0;

    function textFor(block) {
        const copy = block.cloneNode(true);
        copy.querySelectorAll("[aria-hidden='true'], [hidden], [data-no-speech], input, select, textarea, button, script, style").forEach(node => node.remove());
        return copy.textContent.replace(/\s+/g, " ").trim();
    }
    function eligible(block) {
        if (!block.matches(selector) || block.closest(excluded) || !block.getClientRects().length) return false;
        if (getComputedStyle(block).visibility === "hidden") return false;
        if (block.querySelector("h1, h2, h3, h4, h5, h6, p, li, label, legend, .helptext")) return false;
        const text = textFor(block);
        return !!text && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(text) && !/^(estudiante|docente|administrador|próximamente|sesión iniciada|tu cuenta)$/i.test(text);
    }
    function choose(block) {
        selected?.classList.remove("speech-selected");
        selected = block;
        selected?.classList.add("speech-selected");
        choice.value = String(targets.indexOf(block));
    }
    function refresh() {
        const previous = selected;
        targets.forEach(block => block.classList.remove("speech-candidate", "speech-selected"));
        targets = Array.from(document.querySelectorAll(selector)).filter(eligible);
        choice.replaceChildren();
        targets.forEach((block, index) => {
            block.classList.add("speech-candidate");
            const option = document.createElement("option");
            option.value = String(index);
            option.textContent = `${index + 1}. ${textFor(block).slice(0, 160)}`;
            choice.append(option);
        });
        read.disabled = choice.disabled = !targets.length;
        choose(targets.includes(previous) ? previous : (targets[0] || null));
    }
    function stopSpeech() {
        run += 1;
        const wasReading = read.hasAttribute("aria-busy");
        synthesis?.cancel();
        stop.hidden = !enabled;
        read.removeAttribute("aria-busy");
        if (wasReading) feedback.textContent = "Lectura detenida.";
    }
    function setMode(active, returnFocus = false) {
        enabled = active;
        root.dataset.speechSelecting = String(active);
        toggle.setAttribute("aria-pressed", String(active));
        picker.hidden = !active;
        stop.hidden = !active;
        if (active) {
            refresh();
            feedback.textContent = targets.length ? "Selección activada. Pulsa un texto o elígelo en la lista para escucharlo." : "No hay textos disponibles para leer en esta página.";
        } else {
            window.dispatchEvent(new Event("aprendo:stop-speech"));
            targets.forEach(block => block.classList.remove("speech-candidate", "speech-selected"));
            targets = []; selected = null; choice.replaceChildren();
            feedback.textContent = "Selección y lectura terminadas.";
            if (returnFocus) toggle.focus();
        }
    }
    function chunksFor(text) {
        const chunks = [];
        while (text.length > 180) {
            const split = text.lastIndexOf(" ", 180);
            const length = split > 0 ? split : 180;
            chunks.push(text.slice(0, length)); text = text.slice(length).trim();
        }
        if (text) chunks.push(text);
        return chunks;
    }
    function speak(block) {
        window.dispatchEvent(new Event("aprendo:stop-speech"));
        if (!synthesis || typeof SpeechSynthesisUtterance === "undefined") {
            feedback.textContent = "La lectura en voz alta no está disponible en este navegador."; return;
        }
        const volume = window.AprendoPersonalization?.voiceVolume() ?? .8;
        if (volume <= 0) {
            feedback.textContent = "El volumen de lectura está en cero. Puedes aumentarlo en Configuración."; return;
        }
        const chunks = chunksFor(textFor(block));
        const current = run;
        if (!chunks.length) return;
        stop.hidden = false;
        read.setAttribute("aria-busy", "true");
        feedback.textContent = "Leyendo el texto elegido. Puedes detenerlo con el botón lateral o con Escape.";
        function next() {
            if (current !== run) return;
            if (!chunks.length) { stopSpeech(); feedback.textContent = "Lectura finalizada. Puedes elegir otro texto."; return; }
            const utterance = new SpeechSynthesisUtterance(chunks.shift());
            const spanish = synthesis.getVoices().filter(voice => voice.lang.toLowerCase().startsWith("es"));
            const voice = spanish.find(voice => voice.localService) || spanish[0];
            if (voice) utterance.voice = voice;
            utterance.lang = voice?.lang || "es-CL"; utterance.volume = volume; utterance.rate = .95;
            utterance.onend = next;
            utterance.onerror = event => {
                if (current !== run) return;
                stopSpeech(); feedback.textContent = ["canceled", "interrupted"].includes(event.error) ? "Lectura detenida." : "No se pudo reproducir la voz. Comprueba las voces y el audio de tu navegador.";
            };
            synthesis.speak(utterance);
        }
        next();
    }
    toggle.addEventListener("click", () => {
        if (!synthesis || typeof SpeechSynthesisUtterance === "undefined") {
            feedback.textContent = "La lectura en voz alta no está disponible en este navegador."; return;
        }
        setMode(!enabled);
        if (enabled) choice.focus();
    });
    choice.addEventListener("change", () => choose(targets[Number(choice.value)] || null));
    read.addEventListener("click", () => {
        if (selected && eligible(selected)) speak(selected);
        else { refresh(); feedback.textContent = "El texto cambió. Elige de nuevo el texto que quieres escuchar."; }
    });
    stop.addEventListener("click", () => {
        window.dispatchEvent(new Event("aprendo:stop-speech"));
        feedback.textContent = "Lectura detenida."; toggle.focus();
    });
    close.addEventListener("click", () => setMode(false, true));
    document.addEventListener("click", event => {
        if (!enabled || !(event.target instanceof Element)) return;
        if (event.target.closest("[data-open-settings]")) { setMode(false); return; }
        if (event.target.closest("[data-no-speech], button, input, select, textarea, [contenteditable]")) return;
        let block = event.target;
        while (block && !eligible(block)) block = block.parentElement;
        if (!block) return;
        // Solo en modo selección: pulsar el texto no navega ni cambia casillas.
        event.preventDefault(); event.stopImmediatePropagation();
        refresh(); choose(block); speak(block);
    }, true);
    document.addEventListener("keydown", event => {
        if (!enabled || event.key !== "Escape" || document.getElementById("settings-panel")?.open) return;
        event.preventDefault(); setMode(false, true);
    });
    window.addEventListener("aprendo:stop-speech", stopSpeech);
    window.addEventListener("pagehide", stopSpeech);
    tools.hidden = false;
    root.dataset.speechTools = "true";
})();
