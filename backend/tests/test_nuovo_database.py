"""`scripts/nuovo_database.py`: database nuovo, migrato, con admin e operatore."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import leggi_impostazioni
from app.core.security import verifica_password
from app.moduli.accesso.models import Utente

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "nuovo_database.py"


def _carica():
    spec = spec_from_file_location("nuovo_database", SCRIPT)
    modulo = module_from_spec(spec)
    sys.modules["nuovo_database"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


nuovo_database = _carica()


@pytest.mark.parametrize(
    "nome",
    ["", "Adflow", "1adflow", "adflow-demo", "adflow demo", "a" * 64, "adflow;drop"],
)
def test_nome_non_valido(nome):
    assert "lettere minuscole" in nuovo_database.problema_del_nome(nome)


@pytest.mark.parametrize("nome", ["adflow_test", "demo_test", "postgres"])
def test_nomi_riservati(nome):
    assert nuovo_database.problema_del_nome(nome) is not None


def test_nome_valido():
    assert nuovo_database.problema_del_nome("adflow_demo_invito") is None


def test_senza_nome_stampa_l_uso(capsys):
    assert nuovo_database.main([]) == 2
    assert nuovo_database.main(["--aiuto"]) == 2
    assert "nuovo_database.py NOME" in capsys.readouterr().out


def test_in_produzione_si_rifiuta(monkeypatch):
    monkeypatch.setattr(leggi_impostazioni(), "ambiente", "produzione")
    with pytest.raises(SystemExit, match="produzione"):
        nuovo_database.crea("adflow_mai_creato")


def _servizio():
    base = make_url(leggi_impostazioni().database_url_test)
    return base, create_engine(
        base.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )


def test_crea_migra_e_mette_admin_e_operatore(monkeypatch, capsys):
    base, servizio = _servizio()
    # Lo stesso PostgreSQL dei test: l'indirizzo dell'app qui è quello dei test.
    monkeypatch.setattr(
        leggi_impostazioni(),
        "database_url",
        base.render_as_string(hide_password=False),
    )
    nome = f"adflow_prova_{uuid4().hex[:12]}"
    try:
        url = nuovo_database.crea(nome)
        motore = create_engine(url)
        try:
            with Session(motore) as db:
                assert db.scalar(text("SELECT version_num FROM alembic_version"))
                utenti = {u.email: u for u in db.scalars(select(Utente))}
        finally:
            motore.dispose()
        assert set(utenti) == {"admin@example.com", "operatore@example.com"}
        assert utenti["admin@example.com"].ruolo == "admin"
        assert utenti["operatore@example.com"].ruolo == "operatore"
        for utente in utenti.values():
            assert utente.attivo
            assert verifica_password("password", utente.password_hash)
        with pytest.raises(SystemExit, match="c'è già"):
            nuovo_database.crea(nome)
        assert "admin@example.com" in capsys.readouterr().out
    finally:
        with servizio.connect() as c:
            c.execute(text(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)'))
        servizio.dispose()


def test_a_meta_strada_il_database_si_cancella(monkeypatch):
    base, servizio = _servizio()
    monkeypatch.setattr(
        leggi_impostazioni(),
        "database_url",
        base.render_as_string(hide_password=False),
    )
    nome = f"adflow_prova_{uuid4().hex[:12]}"

    def guasto(*argomenti, **chiavi):
        raise RuntimeError("migrazione rotta")

    from alembic import command

    monkeypatch.setattr(command, "upgrade", guasto)
    try:
        with pytest.raises(RuntimeError, match="migrazione rotta"):
            nuovo_database.crea(nome)
        with servizio.connect() as c:
            assert not c.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": nome}
            )
    finally:
        with servizio.connect() as c:
            c.execute(text(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)'))
        servizio.dispose()
