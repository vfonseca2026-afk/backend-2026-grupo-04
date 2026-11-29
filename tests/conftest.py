import os
from uuid import uuid4

import pytest


@pytest.fixture
def usuario_prueba():
    nombre = f"test-{uuid4().hex}"
    return {
        "nombre_usuario": nombre,
        "email": f"{nombre}@example.com",
        "password": "Prueba local 123!",
    }


@pytest.fixture(scope="session")
def postgres_prueba():
    if os.getenv("RUN_POSTGRES_TESTS") != "1":
        pytest.skip(
            "Activa RUN_POSTGRES_TESTS con una base PostgreSQL aislada y migrada."
        )
    if not os.getenv("DB_NAME", "").endswith("_test"):
        pytest.fail("DB_NAME debe terminar en _test.")
    from infrastructure.database import engine

    with engine.connect() as conn:
        assert (
            conn.exec_driver_sql("select current_database()")
            .scalar_one()
            .endswith("_test")
        )
    return engine
