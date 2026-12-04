"""Allinea la tua copia di AdFlow Suite: main, dipendenze, database e frontend.

Dalla radice del repository:

    uv run python allinea.py          aggiorna e prepara l'ambiente, anche la prima volta
    uv run python allinea.py --stato  mostra lo stato senza toccare nulla

Cosa fa, in ordine: scarica le novità da GitHub e aggiorna `main` (mai il tuo
branch di lavoro, mai con modifiche non salvate di mezzo), crea `.venv` e
installa le dipendenze cambiate e l'hook di pre-commit, la prima volta copia
`backend/.env.example` in `backend/.env` e si ferma perché si mettano le
credenziali di PostgreSQL, porta il database all'ultima migrazione, installa le
dipendenze del frontend se mancano ed elenca le PR aperte.

Con `--stato` non scarica, non installa e non migra: dice su che branch sei,
quanto sei avanti e indietro rispetto all'ultima copia scaricata di `main`, se
hai modifiche non salvate, che cosa manca dell'ambiente e se il database è
all'ultima migrazione.

Usa solo la libreria standard: funziona anche prima di installare le dipendenze.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent
BACKEND = RADICE / "backend"

USO = "Uso: uv run python allinea.py [--stato]"


# --- comandi -----------------------------------------------------------------


def esegui(*comando: str, dove: Path = RADICE) -> tuple[int, str]:
    """Lancia un comando e restituisce codice di uscita e ciò che ha scritto."""
    try:
        esito = subprocess.run(
            comando,
            cwd=dove,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        return 127, f"comando non trovato: {comando[0]}"
    return esito.returncode, (esito.stdout + esito.stderr).strip()


def git(*argomenti: str) -> tuple[int, str]:
    return esegui("git", *argomenti)


def passo(nome: str, esito: str, dettaglio: str = "") -> None:
    print(f"  {nome:<12} {esito}")
    for riga in dettaglio.splitlines()[-6:]:
        print(f"               {riga}")


def allinea_repository() -> None:
    codice, _ = git("fetch", "--prune", "origin")
    if codice != 0:
        passo("GitHub", "non raggiungibile: lavoro con ciò che c'è in locale")
    _, branch = git("branch", "--show-current")
    _, sporco = git("status", "--porcelain", "--untracked-files=no")

    if branch == "main":
        if sporco:
            passo("main", "hai modifiche non salvate su main: non lo aggiorno")
            print(
                "               Su main non si lavora: sposta le modifiche su un branch."
            )
            return
        _, prima = git("rev-parse", "HEAD")
        codice, uscita = git("pull", "--ff-only", "origin", "main")
        _, dopo = git("rev-parse", "HEAD")
        if codice != 0:
            passo("main", "non riesco ad aggiornarlo", uscita)
        elif prima == dopo:
            passo("main", "già aggiornato")
        else:
            _, nuovi = git("rev-list", "--count", f"{prima}..{dopo}")
            passo("main", f"aggiornato: {nuovi} commit nuovi")
        return

    passo("branch", f"sei su {branch or '(nessun branch)'}")
    _, indietro = git("rev-list", "--count", "HEAD..origin/main")
    codice, _ = git("merge-base", "--is-ancestor", "HEAD", "origin/main")
    if codice == 0:
        print("               È già tutto in main: torna su main con `git switch main`")
        print("               e rilancia questo comando.")
    elif indietro.isdigit() and int(indietro) > 0:
        print(
            f"               main ha {indietro} commit nuovi. Quando sei a un punto fermo:"
        )
        print("               `git merge origin/main`.")
    else:
        print("               È già allineato a main.")
    if sporco:
        print("               Hai modifiche non salvate: non le ho toccate.")


def allinea_ambiente() -> bool:
    """Dipendenze, file .env e hook. Restituisce False se il database non è pronto."""
    if shutil.which("uv") is None:
        passo("dipendenze", "manca uv: installalo (vedi README) e rilancia")
        return False
    if not (RADICE / ".venv").exists():
        codice, uscita = esegui("uv", "venv", "--python", "3.11", "--seed", ".venv")
        if codice != 0:
            passo("ambiente", "non riesco a creare .venv", uscita)
            return False
        passo("ambiente", "creato .venv")
    codice, uscita = esegui(
        "uv", "pip", "install", "-q", "-r", "backend/requirements-dev.txt"
    )
    passo(
        "dipendenze",
        "a posto" if codice == 0 else "errore",
        "" if codice == 0 else uscita,
    )

    if not (RADICE / ".git" / "hooks" / "pre-commit").exists():
        codice, _ = esegui("uv", "run", "pre-commit", "install")
        if codice == 0:
            passo("pre-commit", "installato")

    if not (BACKEND / ".env").exists():
        shutil.copyfile(BACKEND / ".env.example", BACKEND / ".env")
        passo("backend/.env", "creato da .env.example")
        print("               Aprilo, metti utente e password del tuo PostgreSQL in")
        print("               DATABASE_URL e DATABASE_URL_TEST, poi rilancia.")
        return False
    return True


def problema_database(uscita: str) -> str:
    """Il motivo probabile di un errore di Alembic, detto in una riga."""
    if "Can't locate revision" in uscita:
        return (
            "il database è a una migrazione che questo branch non conosce "
            "(presa da un altro branch?)"
        )
    return "PostgreSQL è acceso? backend/.env ha le credenziali giuste?"


def allinea_database() -> None:
    codice, uscita = esegui("uv", "run", "alembic", "upgrade", "head", dove=BACKEND)
    if codice == 0:
        passo("database", "all'ultima migrazione")
    else:
        passo("database", "non riesco a migrare", uscita)
        print(f"               {problema_database(uscita)}")


def allinea_frontend() -> None:
    frontend = RADICE / "frontend"
    if not (frontend / "package.json").exists():
        return
    if (frontend / "node_modules").exists():
        passo(
            "frontend",
            "node_modules presente (dopo un cambio di package.json: npm install)",
        )
        return
    # Su Windows npm è un file .cmd: va lanciato con il percorso intero.
    npm = shutil.which("npm")
    if npm is None:
        passo("frontend", "manca npm: installa Node 22+")
        return
    codice, uscita = esegui(npm, "install", dove=frontend)
    passo(
        "frontend",
        "dipendenze installate" if codice == 0 else "errore",
        "" if codice == 0 else uscita,
    )


def pr_aperte() -> None:
    if shutil.which("gh") is None:
        return
    codice, uscita = esegui(
        "gh",
        "pr",
        "list",
        "--state",
        "open",
        "--limit",
        "20",
        "--json",
        "number,title,headRefName,reviewDecision",
        "--template",
        '{{range .}}#{{.number}} {{.title}} ({{.headRefName}}){{if eq .reviewDecision "CHANGES_REQUESTED"}} · modifiche richieste{{end}}{{"\\n"}}{{end}}',
    )
    if codice != 0:
        return
    print("\nPR aperte:")
    for riga in uscita.splitlines() or ["nessuna"]:
        print(f"  {riga}")


# --- stato, senza toccare nulla ----------------------------------------------


def stato_repository() -> None:
    _, branch = git("branch", "--show-current")
    passo("branch", branch or "(nessun branch)")
    _, indietro = git("rev-list", "--count", "HEAD..origin/main")
    _, avanti = git("rev-list", "--count", "origin/main..HEAD")
    if indietro.isdigit() and avanti.isdigit():
        passo(
            "main",
            f"{indietro} commit indietro e {avanti} avanti rispetto a origin/main",
            "(all'ultimo scaricamento: `uv run python allinea.py` lo aggiorna)",
        )
    _, sporco = git("status", "--porcelain", "--untracked-files=no")
    passo("modifiche", "ci sono modifiche non salvate" if sporco else "tutto salvato")


def stato_migrazione(codice: int, uscita: str) -> str:
    """Che cosa dice `alembic current`: all'ultima migrazione, indietro o non leggibile."""
    if codice != 0:
        return f"non leggibile: {problema_database(uscita)}"
    if "(head)" in uscita:
        return "all'ultima migrazione"
    return "non all'ultima migrazione: `uv run python allinea.py` la applica"


