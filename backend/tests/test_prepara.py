"""`prepara.py`: argomenti, comandi lanciati, e con `--stato` nulla che cambi."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

import pytest

RADICE = Path(__file__).resolve().parents[2]


def _prepara():
    spec = spec_from_file_location("prepara", RADICE / "prepara.py")
    modulo = module_from_spec(spec)
    sys.modules["prepara"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


prepara = _prepara()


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
    monkeypatch.setattr(prepara, "RADICE", tmp_path)
    monkeypatch.setattr(prepara, "BACKEND", tmp_path / "backend")
    monkeypatch.setattr(prepara, "esegui", esegui_finto)
    monkeypatch.setattr(prepara.shutil, "which", lambda nome: f"/bin/{nome}")
    monkeypatch.setattr(prepara, "STRUMENTI", tmp_path / ".strumenti")

    def scarica_vietato(url):
        raise AssertionError("nei test non si scarica niente")

    monkeypatch.setattr(prepara, "scarica", scarica_vietato)
    return lanciati


def test_un_argomento_non_previsto_si_ferma_con_l_uso(comandi, capsys):
    assert prepara.main(["3"]) == 2
    assert prepara.main(["tutte", "--stato"]) == 2

    uscita = capsys.readouterr().out
    assert "Argomento non previsto: 3" in uscita
    assert prepara.USO in uscita
    assert comandi == []


def test_con_stato_non_lancia_comandi_che_cambiano_qualcosa(comandi, capsys):
    assert prepara.main(["--stato"]) == 0

    assert comandi, "lo stato legge almeno git"
    for comando in comandi:
        assert comando[:2] not in {("git", "fetch"), ("git", "pull"), ("git", "config")}
        assert "install" not in comando
        assert "upgrade" not in comando
        assert "venv" not in comando
    assert ("uv", "run", "alembic", "current") in comandi
    assert "all'ultima migrazione" in capsys.readouterr().out


def test_senza_argomenti_aggiorna_installa_e_migra(comandi, capsys):
    assert prepara.main([]) == 0

    assert ("git", "fetch", "--prune", "origin") in comandi
    assert (
        "uv",
        "pip",
        "install",
        "-q",
        "-r",
        "backend/requirements-dev.txt",
    ) in comandi
    assert ("uv", "run", "python", "backend/scripts/crea_database.py") in comandi
    assert comandi.index(
        ("uv", "run", "python", "backend/scripts/crea_database.py")
    ) < comandi.index(("uv", "run", "alembic", "upgrade", "head"))
    assert ("uv", "run", "alembic", "upgrade", "head") in comandi
    assert "uv run python avvia.py" in capsys.readouterr().out


def test_la_prima_volta_crea_backend_env_e_si_ferma_prima_del_database(
    comandi, tmp_path
):
    (tmp_path / "backend" / ".env").unlink()
    (tmp_path / "backend" / ".env.example").write_text("DATABASE_URL=\n", "utf-8")

    assert prepara.main([]) == 0

    assert (tmp_path / "backend" / ".env").read_text("utf-8") == "DATABASE_URL=\n"
    assert ("uv", "run", "alembic", "upgrade", "head") not in comandi
    assert ("uv", "run", "python", "backend/scripts/crea_database.py") not in comandi


def test_stato_della_migrazione():
    assert prepara.stato_migrazione(0, "014 (head)") == "all'ultima migrazione"
    assert prepara.stato_migrazione(0, "013").startswith("non all'ultima")
    assert "PostgreSQL" in prepara.stato_migrazione(1, "connection refused")


def test_una_migrazione_di_un_altro_branch_non_si_scambia_per_postgresql_spento():
    uscita = "FAILED: Can't locate revision identified by '015'"
    assert "un altro branch" in prepara.problema_database(uscita)
    assert "un altro branch" in prepara.stato_migrazione(1, uscita)


def test_prepara_non_legge_i_documenti_del_processo():
    """Dall'ADR-127 lo script prepara solo l'ambiente: nessun legame con tasks.md."""
    testo = (RADICE / "prepara.py").read_text("utf-8")
    assert "tasks.md" not in testo
    assert "docs/" not in testo


# --- Database e Mailpit ------------------------------------------------------


def test_database_che_non_si_crea_non_ferma_le_migrazioni(comandi, monkeypatch, capsys):
    def esegui_finto(*comando, dove=None):
        comandi.append(comando)
        if comando[-1] == "backend/scripts/crea_database.py":
            return 1, "adflow: non riesco a crearlo (permesso negato)"
        return 0, "0"

    monkeypatch.setattr(prepara, "esegui", esegui_finto)
    assert prepara.main([]) == 0
    # I database possono esserci già anche senza permesso di crearli: si migra.
    assert ("uv", "run", "alembic", "upgrade", "head") in comandi
    assert "createdb adflow" in capsys.readouterr().out


def _pacchetto_tar(nome: str, contenuto: bytes) -> bytes:
    import io
    import tarfile

    memoria = io.BytesIO()
    with tarfile.open(fileobj=memoria, mode="w:gz") as archivio:
        info = tarfile.TarInfo(nome)
        info.size = len(contenuto)
        archivio.addfile(info, io.BytesIO(contenuto))
        leggimi = tarfile.TarInfo("LICENSE")
        leggimi.size = 3
        archivio.addfile(leggimi, io.BytesIO(b"MIT"))
    return memoria.getvalue()


def _mailpit_finto(monkeypatch, tmp_path, contenuto: bytes, impronta: str | None):
    import hashlib

    pacchetto = _pacchetto_tar("mailpit", b"#!eseguibile")
    monkeypatch.setattr(prepara, "STRUMENTI", tmp_path / ".strumenti")
    monkeypatch.setattr(prepara, "RADICE", tmp_path)
    monkeypatch.setattr(prepara.shutil, "which", lambda nome: None)
    monkeypatch.setattr(prepara, "piattaforma", lambda: ("linux", "amd64"))
    monkeypatch.setattr(prepara.platform, "system", lambda: "Linux")
    monkeypatch.setattr(
        prepara,
        "MAILPIT_PACCHETTI",
        {
            ("linux", "amd64"): (
                "mailpit-linux-amd64.tar.gz",
                impronta or hashlib.sha256(pacchetto).hexdigest(),
            )
        },
    )
    scaricati = []

    def scarica(url):
        scaricati.append(url)
        return pacchetto if contenuto is None else contenuto

    monkeypatch.setattr(prepara, "scarica", scarica)
    return scaricati


def test_mailpit_si_scarica_con_l_impronta_giusta(monkeypatch, tmp_path, capsys):
    scaricati = _mailpit_finto(monkeypatch, tmp_path, None, None)
    prepara.prepara_mailpit()
    eseguibile = tmp_path / ".strumenti" / "mailpit"
    assert eseguibile.read_bytes() == b"#!eseguibile"
    assert not (tmp_path / ".strumenti" / "LICENSE").exists()
    assert scaricati == [
        "https://github.com/axllent/mailpit/releases/download/"
        f"{prepara.MAILPIT_VERSIONE}/mailpit-linux-amd64.tar.gz"
    ]
    assert "installato" in capsys.readouterr().out
    # La seconda volta c'è già: non si riscarica.
    prepara.prepara_mailpit()
    assert len(scaricati) == 1


def test_mailpit_con_impronta_diversa_non_si_installa(monkeypatch, tmp_path, capsys):
    _mailpit_finto(monkeypatch, tmp_path, None, "0" * 64)
    prepara.prepara_mailpit()
    assert not (tmp_path / ".strumenti" / "mailpit").exists()
    assert "non è quello atteso" in capsys.readouterr().out


def test_le_impronte_di_mailpit_sono_sha256():
    for nome, impronta in prepara.MAILPIT_PACCHETTI.values():
        assert nome.startswith("mailpit-")
        assert len(impronta) == 64 and int(impronta, 16) >= 0
