"""Prepara la tua copia di AdFlow Suite: main, dipendenze, database e frontend.

Dalla radice del repository:

    uv run python prepara.py          aggiorna e prepara l'ambiente, anche la prima volta
    uv run python prepara.py --stato  mostra lo stato senza toccare nulla

Cosa fa, in ordine: scarica le novità da GitHub e aggiorna `main` (mai il tuo
branch di lavoro, mai con modifiche non salvate di mezzo), crea `.venv` e
installa le dipendenze cambiate e l'hook di pre-commit, scarica Mailpit (il
catcher della posta locale) in `.strumenti/`, la prima volta copia
`backend/.env.example` in `backend/.env` e si ferma perché si mettano le
credenziali di PostgreSQL, crea i database `adflow` e `adflow_test` se mancano,
li porta all'ultima migrazione, installa le dipendenze del frontend se mancano
ed elenca le PR aperte. Dopo, `uv run python avvia.py` avvia tutto.

Restano da installare a mano, una volta: uv, PostgreSQL 16 e Node 22+.

Con `--stato` non scarica, non installa e non migra: dice su che branch sei,
quanto sei avanti e indietro rispetto all'ultima copia scaricata di `main`, se
hai modifiche non salvate, che cosa manca dell'ambiente e se il database è
all'ultima migrazione.

Usa solo la libreria standard: funziona anche prima di installare le dipendenze.
"""

from __future__ import annotations

import hashlib
import io
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

RADICE = Path(__file__).resolve().parent
BACKEND = RADICE / "backend"
STRUMENTI = RADICE / ".strumenti"

# Mailpit (licenza MIT, github.com/axllent/mailpit): il catcher della posta
# locale, dove arrivano notifiche e inviti in sviluppo e nella demo. Versione
# fissa, con lo SHA-256 pubblicato da GitHub per ogni pacchetto: un file
# diverso non si installa. Per aggiornarla si cambiano versione e impronte.
MAILPIT_VERSIONE = "v1.34.1"
MAILPIT_PACCHETTI = {
    ("linux", "amd64"): (
        "mailpit-linux-amd64.tar.gz",
        "018fb5d931f8d3725ea46839622fcb89ab2440a104186c7f410a74ada04895cc",
    ),
    ("linux", "arm64"): (
        "mailpit-linux-arm64.tar.gz",
        "0561a0dd94fa42836854c10eaadce02d176e8ff0cbfb556243d92ccc5dbf473b",
    ),
    ("darwin", "amd64"): (
        "mailpit-darwin-amd64.tar.gz",
        "85521713bd38f73c6fce2ffdfd756df1644f6e6e294334aa944d485e76c45d56",
    ),
    ("darwin", "arm64"): (
        "mailpit-darwin-arm64.tar.gz",
        "78d38a3a625d52133cc1542fda6f2936eae9e27b21996b89ca777a85d906144e",
    ),
    ("windows", "amd64"): (
        "mailpit-windows-amd64.zip",
        "6a562cb4d37d5806fa024e0614de7513e0b132934d47bd9b249bed1ff31eced3",
    ),
    ("windows", "arm64"): (
        "mailpit-windows-arm64.zip",
        "068687040bb9eb7deaf626406e73cec0ad139bd34079de10b5c8a7c2d737c822",
    ),
}

USO = "Uso: uv run python prepara.py [--stato]"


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


def aggiorna_repository() -> None:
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


def prepara_ambiente() -> bool:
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


def piattaforma() -> tuple[str, str]:
    """Sistema e processore nei nomi dei pacchetti di Mailpit."""
    sistema = platform.system().lower()
    macchina = platform.machine().lower()
    processore = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64"}.get(
        macchina, macchina
    )
    return sistema, processore


def eseguibile_mailpit(cartella: Path | None = None) -> Path:
    """Dove `prepara.py` mette Mailpit (e dove `avvia.py` lo cerca)."""
    nome = "mailpit.exe" if platform.system() == "Windows" else "mailpit"
    return (cartella or STRUMENTI) / nome


def scarica(url: str) -> bytes:
    with urlopen(url, timeout=60) as risposta:
        return risposta.read()


def estrai_mailpit(pacchetto: str, contenuto: bytes, destinazione: Path) -> None:
    """Estrae solo l'eseguibile, senza percorsi presi dall'archivio."""
    nome = destinazione.name
    if pacchetto.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(contenuto)) as archivio:
            dati = archivio.read(nome)
    else:
        with tarfile.open(fileobj=io.BytesIO(contenuto), mode="r:gz") as archivio:
            membro = archivio.getmember(nome)
            if not membro.isfile():
                raise ValueError("nel pacchetto Mailpit non è un file")
            estratto = archivio.extractfile(membro)
            if estratto is None:
                raise ValueError("nel pacchetto manca l'eseguibile")
            dati = estratto.read()
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    provvisorio = destinazione.with_suffix(".scaricando")
    provvisorio.write_bytes(dati)
    provvisorio.chmod(0o755)
    provvisorio.replace(destinazione)


