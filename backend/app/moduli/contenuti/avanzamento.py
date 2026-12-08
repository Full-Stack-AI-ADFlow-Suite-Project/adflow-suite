"""Avanzamento della generazione di una campagna, per la barra delle pagine.

Si calcola da ciò che è già salvato, come ``generazione.prossima_tappa()``:
gruppi di foto analizzati, piano, post con la prima versione, uscite con
l'immagine AI. Ogni lavoro pesa quanto dura, in media: un'immagine AI circa
50 secondi, un testo circa 2 (Storico AI). L'immagine si crea una volta per
uscita e la usano i post di tutti i canali, quindi pesa una volta sola.

Prima del piano i post e le immagini non esistono ancora: si stimano dai post
chiesti e dalle foto caricate, e la stima si corregge quando il piano c'è.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.moduli.artigiani import service as artigiani
from app.moduli.campagne import service as campagne

from . import service
from .domain import IMMAGINE_AI
from .models import Post, VersionePost
from .schemas import AvanzamentoGenerazione

# Peso di ogni lavoro, in proporzione al tempo che richiede.
PESO_ANALISI = 2
PESO_PIANO = 4
PESO_TESTO = 1
PESO_IMMAGINE = 20

# Gli stati in cui la generazione deve ancora finire o è ferma a metà.
_PRIMA_DELLA_FINE = ("bozza", "inviata", "in_generazione", "generazione_fallita")


def _canali(campagna: Any) -> list[str]:
    """I canali su cui la campagna esce ancora (come ``generazione._canali``)."""
    tolti = set(campagna.canali_tolti or [])
    return [canale for canale in campagna.canali or [] if canale not in tolti]


def _utilizzabile(foto: Any) -> bool:
    """Una foto non ancora analizzata conta; dopo l'analisi, solo se idonea."""
    analisi = foto.analisi_ai
    return not isinstance(analisi, dict) or analisi.get("idonea") is not False


def _chiesti(campagna: Any) -> int:
    snapshot = campagna.profilo_snapshot
    frequenza = campagna.frequenza or (
        snapshot.get("frequenza") if isinstance(snapshot, dict) else None
    )
    return campagne.post_chiesti(
        artigiani.post_a_settimana(frequenza), campagna.inizio, campagna.fine
    )


def calcola(db: Session, campagna: Any) -> AvanzamentoGenerazione:
    """L'avanzamento della generazione di ``campagna``, da 0 a 100."""
    canali = _canali(campagna)
    gruppi = [
        g
        for g in campagne.gruppi_della_campagna(db, campagna.id)
        if g.origine == "caricate" and g.foto
    ]
    gruppi_analizzati = sum(
        all(foto.analisi_ai is not None for foto in g.foto) for g in gruppi
    )
    piano = service.piano_corrente(db, campagna.id)

    if piano is None:
        chiesti = _chiesti(campagna)
        foto = sum(_utilizzabile(f) for g in gruppi for f in g.foto)
        post_totali = chiesti * len(canali)
        post_scritti = 0
        immagini_totali = max(0, chiesti - foto) if canali else 0
        immagini_create = 0
    else:
        post = list(
            db.scalars(
                select(Post).where(
                    Post.campagna_id == campagna.id, Post.canale.in_(canali)
                )
            )
        )
        scritti = set(
            db.scalars(
                select(VersionePost.post_id).where(
                    VersionePost.post_id.in_([p.id for p in post])
                )
            )
        )
        post_totali = len(post)
        post_scritti = sum(p.id in scritti for p in post)
        # Un'uscita con immagine AI l'ha creata quando il primo dei suoi post
        # `immagine_ai` è stato scritto: immagine e testo stanno nello stesso passo.
        uscite_ai: dict[int, bool] = {}
        for p in post:
            if p.riempitivo == IMMAGINE_AI:
                uscite_ai[p.uscita_id] = uscite_ai.get(p.uscita_id, False) or (
                    p.id in scritti
                )
        immagini_totali = len(uscite_ai)
        immagini_create = sum(uscite_ai.values())

    if campagna.stato in _PRIMA_DELLA_FINE:
        totale = (
            PESO_ANALISI * len(gruppi)
            + PESO_PIANO
            + PESO_TESTO * post_totali
            + PESO_IMMAGINE * immagini_totali
        )
        fatto = (
            PESO_ANALISI * gruppi_analizzati
            + (PESO_PIANO if piano is not None else 0)
            + PESO_TESTO * post_scritti
            + PESO_IMMAGINE * immagini_create
        )
        percentuale = min(99, fatto * 100 // totale) if totale else 0
    else:
        percentuale = 100

    if campagna.stato not in _PRIMA_DELLA_FINE:
        tappa = "fine"
    elif gruppi_analizzati < len(gruppi):
        tappa = "analisi"
    elif piano is None:
        tappa = "piano"
    else:
        tappa = "post"

    return AvanzamentoGenerazione(
        stato=campagna.stato,
        tappa=tappa,
        percentuale=percentuale,
        post_scritti=post_scritti,
        post_totali=post_totali,
        immagini_create=immagini_create,
        immagini_totali=immagini_totali,
        stimato=piano is None,
    )


def avanzamento(
    db: Session, campagna_id: int, utente_id: int, ruolo: str
) -> AvanzamentoGenerazione:
    """L'avanzamento, per il proprietario della campagna e per gli operatori."""
    campagna = campagne.campagna_leggibile(db, campagna_id, utente_id, ruolo)
    return calcola(db, campagna)
