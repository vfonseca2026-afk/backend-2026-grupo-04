# Pruebas de la entrega final

La suite completa requiere una base PostgreSQL 16 descartable y Mailpit. CI inicia ambos servicios, aplica migraciones, verifica el esquema y ejecuta la suite con `uv.lock`. Las pruebas que escriben en PostgreSQL requieren `RUN_POSTGRES_TESTS=1` y una base cuyo nombre termina en `_test`.

| Nivel | Comando con uv | Ejecución local de referencia |
| --- | --- | --- |
| Unitarias | `uv run --locked python -m pytest tests/unit -v` | 9 aprobadas |
| Integración | `uv run --locked python -m pytest tests/integration -v` | 8 aprobadas |
| E2E | `uv run --locked python -m pytest tests/e2e -v` | 5 aprobadas |
| Regresión previa | `uv run --locked python -m pytest tests/test_base_inicial.py -v` | 7 aprobadas |

La revisión `a21d164` obtuvo 29 pruebas aprobadas, 0 fallidas y **91,70 % de cobertura de líneas**. GitHub Actions adjunta JUnit y cobertura XML en `pruebas-<SHA>` para cada revisión. [Historial del workflow](https://github.com/vfonseca2026-afk/backend-2026-grupo-04/actions/workflows/backend.yml).

Ejemplo en Bash para reproducir desde la raíz del repositorio. En PowerShell las variables se configuran con `$env:NOMBRE = 'valor'`.

```sh
uv sync --locked --python 3.13
docker run --rm -d --name cine-qa-db -p 127.0.0.1:55432:5432 -e POSTGRES_DB=cine_qa_test -e POSTGRES_USER=cine_qa -e POSTGRES_PASSWORD=solo_local postgres:16
docker run --rm -d --name cine-qa-correo -p 127.0.0.1:51025:1025 -p 127.0.0.1:58025:8025 axllent/mailpit:v1.27.0
export DB_HOST=127.0.0.1 DB_PORT=55432 DB_NAME=cine_qa_test
export DB_USER=cine_qa DB_PASSWORD=solo_local RUN_POSTGRES_TESTS=1
export JWT_SECRET="$(uv run --locked python -c 'import secrets; print(secrets.token_hex(32))')"
export CORS_ORIGINS=http://127.0.0.1:8000 COOKIE_SECURE=false
export SMTP_HOST=127.0.0.1 SMTP_PORT=51025 SMTP_STARTTLS=false
export MAILPIT_API=http://127.0.0.1:58025
docker exec cine-qa-db pg_isready -U cine_qa -d cine_qa_test
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked ruff check app application domain infrastructure migrations presentation tests
uv run --locked ruff format --check app application domain infrastructure migrations presentation tests
mkdir -p test-results
uv run --locked python -m pytest -v --junitxml=test-results/pytest.xml --cov --cov-report=term --cov-report=xml:test-results/coverage.xml
docker stop cine-qa-db cine-qa-correo
```

Si `pg_isready` aún indica inicio, espera a que acepte conexiones. Los E2E arrancan Uvicorn en un puerto libre y usan HTTP real. El umbral de cobertura es de 85 %. Un fallo de calidad o pruebas bloquea el job de imagen.
