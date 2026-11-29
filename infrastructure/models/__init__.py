# Importar todos los modelos aquí garantiza que SQLAlchemy conozca las cuatro
# tablas (y sus relaciones) apenas se use cualquiera de ellos.
from infrastructure.models import (  # noqa: F401
    cuenta_model,
    genero_model,
    pelicula_model,
    refresh_model,
    resena_model,
    usuario_model,
)
