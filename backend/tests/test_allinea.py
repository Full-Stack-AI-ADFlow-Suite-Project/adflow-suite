"""`allinea.py`: gli argomenti, i comandi che lancia e, con `--stato`, nessun comando che cambi qualcosa."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

import pytest

RADICE = Path(__file__).resolve().parents[2]


def _allinea():
    spec = spec_from_file_location("allinea", RADICE / "allinea.py")
    modulo = module_from_spec(spec)
    sys.modules["allinea"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


allinea = _allinea()


@pytest.fixture
def comandi(monkeypatch, tmp_path):
    """Una copia finta del repository: i comandi si registrano e non partono."""
    lanciati: list[tuple[str, ...]] = []

    def esegui_finto(*comando, dove=None):
        lanciati.append(comando)
        if comando[:3] == ("uv", "run", "alembic"):
            return 0, "014 (head)"
        return 0, "0"

    (tmp_path / ".venv").mkdir()
    (tmp_path / ".git" / "hooks").mkdir(parents=True)
    (tmp_path / ".git" / "hooks" / "pre-commit").touch()
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / ".env").touch()
    monkeypatch.setattr(allinea, "RADICE", tmp_path)
    monkeypatch.setattr(allinea, "BACKEND", tmp_path / "backend")
    monkeypatch.setattr(allinea, "esegui", esegui_finto)
    monkeypatch.setattr(allinea.shutil, "which", lambda nome: f"/bin/{nome}")
    return lanciati


def test_un_argomento_non_previsto_si_ferma_con_l_uso(comandi, capsys):
    assert allinea.main(["3"]) == 2
    assert allinea.main(["tutte", "--stato"]) == 2

    uscita = capsys.readouterr().out
    assert "Argomento non previsto: 3" in uscita
    assert allinea.USO in uscita
    assert comandi == []


def test_con_stato_non_lancia_comandi_che_cambiano_qualcosa(comandi, capsys):
    assert allinea.main(["--stato"]) == 0

    assert comandi, "lo stato legge almeno git"
    for comando in comandi:
        assert comando[:2] not in {("git", "fetch"), ("git", "pull"), ("git", "config")}
        assert "install" not in comando
        assert "upgrade" not in comando
        assert "venv" not in comando
    assert ("uv", "run", "alembic", "current") in comandi
    assert "all'ultima migrazione" in capsys.readouterr().out


def test_senza_argomenti_aggiorna_installa_e_migra(comandi, capsys):
    assert allinea.main([]) == 0

    assert ("git", "fetch", "--prune", "origin") in comandi
    assert (
        "uv",
        "pip",
        "install",
        "-q",
        "-r",
        "backend/requirements-dev.txt",
    ) in comandi
    assert ("uv", "run", "alembic", "upgrade", "head") in comandi
    assert "uv run python avvia.py" in capsys.readouterr().out


def test_la_prima_volta_crea_backend_env_e_si_ferma_prima_del_database(
    comandi, tmp_path
):
    (tmp_path / "backend" / ".env").unlink()
    (tmp_path / "backend" / ".env.example").write_text("DATABASE_URL=\n", "utf-8")

    assert allinea.main([]) == 0

    assert (tmp_path / "backend" / ".env").read_text("utf-8") == "DATABASE_URL=\n"
    assert ("uv", "run", "alembic", "upgrade", "head") not in comandi


def test_stato_della_migrazione():
    assert allinea.stato_migrazione(0, "014 (head)") == "all'ultima migrazione"
    assert allinea.stato_migrazione(0, "013").startswith("non all'ultima")
    assert "PostgreSQL" in allinea.stato_migrazione(1, "connection refused")


def test_una_migrazione_di_un_altro_branch_non_si_scambia_per_postgresql_spento():
    uscita = "FAILED: Can't locate revision identified by '015'"
    assert "un altro branch" in allinea.problema_database(uscita)
    assert "un altro branch" in allinea.stato_migrazione(1, uscita)


def test_allinea_non_legge_i_documenti_del_processo():
    """Dall'ADR-127 lo script prepara solo l'ambiente: nessun legame con tasks.md."""
    testo = (RADICE / "allinea.py").read_text("utf-8")
    assert "tasks.md" not in testo
    assert "docs/" not in testo
