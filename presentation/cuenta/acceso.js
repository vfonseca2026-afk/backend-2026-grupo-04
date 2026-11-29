const aviso = document.querySelector("#aviso");
const vistas = document.querySelectorAll("[data-vista]");
const botones = document.querySelectorAll("button");

function notificar(texto, error = false) {
  aviso.textContent = texto;
  aviso.dataset.error = String(error);
  aviso.hidden = !texto;
}

function mostrar(id, mensaje = "") {
  vistas.forEach((vista) => {
    if (vista.id !== id) vista.querySelector("form")?.reset();
    vista.hidden = vista.id !== id;
  });
  notificar(mensaje);
  document.querySelector("#" + id + " h1").focus();
}

document.querySelectorAll("[data-ir]").forEach((boton) => {
  boton.addEventListener("click", () => mostrar(boton.dataset.ir));
});

async function pedir(ruta, { metodo = "POST", datos, access } = {}) {
  const headers = { Accept: "application/json" };
  if (datos) headers["Content-Type"] = "application/json";
  if (access) headers.Authorization = "Bearer " + access;
  const respuesta = await fetch(ruta, {
    method: metodo,
    headers,
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    body: datos ? JSON.stringify(datos) : undefined,
  });
  const json = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    const error = new Error(json?.error?.message || "No pudimos completar la solicitud.");
    error.status = respuesta.status;
    throw error;
  }
  return json;
}

function formulario(id, ejecutar, errores = {}) {
  document.querySelector("#form-" + id).addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    if (form.getAttribute("aria-busy") === "true") return;
    notificar("");
    form.setAttribute("aria-busy", "true");
    botones.forEach((boton) => { boton.disabled = true; });
    try {
      await ejecutar(Object.fromEntries(new FormData(form)), form);
    } catch (error) {
      const mensaje = errores[error.status] || (error.status
        ? error.message : "No pudimos conectar con CineDB. Inténtalo de nuevo.");
      notificar(mensaje, true);
    } finally {
      form.removeAttribute("aria-busy");
      botones.forEach((boton) => { boton.disabled = false; });
    }
  });
}

formulario("login", async (datos, form) => {
  const { access_token: access } = await pedir("/auth/login", { datos });
  const identidad = await pedir("/auth/me", { metodo: "GET", access });
  document.querySelector("#sesion-email").textContent = datos.email;
  document.querySelector("#sesion-rol").textContent = identidad.rol;
  document.querySelector("#sesion-id").textContent = identidad.usuario_id;
  form.reset();
  mostrar("sesion");
}, { 401: "El correo o la contraseña no son válidos, o el acceso está bloqueado temporalmente." });

formulario("registro", async (datos) => {
  await pedir("/auth/registro", { datos });
  mostrar("login", "Cuenta creada. Puedes iniciar sesión.");
  document.querySelector("#login-email").value = datos.email;
}, { 409: "El correo o el nombre de usuario ya está registrado." });

formulario("solicitar", async (datos) => {
  const respuesta = await pedir("/auth/recuperacion", { datos });
  mostrar("reset", respuesta.mensaje);
});

formulario("reset", async ({ token, password, confirmacion }) => {
  if (password !== confirmacion) {
    notificar("Las contraseñas deben coincidir.", true);
    return;
  }
  await pedir("/auth/restablecer", { datos: { token: token.trim(), password } });
  mostrar("login", "Contraseña actualizada. Inicia sesión con la nueva.");
}, { 401: "El código no es válido, ya se utilizó o venció. Puedes solicitar otro." });

formulario("salir", async () => {
  await pedir("/auth/logout");
  mostrar("login", "Sesión cerrada.");
});
