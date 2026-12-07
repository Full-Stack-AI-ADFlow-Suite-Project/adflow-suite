"""`scripts/crea_database.py`: crea i database mancanti, non tocca gli altri."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import leggi_impostazioni

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "crea_database.py"


def _carica():
    spec = spec_from_file_location("crea_database", SCRIPT)
    modulo = module_from_spec(spec)
    sys.modules["crea_database"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


crea_database = _carica()


def test_indirizzo_malformato_una_riga_senza_traceback(monkeypatch, capsys):
    impostazioni = leggi_impostazioni()
    monkeypatch.setattr(
        impostazioni, "database_url", "postgresql+psycopg://u:segreta@h:porta/x"
    )
    monkeypatch.setattr(impostazioni, "database_url_test", "non-un-url")
    assert crea_database.main() == 1
    uscita = capsys.readouterr().out
    assert "DATABASE_URL: non è un indirizzo PostgreSQL valido" in uscita
    assert "DATABASE_URL_TEST: non è un indirizzo PostgreSQL valido" in uscita
    assert "segreta" not in uscita


def test_crea_quello_che_manca_e_lascia_quello_che_c_e(monkeypatch, capsys):
    impostazioni = leggi_impostazioni()
    base = make_url(impostazioni.database_url_test)
    nome = f"adflow_prova_{uuid4().hex[:12]}"
    monkeypatch.setattr(
        impostazioni,
        "database_url",
        base.set(database=nome).render_as_string(hide_password=False),
    )
    servizio = create_engine(
        base.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        assert crea_database.main() == 0
        uscita = capsys.readouterr().out
        assert f"{nome}: creato" in uscita
        assert f"{base.database}: c'è già" in uscita
        assert crea_database.main() == 0
        assert f"{nome}: c'è già" in capsys.readouterr().out
    finally:
        with servizio.connect() as c:
            c.execute(text(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)'))
        servizio.dispose()
