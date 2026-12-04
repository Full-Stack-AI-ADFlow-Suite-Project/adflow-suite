"""Prova del ritocco in un ambiente separato dall'applicazione (ADR-124, RT-32).

Da ``backend/``::

    uv run python scripts/prova_ritocco_isolata.py --cartella PERCORSO --nome NOME

Per ogni prova crea (o riusa) un database ``adflow_prova_<nome>`` e una cartella
``<radice>/<nome>/`` (default ``~/prove-ritocco``) con ``archivio/`` per i file dell'app
e ``uscita/`` per rapporto, foglio di confronto e JPEG delle varianti. Poi migra il
database, fa il seed, e lancia ``python -m app.cli prova-ritocco`` con quegli indirizzi.
Il provider, i modelli e la chiave restano quelli di ``backend/.env`` (nessun valore
viene stampato). Il database dell'applicazione, quello dei test e il loro archivio non
si toccano. Con ``AI_PROVIDER=litellm`` la prova **spende denaro**.

Prezzi: se in ``.env`` quelli dell'ingresso e dell'uscita sono a zero, si usano
2,50 e 10,00 dollari per milione di token (gpt-4o) solo per il costo del rapporto.
"""

import argparse
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.cli import UTENTI_SEED  # noqa: E402
from app.core.config import leggi_impostazioni  # noqa: E402
from app.core.db import crea_motore  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
PREZZO_INGRESSO = "2.50"
PREZZO_USCITA = "10.00"


def _nome_valido(nome: str) -> str:
    if not re.fullmatch(r"[a-z0-9_]{1,30}", nome):
        raise SystemExit("Il nome della prova: minuscole, cifre e «_», al massimo 30.")
    return nome


def _prepara_database(base: str, nome_db: str) -> str:
    """Crea il database di prova se manca e ne restituisce l'indirizzo."""
    url = make_url(base)
    if url.database in (None, nome_db) or nome_db.endswith("_test"):
        raise SystemExit(
            "Il database di prova deve essere diverso da quello esistente."
        )
    amministrazione = crea_motore(
        url.set(database="postgres").render_as_string(hide_password=False)
    ).execution_options(isolation_level="AUTOCOMMIT")
    with amministrazione.connect() as conn:
        esiste = conn.scalar(
            text("select 1 from pg_database where datname = :n"), {"n": nome_db}
        )
        if not esiste:
            conn.execute(text(f'create database "{nome_db}"'))
    amministrazione.dispose()
    return url.set(database=nome_db).render_as_string(hide_password=False)


def _lancia(argomenti: list[str], ambiente: dict[str, str]) -> int:
    return subprocess.run(
        [sys.executable, *argomenti], cwd=BACKEND, env=ambiente, check=False
    ).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cartella", required=True, type=Path)
    parser.add_argument("--nome", required=True, type=_nome_valido)
    parser.add_argument("--radice", type=Path, default=Path.home() / "prove-ritocco")
    parser.add_argument("--verita", type=Path, default=None)
    parser.add_argument(
        "--artigiano",
        default=UTENTI_SEED[0][0],
        help="email dell'artigiano la cui bottega ospita la prova (default: quello del seed)",
    )
    argomenti = parser.parse_args()

    if not argomenti.cartella.is_dir():
        raise SystemExit(f"La cartella delle foto non esiste: {argomenti.cartella}")
    impostazioni = leggi_impostazioni()
    radice = (argomenti.radice / argomenti.nome).resolve()
    archivio = radice / "archivio"
    uscita = radice / "uscita"
    if radice == Path(impostazioni.archivio_foto_dir).resolve():
        raise SystemExit("La cartella della prova coincide con l'archivio dell'app.")
    if argomenti.cartella.resolve() in (archivio, uscita):
        raise SystemExit("La cartella delle foto non può essere quella di uscita.")
    archivio.mkdir(parents=True, exist_ok=True)
    uscita.mkdir(parents=True, exist_ok=True)

    nome_db = f"adflow_prova_{argomenti.nome}"
    ambiente = dict(os.environ)
    ambiente["DATABASE_URL"] = _prepara_database(impostazioni.database_url, nome_db)
    ambiente["ARCHIVIO_FOTO_DIR"] = str(archivio)
    ambiente["PROVA_PASSWORD"] = secrets.token_urlsafe(
        16
    )  # solo per il seed, mai stampata
    if impostazioni.ai_prezzo_ingresso_milione == 0:
        ambiente["AI_PREZZO_INGRESSO_MILIONE"] = PREZZO_INGRESSO
    if impostazioni.ai_prezzo_uscita_milione == 0:
        ambiente["AI_PREZZO_USCITA_MILIONE"] = PREZZO_USCITA

    print(f"Prova «{argomenti.nome}»: database {nome_db}, cartella {radice}")
    print(f"Provider AI: {impostazioni.ai_provider}")
    passi = [
        ["-m", "alembic", "upgrade", "head"],
        [
            "-c",
            "import os\n"
            "from app.cli import esegui_seed\n"
            "from app.core.db import transazione\n"
            "with transazione() as db:\n"
            "    esegui_seed(db, os.environ['PROVA_PASSWORD'])\n",
        ],
        [
            "-m",
            "app.cli",
            "prova-ritocco",
            "--cartella",
            str(argomenti.cartella),
            "--uscita",
            str(uscita),
            "--artigiano",
            argomenti.artigiano,
            *(["--verita", str(argomenti.verita)] if argomenti.verita else []),
        ],
    ]
    for passo in passi:
        codice = _lancia(passo, ambiente)
        if codice != 0:
            return codice
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
