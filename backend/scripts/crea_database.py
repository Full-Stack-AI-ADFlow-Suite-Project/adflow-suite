"""Crea i database di DATABASE_URL e DATABASE_URL_TEST se mancano.

Lo lancia `prepara.py` dalla radice, prima delle migrazioni:

    uv run python backend/scripts/crea_database.py

Si collega al database di manutenzione `postgres` con le stesse credenziali
di `backend/.env` e crea solo ciò che non c'è: non cancella e non svuota
niente. Stampa una riga per database; esce con 1 se PostgreSQL non risponde o
l'utente non ha il permesso di creare database (CREATEDB).
"""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


def main() -> int:
    import os

    os.chdir(BACKEND)  # backend/.env si legge da qui
    from psycopg import sql
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    from sqlalchemy.exc import ArgumentError, SQLAlchemyError

    from app.core.config import leggi_impostazioni

    impostazioni = leggi_impostazioni()
    esito = 0
    for chiave, url in (
        ("DATABASE_URL", impostazioni.database_url),
        ("DATABASE_URL_TEST", impostazioni.database_url_test),
    ):
        try:
            indirizzo = make_url(url)
            indirizzo.port  # una porta non numerica è un errore qui, non dopo
        except (ArgumentError, ValueError):
            print(f"{chiave}: non è un indirizzo PostgreSQL valido")
            esito = 1
            continue
        nome = indirizzo.database
        if not nome:
            print(f"{chiave}: manca il nome del database")
            esito = 1
            continue
        motore = None
        try:
            motore = create_engine(
                indirizzo.set(database="postgres"), isolation_level="AUTOCOMMIT"
            )
            with motore.connect() as connessione:
                esiste = connessione.scalar(
                    text("SELECT 1 FROM pg_database WHERE datname = :nome"),
                    {"nome": nome},
                )
                if esiste:
                    print(f"{nome}: c'è già")
                    continue
                grezza = connessione.connection.driver_connection
                grezza.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(nome))
                )
                print(f"{nome}: creato")
        except (SQLAlchemyError, ValueError) as errore:
            motivo = str(getattr(errore, "orig", errore)).splitlines()[0]
            print(f"{nome}: non riesco a crearlo ({motivo})")
            esito = 1
        finally:
            if motore is not None:
                motore.dispose()
    return esito


if __name__ == "__main__":
    sys.exit(main())
