"""Revisione: tabella delle notifiche, firme di architettura §6 e fabbriche."""
import inspect
from datetime import datetime, timezone

import pytest
from sqlalchemy import text

from app.moduli.accesso import service as accesso
from app.moduli.campagne import service as campagne
from app.moduli.contenuti import service as contenuti
from app.moduli.notifiche import domain
from app.moduli.notifiche import service as notifiche
from app.moduli.revisione import service as revisione
from tests.moduli.campagne.fabbrica import (
    campagna_in_revisione,
    campagna_sospesa,
    nota_interna,
)
from tests.moduli.contenuti.fabbrica import piano, post_da_approvare, post_fallito
from tests.moduli.notifiche.fabbrica import notifica

ORA = datetime(2030, 1, 5, 12, tzinfo=timezone.utc)


def test_la_notifica_nasce_da_inviare_per_email(db):
    nuova = notifica(db)
    db.expire(nuova)
    assert nuova.canale == "email"
    assert nuova.stato_invio == "da_inviare"
    assert nuova.post_id is None
    assert nuova.inviata_il is None
    assert nuova.creata_il is not None


def test_la_notifica_di_un_post_ricorda_il_post(db):
    fallito = post_fallito(db)
    nuova = notifica(db, campagna=None, tipo="post_fallito", post_id=fallito.id)
    db.expire(nuova)
    assert nuova.post_id == fallito.id
    assert (
        db.scalar(
            text("select count(*) from notifica where post_id = :id"),
            {"id": fallito.id},
        )
        == 1
    )


def test_i_tipi_di_notifica_hanno_un_destinatario():
    assert set(domain.TIPI) == set(domain.DESTINATARI)
    assert set(domain.DESTINATARI.values()) == {domain.ARTIGIANO, domain.OPERATORI}
    # CA-55: gli eventi che avvisano gli operatori (piano_da_rivedere resta per le righe vecchie).
    for tipo in (
        "campagna_pronta",
        "piano_da_rivedere",
        "generazione_fallita",
        "post_fallito",
    ):
        assert domain.DESTINATARI[tipo] == domain.OPERATORI
    # Respinta e scaduta vanno per email all'artigiano (prodotto §4).
    for tipo in ("campagna_respinta", "campagna_scaduta"):
        assert domain.DESTINATARI[tipo] == domain.ARTIGIANO
    assert set(domain.TIPI_DI_UN_POST) <= set(domain.TIPI)


@pytest.mark.parametrize(
    ("modulo", "funzione", "parametri"),
    [
        (
            notifiche,
            "crea",
            [
                "db",
                "tipo",
                "campagna_id",
                "adesso",
                "artigiano_id",
                "post_id",
                "contenuto",
            ],
        ),
        (accesso, "utente", ["db", "utente_id"]),
        (accesso, "operatori", ["db"]),
        (campagne, "campagne_di", ["db", "profilo_id", "stati"]),
        (campagne, "togli_canale", ["db", "campagna", "canale"]),
        (campagne, "ultima_nota", ["db", "campagna_id"]),
        (contenuti, "scarta_post_della_campagna", ["db", "campagna_id"]),
        (contenuti, "scarta_post_del_canale", ["db", "campagna_id", "canale"]),
        (contenuti, "scadi_post", ["db", "campagna_id", "adesso"]),
        (contenuti, "annulla_post", ["db", "campagna_id", "post_ids"]),
        (contenuti, "riprogramma_post", ["db", "post_id", "data_ora", "adesso"]),
        (
            contenuti,
            "segna_controllato",
            ["db", "post_id", "utente_id", "valore", "adesso"],
        ),
        (
            contenuti,
            "modifica_post",
            ["db", "post_id", "utente_id", "testo", "hashtag", "adesso"],
        ),
        (contenuti, "puo_rigenerare", ["db", "post_id", "adesso"]),
        (contenuti, "accendi_intervento", ["db", "post_id", "tipo", "adesso"]),
        (contenuti, "ferma_generazione", ["db", "campagna_id", "adesso"]),
        (revisione, "scadenze", ["db", "adesso"]),
    ],
)
def test_firme_della_revisione(modulo, funzione, parametri):
    """Le firme di architettura §6: chi le scrive e chi le usa parte da queste."""
    firma = inspect.signature(getattr(modulo, funzione))
    assert list(firma.parameters) == parametri


def test_scadenze_lascia_stare_una_campagna_sana(db):
    """Il tick la chiama a ogni minuto: una campagna in revisione con il piano
    e i suoi post ancora nel futuro non subisce niente (R-06)."""
    record = campagna_in_revisione(db)
    piano(db, record)
    for _ in range(5):
        post_da_approvare(db, campagna_id=record.id)
    assert revisione.scadenze(db, ORA) is None
    db.expire(record)
    assert record.stato == "in_revisione"


def test_le_fabbriche_della_revisione(db):
    sospesa = campagna_sospesa(db)
    assert sospesa.stato == "sospesa"
    nota = nota_interna(db, sospesa, nota="Da ricontrollare")
    assert (nota.esito, nota.nota, nota.campagna_id) == (
        "nota",
        "Da ricontrollare",
        sospesa.id,
    )
    fallito = post_fallito(db)
    assert fallito.stato == "fallito"
    assert campagne.campagna(db, fallito.campagna_id).stato == "attiva"
