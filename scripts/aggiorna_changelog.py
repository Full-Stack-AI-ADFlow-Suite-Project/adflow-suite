"""Aggiorna la sezione "Non rilasciato" di CHANGELOG.md dai messaggi dei commit.

Dalla radice del repository:

    uv run python scripts/aggiorna_changelog.py                riscrive la sezione
    uv run python scripts/aggiorna_changelog.py --controlla    esce con 1 se non è aggiornata
    uv run python scripts/aggiorna_changelog.py --rilascia 0.3.0 --titolo "Notifiche"

La sezione "Non rilasciato" elenca i commit arrivati dopo l'ultima versione
del changelog (il suo tag ``v*``, o il commit del rilascio finché il tag manca),
raggruppati per tipo secondo il prefisso del messaggio (``feat:``, ``fix:``,
``refactor:``, ``docs:``, ``test:``, ``chore:``; senza prefisso, "Altro"). Non
entrano i merge né i commit che toccano solo CHANGELOG.md, così l'aggiornamento
del changelog non cambia il changelog. Non si scrivono autori né hash. Le
versioni già rilasciate non si toccano: sono testo scritto da chi rilascia.

``--controlla`` è il controllo delle PR (``.github/workflows/changelog.yml``).
``--rilascia`` trasforma "Non rilasciato" nella sezione della versione, con la
data di oggi, e ne apre una nuova vuota; poi si fa il tag ``vX.Y.Z``.

Usa solo la libreria standard e git.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CHANGELOG = RADICE / "CHANGELOG.md"
TITOLO_NON_RILASCIATO = "## Non rilasciato"
VUOTA = "Niente, per ora."

# Tipo del commit → titolo della sottosezione, nell'ordine in cui compaiono.
GRUPPI = {
    "feat": "Funzioni",
    "fix": "Correzioni",
    "refactor": "Struttura del codice",
    "docs": "Documentazione",
    "test": "Test",
    "chore": "Manutenzione",
    "": "Altro",
}
PREFISSO = re.compile(r"^(?P<tipo>[a-z]+)(?:\([^)]*\))?!?:\s*(?P<resto>.+)$")
MESI = (
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre "
    "ottobre novembre dicembre"
).split()


@dataclass(frozen=True)
class Commit:
    """Un commit come serve al changelog."""

    istante: int
    messaggio: str
    file: tuple[str, ...]


def git(*argomenti: str, dove: Path = RADICE) -> str:
    """Lancia git e restituisce ciò che scrive; un errore ferma lo script."""
    esito = subprocess.run(
        ["git", *argomenti],
        cwd=dove,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if esito.returncode != 0:
        raise SystemExit(f"git {' '.join(argomenti)}: {esito.stderr.strip()}")
    return esito.stdout


def ultima_versione(testo: str) -> str | None:
    """La versione più recente già scritta nel changelog, per esempio «0.2.0»."""
    trovata = re.search(
        r"^## (\d+\.\d+\.\d+(?:-[\w.]+)?) · ", testo, flags=re.MULTILINE
    )
    return trovata[1] if trovata else None


def punto_di_partenza(testo: str, dove: Path = RADICE) -> str | None:
    """Da dove contare i commit di "Non rilasciato".

    Il tag ``v<versione>`` dell'ultima versione del changelog, se esiste; se
    non esiste ancora (la PR di rilascio, prima del tag), il commit che ha
    scritto quella versione nel changelog. Senza versioni, tutta la storia.
    """
    versione = ultima_versione(testo)
    if versione is None:
        return None
    tag = f"v{versione}"
    esiste = subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
        cwd=dove,
        capture_output=True,
    )
    if esiste.returncode == 0:
        return tag
    aggiunta = git(
        "log",
        "--reverse",
        "--format=%H",
        "-S",
        f"## {versione} · ",
        "--",
        "CHANGELOG.md",
        dove=dove,
    )
    return aggiunta.split()[0] if aggiunta.split() else None


def commit_dopo(tag: str | None, dove: Path = RADICE) -> list[Commit]:
    """I commit dopo ``tag`` (un tag o un commit; tutti, se manca), senza merge, dal più vecchio."""
    intervallo = f"{tag}..HEAD" if tag else "HEAD"
    testo = git(
        "log",
        "--no-merges",
        "--name-only",
        "--format=\x1e%at\x1f%s",
        intervallo,
        dove=dove,
    )
    commits = []
    for blocco in testo.split("\x1e")[1:]:
        righe = blocco.strip("\n").split("\n")
        istante, messaggio = righe[0].split("\x1f", 1)
        file = tuple(r for r in righe[1:] if r.strip())
        commits.append(Commit(int(istante), messaggio.strip(), file))
    return sorted(commits, key=lambda c: (c.istante, c.messaggio))


def conta(commit: Commit) -> bool:
    """Vero se il commit entra nel changelog: non tocca solo CHANGELOG.md."""
    return any(f != "CHANGELOG.md" for f in commit.file)


def classifica(messaggio: str) -> tuple[str, str]:
    """Il tipo del commit (chiave di ``GRUPPI``) e la descrizione da mostrare."""
    trovato = PREFISSO.match(messaggio)
    if trovato and trovato["tipo"] in GRUPPI:
        tipo, testo = trovato["tipo"], trovato["resto"]
    else:
        tipo, testo = "", messaggio
    testo = testo.strip().rstrip(".")
    return tipo, testo[:1].upper() + testo[1:]


def corpo_non_rilasciato(commits: list[Commit]) -> str:
    """Il testo della sezione "Non rilasciato", senza il titolo."""
    per_tipo: dict[str, list[str]] = {tipo: [] for tipo in GRUPPI}
    for commit in commits:
        if conta(commit):
            tipo, testo = classifica(commit.messaggio)
            per_tipo[tipo].append(testo)
    parti = [
        f"### {GRUPPI[tipo]}\n" + "".join(f"- {voce}.\n" for voce in voci)
        for tipo, voci in per_tipo.items()
        if voci
    ]
    return "\n".join(parti) if parti else VUOTA + "\n"


def dividi(testo: str) -> tuple[str, str, str]:
    """Il changelog diviso in: prima della sezione, il suo corpo, dopo."""
    inizio = testo.find(TITOLO_NON_RILASCIATO + "\n")
    if inizio < 0:
        raise SystemExit(f"In CHANGELOG.md manca la sezione «{TITOLO_NON_RILASCIATO}».")
    corpo_da = inizio + len(TITOLO_NON_RILASCIATO) + 1
    seguente = re.search(r"^## ", testo[corpo_da:], flags=re.MULTILINE)
    fine = corpo_da + seguente.start() if seguente else len(testo)
    return testo[:inizio], testo[corpo_da:fine], testo[fine:]


def con_sezione(testo: str, corpo: str) -> str:
    """Il changelog con il corpo di "Non rilasciato" sostituito da ``corpo``."""
    prima, _, dopo = dividi(testo)
    separatore = "\n" if dopo else ""
    return f"{prima}{TITOLO_NON_RILASCIATO}\n\n{corpo}{separatore}{dopo}"


def data_italiana(giorno: date) -> str:
    """Per esempio «4 dicembre 2026»."""
    return f"{giorno.day} {MESI[giorno.month - 1]} {giorno.year}"


def rilascia(testo: str, versione: str, giorno: date, titolo: str = "") -> str:
    """Trasforma "Non rilasciato" nella sezione della versione e ne apre una vuota."""
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.]+)?", versione):
        raise SystemExit(f"Versione non valida: {versione} (forma attesa: 0.3.0).")
    if f"## {versione} · " in testo:
        raise SystemExit(f"La versione {versione} è già nel changelog.")
    prima, corpo, dopo = dividi(testo)
    if corpo.strip() in ("", VUOTA):
        raise SystemExit("Non c'è niente da rilasciare.")
    intestazione = f"## {versione} · {data_italiana(giorno)}"
    if titolo:
        intestazione += f" · {titolo}"
    return (
        f"{prima}{TITOLO_NON_RILASCIATO}\n\n{VUOTA}\n\n"
        f"{intestazione}\n{corpo.rstrip()}\n" + ("\n" + dopo if dopo else "")
    )


def atteso(testo: str, dove: Path = RADICE) -> str:
    """Il changelog com'è dopo aver rigenerato "Non rilasciato" dai commit."""
    partenza = punto_di_partenza(testo, dove)
    return con_sezione(testo, corpo_non_rilasciato(commit_dopo(partenza, dove)))


