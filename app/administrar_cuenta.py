"""Cambia el rol de una cuenta registrada desde un entorno con acceso a la base."""

from argparse import ArgumentParser

from infrastructure.database import SessionLocal
from infrastructure.repositories.auth_repository import AuthRepository


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("usuario_id", type=int)
    parser.add_argument("rol", choices=("admin", "miembro"))
    args = parser.parse_args()

    with SessionLocal() as session:
        repo = AuthRepository(session)
        fila = repo.por_id(args.usuario_id, bloquear=True)
        if fila is None:
            parser.error("El ID no tiene una cuenta registrada.")
        cuenta, _ = fila
        cuenta.rol = args.rol
        repo.guardar()


if __name__ == "__main__":
    main()
