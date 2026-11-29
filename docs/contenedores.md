# Entorno local con Docker

Desde una copia limpia, copia `.env.example` a `.env` y cambia la contraseña de PostgreSQL. Conserva el archivo fuera de Git.

```sh
docker compose build api
docker compose up -d --wait db
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.seed
docker compose up -d api adminer
docker compose logs --tail=100 api db
docker compose down
```

Swagger queda en http://localhost:8000/docs. Adminer queda en http://localhost:8080 y usa `db` como servidor. Los puertos se publican solo en la máquina local por defecto. `API_PORT`, `DB_PORT` y `ADMINER_PORT` configuran los puertos en el host. El volumen de PostgreSQL se mantiene al detener o recrear la API.