def prepara_mailpit() -> None:
    """Scarica Mailpit in `.strumenti/` se non c'è già (lì o nel PATH)."""
    destinazione = eseguibile_mailpit()
    if destinazione.exists():
        passo("posta", f"Mailpit presente in {destinazione.relative_to(RADICE)}")
        return
    if shutil.which("mailpit"):
        passo("posta", "Mailpit già installato nel sistema")
        return
    pacchetto = MAILPIT_PACCHETTI.get(piattaforma())
    if pacchetto is None:
        passo(
            "posta",
            "Mailpit non ha un pacchetto per questo sistema: installalo da "
            "mailpit.axllent.org",
        )
        return
    nome, impronta = pacchetto
    url = (
        f"https://github.com/axllent/mailpit/releases/download/"
        f"{MAILPIT_VERSIONE}/{nome}"
    )
    try:
        contenuto = scarica(url)
    except (URLError, OSError) as errore:
        passo("posta", f"non riesco a scaricare Mailpit: {errore}")
        return
    if hashlib.sha256(contenuto).hexdigest() != impronta:
        passo("posta", "il pacchetto di Mailpit non è quello atteso: non lo installo")
        return
    try:
        estrai_mailpit(nome, contenuto, destinazione)
    except (KeyError, ValueError, OSError, tarfile.TarError, zipfile.BadZipFile) as e:
        passo("posta", f"non riesco a estrarre Mailpit: {e}")
        return
    passo("posta", f"Mailpit {MAILPIT_VERSIONE} installato in .strumenti/")


def crea_database() -> bool:
    """Crea `adflow` e `adflow_test` se mancano; False se non ci riesce."""
    codice, uscita = esegui("uv", "run", "python", "backend/scripts/crea_database.py")
    if codice == 0:
        creati = [
            r.split(":")[0] for r in uscita.splitlines() if r.endswith(": creato")
        ]
        passo("database", "creati: " + ", ".join(creati) if creati else "presenti")
        return True
    passo("database", "non riesco a crearli", uscita)
    print("               PostgreSQL è acceso? L'utente di backend/.env può creare")
    print(
        "               database? Altrimenti: createdb adflow e createdb adflow_test."
    )
    return False


def problema_database(uscita: str) -> str:
    """Il motivo probabile di un errore di Alembic, detto in una riga."""
    if "Can't locate revision" in uscita:
        return (
            "il database è a una migrazione che questo branch non conosce "
            "(presa da un altro branch?)"
        )
    return "PostgreSQL è acceso? backend/.env ha le credenziali giuste?"


def migra_database() -> None:
    codice, uscita = esegui("uv", "run", "alembic", "upgrade", "head", dove=BACKEND)
    if codice == 0:
        passo("database", "all'ultima migrazione")
    else:
        passo("database", "non riesco a migrare", uscita)
        print(f"               {problema_database(uscita)}")


def prepara_frontend() -> None:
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
            "(all'ultimo scaricamento: `uv run python prepara.py` lo aggiorna)",
        )
    _, sporco = git("status", "--porcelain", "--untracked-files=no")
    passo("modifiche", "ci sono modifiche non salvate" if sporco else "tutto salvato")


def stato_migrazione(codice: int, uscita: str) -> str:
    """Che cosa dice `alembic current`: all'ultima migrazione, indietro o non leggibile."""
    if codice != 0:
        return f"non leggibile: {problema_database(uscita)}"
    if "(head)" in uscita:
        return "all'ultima migrazione"
    return "non all'ultima migrazione: `uv run python prepara.py` la applica"


def stato_ambiente() -> None:
    venv = (RADICE / ".venv").exists()
    env = (BACKEND / ".env").exists()
    passo("ambiente", ".venv presente" if venv else "manca .venv")
    passo("backend/.env", "presente" if env else "manca")
    mailpit = eseguibile_mailpit().exists() or shutil.which("mailpit")
    passo("posta", "Mailpit presente" if mailpit else "manca Mailpit")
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

    print("AdFlow Suite · preparazione")
    aggiorna_repository()
    pronto = prepara_ambiente()
    prepara_mailpit()
    if pronto:
        # Anche se non riesce a crearli (per esempio senza accesso al database
        # di servizio `postgres`), i database possono esserci già: si migra.
        crea_database()
        migra_database()
    prepara_frontend()
    pr_aperte()
    print("\nPer avviare API, worker e frontend: uv run python avvia.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
