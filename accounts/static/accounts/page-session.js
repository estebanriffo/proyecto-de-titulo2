(() => {
    'use strict';
    const config = document.getElementById('page-session-config')?.dataset;
    if (!config?.sessionStatusUrl) return;
    const storageKey = 'aamr-page-session-v1';
    // Solo una huella opaca, nunca correos, tokens CSRF ni credenciales.
    try {
        const marker = config.pageScope || 'signed_out';
        if (localStorage.getItem(storageKey) !== marker) localStorage.setItem(storageKey, marker);
    } catch (_) { /* El foco y la consulta periódica cubren storage no disponible. */ }
    if (!config.pageScope) return;

    const root = document.documentElement;
    const lock = document.createElement('section');
    lock.id = 'session-page-lock'; lock.hidden = true;
    lock.setAttribute('aria-labelledby', 'session-page-title');
    const card = document.createElement('div'); card.className = 'session-page-message';
    const title = document.createElement('h1'); title.id = 'session-page-title'; title.tabIndex = -1;
    const message = document.createElement('p'); message.setAttribute('role', 'status');
    const retry = document.createElement('button'); retry.type = 'button'; retry.textContent = 'Volver a comprobar';
    const home = document.createElement('a'); home.href = config.homeUrl; home.textContent = 'Ir al inicio de la cuenta actual';
    const login = document.createElement('a'); login.href = config.loginUrl; login.target = '_blank'; login.rel = 'noopener';
    login.textContent = 'Iniciar sesión en otra pestaña';
    card.append(title, message, retry, home, login); lock.append(card); document.body.append(lock);
    let previousFocus = null, serial = 0, pending = null;

    function shield(heading, text, final = false) {
        if (lock.hidden) previousFocus = document.activeElement;
        root.setAttribute('data-session-page-locked', ''); lock.hidden = false;
        title.textContent = heading; message.textContent = text;
        retry.disabled = !final;
        if (final) {
            for (const dialog of document.querySelectorAll('dialog[open]')) dialog.close();
            if (!document.hidden) title.focus();
        }
        window.speechSynthesis?.cancel();
        for (const media of document.querySelectorAll('audio, video')) media.pause();
    }
    function restore() {
        root.removeAttribute('data-session-page-locked'); lock.hidden = true;
        if (previousFocus?.isConnected) previousFocus.focus();
        previousFocus = null;
    }
    async function check(mask = false) {
        if (document.hidden) return;
        pending?.abort();
        const controller = new AbortController(); pending = controller;
        const request = ++serial;
        if (mask) shield('Comprobando tu sesión', 'Espera un momento. El trabajo de esta pestaña se conserva.');
        const timer = window.setTimeout(() => controller.abort(), 8000);
        try {
            const response = await fetch(config.sessionStatusUrl, {
                credentials: 'same-origin', cache: 'no-store', headers: {Accept: 'application/json'}, signal: controller.signal,
            });
            if (request !== serial || document.hidden) return;
            if (response.status === 401 || response.status === 403) {
                shield('Esta sesión ya no está disponible', 'El contenido anterior está oculto. Inicia sesión con la cuenta de esta pestaña y vuelve a comprobar; tus cambios sin guardar se conservan.', true);
                return;
            }
            if (!response.ok) throw new Error('session');
            const current = await response.json();
            if (request !== serial || document.hidden) return;
            if (current.state !== 'ready' || typeof current.page_scope !== 'string') throw new Error('session');
            if (current.page_scope !== config.pageScope) {
                shield('La cuenta o sus permisos cambiaron', 'Esta pestaña muestra una sesión anterior y su contenido está oculto. Ve al inicio de la cuenta actual. Para recuperar el trabajo sin guardar, inicia sesión con la cuenta anterior en otra pestaña y vuelve a comprobar.', true);
                return;
            }
            restore();
        } catch (_) {
            if (request === serial && !document.hidden) shield('No se pudo comprobar la sesión', 'El contenido está oculto hasta comprobar el acceso. Tus cambios siguen en esta pestaña. Revisa la conexión y vuelve a comprobar.', true);
        } finally {
            window.clearTimeout(timer);
            if (request === serial) pending = null;
        }
    }
    function pause() {
        ++serial; pending?.abort(); pending = null;
        shield('Comprobando tu sesión', 'Al volver a esta pestaña se comprobará tu acceso. El trabajo sin guardar se conserva.');
    }
    retry.addEventListener('click', () => check(true));
    document.addEventListener('visibilitychange', () => document.hidden ? pause() : check(true));
    // focus() desde un iframe dispara este evento antes de completar el foco
    // en el control de destino. Ocultar ahora guardaría el iframe y frustraría
    // el retorno con Escape. Comprobar en la siguiente tarea conserva el destino.
    window.addEventListener('focus', () => window.setTimeout(() => check(true), 0));
    window.addEventListener('online', () => check(true));
    window.addEventListener('pagehide', pause);
    window.addEventListener('pageshow', event => { if (event.persisted) check(true); });
    window.addEventListener('storage', event => {
        if (event.key === storageKey && event.newValue !== config.pageScope) {
            pause(); if (!document.hidden) check(true);
        }
    });
    window.setInterval(() => check(), 15000);
    check();
})();
