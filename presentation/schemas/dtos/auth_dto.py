from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
)

from domain.auth import MAX_PASSWORD, MIN_PASSWORD

Password = Annotated[
    SecretStr,
    Field(
        min_length=MIN_PASSWORD,
        max_length=MAX_PASSWORD,
        json_schema_extra={"writeOnly": True},
    ),
]
Nombre = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]


class EntradaAuth(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginDTO(EntradaAuth):
    email: EmailStr
    password: Annotated[
        SecretStr,
        Field(
            min_length=1, max_length=MAX_PASSWORD, json_schema_extra={"writeOnly": True}
        ),
    ]


class RegistroDTO(EntradaAuth):
    nombre_usuario: Nombre
    email: EmailStr
    password: Password


class SolicitarRecuperacionDTO(EntradaAuth):
    email: EmailStr


class RestablecerDTO(EntradaAuth):
    token: Annotated[SecretStr, Field(min_length=1, max_length=2048)]
    password: Password


class RecuperacionAceptadaDTO(BaseModel):
    mensaje: str = "Si la cuenta existe y está activa, recibirá un correo."


class IdentidadDTO(BaseModel):
    usuario_id: int
    rol: str


class AccessDTO(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900
