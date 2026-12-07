"""Crea un database nuovo, già migrato, con l'admin e l'operatore pronti.

Dalla radice del repository:

    uv run python backend/scripts/nuovo_database.py NOME

Crea il database NOME sullo stesso PostgreSQL e con le stesse credenziali di
DATABASE_URL in ``backend/.env``, lo porta all'ultima migrazione e crea due
utenti con la password ``password``:

    admin@example.com      admin
    operatore@example.com  operatore

Gli artigiani li crea poi l'operatore dalla pagina Nuovo artigiano (invito per
email, ADR-128). Per usare il database nuovo si mette NOME in fondo a
DATABASE_URL in ``backend/.env`` e si riavvia ``avvia.py``.

Solo per sviluppo e demo: la password è nota a tutti. Con ``AMBIENTE=produzione``
il comando si rifiuta. Non tocca un database che esiste già e non accetta i
nomi che finiscono in ``_test``, che la suite dei test svuota.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

PASSWORD = "password"
UTENTI = (
    ("admin@example.com", "Amministratore", "admin"),
    ("operatore@example.com", "Operatore del consorzio", "operatore"),
)
USO = "Uso: uv run python backend/scripts/nuovo_database.py NOME"


def problema_del_nome(nome: str) -> str | None:
    """Perché il nome non va bene; None se va bene."""
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", nome):
        return (
            "Il nome usa solo lettere minuscole, cifre e _, comincia con una "
            "lettera e ha al massimo 63 caratteri."
        )
    if nome.endswith("_test"):
        return "Un nome che finisce in _test è dei test: la suite lo svuota."
    if nome == "postgres":
        return "postgres è il database di servizio di PostgreSQL."
    return None


def crea(nome: str) -> str:
    """Crea, migra e riempie il database; restituisce il suo indirizzo.

    Raises:
        SystemExit: in produzione, con un nome non valido o se il database c'è già.
    """
    from alembic import command
    from alembic.config import Config
    from psycopg import sql
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    from sqlalchemy.orm import Session

    from app.core.config import leggi_impostazioni
    from app.moduli.accesso.service import crea_utente

    impostazioni = leggi_impostazioni()
    if impostazioni.ambiente == "produzione":
        raise SystemExit(
            "AMBIENTE=produzione: qui non si creano utenti con una password nota."
        )
    problema = problema_del_nome(nome)
    if problema:
        raise SystemExit(problema)

    base = make_url(impostazioni.database_url)
    indirizzo = base.set(database=nome)
    servizio = create_engine(
        base.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        with servizio.connect() as connessione:
            if connessione.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :nome"), {"nome": nome}
            ):
                raise SystemExit(
                    f"Il database {nome} c'è già: non lo tocco. Scegli un altro nome "
                    f"o cancellalo prima con: dropdb {nome}"
                )
            connessione.connection.driver_connection.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(nome))
            )
    finally:
        servizio.dispose()
    print(f"{nome}: creato")

    url = indirizzo.render_as_string(hide_password=False)
    try:
        alembic = Config(str(BACKEND / "alembic.ini"))
        alembic.set_main_option("script_location", str(BACKEND / "alembic"))
        alembic.attributes["url"] = url
        command.upgrade(alembic, "head")
        print(f"{nome}: all'ultima migrazione")

        motore = create_engine(url)
        try:
            with Session(motore) as db, db.begin():
                for email, nome_utente, ruolo in UTENTI:
                    crea_utente(db, email, PASSWORD, nome_utente, ruolo)
        finally:
            motore.dispose()
    except BaseException:
        # Il database l'ha appena creato questo comando: a metà non serve.
        _cancella(base, nome)
        print(f"{nome}: non completato, cancellato", file=sys.stderr)
        raise
    for email, _, ruolo in UTENTI:
        print(f"{ruolo}: {email} · password: {PASSWORD}")
    return url


def _cancella(base, nome: str) -> None:
    from psycopg import sql
    from sqlalchemy import create_engine

    servizio = create_engine(
        base.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        with servizio.connect() as connessione:
            connessione.connection.driver_connection.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                    sql.Identifier(nome)
                )
            )
    finally:
        servizio.dispose()


def main(argomenti: list[str]) -> int:
    if len(argomenti) != 1 or argomenti[0].startswith("-"):
        print(USO)
        return 2
    os.chdir(BACKEND)  # backend/.env e alembic.ini si leggono da qui
    nome = argomenti[0]
    crea(nome)
    print(
        f"\nPer usarlo: in backend/.env metti {nome} in fondo a DATABASE_URL "
        "(al posto del nome di adesso), poi riavvia avvia.py."
    )
    print("Solo per sviluppo e demo: la password è nota a tutti.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
