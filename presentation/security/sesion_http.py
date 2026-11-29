import os

from fastapi import Request, Response

from domain.auth import SinPermiso

COOKIE = "refresh_token"


def origenes() -> list[str]:
    return [
        origen.strip()
        for origen in os.getenv(
            "CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000"
        ).split(",")
        if origen.strip() and "*" not in origen
    ]


def exigir_origen(request: Request) -> None:
    if request.headers.get("origin") not in origenes():
        raise SinPermiso("Origen no autorizado.")


def poner_cookie(response: Response, refresh: str, max_age: int) -> None:
    response.set_cookie(
        COOKIE,
        refresh,
        max_age=max_age,
        path="/auth",
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "true").lower() != "false",
        samesite="strict",
    )


def quitar_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE,
        path="/auth",
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "true").lower() != "false",
        samesite="strict",
    )
