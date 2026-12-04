"""Errori dei service: main.py li trasforma in {"detail": "messaggio"}."""

from collections.abc import Iterable, Mapping
from typing import Any


class ErroreDominio(Exception):
    """Errore di un service: ``main.py`` lo traduce nel suo codice HTTP.

    I service sollevano solo queste classi, mai ``HTTPException``
    (architettura §7); ``messaggio`` è la frase in italiano per l'utente.
    """

    status_code: int = 500

    def __init__(self, messaggio: str) -> None:
        super().__init__(messaggio)
        self.messaggio = messaggio


class NonAutenticato(ErroreDominio):
    """401: nessuna sessione valida."""

    status_code = 401


class NonPermesso(ErroreDominio):
    """403: il ruolo non permette l'operazione."""

    status_code = 403


class NonTrovato(ErroreDominio):
    """404: la risorsa non esiste o è di un altro artigiano."""

    status_code = 404


class StatoNonValido(ErroreDominio):
    """409: lo stato attuale non ammette l'operazione (le regole R-xx)."""

    status_code = 409


class DatiNonValidi(ErroreDominio):
    """422: i dati ricevuti non sono validi."""

    status_code = 422


class ServizioNonDisponibile(ErroreDominio):
    """503: un servizio necessario (database, disco) non risponde."""

    status_code = 503


def frase_di_validazione(errori: Iterable[Mapping[str, Any]]) -> str:
    """La frase in italiano per un 422 dello schema (constitution §4).

    ``errori`` sono quelli di ``RequestValidationError.errors()``. Se un
    validatore di uno schema ha dato il suo messaggio (un ``ValueError``,
    scritto in italiano), la frase è quel messaggio: il primo. Altrimenti è
    «Dati non validi.» con i nomi dei campi da controllare. I valori ricevuti
    non entrano mai nella frase.
    """
    errori = list(errori)
    for errore in errori:
        causa = (errore.get("ctx") or {}).get("error")
        if errore.get("type") == "value_error" and isinstance(causa, ValueError):
            messaggio = str(causa).strip()
            if messaggio:
                return messaggio
    campi: list[str] = []
    for errore in errori:
        posizione = errore.get("loc") or ()
        # ("body", "titolo"), ("query", "stato"): il primo è da dove arriva.
        campo = posizione[1] if len(posizione) > 1 else None
        if isinstance(campo, str) and campo not in campi:
            campi.append(campo)
    if campi:
        return f"Dati non validi. Controllare: {', '.join(campi)}."
    return "Dati non validi."
