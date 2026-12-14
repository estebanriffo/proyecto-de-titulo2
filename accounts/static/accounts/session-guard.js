(() => {
    "use strict";
    const config = document.getElementById?.("form-session-config")?.dataset || document.body.dataset;
    if (!config.formUser || !config.sessionStatusUrl) return;
    const prepared = new WeakSet(), busy = new WeakSet();
    function notice(form, text, needsLogin = false) {
        let box = form.querySelector("[data-session-notice]");
        if (!box) {
            box = document.createElement("div");
            box.dataset.sessionNotice = ""; box.className = "session-notice";
            box.setAttribute("role", "alert"); box.tabIndex = -1;
            form.prepend(box);
        }
        box.replaceChildren();
        const message = document.createElement("p"); message.textContent = text;
        box.append(message);
        if (needsLogin) {
            const link = document.createElement("a");
            link.href = config.loginUrl; link.target = "_blank"; link.rel = "noopener";
            link.textContent = "Iniciar sesión en otra pestaña"; box.append(link);
            const help = document.createElement("p");
            help.textContent = "Usa la misma cuenta. Después vuelve a esta pestaña y pulsa de nuevo el botón de envío. Conserva esta pestaña abierta.";
            box.append(help);
        }
        box.focus();
    }
    document.addEventListener("submit", async event => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.closest("main") ||
            form.method.toLowerCase() !== "post" || !form.querySelector("[name=csrfmiddlewaretoken]")) return;
        if (prepared.has(form)) { prepared.delete(form); return; }
        event.preventDefault();
        event.stopImmediatePropagation();
        if (busy.has(form) || form.getAttribute("aria-busy") === "true") return;
        const submitter = event.submitter;
        let handedOff = false;
        busy.add(form); form.setAttribute("aria-busy", "true");
        try {
            const response = await fetch(config.sessionStatusUrl, {
                credentials: "same-origin", cache: "no-store", headers: {"Accept": "application/json"},
            });
            if (response.status === 401) {
                notice(form, "Tu sesión terminó. El formulario no se ha enviado y tus cambios siguen en esta pestaña.", true); return;
            }
            if (!response.ok) throw new Error("access");
            const current = await response.json();
            if (current.state !== "ready" || current.user_scope !== config.formUser) {
                notice(form, "Esta pestaña pertenece a otra cuenta. Vuelve a identificarte con la cuenta con la que abriste este formulario.", true); return;
            }
            if (typeof current.csrf_token !== "string" || !/^[A-Za-z0-9]{64}$/.test(current.csrf_token)) throw new Error("token");
            form.querySelector("[name=csrfmiddlewaretoken]").value = current.csrf_token;
            form.querySelector("[data-session-notice]")?.remove();
            // El controlador del formulario administra su propio trabajo asíncrono.
            form.removeAttribute("aria-busy");
            handedOff = true;
            prepared.add(form);
            try { form.requestSubmit(submitter || undefined); }
            finally { prepared.delete(form); }
        } catch (_) {
            notice(form, "No se pudo comprobar tu sesión. El formulario no se ha enviado. Conserva esta pestaña y vuelve a intentarlo.");
        } finally {
            busy.delete(form);
            if (!handedOff) form.removeAttribute("aria-busy");
        }
    }, true);
})();
