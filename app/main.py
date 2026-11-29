from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from presentation.error_handlers import registrar_manejadores_de_errores
from presentation.routers.auth_router import router as auth_router
from presentation.routers.cuenta_router import router as cuenta_router
from presentation.routers.genero_router import router as genero_router
from presentation.routers.pelicula_router import router as pelicula_router
from presentation.routers.resena_router import router as resena_router
from presentation.routers.salud_router import router as salud_router
from presentation.routers.usuario_router import router as usuario_router
from presentation.security.sesion_http import origenes

DESCRIPCION = """
API REST para **reseñar películas** (estilo IMDb).

Están disponibles los CRUD de Géneros, Usuarios, Películas y Reseñas.
El catálogo permite filtrar, ordenar y paginar las películas.
Las reseñas aplican reglas de usuario activo, año de estreno y publicación única
por combinación de usuario y película.

Todos los errores controlados usan la estructura:
`{"error": {"code": "...", "message": "...", "details": []}}`.

Las tablas se preparan mediante migraciones y los datos iniciales se cargan
explícitamente con `uv run python -m app.seed`.
"""

app = FastAPI(
    title="API de Reseñas de Películas",
    version="0.1.0",
    description=DESCRIPCION,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
registrar_manejadores_de_errores(app)

app.include_router(salud_router)
app.include_router(auth_router)
app.include_router(genero_router)
app.include_router(usuario_router)
app.include_router(pelicula_router)
app.include_router(resena_router)

app.include_router(cuenta_router)
app.mount(
    "/catalogo/recursos",
    StaticFiles(
        directory=Path(__file__).resolve().parents[1] / "presentation/catalogo/assets"
    ),
    name="recursos_catalogo",
)
