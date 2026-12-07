"""Nomi dei job e funzione di accodamento (architettura §4)."""

import contextlib
import re
from collections.abc import Generator
from threading import Lock
from typing import Any

import procrastinate
import procrastinate.sync_psycopg_connector
import psycopg
from procrastinate import exceptions, manager
from sqlalchemy import make_url

from app.core.config import leggi_impostazioni


def _applica_patch_multilingua_procrastinate() -> None:
    """Compatibilità con PostgreSQL non in lingua inglese (es. Windows in italiano).

    Procrastinate cerca 'Key ((.*?))=((.*?))' nei dettagli di un UniqueViolation.
    In italiano PostgreSQL stampa 'La chiave ((.*?))=((.*?))', causando un AssertionError.
    """

    @contextlib.contextmanager
    def _wrap_exceptions() -> Generator[None, None, None]:
        try:
            yield
        except psycopg.errors.UniqueViolation as exc:
            constraint_name = exc.diag.constraint_name
            queueing_lock = None
            if constraint_name == manager.QUEUEING_LOCK_CONSTRAINT:
                detail = exc.diag.message_detail or ""
                match = re.search(
                    r"\((queueing_lock)\)=\((.*?)\)", detail
                ) or re.search(r"Key \((.*?)\)=\((.*?)\)", detail)
                if match:
                    _, queueing_lock = match.groups()
                else:
                    queueing_lock = "unknown"
            raise exceptions.UniqueViolation(
                constraint_name=constraint_name, queueing_lock=queueing_lock
            )
        except psycopg.Error as exc:
            raise exceptions.ConnectorException from exc

    procrastinate.sync_psycopg_connector.wrap_exceptions = _wrap_exceptions


_applica_patch_multilingua_procrastinate()


def indirizzo_psycopg(url: str) -> str:
    """L'indirizzo di `.env` senza il nome del driver: psycopg non accetta `+psycopg`."""
    return make_url(url).set(drivername="postgresql").render_as_string(False)


app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(
        conninfo=indirizzo_psycopg(leggi_impostazioni().database_url)
    )
)
_apertura = Lock()

# Chi accoda salva alla fine della sua richiesta: un job partito prima troverebbe
# lo stato vecchio e non farebbe nulla. Per questo parte qualche secondo dopo.
ATTESA_PARTENZA_SECONDI = 3

# I nomi fanno parte del contratto tra i moduli (architettura §4). Solo i job dell'MVP:
# ritocco, promemoria e metriche sono in roadmap (ADR-114).
GENERA_CAMPAGNA = "genera_campagna"
TICK_PUBBLICAZIONE = "tick_pubblicazione"
# La pubblicazione subito di una campagna per la presentazione (app.cli
# pubblica-campagna): la esegue il worker, mai insieme al tick.
PUBBLICA_CAMPAGNA = "pubblica_campagna"
RIGENERA_POST = "rigenera_post"
RIGENERA_IMMAGINE = "rigenera_immagine"
INVIA_NOTIFICA = "invia_notifica"
# L'email con il link di attivazione dell'artigiano (ADR-128).
INVIA_INVITO = "invia_invito"

_NOMI_JOB = {
    GENERA_CAMPAGNA,
    TICK_PUBBLICAZIONE,
    PUBBLICA_CAMPAGNA,
    RIGENERA_POST,
    RIGENERA_IMMAGINE,
    INVIA_NOTIFICA,
    INVIA_INVITO,
}

# Job che non devono girare insieme a un altro: stesso lock, uno alla volta.
# Chi accoda non importa il worker, quindi il lock si decide qui.
_LOCK_DEI_JOB = {PUBBLICA_CAMPAGNA: TICK_PUBBLICAZIONE}


def accoda(nome: str, **kwargs: Any) -> int:
    """Accoda un job per nome senza importare il modulo destinatario.

    Restituisce l'id del job. Il worker lo prende dopo `ATTESA_PARTENZA_SECONDI`,
    quando chi l'ha accodato ha salvato.
    """
    if nome not in _NOMI_JOB:
        raise ValueError(f"Nome job non valido: {nome}")

    attesa = {"seconds": ATTESA_PARTENZA_SECONDI} if ATTESA_PARTENZA_SECONDI else None
    opzioni: dict[str, Any] = {"schedule_in": attesa}
    if nome in _LOCK_DEI_JOB:
        opzioni["lock"] = _LOCK_DEI_JOB[nome]
    job = app.configure_task(nome, **opzioni)
    try:
        return job.defer(**kwargs)
    except procrastinate.exceptions.AppNotOpen:
        # Nell'API la coda si apre al primo job; nel worker è già aperta.
        with _apertura:
            app.open()
        return job.defer(**kwargs)
