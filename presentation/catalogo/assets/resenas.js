import { api } from "./sesion.js";

export function prepararEditor(pelicula, usuario, propia, actualizar) {
  const editor = document.querySelector("#editor");
  const form = editor.querySelector("form");
  const abrir = document.querySelector("#escribir");
  const eliminar = document.querySelector("#eliminar");
  const mensaje = document.querySelector("#estado-resena");
  editor.hidden = true;
  mensaje.textContent = "";
  form.reset();
  abrir.hidden = pelicula.anio_estreno > new Date().getFullYear();
  if (abrir.hidden) mensaje.textContent = "Podrás reseñar esta película el año de su estreno.";
  abrir.textContent = propia ? "Editar mi reseña" : "Escribir una reseña";
  eliminar.hidden = !propia;
  abrir.onclick = () => {
    if (propia) {
      for (const campo of ["titulo", "comentario", "puntuacion"]) form.elements[campo].value = propia[campo];
    }
    editor.hidden = false;
    form.elements.titulo.focus();
  };
  document.querySelector("#cancelar").onclick = () => {
    editor.hidden = true;
    abrir.focus();
  };

  async function guardar(operacion, exito) {
    if (form.inert) return;
    const ubicacion = location.hash;
    form.inert = abrir.disabled = eliminar.disabled = true;
    try {
      await operacion();
      if (location.hash !== ubicacion) return;
      await actualizar();
      if (location.hash === ubicacion) mensaje.textContent = exito;
    } catch (error) {
      if (location.hash === ubicacion) mensaje.textContent = error.message;
    } finally {
      form.inert = abrir.disabled = eliminar.disabled = false;
    }
  }

  form.onsubmit = evento => {
    evento.preventDefault();
    const datos = Object.fromEntries(new FormData(form));
    datos.titulo = datos.titulo.trim();
    datos.comentario = datos.comentario.trim();
    datos.puntuacion = Number(datos.puntuacion);
    if (!datos.titulo || datos.comentario.length < 10) {
      mensaje.textContent = "Escribe un título y un comentario de al menos 10 caracteres.";
      return;
    }
    guardar(() => propia ? api("/resenas/" + propia.id, "PUT", datos)
      : api("/resenas", "POST", { ...datos, usuario_id: usuario, pelicula_id: pelicula.id }),
      propia ? "Reseña actualizada." : "Reseña publicada.");
  };
  eliminar.onclick = () => {
    if (propia && window.confirm("¿Eliminar tu reseña de «" + pelicula.titulo + "»?")) {
      guardar(() => api("/resenas/" + propia.id, "DELETE"), "Reseña eliminada.");
    }
  };
}
