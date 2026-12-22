(() => {
  "use strict";
  const form = document.getElementById("support-contact-form");
  if (!form || !window.fetch || !window.FormData) return;
  const send = document.getElementById("support-submit");
  const check = document.getElementById("support-check");
  const live = document.getElementById("support-live");
  const image = document.getElementById("id_image");
  const preview = document.getElementById("support-preview");
  const dialog = document.getElementById("support-success");
  const token = document.getElementById("id_request_token");
  function hasDraft() {
    return Boolean(form.elements.namedItem("category")?.value ||
      form.elements.namedItem("message")?.value.trim() || image.files?.length);
  }
  let busy = false, dirty = hasDraft(), blob = null;
  function clearPreview() {
    if (blob) URL.revokeObjectURL(blob);
    blob = null; preview.hidden = true; preview.querySelector("img").removeAttribute("src");
  }
  image.addEventListener("change", () => {
    clearPreview(); dirty = true;
    const file = image.files[0];
    if (!file) return;
    document.getElementById("support-image-name").textContent = file.name;
    blob = URL.createObjectURL(file); preview.querySelector("img").src = blob; preview.hidden = false;
  });
  document.getElementById("support-remove-image").addEventListener("click", () => {
    image.value = ""; clearPreview(); dirty = true; image.focus();
  });
  form.addEventListener("input", () => { dirty = true; });
  window.addEventListener("beforeunload", event => {
    if (busy || !check.hidden || (dirty && hasDraft())) { event.preventDefault(); event.returnValue = ""; }
  });
  function close() { dialog.close(); send.focus(); }
  document.getElementById("support-close").addEventListener("click", close);
  dialog.addEventListener("close", () => { send.focus(); });
  function openSuccess() {
    if (!dialog.open && dialog.showModal) dialog.showModal();
    else if (!dialog.showModal) live.textContent = "Tu mensaje se envió correctamente al correo de soporte.";
  }
  if (dialog.dataset.open === "true") { dirty = false; openSuccess(); }
  function errors(data) {
    form.querySelectorAll("[data-client-error], [data-error-summary], .form-field .errorlist").forEach(el => el.remove());
    form.querySelectorAll("[aria-invalid]").forEach(el => el.removeAttribute("aria-invalid"));
    form.querySelectorAll("[aria-describedby]").forEach(el => {
      const ids = el.getAttribute("aria-describedby").split(" ").filter(id => document.getElementById(id));
      if (ids.length) el.setAttribute("aria-describedby", ids.join(" ")); else el.removeAttribute("aria-describedby");
    });
    if (!data || !Object.keys(data).length) return;
    const summary = document.createElement("div"); summary.className = "error-summary";
    summary.dataset.clientError = ""; summary.setAttribute("role", "alert"); summary.tabIndex = -1;
    const title = document.createElement("h2"); title.textContent = "Revisa el formulario"; summary.append(title);
    const list = document.createElement("ul");
    Object.entries(data).forEach(([name, messages]) => {
      const field = form.elements.namedItem(name);
      const text = messages.map(item => item.message).join(" ");
      const li = document.createElement("li");
      if (field && field.type !== "hidden") {
        field.setAttribute("aria-invalid", "true");
        const link = document.createElement("a"); link.href = "#" + field.id;
        const label = (form.querySelector(`label[for="${field.id}"]`)?.textContent || name).trim().replace(/:\s*$/, "");
        link.textContent = label + ": " + text;
        li.append(link);
        const message = document.createElement("p"); message.id = field.id + "_client_error";
        message.dataset.clientError = ""; message.textContent = text; message.className = "errorlist";
        field.after(message);
        const descriptions = (field.getAttribute("aria-describedby") || "").split(" ").filter(id => id && !id.endsWith("_client_error"));
        field.setAttribute("aria-describedby", [...descriptions, message.id].join(" "));
      } else li.textContent = text;
      list.append(li);
    });
    summary.append(list); form.prepend(summary); summary.focus();
  }
  function busyState(value) {
    busy = value; send.disabled = value; check.disabled = value;
    send.textContent = value ? "Enviando…" : "Enviar mensaje";
    form.setAttribute("aria-busy", String(value));
  }
  function accepted(data, reset) {
    if (reset) { form.reset(); clearPreview(); }
    if (data.request_token) { token.value = data.request_token; token.defaultValue = data.request_token; }
    if (data.form_status_url) form.dataset.statusUrl = data.form_status_url;
    dirty = false; errors(null); check.hidden = true; live.textContent = data.message; openSuccess();
  }
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (busy || send.disabled) return;
    busyState(true); live.textContent = "Enviando tu mensaje…";
    const statusUrl = form.dataset.statusUrl;
    try {
      const response = await fetch(form.action || location.href, {method: "POST", body: new FormData(form),
        credentials: "same-origin", headers: {Accept: "application/json"}});
      if (!response.headers.get("Content-Type")?.includes("application/json")) throw new Error("session");
      const data = await response.json();
      if (data.ok && data.status === "accepted") accepted(data, true);
      else {
        errors(data.errors); live.textContent = data.message || "Revisa los campos indicados. Tu mensaje se conserva.";
        if (data.request_token) token.value = data.request_token;
        if (data.form_status_url) form.dataset.statusUrl = data.form_status_url;
        check.hidden = !["processing", "unknown"].includes(data.status);
        check.dataset.url = data.status_url || statusUrl;
      }
    } catch (_) {
      live.textContent = "No se pudo confirmar el envío. El mensaje podría haber sido enviado. Tu texto e imagen se conservan; comprueba el envío antes de reintentar.";
      check.hidden = false; check.dataset.url = statusUrl;
    } finally { busyState(false); }
  });
  check.addEventListener("click", async () => {
    if (busy || !check.dataset.url) return;
    check.disabled = true;
    try {
      const response = await fetch(check.dataset.url, {credentials: "same-origin", headers: {Accept: "application/json"}});
      if (response.status === 404) { live.textContent = "No hay un envío registrado con esta clave. Puedes revisar el formulario e intentar enviarlo."; return; }
      if (!response.ok) throw new Error("status");
      const data = await response.json(); live.textContent = data.message;
      if (data.ok && data.status === "accepted") accepted(data, true);
    } catch (_) { live.textContent = "No se pudo consultar el envío. Comprueba tu conexión y que sigues usando la misma cuenta. Tu texto se conserva."; }
    finally { check.disabled = false; }
  });
})();
