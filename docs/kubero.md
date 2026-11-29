# Operación en Kubero UCT

El workflow Backend verifica PR y pushes. Tras superar los controles, construye la imagen de la revisión. Para pushes a `main` publica `ghcr.io/vfonseca2026-afk/backend-2026-grupo-04:<SHA>` y registra su digest. La promoción institucional se realiza con una cuenta autorizada. [GitHub Actions](https://github.com/vfonseca2026-afk/backend-2026-grupo-04/actions/workflows/backend.yml).

1. Selecciona el digest de un run exitoso de `main`. Registra el digest anterior para poder revertir.
2. En Kubero configura el servicio en el puerto 8000, HTTPS y las sondas `/health/live` y `/health/ready`. Conecta PostgreSQL persistente usando el mecanismo institucional.
3. Configura `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `JWT_SECRET`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS=true` y, si corresponde, `SMTP_USER` y `SMTP_PASSWORD` mediante secretos. Define `COOKIE_SECURE=true` y los orígenes HTTPS exactos en `CORS_ORIGINS`. Mantén Adminer y el buzón de prueba restringidos.
4. Respalda la base según el procedimiento institucional. Ejecuta `alembic upgrade head` una vez con la imagen aprobada y sus secretos. Promueve el digest después de verificar la migración.
5. Comprueba que la URL institucional responda a `/health/ready` con el SHA esperado. Revisa logs y confirma persistencia al reiniciar solo la API. Registra URL, nombre de la app, SHA, digest y run.
6. Para revertir, promueve el digest anterior si es compatible con el esquema vigente. Si la reversión exige modificar el esquema, revisa el respaldo y el procedimiento de restauración antes de ejecutar un downgrade.

La URL, el nombre de app y la revisión ejecutada deben completarse con evidencia del entorno institucional.

### Redespliegue automático de revisiones compatibles

En pushes a `main`, el job `promover` comienza después de `calidad` e `imagen`. Utiliza el secret `KUBERO_TOKEN` de GitHub Actions para cambiar la etiqueta de `cinedb / production / backend` al SHA publicado. Si `main` ya avanzó, la ejecución anterior omite la promoción. El job comprueba tres respuestas consecutivas de salud con el SHA esperado. Si la revisión promovida no se estabiliza, solicita la reversión a la etiqueta previa y marca la ejecución como fallida.

Si cambian `migrations/` o `alembic.ini` entre la revisión activa y la publicada, el job detiene la actualización antes de cambiar la imagen. Aplica el procedimiento de respaldo, migración y promoción manual de esta guía. Antes de rotar el token, genera su reemplazo en el perfil de Kubero y actualiza `KUBERO_TOKEN` en los secretos de Actions.