def stato_ambiente() -> None:
    venv = (RADICE / ".venv").exists()
    env = (BACKEND / ".env").exists()
    passo("ambiente", ".venv presente" if venv else "manca .venv")
    passo("backend/.env", "presente" if env else "manca")
    if (RADICE / "frontend" / "package.json").exists():
        presenti = (RADICE / "frontend" / "node_modules").exists()
        passo("frontend", "node_modules presente" if presenti else "manca node_modules")
    if venv and env and shutil.which("uv") is not None:
        codice, uscita = esegui("uv", "run", "alembic", "current", dove=BACKEND)
        passo("database", stato_migrazione(codice, uscita))
    else:
        passo("database", "non controllato: prima serve l'ambiente")


# --- avvio -------------------------------------------------------------------


def main(argomenti: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sconosciuti = [a for a in argomenti if a != "--stato"]
    if sconosciuti:
        print(f"Argomento non previsto: {' '.join(sconosciuti)}")
        print(USO)
        return 2

    if "--stato" in argomenti:
        print("AdFlow Suite · stato")
        stato_repository()
        stato_ambiente()
        return 0

    print("AdFlow Suite · allineamento")
    allinea_repository()
    if allinea_ambiente():
        allinea_database()
    allinea_frontend()
    pr_aperte()
    print("\nPer avviare API, worker e frontend: uv run python avvia.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
