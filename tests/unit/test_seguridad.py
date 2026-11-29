from datetime import UTC, datetime, timedelta

import pytest

from domain.auth import Identidad, NoAutenticado, SinPermiso
from infrastructure.security.credenciales import (
    emitir_jwt,
    hash_password,
    verificar_jwt,
    verificar_password,
)
from presentation.schemas.dtos.auth_dto import RegistroDTO, RestablecerDTO


@pytest.fixture
def clave(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "tests-solo-local-clave-para-firmar-jwts-01")


def test_argon2():
    almacenado = hash_password("Una clave suficientemente larga")
    assert almacenado.startswith("$argon2id$")
    assert verificar_password("Una clave suficientemente larga", almacenado)
    assert not verificar_password("otra", almacenado)
    assert not verificar_password("otra", None)


def test_acepta_jwt_firmado(clave):
    vence = datetime.now(UTC) + timedelta(minutes=1)
    token = emitir_jwt(42, "access", vence, ver=3)
    assert verificar_jwt(token, "access", "ver")["sub"] == "42"


@pytest.mark.parametrize(
    "caso", ["firma", "propósito", "expiración", "sujeto", "claim"]
)
def test_rechaza_jwt_invalido(clave, caso):
    ahora = datetime.now(UTC)
    token = emitir_jwt(
        0 if caso == "sujeto" else 1,
        "reset" if caso == "propósito" else "access",
        ahora - timedelta(seconds=1)
        if caso == "expiración"
        else ahora + timedelta(minutes=1),
        **({} if caso == "claim" else {"ver": 2}),
    )
    if caso == "firma":
        header, payload, firma = token.split(".")
        firma = ("A" if firma[0] != "A" else "B") + firma[1:]
        token = ".".join((header, payload, firma))
    with pytest.raises(NoAutenticado):
        verificar_jwt(token, "access", "ver")


def test_permiso_propietario_y_admin():
    Identidad(1, "miembro").requerir_propietario(1)
    Identidad(2, "admin").requerir_propietario(1)
    with pytest.raises(SinPermiso):
        Identidad(1, "miembro").requerir_propietario(2)


def test_politica_compartida_y_sin_rol(usuario_prueba):
    from pydantic import ValidationError

    datos = usuario_prueba | {"password": "12345678901"}
    with pytest.raises(ValidationError):
        RegistroDTO.model_validate(datos)
    with pytest.raises(ValidationError):
        RestablecerDTO(token="token", password=datos["password"])
    with pytest.raises(ValidationError):
        RegistroDTO.model_validate(usuario_prueba | {"rol": "admin"})
