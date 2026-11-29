import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from application.services.auth_service import MAX_FALLOS, AuthService
from application.services.recuperacion_service import RecuperacionService
from domain.auth import NoAutenticado
from infrastructure.models.cuenta_model import CuentaModel
from infrastructure.models.refresh_model import RefreshModel
from infrastructure.models.usuario_model import UsuarioModel
from infrastructure.repositories.auth_repository import AuthRepository
from infrastructure.security.credenciales import huella_token


@pytest.fixture
def db(postgres_prueba):
    with postgres_prueba.connect() as conn, conn.begin() as transaccion:
        with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
            yield session
        transaccion.rollback()


@pytest.fixture
def servicios(db, usuario_prueba):
    repo = AuthRepository(db)
    auth = AuthService(repo)
    datos = usuario_prueba
    identidad = auth.registrar(
        datos["nombre_usuario"], datos["email"], datos["password"]
    )
    return auth, RecuperacionService(repo), identidad.usuario_id, datos


def test_registro_persiste_hash_y_relacion(db, servicios):
    _, _, uid, datos = servicios
    cuenta = db.get(CuentaModel, uid)
    perfil = db.get(UsuarioModel, uid)
    assert perfil.email == cuenta.identificador == datos["email"]
    assert cuenta.password_hash.startswith("$argon2id$")
    assert datos["password"] not in cuenta.password_hash


def test_identificador_duplicado(db, servicios):
    auth, _, _, datos = servicios
    with pytest.raises(IntegrityError):
        auth.registrar("usuario-duplicado", datos["email"], datos["password"])
    db.rollback()


def test_bloqueo_de_login_persiste(db, servicios):
    auth, _, uid, datos = servicios
    for _ in range(MAX_FALLOS):
        with pytest.raises(NoAutenticado):
            auth.login(datos["email"], "incorrecta")
    assert db.get(CuentaModel, uid).bloqueada_hasta is not None
    with pytest.raises(NoAutenticado):
        auth.login(datos["email"], datos["password"])


def test_refresh_persiste_hash_y_reutilizacion_revoca(db, servicios):
    auth, _, uid, datos = servicios
    original = auth.login(datos["email"], datos["password"])
    nuevo = auth.refresh(original.refresh)
    with pytest.raises(NoAutenticado):
        auth.refresh(original.refresh)
    with pytest.raises(NoAutenticado):
        auth.refresh(nuevo.refresh)
    filas = db.scalars(select(RefreshModel).where(RefreshModel.usuario_id == uid)).all()
    assert {fila.huella for fila in filas} == {
        huella_token(original.refresh),
        huella_token(nuevo.refresh),
    }
    assert all(fila.revocado for fila in filas)


def test_recuperacion_se_consume_y_anula_version(db, servicios):
    auth, reset, uid, datos = servicios
    anterior = auth.login(datos["email"], datos["password"])
    _, token = reset.solicitar(datos["email"])
    assert reset.solicitar(datos["email"]) is None
    reset.restablecer(token, "Otra contraseña larga")
    assert db.get(CuentaModel, uid).version == 1
    assert db.get(CuentaModel, uid).recuperacion_jti is None
    with pytest.raises(NoAutenticado):
        reset.restablecer(token, datos["password"])
    with pytest.raises(NoAutenticado):
        auth.actual(anterior.access)
    with pytest.raises(NoAutenticado):
        auth.refresh(anterior.refresh)


def test_eliminar_perfil_elimina_cuenta_y_refresh(db, servicios):
    auth, _, uid, datos = servicios
    sesion = auth.login(datos["email"], datos["password"])
    db.delete(db.get(UsuarioModel, uid))
    db.commit()
    assert db.get(CuentaModel, uid) is None
    assert db.get(RefreshModel, huella_token(sesion.refresh)) is None


def test_perfil_inactivo_no_autentica(db, servicios):
    auth, _, uid, datos = servicios
    sesion = auth.login(datos["email"], datos["password"])
    db.get(UsuarioModel, uid).activo = False
    db.commit()
    with pytest.raises(NoAutenticado):
        auth.actual(sesion.access)
    with pytest.raises(NoAutenticado):
        auth.refresh(sesion.refresh)
    with pytest.raises(NoAutenticado):
        auth.login(datos["email"], datos["password"])
