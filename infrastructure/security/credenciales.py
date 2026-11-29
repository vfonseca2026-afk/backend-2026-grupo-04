import os
import secrets
from datetime import datetime, timedelta
from hashlib import sha256

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from domain.auth import NoAutenticado

ACCESS_TTL = timedelta(minutes=15)
ALGORITMO = "HS256"
_EMISOR = "backend-2026-grupo-04"
_hash = PasswordHasher()
_senuelo = _hash.hash(secrets.token_urlsafe(32))


def huella_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def hash_password(password: str) -> str:
    return _hash.hash(password)


def verificar_password(password: str, hash_guardado: str | None) -> bool:
    try:
        _hash.verify(hash_guardado or _senuelo, password)
    except VerificationError:
        return False
    return hash_guardado is not None


def clave_jwt() -> str:
    clave = os.getenv("JWT_SECRET", "")
    if len(clave.encode()) < 32:
        raise RuntimeError("Configura JWT_SECRET con al menos 32 bytes aleatorios.")
    return clave


def emitir_jwt(usuario_id: int, proposito: str, vence: datetime, **claims) -> str:
    return jwt.encode(
        {
            "iss": _EMISOR,
            "sub": str(usuario_id),
            "type": proposito,
            "exp": vence,
            **claims,
        },
        clave_jwt(),
        algorithm=ALGORITMO,
    )


def verificar_jwt(token: str, proposito: str, *requeridos: str) -> dict:
    try:
        claims = jwt.decode(
            token,
            clave_jwt(),
            algorithms=[ALGORITMO],
            issuer=_EMISOR,
            options={"require": ["iss", "sub", "exp", "type", *requeridos]},
        )
        if (
            claims["type"] != proposito
            or not claims["sub"].isascii()
            or not claims["sub"].isdecimal()
            or not 0 < int(claims["sub"]) <= 2_147_483_647
        ):
            raise NoAutenticado()
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise NoAutenticado() from exc
    return claims
