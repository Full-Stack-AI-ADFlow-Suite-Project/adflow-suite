"""Avanzamento della generazione: pesi, stima prima del piano, permessi."""
from datetime import datetime, timezone

from app.moduli.campagne import service as campagne
from app.moduli.contenuti import avanzamento
from app.moduli.contenuti.models import Post, VersionePost
from tests.moduli.artigiani.fabbrica import profilo
from tests.moduli.campagne.fabbrica import ANALISI_IDONEA, campagna_inviata
from tests.moduli.contenuti.fabbrica import piano, uscita


def _post(db, campagna, numero_uscita, canale, *, riempitivo=None, scritto=False):
    record = Post(
        campagna_id=campagna.id,
        uscita_id=numero_uscita.id,
        canale=canale,
        data_ora=datetime(2030, 1, 5, 12, tzinfo=timezone.utc),
        stato="da_approvare",
        riempitivo=riempitivo,
    )
    db.add(record)
    db.flush()
    if scritto:
        db.add(
            VersionePost(
                post_id=record.id,
                numero=1,
                testo="Testo",
                hashtag=[],
                tipo_intervento="generazione",
            )
        )
        db.flush()
    return record


def _analizza(db, campagna):
    for foto in campagne.foto_della_campagna(db, campagna.id):
        foto.analisi_ai = dict(ANALISI_IDONEA)
    db.flush()


def test_appena_inviata_parte_da_zero_e_stima_i_post(db):
    campagna = campagna_inviata(db)
    esito = avanzamento.calcola(db, campagna)
    chiesti = avanzamento._chiesti(campagna)
    assert esito.percentuale == 0
    assert esito.tappa == "analisi"
    assert esito.stimato is True
    assert esito.post_totali == chiesti * len(campagna.canali)
    # 4 foto caricate: le uscite che restano scoperte avranno un'immagine AI.
    assert esito.immagini_totali == max(0, chiesti - 4)


def test_l_immagine_pesa_una_volta_per_uscita_e_piu_di_un_testo(db):
    campagna = campagna_inviata(db, canali=["facebook", "instagram"])
    campagna.stato = "in_generazione"
    _analizza(db, campagna)
    piano(db, campagna)
    con_ai = uscita(db, campagna)
    con_foto = uscita(db, campagna)
    # Il primo post dell'uscita ha creato l'immagine; l'altro canale la riusa.
    _post(db, campagna, con_ai, "facebook", riempitivo="immagine_ai", scritto=True)
    _post(db, campagna, con_ai, "instagram", riempitivo="immagine_ai")
    _post(db, campagna, con_foto, "facebook")
    _post(db, campagna, con_foto, "instagram")

    esito = avanzamento.calcola(db, campagna)

    assert (esito.post_scritti, esito.post_totali) == (1, 4)
    assert (esito.immagini_create, esito.immagini_totali) == (1, 1)
    assert esito.stimato is False
    assert esito.tappa == "post"
    totale = (
        avanzamento.PESO_ANALISI
        + avanzamento.PESO_PIANO
        + 4 * avanzamento.PESO_TESTO
        + avanzamento.PESO_IMMAGINE
    )
    fatto = totale - 3 * avanzamento.PESO_TESTO
    assert esito.percentuale == fatto * 100 // totale


def test_a_generazione_finita_e_al_cento_per_cento(db):
    campagna = campagna_inviata(db)
    campagna.stato = "in_revisione"
    db.flush()
    esito = avanzamento.calcola(db, campagna)
    assert (esito.percentuale, esito.tappa) == (100, "fine")


def test_lo_legge_il_proprietario_non_un_altro_artigiano(db, client, utente_di_prova):
    persona = utente_di_prova("artigiano")
    bottega = profilo(db, utente_id=persona.id)
    campagna = campagna_inviata(db, profilo_id=bottega.id)

    risposta = client.get(f"/api/campagne/{campagna.id}/avanzamento")
    assert risposta.status_code == 200
    assert risposta.headers["cache-control"] == "no-store"
    assert risposta.json()["percentuale"] == 0

    utente_di_prova("artigiano")
    assert client.get(f"/api/campagne/{campagna.id}/avanzamento").status_code == 404

    utente_di_prova("operatore")
    assert client.get(f"/api/campagne/{campagna.id}/avanzamento").status_code == 200
