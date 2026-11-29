# Entorno local con Docker

Copia `.env.example` a `.env`, cambia la contraseña de PostgreSQL y genera `JWT_SECRET` con `uv run python -c "import secrets; print(secrets.token_hex(32))"`. Guarda la clave únicamente en el entorno local. Si cambias `API_PORT`, agrega el nuevo origen a `CORS_ORIGINS`.

```sh
docker compose build api
docker compose up -d --wait db
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.seed
docker compose --profile correo up -d api adminer mailpit
docker compose logs --tail=100 api db
docker compose --profile correo down
```

Swagger está en <http://localhost:8000/docs> y la revisión en <http://localhost:8000/health/ready>. Adminer se abre en <http://localhost:8080>, con servidor `db`. Mailpit recibe correo de prueba y se abre en <http://localhost:8025>. Sus puertos se publican en loopback por defecto. La API usa `db:5432` y `mailpit:1025` dentro de Compose. El volumen de PostgreSQL se conserva al detener los servicios o recrear la API.

`API_PORT`, `DB_PORT`, `ADMINER_PORT` y `MAILPIT_PORT` cambian los puertos publicados en el host. `docker compose run --rm api alembic current` muestra la revisión del esquema.
