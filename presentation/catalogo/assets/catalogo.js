import { api, salir } from "./sesion.js";

const aviso = document.querySelector("#aviso");
document.querySelector("#salir").onclick = () => salir().catch(error => { aviso.textContent = error.message; });

try {
  await api("/auth/me");
  aviso.textContent = "";
  document.querySelector("#contenido").hidden = false;
} catch (error) { aviso.textContent = error.message; }
