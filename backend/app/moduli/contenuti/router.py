"""Endpoint del modulo contenuti: chiamano service.py, senza logica di business."""
from datetime import date, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.adapters.ai.base import TIPI_USO
from app.core.db import get_db
from app.core.orologio import adesso
from app.core.percorsi import IdPercorso, IdQueryOpzionale
from app.moduli.accesso.service import richiede_ruolo

from . import avanzamento, service, settimana
from .schemas import (
    AvanzamentoGenerazione,
    CalendarioCampagna,
    CalendarioSettimana,
    ChiamataAIDettaglio,
    NumeriAI,
    PaginaChiamateAI,
    ValutazioneAISchema,
    VotoAI,
)

router = APIRouter(tags=["contenuti"])

# I tipi di chiamata che lo storico sa filtrare (``adapters/ai/base.py``).
TipoChiamataAI = Literal[*TIPI_USO]


@router.get("/calendario", response_model=CalendarioSettimana)
def calendario_settimanale(
    db: Annotated[Session, Depends(get_db, scope="function")],
    utente: Annotated[Any, Depends(richiede_ruolo("artigiano", "operatore"))],
    ora: Annotated[datetime, Depends(adesso)],
    response: Response,
    dal: Annotated[date | None, Query()] = None,
) -> CalendarioSettimana:
    """La settimana da lunedì a domenica: i post dell'artigiano, o di tutti (R-48)."""
    response.headers["Cache-Control"] = "no-store"
    return settimana.leggi(db, utente.id, utente.ruolo, dal, ora)


@router.get("/campagne/{id}/calendario", response_model=CalendarioCampagna)
def calendario(
    id: IdPercorso,
    db: Annotated[Session, Depends(get_db, scope="function")],
    utente: Annotated[Any, Depends(richiede_ruolo("artigiano", "operatore"))],
    response: Response,
) -> CalendarioCampagna:
    response.headers["Cache-Control"] = "no-store"
    return service.calendario_campagna(db, id, utente.id, utente.ruolo)


@router.get("/campagne/{id}/avanzamento", response_model=AvanzamentoGenerazione)
def avanzamento_generazione(
    id: IdPercorso,
    db: Annotated[Session, Depends(get_db, scope="function")],
    utente: Annotated[Any, Depends(richiede_ruolo("artigiano", "operatore"))],
    response: Response,
) -> AvanzamentoGenerazione:
    """Quanto della generazione è fatto: per la barra delle pagine campagna."""
    response.headers["Cache-Control"] = "no-store"
    return avanzamento.avanzamento(db, id, utente.id, utente.ruolo)


# --- Storico dell'AI (R-50): solo operatore, l'admin passa ---------------------


@router.get("/storico-ai", response_model=PaginaChiamateAI)
def storico_ai(
    db: Annotated[Session, Depends(get_db, scope="function")],
    _: Annotated[Any, Depends(richiede_ruolo("operatore"))],
    response: Response,
    campagna_id: IdQueryOpzionale = None,
    tipo: Annotated[TipoChiamataAI | None, Query()] = None,
    modello: Annotated[str | None, Query()] = None,
    versione_prompt: Annotated[str | None, Query()] = None,
    esito: Annotated[str | None, Query()] = None,
    dal: Annotated[date | None, Query()] = None,
    al: Annotated[date | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> PaginaChiamateAI:
    """Le chiamate all'AI, dalla più recente, 50 per pagina; `dal` e `al` (Roma) compresi."""
    response.headers["Cache-Control"] = "no-store"
    return service.storico_ai(
        db,
        campagna_id=campagna_id,
        tipo=tipo,
        modello=modello,
        versione_prompt=versione_prompt,
        esito=esito,
        dal=dal,
        al=al,
        pagina=pagina,
    )


# `/storico-ai/numeri` prima di `/storico-ai/{id}`: il percorso fisso vince.
@router.get("/storico-ai/numeri", response_model=NumeriAI)
def numeri_ai(
    db: Annotated[Session, Depends(get_db, scope="function")],
    _: Annotated[Any, Depends(richiede_ruolo("operatore"))],
    response: Response,
    campagna_id: IdQueryOpzionale = None,
    tipo: Annotated[TipoChiamataAI | None, Query()] = None,
    modello: Annotated[str | None, Query()] = None,
    versione_prompt: Annotated[str | None, Query()] = None,
    esito: Annotated[str | None, Query()] = None,
    dal: Annotated[date | None, Query()] = None,
    al: Annotated[date | None, Query()] = None,
) -> NumeriAI:
    response.headers["Cache-Control"] = "no-store"
    return service.numeri_ai(
        db,
        campagna_id=campagna_id,
        tipo=tipo,
        modello=modello,
        versione_prompt=versione_prompt,
        esito=esito,
        dal=dal,
        al=al,
    )


@router.get("/storico-ai/{id}", response_model=ChiamataAIDettaglio)
def chiamata_ai(
    id: IdPercorso,
    db: Annotated[Session, Depends(get_db, scope="function")],
    _: Annotated[Any, Depends(richiede_ruolo("operatore"))],
    response: Response,
) -> ChiamataAIDettaglio:
    """Richiesta, risposta, errore e valutazioni; 404 se la chiamata non c'è."""
    response.headers["Cache-Control"] = "no-store"
    return service.chiamata_ai(db, id)


@router.post("/storico-ai/{id}/voto", response_model=ValutazioneAISchema)
def vota_chiamata_ai(
    id: IdPercorso,
    dati: VotoAI,
    db: Annotated[Session, Depends(get_db, scope="function")],
    utente: Annotated[Any, Depends(richiede_ruolo("operatore"))],
) -> ValutazioneAISchema:
    """Aggiunge un voto da 1 a 5 con una nota; i voti di prima restano."""
    return service.vota_chiamata_ai(db, id, utente.id, dati.voto, dati.nota)
