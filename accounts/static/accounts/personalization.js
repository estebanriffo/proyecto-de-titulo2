(() => {
    "use strict";

    const panel = document.getElementById("settings-panel");
    if (!panel) return;
    const form = document.getElementById("preferences-form");
    const root = document.documentElement;
    const feedback = document.getElementById("speech-feedback");
    const status = document.getElementById("preferences-status");
    const storageKey = `aamr-preferences-v1-${panel.dataset.preferencesScope}`;
    const defaults = {
        font: "default", textSize: 100, palette: "original",
        headerColor: "#ffffff", bodyColor: "#eef4f8", footerColor: "#ffffff",
        voiceVolume: 80, activityVolume: 80,
        textColor: "#000000", customText: false, readingSpacing: false, simplePresentation: false, reduceMotion: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false,
    };
    const palettes = {
        original: ["#ffffff", "#eef4f8", "#ffffff"],
        ocean: ["#dcebf7", "#f1f7fc", "#193f70"],
        garden: ["#dceee4", "#f2f7f1", "#22635e"],
        sand: ["#efe2c7", "#fcf7ec", "#594b35"],
        night: ["#172636", "#101c28", "#172636"],
        contrast: ["#000000", "#000000", "#000000"],
    };
    const fonts = {
        default: '"Atkinson Hyperlegible Next", system-ui, sans-serif',
        arial: "Arial, sans-serif",
        verdana: "Verdana, sans-serif",
        opendyslexic: '"OpenDyslexic", Verdana, sans-serif',
    };
    let preferences = { ...defaults };
    const gameFrames = "iframe.activity-player, iframe#godot-frame";
    window.AprendoPersonalization = Object.freeze({voiceVolume: () => preferences.voiceVolume / 100});

    function numberInRange(value, minimum, maximum, fallback) {
        return typeof value === "number" && Number.isFinite(value)
            ? Math.min(maximum, Math.max(minimum, value)) : fallback;
    }

    function restore() {
        try {
            const saved = JSON.parse(sessionStorage.getItem(storageKey));
            if (!saved || typeof saved !== "object") return;
            if (Object.hasOwn(fonts, saved.font)) preferences.font = saved.font;
            if (Object.hasOwn(palettes, saved.palette) || saved.palette === "custom") {
                preferences.palette = saved.palette;
            }
            for (const key of ["headerColor", "bodyColor", "footerColor", "textColor"]) {
                if (typeof saved[key] === "string" && /^#[0-9a-f]{6}$/i.test(saved[key])) {
                    preferences[key] = saved[key];
                }
            }
            for (const key of ["customText", "readingSpacing", "reduceMotion", "simplePresentation"]) {
                if (typeof saved[key] === "boolean") preferences[key] = saved[key];
            }
            preferences.textSize = numberInRange(saved.textSize, 50, 300, 100);
            preferences.voiceVolume = numberInRange(saved.voiceVolume, 0, 100, 80);
            preferences.activityVolume = numberInRange(saved.activityVolume, 0, 100, 80);
        } catch {
            status.textContent = "Puedes personalizar la página. Este navegador no pudo recuperar las preferencias.";
        }
    }

    function luminance(hex) {
        const channels = hex.match(/[0-9a-f]{2}/gi).map(channel => {
            const value = parseInt(channel, 16) / 255;
            return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
        });
        const luminance = channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
        return luminance;
    }
    function contrast(a, b) {
        const values = [luminance(a), luminance(b)].sort((x, y) => y - x);
        return (values[0] + .05) / (values[1] + .05);
    }
    function foreground(hex) {
        return contrast(hex, "#000000") > contrast(hex, "#ffffff") ? "#000000" : "#ffffff";
    }

    function sendVolume(frame) {
        frame.contentWindow?.postMessage({
            type: "aamr:set-volume", volume: preferences.activityVolume / 100,
        }, "*");
    }

    function apply() {
        root.dataset.personalized = "true";
        root.style.setProperty("--reading-font", fonts[preferences.font]);
        root.dataset.simplePresentation = String(preferences.simplePresentation);
        root.dataset.readingSpacing = String(preferences.readingSpacing);
        root.dataset.reduceMotion = String(preferences.reduceMotion);
        root.dataset.highContrast = String(preferences.palette === "contrast");
        root.style.fontSize = `${preferences.textSize}%`;
        for (const region of ["header", "body", "footer"]) {
            const color = preferences[`${region}Color`];
            root.style.setProperty(`--personal-${region}`, color);
            root.style.setProperty(`--personal-${region}-text`, foreground(color));
        }
        const adequate = contrast(preferences.textColor, preferences.bodyColor) >= 4.5;
        if (preferences.customText && adequate) root.style.setProperty("--personal-body-text", preferences.textColor);
        document.getElementById("contrast-status").textContent = preferences.customText && !adequate
            ? "Tu combinación no alcanza 4,5 a 1. Se aplicó automáticamente texto negro o blanco. Elige otro color si lo prefieres."
            : "Contraste del texto del cuerpo: " + contrast(preferences.customText ? preferences.textColor : foreground(preferences.bodyColor), preferences.bodyColor).toFixed(2) + " a 1. Las tarjetas mantienen su propia combinación accesible.";
        for (const key of Object.keys(defaults)) {
            const control = form.elements.namedItem(key);
            if (control.type === "checkbox") control.checked = preferences[key];
            else control.value = preferences[key];
        }
        form.querySelectorAll("[data-color-key]").forEach(control => { control.value = preferences[control.dataset.colorKey]; control.removeAttribute("aria-invalid"); });
        for (const [key, id] of [["textSize", "text-size-value"], ["voiceVolume", "voice-volume-value"], ["activityVolume", "activity-volume-value"]]) {
            document.getElementById(id).value = `${preferences[key]} %`;
        }
        document.querySelectorAll("audio, video").forEach(media => {
            media.volume = preferences.activityVolume / 100;
        });
        document.querySelectorAll(gameFrames).forEach(sendVolume);
        if (preferences.voiceVolume === 0) window.dispatchEvent(new Event("aprendo:stop-speech"));
    }

    function save() {
        try {
            sessionStorage.setItem(storageKey, JSON.stringify(preferences));
            status.textContent = "Cambios guardados para esta sesión del navegador.";
        } catch {
            status.textContent = "Los cambios se aplican a esta página. El navegador no permite guardarlos.";
        }
    }

    function stopSpeech() {
        window.dispatchEvent(new Event("aprendo:stop-speech"));
    }

    document.getElementById("stop-all-reading").addEventListener("click", () => {
        stopSpeech();
        feedback.textContent = "Lecturas detenidas.";
    });
    document.querySelectorAll("[data-open-settings]").forEach(button => {
        button.hidden = false;
        button.addEventListener("click", () => {
            panel.showModal();
            button.setAttribute("aria-expanded", "true");
        });
    });
    panel.addEventListener("close", () => {
        document.querySelectorAll("[data-open-settings]").forEach(button => button.setAttribute("aria-expanded", "false"));
    });
    panel.querySelector("[data-close-settings]").addEventListener("click", () => panel.close());
    panel.addEventListener("click", event => {
        const bounds = panel.getBoundingClientRect();
        if (event.target === panel && (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom)) panel.close();
    });
    form.addEventListener("submit", event => {
        event.preventDefault();
        if (form.checkValidity()) panel.close();
        else form.reportValidity();
    });
    form.addEventListener("input", event => {
        if (event.target.dataset.colorKey) {
            if (/^#[0-9a-f]{6}$/i.test(event.target.value.trim())) updateColor(event);
            return;
        }
        const { name, value } = event.target;
        if (!Object.hasOwn(defaults, name)) return;
        preferences[name] = event.target.type === "checkbox" ? event.target.checked : event.target.type === "range" ? Number(value) : value;
        if (name === "palette") {
            if (Object.hasOwn(palettes, value)) {
                [preferences.headerColor, preferences.bodyColor, preferences.footerColor] = palettes[value];
            }
        } else if (["headerColor", "bodyColor", "footerColor"].includes(name)) {
            preferences.palette = "custom";
        }
        if (name === "voiceVolume") {
            stopSpeech();
            feedback.textContent = "Volumen actualizado. Usa el botón lateral para elegir el texto que quieres escuchar.";
        }
        apply();
        save();
    });
    function updateColor(event) {
        const key = event.target.dataset.colorKey;
        if (!["headerColor", "bodyColor", "footerColor", "textColor"].includes(key)) return;
        const value = event.target.value.trim();
        if (!/^#[0-9a-f]{6}$/i.test(value)) {
            event.target.setAttribute("aria-invalid", "true");
            status.textContent = "Usa # y seis caracteres del 0 al 9 o de la A a la F, por ejemplo #193f70. El color anterior se conserva.";
            return;
        }
        event.target.removeAttribute("aria-invalid");
        preferences[key] = value;
        if (key !== "textColor") preferences.palette = "custom";
        apply(); save();
    }
    form.addEventListener("change", updateColor);
    form.addEventListener("focusout", updateColor);
    document.getElementById("reset-preferences").addEventListener("click", () => {
        stopSpeech();
        preferences = { ...defaults };
        apply();
        save();
    });
    window.addEventListener("message", event => {
        if (event.data?.type !== "aamr:audio-ready") return;
        const frame = Array.from(document.querySelectorAll(gameFrames)).find(frame => frame.contentWindow === event.source);
        if (frame) sendVolume(frame);
    });
    document.querySelectorAll(gameFrames).forEach(frame => frame.addEventListener("load", () => sendVolume(frame)));
    document.addEventListener("play", event => {
        if (event.target instanceof HTMLMediaElement) event.target.volume = preferences.activityVolume / 100;
    }, true);
    window.addEventListener("pageshow", event => {
        if (event.persisted) {
            restore();
            apply();
        }
    });
    window.addEventListener("pagehide", stopSpeech);
    restore();
    apply();
})();
