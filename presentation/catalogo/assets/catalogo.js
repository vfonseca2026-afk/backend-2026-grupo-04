import { api, salir } from "./sesion.js";

import { prepararEditor } from "./resenas.js";

const $ = selector => document.querySelector(selector);
const aviso = $("#aviso");
let identidad;
let version = 0;

function nodo(tag, texto, clase) {
  const elemento = document.createElement(tag);
  elemento.textContent = texto;
  if (clase) elemento.className = clase;
  return elemento;
}

function informar(error) {
  aviso.textContent = error.message || "No se pudo conectar con CineDB.";
}

function enlace(texto, cambios) {
  const destino = new URLSearchParams(location.hash.slice(1));
  for (const [clave, valor] of Object.entries(cambios)) {
    if (valor) destino.set(clave, valor);
    else destino.delete(clave);
  }
  const a = nodo("a", texto);
  a.href = "#" + destino;
  return a;
}

function paginar(contenedor, datos, clave) {
  contenedor.replaceChildren();
  if (datos.total_paginas < 2) return;
  if (datos.pagina > 1) contenedor.append(enlace("← Anterior", { [clave]: datos.pagina - 1 }));
  contenedor.append(nodo("span", datos.pagina + " de " + datos.total_paginas));
  if (datos.pagina < datos.total_paginas) contenedor.append(enlace("Siguiente →", { [clave]: datos.pagina + 1 }));
}

const fondos = ["ruta", "ciudad", "valle", "mar", "bosque", "cielo"];
const carteles = {"Horizonte lejano":"cielo", "Camino al norte":"ruta", "Ciudad de sombras":"ciudad",
  "Días de verano":"valle", "El secreto del puerto":"mar", "La última estación":"bosque"};

function poster(pelicula) {
  const bloque = nodo("div", "", "poster");
  bloque.setAttribute("aria-hidden", "true");
  const foto = document.createElement("img");
  foto.alt = "";
  foto.loading = "lazy";
  foto.src = "/catalogo/recursos/" + (Object.hasOwn(carteles, pelicula.titulo)
    ? carteles[pelicula.titulo] : fondos[pelicula.id % fondos.length]) + ".jpg";
  bloque.append(foto, nodo("strong", pelicula.titulo));
  return bloque;
}

async function cartelera(params, turno) {
  const titulo = params.get("q") || "";
  $("#buscar").elements.titulo.value = titulo;
  const consulta = new URLSearchParams({ pagina: params.get("p") || 1, limite: 12 });
  if (titulo) consulta.set("titulo", titulo);
  const datos = await api("/peliculas?" + consulta);
  if (turno !== version) return;
  $("#peliculas").replaceChildren(...datos.items.map(p => {
    const a = enlace("", { pelicula: p.id, r: null });
    a.className = "tarjeta";
    a.append(poster(p), nodo("h2", p.titulo), nodo("small", p.anio_estreno + " · " + p.duracion_min + " min · " + p.clasificacion));
    return a;
  }));
  $("#resultados").textContent = datos.total ? datos.total + (datos.total === 1 ? " película" : " películas") : "No hay películas que coincidan con tu búsqueda.";
  paginar($("#paginas"), datos, "p");
  $("#cartelera").hidden = false;
}

function tarjetaResena(resena) {
  const articulo = nodo("article", "", "critica");
  const propia = resena.usuario_id === identidad.usuario_id;
  const fecha = new Date(resena.fecha).toLocaleDateString("es-CL");
  articulo.append(nodo("span", "★ " + resena.puntuacion + " / 10", "nota"), nodo("h3", resena.titulo),
    nodo("p", resena.comentario), nodo("small", (propia ? "Tu reseña" : "Usuario " + resena.usuario_id) + " · " + fecha));
  return articulo;
}

async function ficha(params, turno) {
  const id = encodeURIComponent(params.get("pelicula"));
  const pagina = encodeURIComponent(params.get("r") || 1);
  const [pelicula, resenas, propias] = await Promise.all([
    api("/peliculas/" + id), api("/peliculas/" + id + "/resenas?limite=10&pagina=" + pagina),
    api("/resenas?limite=1&pelicula_id=" + id + "&usuario_id=" + identidad.usuario_id),
  ]);
  if (turno !== version) return;
  if (resenas.pagina > Math.max(1, resenas.total_paginas)) {
    location.replace(enlace("", { r: resenas.total_paginas || null }).href);
    return;
  }
  $("#volver").href = enlace("", { pelicula: null, r: null }).href;
  $("#titulo").textContent = pelicula.titulo;
  $("#arte").replaceChildren(poster(pelicula));
  $("#metadatos").textContent = [pelicula.anio_estreno, pelicula.duracion_min + " min", pelicula.clasificacion].join(" · ");
  $("#sinopsis").textContent = pelicula.sinopsis;
  $("#director").textContent = "Dirección · " + pelicula.director;
  $("#resenas").replaceChildren(...resenas.items.map(tarjetaResena));
  if (!resenas.total) $("#resenas").append(nodo("p", "Todavía no hay reseñas de esta película."));
  paginar($("#paginas-resenas"), resenas, "r");
  prepararEditor(pelicula, identidad.usuario_id, propias.items[0], pintar);
  $("#ficha").hidden = false;
}

async function pintar() {
  const turno = ++version;
  const params = new URLSearchParams(location.hash.slice(1));
  $("#cartelera").hidden = $("#ficha").hidden = true;
  aviso.textContent = "Cargando…";
  try {
    if (params.has("pelicula")) await ficha(params, turno);
    else await cartelera(params, turno);
    if (turno === version) aviso.textContent = "";
  } catch (error) { if (turno === version) informar(error); }
}

$("#buscar").onsubmit = evento => {
  evento.preventDefault();
  const params = new URLSearchParams();
  const titulo = evento.target.elements.titulo.value.trim();
  if (titulo) params.set("q", titulo);
  location.hash = params.toString();
};
$("#salir").onclick = () => salir().catch(informar);

try {
  identidad = await api("/auth/me");
  window.addEventListener("hashchange", pintar);
  await pintar();
} catch (error) { informar(error); }
