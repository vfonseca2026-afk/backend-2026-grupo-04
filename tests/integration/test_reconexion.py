from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool


def test_reemplaza_una_conexion_cerrada_en_el_pool(postgres_prueba):
    externo = create_engine(postgres_prueba.url, poolclass=NullPool)
    postgres_prueba.dispose()
    try:
        with postgres_prueba.connect() as conn:
            pid = conn.exec_driver_sql("select pg_backend_pid()").scalar_one()
        with externo.connect() as conn:
            assert conn.exec_driver_sql(
                "select pg_terminate_backend(%s)", (pid,)
            ).scalar_one()
        with postgres_prueba.connect() as conn:
            nuevo = conn.exec_driver_sql("select pg_backend_pid()").scalar_one()
            assert nuevo != pid
    finally:
        externo.dispose()
