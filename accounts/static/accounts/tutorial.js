(() => {
    "use strict";
    const panel = document.getElementById("tutorial-panel");
    if (!panel) return;
    const triggers = Array.from(document.querySelectorAll("[data-open-tutorial]"));
    const heading = document.getElementById("tutorial-title");
    const intro = document.getElementById("tutorial-intro");
    let opener = null;
    document.documentElement.dataset.tutorialTools = "true";
    const tools = document.getElementById("speech-tools");
    if (tools) { tools.hidden = false; document.documentElement.dataset.speechTools = "true"; }
    function positionBubble(bubble) {
        if (!bubble || (bubble === panel ? panel.hidden : !bubble.open)) return;
        const anchor = triggers[0]?.getBoundingClientRect();
        if (!anchor) return;
        const height = bubble.getBoundingClientRect().height;
        const center = anchor.top + anchor.height / 2;
        const top = Math.max(16, Math.min(center - height / 2, window.innerHeight - height - 16));
        bubble.style.setProperty("--tutorial-top", `${top}px`);
        bubble.style.setProperty("--tutorial-tail", `${Math.max(24, Math.min(center - top, height - 24))}px`);
    }
    const reposition = () => { positionBubble(panel); positionBubble(intro); };
    window.addEventListener("resize", reposition);
    if (typeof ResizeObserver === "function") {
        const observer = new ResizeObserver(reposition);
        [panel, intro, tools].filter(Boolean).forEach(element => observer.observe(element));
    }
    function stopReading() { window.dispatchEvent(new Event("aprendo:stop-speech")); }
    function close() {
        stopReading(); panel.hidden = true;
        triggers.forEach(button => button.setAttribute("aria-expanded", "false"));
        opener?.focus();
    }
    triggers.forEach(button => {
        button.hidden = false;
        button.addEventListener("click", () => {
            stopReading(); opener = button; panel.hidden = false;
            triggers.forEach(trigger => trigger.setAttribute("aria-expanded", "true"));
            heading.focus({preventScroll: true});
            const content = panel.querySelector(".tutorial-bubble-content");
            if (content) content.scrollTop = 0;
            positionBubble(panel);
        });
    });
    panel.querySelector("[data-close-tutorial]").addEventListener("click", close);
    document.addEventListener("keydown", event => {
        if (event.key !== "Escape" || event.defaultPrevented || document.documentElement.dataset.speechSelecting === "true") return;
        const dialog = document.querySelector("dialog[open]");
        if (dialog && dialog !== intro) return;
        if (intro?.open) { event.preventDefault(); stopReading(); intro.close(); }
        else if (!panel.hidden) { event.preventDefault(); close(); }
    });
    const claim = document.getElementById("tutorial-intro-request");
    if (!intro || !claim || typeof intro.show !== "function") return;
    let startAfterClose = false;
    intro.querySelector("[data-intro-dismiss]").addEventListener("click", () => { stopReading(); intro.close(); });
    intro.querySelector("[data-intro-start]").addEventListener("click", () => { stopReading(); startAfterClose = true; intro.close(); });
    intro.addEventListener("close", () => {
        if (startAfterClose) { startAfterClose = false; triggers[0]?.click(); }
        else triggers[0]?.focus();
    });
    window.addEventListener("pagehide", () => { startAfterClose = false; if (intro.open) intro.close(); });
    function whenReady(callback) {
        if (document.visibilityState === "hidden") {
            document.addEventListener("visibilitychange", () => whenReady(callback), {once: true}); return;
        }
        const other = document.querySelector("dialog[open]");
        if (other && other !== intro) { other.addEventListener("close", () => whenReady(callback), {once: true}); return; }
        callback();
    }
    async function requestIntro() {
        try {
            const response = await fetch(claim.dataset.url, {method: "POST", credentials: "same-origin", cache: "no-store",
                headers: {"X-CSRFToken": claim.querySelector("[name=csrfmiddlewaretoken]").value, "X-Form-User": claim.dataset.formUser, "Accept": "application/json"}});
            if (!response.ok) return;
            const data = await response.json();
            if (data.show === true && data.user_scope === claim.dataset.formUser) {
                whenReady(() => { stopReading(); intro.show(); positionBubble(intro); intro.querySelector("h2").focus(); });
            }
        } catch (_) { /* La guía sigue disponible; se podrá reintentar el aviso al volver a cargar. */ }
    }
    const begin = () => whenReady(requestIntro);
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", begin, {once: true});
    else begin();
})();
