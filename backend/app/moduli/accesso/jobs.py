"""Job del modulo accesso: chiamano service.py, senza logica di business."""

import logging

from procrastinate import JobContext, RetryStrategy

from app.core.coda import INVIA_INVITO, app
from app.core.db import transazione
from app.core.orologio import adesso

from . import service

logger = logging.getLogger(__name__)

# Come le notifiche (architettura §4): il primo tentativo più due riprove.
TENTATIVI = 3
ATTESA_SECONDI = 30


class InvitoDaRiprovare(Exception):
    """Chiede a Procrastinate di rieseguire il job dopo l'attesa."""


def esegui_invito(utente_id: int, nuovo: bool, tentativo: int) -> bool:
    """Un tentativo di ``invia_invito``; vero se ne serve un altro.

    Nel log va solo il tipo dell'errore: mai indirizzo, nome, link o token.
    Dopo l'ultimo tentativo l'account resta in attesa e l'operatore può
    mandare un nuovo invito dalla scheda dell'artigiano.
    """
    try:
        with transazione() as db:
            service.manda_invito(db, utente_id, adesso(), nuovo=nuovo)
        return False
    except Exception as errore:
        ultimo = tentativo >= TENTATIVI
        logger.warning(
            "invia_invito utente %s, tentativo %s di %s: %s%s",
            utente_id,
            tentativo,
            TENTATIVI,
            type(errore).__name__,
            " (rinuncio)" if ultimo else "",
        )
        return not ultimo


@app.task(
    name=INVIA_INVITO,
    pass_context=True,
    # Una riprova in meno dei tentativi: la prima esecuzione non è un retry.
    retry=RetryStrategy(
        max_attempts=TENTATIVI - 1,
        wait=ATTESA_SECONDI,
        retry_exceptions=[InvitoDaRiprovare],
    ),
)
def invia_invito(context: JobContext, utente_id: int, nuovo: bool = False) -> None:
    """Manda all'artigiano l'email con il link di attivazione (ADR-128)."""
    if esegui_invito(utente_id, nuovo, context.job.attempts + 1):
        raise InvitoDaRiprovare(f"Invito {utente_id}: serve un nuovo tentativo.")
