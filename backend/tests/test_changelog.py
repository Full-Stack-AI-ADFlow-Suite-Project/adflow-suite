"""`scripts/aggiorna_changelog.py`: la sezione "Non rilasciato" generata dai commit."""

from datetime import date
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import os
import subprocess
import sys

import pytest

RADICE = Path(__file__).resolve().parents[2]


def _modulo():
    spec = spec_from_file_location(
        "aggiorna_changelog", RADICE / "scripts" / "aggiorna_changelog.py"
    )
    modulo = module_from_spec(spec)
    sys.modules["aggiorna_changelog"] = modulo  # serve a dataclass per i tipi
    spec.loader.exec_module(modulo)
    return modulo


cl = _modulo()

TESTO = """# Changelog

Introduzione.

## Non rilasciato

Niente, per ora.

## 0.1.0 · 1 dicembre 2026

- Prima versione.
"""


def test_classifica_il_tipo_dal_prefisso():
    assert cl.classifica("feat: aggiungi il calendario") == (
        "feat",
        "Aggiungi il calendario",
    )
    assert cl.classifica("fix(api)!: rifiuta il byte NUL.") == (
        "fix",
        "Rifiuta il byte NUL",
    )
    assert cl.classifica("wip: prova") == ("", "Wip: prova")
    assert cl.classifica("Aggiorna il README") == ("", "Aggiorna il README")


def test_non_contano_i_commit_che_toccano_solo_il_changelog():
    assert not cl.conta(cl.Commit(1, "docs: aggiorna il changelog", ("CHANGELOG.md",)))
    assert cl.conta(cl.Commit(1, "fix: x", ("CHANGELOG.md", "backend/app/main.py")))


def test_il_corpo_raggruppa_per_tipo_nell_ordine_dei_gruppi():
    commits = [
        cl.Commit(1, "chore: aggiorna una dipendenza", ("a",)),
        cl.Commit(2, "feat: aggiungi il calendario", ("a",)),
        cl.Commit(3, "fix: corregge la data", ("a",)),
        cl.Commit(4, "feat: aggiungi lo storico", ("a",)),
    ]
    assert cl.corpo_non_rilasciato(commits) == (
        "### Funzioni\n- Aggiungi il calendario.\n- Aggiungi lo storico.\n"
        "\n### Correzioni\n- Corregge la data.\n"
        "\n### Manutenzione\n- Aggiorna una dipendenza.\n"
    )
    assert cl.corpo_non_rilasciato([]) == "Niente, per ora.\n"


def test_cambia_solo_la_sezione_non_rilasciato():
    nuovo = cl.con_sezione(TESTO, "### Funzioni\n- Una.\n")
    assert nuovo.startswith("# Changelog\n\nIntroduzione.\n\n## Non rilasciato\n\n")
    assert "### Funzioni\n- Una.\n\n## 0.1.0 · 1 dicembre 2026" in nuovo
    assert nuovo.endswith("- Prima versione.\n")
    assert cl.con_sezione(nuovo, "Niente, per ora.\n") == TESTO


def test_rilascia_chiude_la_sezione_e_ne_apre_una_vuota():
    testo = cl.con_sezione(TESTO, "### Correzioni\n- Corregge la data.\n")
    nuovo = cl.rilascia(testo, "0.2.0", date(2026, 12, 5), "Calendario")

    assert (
        "## Non rilasciato\n\nNiente, per ora.\n\n## 0.2.0 · 5 dicembre 2026 · Calendario\n"
        in nuovo
    )
    assert "### Correzioni\n- Corregge la data.\n\n## 0.1.0" in nuovo
    assert cl.ultima_versione(nuovo) == "0.2.0"


@pytest.mark.parametrize(
    ("versione", "motivo"),
    [("2", "Versione non valida"), ("0.1.0", "già nel changelog")],
)
def test_rilascia_rifiuta_versioni_sbagliate(versione, motivo):
    testo = cl.con_sezione(TESTO, "### Funzioni\n- Una.\n")
    with pytest.raises(SystemExit, match=motivo):
        cl.rilascia(testo, versione, date(2026, 12, 5))


def test_rilascia_rifiuta_una_sezione_vuota():
    with pytest.raises(SystemExit, match="niente da rilasciare"):
        cl.rilascia(TESTO, "0.2.0", date(2026, 12, 5))


# --- su un repository vero ------------------------------------------------


def _git(cartella: Path, *argomenti: str) -> str:
    ambiente = os.environ | {
        "GIT_AUTHOR_NAME": "prova",
        "GIT_AUTHOR_EMAIL": "prova@example.com",
        "GIT_COMMITTER_NAME": "prova",
        "GIT_COMMITTER_EMAIL": "prova@example.com",
    }
    esito = subprocess.run(
        ["git", *argomenti],
        cwd=cartella,
        env=ambiente,
        capture_output=True,
        text=True,
        check=True,
    )
    return esito.stdout


def _commit(cartella: Path, file: str, testo: str, messaggio: str) -> None:
    (cartella / file).write_text(testo, "utf-8")
    _git(cartella, "add", file)
    _git(cartella, "commit", "-q", "--no-verify", "-m", messaggio)


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "CHANGELOG.md", TESTO, "docs: changelog")
    _commit(tmp_path, "app.py", "1\n", "feat: prima funzione")
    _git(tmp_path, "tag", "-a", "v0.1.0", "-m", "0.1.0")
    return tmp_path


def test_conta_i_commit_dopo_il_tag_della_versione(repo):
    _commit(repo, "app.py", "2\n", "fix: corregge la funzione")
    _commit(repo, "CHANGELOG.md", TESTO + "\n", "docs: ritocca il changelog")

    atteso = cl.atteso(TESTO, repo)

    assert "### Correzioni\n- Corregge la funzione.\n" in atteso
    assert "Prima funzione" not in atteso  # è prima del tag
    assert "Ritocca il changelog" not in atteso  # tocca solo CHANGELOG.md


def test_la_pr_di_rilascio_passa_il_controllo_prima_del_tag(repo):
    _commit(repo, "app.py", "2\n", "fix: corregge la funzione")
    rilasciato = cl.rilascia(cl.atteso(TESTO, repo), "0.2.0", date(2026, 12, 5))
    _commit(repo, "CHANGELOG.md", rilasciato, "docs: rilascia la 0.2.0")

    # Il tag v0.2.0 non c'è ancora: si parte dal commit che ha scritto la versione.
    assert cl.punto_di_partenza(rilasciato, repo) != "v0.2.0"
    assert cl.atteso(rilasciato, repo) == rilasciato

    _git(repo, "tag", "-a", "v0.2.0", "-m", "0.2.0")
    assert cl.punto_di_partenza(rilasciato, repo) == "v0.2.0"
    assert cl.atteso(rilasciato, repo) == rilasciato
