let token;
let renovacion;

async function solicitar(ruta, opciones = {}) {
  const respuesta = await fetch(ruta, { credentials: "same-origin", cache: "no-store", ...opciones });
  const json = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    const error = new Error(json?.error?.message || "No se pudo completar la solicitud.");
    error.status = respuesta.status;
    throw error;
  }
  return json;
}

async function renovar() {
  renovacion ??= solicitar("/auth/refresh", { method: "POST" })
    .then(datos => { token = datos.access_token; })
    .catch(error => {
      if (error.status === 401) location.replace("/cuenta");
      throw error;
    }).finally(() => { renovacion = null; });
  return renovacion;
}

export async function api(ruta, metodo = "GET", datos) {
  if (!token) await renovar();
  const enviar = () => solicitar(ruta, {
    method: metodo,
    headers: datos ? { Authorization: "Bearer " + token, "Content-Type": "application/json" }
                   : { Authorization: "Bearer " + token },
    body: datos ? JSON.stringify(datos) : undefined,
  });
  try { return await enviar(); }
  catch (error) {
    if (error.status !== 401) throw error;
    await renovar();
    return enviar();
  }
}

export async function salir() {
  await solicitar("/auth/logout", { method: "POST" });
  location.replace("/cuenta");
}
