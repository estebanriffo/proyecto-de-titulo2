(() => {
    "use strict";
    // Los enlaces a grupos de opciones enfocan su primer control.
    document.querySelectorAll(".error-summary a").forEach(link => {
        link.addEventListener("click", event => {
            const target = document.getElementById(link.hash.slice(1));
            const control = target?.matches("input, select, textarea") ? target : target?.querySelector("input, select, textarea");
            if (control) { event.preventDefault(); control.focus(); }
        });
    });
    const summary = document.querySelector("[data-error-summary]");
    if (summary) summary.focus();
    document.querySelectorAll('input[type="password"]').forEach(input => {
        const label = Array.from(input.labels || []).map(item => item.textContent.trim()).join(" ") || "contraseña";
        const button = document.createElement("button");
        button.type = "button"; button.className = "password-toggle";
        button.textContent = "Mostrar contraseña";
        button.setAttribute("aria-label", "Mostrar contraseña: " + label);
        button.setAttribute("aria-controls", input.id); button.setAttribute("aria-pressed", "false");
        button.addEventListener("click", () => {
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            button.textContent = show ? "Ocultar contraseña" : "Mostrar contraseña";
            button.setAttribute("aria-label", button.textContent + ": " + label);
            button.setAttribute("aria-pressed", String(show));
        });
        input.after(button);
    });
    const frame = document.querySelector("[data-controlled-game]");
    const start = document.getElementById("start-game"), stop = document.getElementById("stop-game");
    if (frame && start && stop) {
        start.addEventListener("click", () => {
            frame.src = frame.dataset.src; frame.hidden = false;
            start.hidden = true; stop.hidden = false;
            document.getElementById("game-status").textContent = "Cargando actividad. Puedes detenerla en cualquier momento.";
            stop.focus();
        });
        stop.addEventListener("click", () => {
            frame.removeAttribute("src"); frame.hidden = true;
            start.hidden = false; stop.hidden = true;
            document.getElementById("game-status").textContent = "Actividad detenida. Al iniciarla de nuevo, comenzará desde el principio.";
            start.focus();
        });
    }
    // El iframe permanece aislado; solo su ventana puede solicitar devolver el foco.
    window.addEventListener("message", event => {
        if (event.data?.type !== "aamr:leave-activity") return;
        const game = Array.from(document.querySelectorAll("iframe.activity-player, iframe#godot-frame")).find(item => item.contentWindow === event.source);
        if (game) (document.getElementById("show-html") || stop)?.focus();
    });
})();
