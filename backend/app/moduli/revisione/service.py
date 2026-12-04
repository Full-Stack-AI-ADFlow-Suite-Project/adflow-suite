"""Logica del modulo revisione: l'unica parte che gli altri moduli possono importare."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errori import StatoNonValido
from app.core.orologio import adesso as ora_adesso
from app.moduli.accesso import service as accesso
from app.moduli.campagne import service as campagne
from app.moduli.contenuti import service as contenuti

from . import scadenze as scadenze_modulo
from .models import Approvazione
from .schemas import (
    CampagnaSchema,
    ErroreSchema,
    FotoLegataSchema,
    FotoNonUsataSchema,
    GruppoFotoNonUsateSchema,
    GruppoSchema,
    PianoSchema,
    PostSchema,
    UscitaSchema,
    VediCampagnaSchema,
    VersionePostSchema,
)


def _versione(versione) -> VersionePostSchema:
    return VersionePostSchema(
        id=versione.id,
        numero=versione.numero,
        testo=versione.testo,
        hashtag=list(versione.hashtag),
        autore_id=versione.autore_id,
        tipo_intervento=versione.tipo_intervento,
        testo_proposto=versione.testo_proposto,
        nota=versione.nota,
        provider_ai=versione.provider_ai,
        modello_ai=versione.modello_ai,
        versione_prompt=versione.versione_prompt,
        errori_validazione=versione.errori_validazione,
        creata_il=versione.creata_il,
        foto=[
            FotoLegataSchema(foto_id=legame.foto_id, posizione=legame.posizione)
            for legame in versione.legami_foto
        ],
    )


def _post(post, stato_campagna: str, adesso: datetime) -> PostSchema:
    corrente = post.versione_corrente
    return PostSchema(
        post_id=post.id,
        canale=post.canale,
        formato=post.formato,
        riempitivo=post.riempitivo,
        data_ora=post.data_ora,
        stato=post.stato,
        da_rivedere=post.da_rivedere,
        controllato_da=post.controllato_da,
        controllato_il=post.controllato_il,
        intervento_in_corso=post.intervento_in_corso,
        intervento_dal=post.intervento_dal,
        versione_corrente=_versione(corrente) if corrente is not None else None,
        versioni=[_versione(v) for v in post.versioni],
        interventi=contenuti.interventi_ammessi(post, stato_campagna, adesso),
    )


def _causa_non_usata(origine: str, analisi: dict) -> str:
    """Perché una foto della campagna non è in nessun post (stessi criteri del piano)."""
    if origine != "caricata":
        return "altro"
    if analisi.get("idonea") is False:
        return "non_idonea"
    if analisi.get("simile_a"):
        return "doppione"
    if not analisi:
        return "non_analizzata"
    return "in_eccesso" if analisi.get("idonea") is True else "altro"


def vedi_campagna(
    db: Session,
    campagna_id: int,
    stato: str | None = None,
    adesso: datetime | None = None,
) -> VediCampagnaSchema:
    """Tutto ciò che serve alla pagina Vedi campagna (architettura §3, prodotto §2.3).

    In ogni stato dopo l'invio: la campagna, il piano corrente se c'è, le
    uscite con i post dei canali, le foto che il piano non usa con il motivo
    e l'ultimo errore della generazione. Con ``stato`` i post si filtrano;
    piano, uscite, foto ed errore restano quelli della campagna intera. Ogni
    post dice gli ``interventi`` che l'operatore può fare ``adesso`` (R-16);
    senza ``adesso`` vale l'ora di ``core.orologio``.
    """
    if adesso is None:
        adesso = ora_adesso()
    record = campagne.campagna(db, campagna_id)
    post = contenuti.post_della_campagna(db, campagna_id)
    usate = {
        legame.foto_id
        for uno in post
        for versione in uno.versioni
        for legame in versione.legami_foto
    }
    if stato is not None:
        post = [uno for uno in post if uno.stato == stato]
    per_uscita = {}
    for uno in post:
        per_uscita.setdefault(uno.uscita_id, []).append(uno)

    gruppi = {g.id: g for g in campagne.gruppi_della_campagna(db, campagna_id)}
    uscite = [
        UscitaSchema(
            id=uscita.id,
            numero=uscita.numero,
            tema=uscita.tema,
            gruppo=(
                GruppoSchema.model_validate(gruppi[uscita.gruppo_id])
                if uscita.gruppo_id in gruppi
                else None
            ),
            post=[
                _post(uno, record.stato, adesso)
                for uno in per_uscita.get(uscita.id, [])
            ],
        )
        for uscita in contenuti.uscite_della_campagna(db, campagna_id)
    ]

    non_usate: dict[int | None, list[FotoNonUsataSchema]] = {}
    for foto in campagne.foto_della_campagna(db, campagna_id):
        if foto.id in usate:
            continue
        analisi = foto.analisi_ai if isinstance(foto.analisi_ai, dict) else {}
        simile_a = analisi.get("simile_a")
        causa = _causa_non_usata(foto.origine, analisi)
        non_usate.setdefault(foto.gruppo_id, []).append(
            FotoNonUsataSchema(
                foto_id=foto.id,
                motivo=analisi.get("motivo"),
                causa=causa,
                # La foto simile si dice solo per un doppione.
                simile_a=(
                    simile_a
                    if causa == "doppione" and isinstance(simile_a, int)
                    else None
                ),
            )
        )
    foto_non_usate = [
        GruppoFotoNonUsateSchema(
            gruppo_id=gruppo_id,
            descrizione=(
                gruppi[gruppo_id].descrizione if gruppo_id in gruppi else None
            ),
            foto=foto,
        )
        for gruppo_id, foto in non_usate.items()
    ]

    piano = contenuti.piano_corrente(db, campagna_id)
    errore = contenuti.ultimo_errore(db, campagna_id)
    return VediCampagnaSchema(
        campagna=CampagnaSchema.model_validate(record),
        piano=PianoSchema.model_validate(piano) if piano is not None else None,
        uscite=uscite,
        foto_non_usate=foto_non_usate,
        ultimo_errore=(
            ErroreSchema.model_validate(errore) if errore is not None else None
        ),
        costo_ai=contenuti.costo_ai_della_campagna(db, campagna_id),
    )


def approva(
    db: Session, campagna_id: int, utente: accesso.Utente, adesso: datetime
) -> None:
    """Approva in blocco una campagna in revisione (R-14, CA-21).

    I post ``da_approvare`` diventano ``approvato``; quelli con la data già
    passata diventano ``scaduto``; ``scartato`` e ``scaduto`` restano. Ogni
    versione approvata ha la sua riga in ``approvazione`` e la campagna una
    decisione ``approvata`` prima di passare ad ``attiva``.

    Raises:
        StatoNonValido: campagna non in revisione, post da rivedere o con un
            intervento in corso, nessun post da approvare (409, CA-22).
    """
    record = campagne.campagna_bloccata(db, campagna_id)
    if record.stato != "in_revisione":
        raise StatoNonValido("La campagna non è in revisione.")
    for versione in contenuti.approva_post(db, campagna_id, adesso):
        db.add(
            Approvazione(
                versione_id=versione.id,
                utente_id=utente.id,
                ruolo=utente.ruolo,
                esito="approvato",
            )
        )
    campagne.registra_decisione(
        db, record, utente.id, "approvata", motivo=None, nota=None, foto_segnate=[]
    )
    campagne.cambia_stato(db, record, "attiva", ora=adesso)


def scadenze(db: Session, adesso: datetime) -> None:
    """Applica le scadenze morbide e ferma le campagne bloccate (R-06, R-35).

    Chiamata dal tick, ogni minuto, prima di ``pubblica_dovuti()``
    (``worker.py``). Tre cose, tutte idempotenti: i post ``da_approvare`` con
    la data passata diventano ``scaduto``; la campagna con un piano diventa
    ``scaduta`` quando i ``da_approvare`` sono meno della metà dei post chiesti
    sui canali non tolti, e senza piano alle 00:00 (Europe/Rome) del giorno
    d'inizio, con la notifica ``campagna_scaduta`` all'artigiano; una campagna
    ferma da 30 minuti in ``inviata`` o ``in_generazione`` va in
    ``generazione_fallita`` con ``contenuti.ferma_generazione()``. Due tick di
    seguito con lo stesso ``adesso``: il secondo non cambia nulla.
    """
    scadenze_modulo.scadenze(db, adesso)