def main(argomenti: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    azione = parser.add_mutually_exclusive_group()
    azione.add_argument(
        "--controlla",
        action="store_true",
        help="non scrive: esce con 1 se non è aggiornato",
    )
    azione.add_argument(
        "--rilascia", metavar="VERSIONE", help="chiude la sezione come versione"
    )
    parser.add_argument(
        "--titolo", default="", help="titolo breve della versione, con --rilascia"
    )
    scelte = parser.parse_args(argomenti)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    testo = CHANGELOG.read_text("utf-8")
    nuovo = atteso(testo)
    if scelte.controlla:
        if nuovo == testo:
            print("CHANGELOG.md è aggiornato.")
            return 0
        print(
            "CHANGELOG.md non è aggiornato: lancia `uv run python scripts/aggiorna_changelog.py` e fai commit."
        )
        print("Se main è andato avanti, prima `git merge origin/main`.")
        return 1
    if scelte.rilascia:
        nuovo = rilascia(nuovo, scelte.rilascia, date.today(), scelte.titolo)
    if nuovo != testo:
        CHANGELOG.write_text(nuovo, "utf-8")
        print("CHANGELOG.md aggiornato.")
    else:
        print("CHANGELOG.md era già aggiornato.")
    if scelte.rilascia:
        print(
            f"Ora: commit, poi `git tag -a v{scelte.rilascia}` sul commit del rilascio."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
