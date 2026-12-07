"""Invito dell'artigiano: link firmato, una volta sola, a tempo (ADR-128, R-37)."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
import logging
import time
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.adapters.email import EmailFinto, usa_email
from app.core import limite_login
from app.core.errori import DatiNonValidi, NonTrovato, StatoNonValido
from app.core.orologio import adesso
from app.core.security import verifica_password
from app.moduli.accesso import invito, jobs
from app.moduli.accesso import service as accesso
from app.moduli.accesso.models import Sessione, Utente
from tests.moduli.accesso.fabbrica import utente
from tests.moduli.accesso.inviti import esegui_inviti, inviti_in_coda
from tests.moduli.accesso.inviti import token as _token

PASSWORD = "una-password-lunga-scelta"


def _artigiano_invitato(db: Session, posta: EmailFinto) -> tuple[Utente, str]:
    record = accesso.crea_artigiano(db, f"{uuid4().hex}@example.test", "Mario Rossi")
    assert accesso.manda_invito(db, record.id, adesso(), nuovo=False)
    return record, _token(posta.inviate[-1])


# --- Il token ----------------------------------------------------------------


@pytest.mark.parametrize(
    "token",
    [
        "",
        "1.2",
        "1.2.3.4",
        "a.2.firma",
        "1.b.firma",
        "0.2.firma",
        f"{2**31}.2.firma",
        "1.2.",
        "١.2.firma",  # cifre non ASCII
        "1.2.firmà",
        "1.2." + "x" * 300,
    ],
)
def test_token_malformato_non_si_legge(token):
    assert invito.leggi_token(token) is None


def test_hash_in_attesa_non_verifica_nessuna_password():
    valore = invito.hash_in_attesa()
    assert invito.in_attesa(valore)
    assert not verifica_password("", valore)
    assert not verifica_password(valore, valore)
    assert invito.hash_in_attesa() != valore


# --- Creazione e email ------------------------------------------------------


def test_email_di_invito_con_link_nel_frammento_e_scadenza(db, posta):
    record, token = _artigiano_invitato(db, posta)
    email = posta.inviate[0]
    assert email.destinatario == record.email
    assert email.oggetto == "Attiva il tuo accesso ad AdFlow"
    assert "Ciao Mario Rossi" in email.corpo
    assert "72 ore" in email.corpo and "una volta sola" in email.corpo
    assert f"http://localhost:5173/attiva#t={token}" in email.corpo
    assert email.allegati == []


def test_url_pubblico_e_validita_dalla_configurazione(db, posta, monkeypatch):
    from app.core.config import leggi_impostazioni

    monkeypatch.setattr(
        leggi_impostazioni(), "url_pubblico_app", "https://adflow.example.test/"
    )
    monkeypatch.setattr(leggi_impostazioni(), "invito_validita_ore", 24)
    _, token = _artigiano_invitato(db, posta)
    corpo = posta.inviate[0].corpo
    assert f"https://adflow.example.test/attiva#t={token}" in corpo
    assert "24 ore" in corpo


def test_ca117_creazione_mette_l_invito_in_coda_e_il_job_lo_manda(
    db, client, utente_di_prova, posta, coda, monkeypatch
):
    utente_di_prova("operatore")
    risposta = client.post(
        "/api/artigiani", json={"email": "anna@bottega.example.test", "nome": "Anna"}
    )
    assert risposta.status_code == 201
    utente_id = risposta.json()["id"]
    # Nessuna email durante la richiesta: parte dal worker, dopo il salvataggio.
    assert posta.inviate == []
    assert inviti_in_coda(coda) == [{"utente_id": utente_id, "nuovo": False}]
    assert esegui_inviti(coda, db, monkeypatch) == [False]
    assert [e.destinatario for e in posta.inviate] == ["anna@bottega.example.test"]


def test_ca121_nessun_token_nei_log(db, client, posta, caplog):
    caplog.set_level(logging.DEBUG)
    _, token = _artigiano_invitato(db, posta)
    client.post("/api/auth/invito", json={"token": token})
    client.post("/api/auth/attiva", json={"token": token, "password": PASSWORD})
    client.post("/api/auth/attiva", json={"token": token, "password": PASSWORD})
    assert token not in caplog.text
    assert PASSWORD not in caplog.text


# --- Verifica e attivazione --------------------------------------------------


def test_verifica_non_consuma_il_link(db, client, posta):
    record, token = _artigiano_invitato(db, posta)
    for _ in range(2):
        risposta = client.post("/api/auth/invito", json={"token": token})
        assert risposta.status_code == 200
        assert risposta.json() == {"nome": "Mario Rossi", "email": record.email}
        assert risposta.headers["cache-control"] == "no-store"


def test_ca118_attivazione_una_volta_sola(db, client, posta):
    record, token = _artigiano_invitato(db, posta)
    prima = client.post("/api/auth/attiva", json={"token": token, "password": PASSWORD})
    assert prima.status_code == 200
    db.refresh(record)
    assert verifica_password(PASSWORD, record.password_hash)
    assert not accesso.in_attesa_di_attivazione(record)
    assert record.deve_cambiare_password is False
    seconda = client.post(
        "/api/auth/attiva", json={"token": token, "password": "un'altra-password-lunga"}
    )
    assert seconda.status_code == 409
    assert "scaduto o è già stato usato" in seconda.json()["detail"]
    assert client.post("/api/auth/invito", json={"token": token}).status_code == 409
    db.refresh(record)
    assert verifica_password(PASSWORD, record.password_hash)


def test_ca118_link_scaduto(db, posta):
    record, token = _artigiano_invitato(db, posta)
    oltre = adesso() + timedelta(hours=72, seconds=1)
    with pytest.raises(accesso.InvitoNonValido):
        accesso.attiva_accesso(db, token, PASSWORD, oltre)
    prima = adesso() + timedelta(hours=71)
    assert accesso.attiva_accesso(db, token, PASSWORD, prima).id == record.id


@pytest.mark.parametrize("parte", [0, 1, 2])
def test_ca118_link_alterato(db, client, posta, parte):
    _, token = _artigiano_invitato(db, posta)
    pezzi = token.split(".")
    pezzi[parte] = str(int(pezzi[parte]) + 1) if parte < 2 else pezzi[2][::-1]
    alterato = ".".join(pezzi)
    risposta = client.post(
        "/api/auth/attiva", json={"token": alterato, "password": PASSWORD}
    )
    assert risposta.status_code == 409


def test_firma_con_un_altro_segreto_non_vale(db, posta, monkeypatch):
    from app.core.config import leggi_impostazioni

    _, token = _artigiano_invitato(db, posta)
    monkeypatch.setattr(leggi_impostazioni(), "inviti_segreto", "x" * 40)
    with pytest.raises(accesso.InvitoNonValido):
        accesso.verifica_invito(db, token, adesso())


@pytest.mark.parametrize(
    "password", ["", "corta", "a" * 11, "a\ud800" * 10, " " * 12, " \t " * 5]
)
def test_ca120_password_troppo_corta_o_non_valida_non_consuma_il_link(
    db, client, posta, password
):
    record, token = _artigiano_invitato(db, posta)
    with pytest.raises(DatiNonValidi):
        accesso.attiva_accesso(db, token, password, adesso())
    db.refresh(record)
    assert accesso.in_attesa_di_attivazione(record)
    assert accesso.verifica_invito(db, token, adesso()).id == record.id


def test_ca120_password_di_12_caratteri_basta_e_si_entra(db, client, posta):
    record, token = _artigiano_invitato(db, posta)
    attivazione = client.post(
        "/api/auth/attiva", json={"token": token, "password": "a" * 12}
    )
    assert attivazione.status_code == 200
    login = client.post(
        "/api/auth/login", json={"email": record.email, "password": "a" * 12}
    )
    assert login.status_code == 200
    assert login.json()["ruolo"] == "artigiano"


def test_dati_non_validi_senza_riflettere_la_password(client):
    risposta = client.post(
        "/api/auth/attiva", json={"token": "1.2.x", "password": "x" * 2000}
    )
    assert risposta.status_code == 422
    assert "x" * 50 not in risposta.text
    assert (
        client.post("/api/auth/invito", json={"token": "t", "altro": 1}).status_code
        == 422
    )


def test_account_disattivato_o_non_artigiano(db, posta):
    record, token = _artigiano_invitato(db, posta)
    record.attivo = False
    db.flush()
    with pytest.raises(accesso.InvitoNonValido):
        accesso.verifica_invito(db, token, adesso())
    with pytest.raises(accesso.InvitoNonValido):
        accesso.attiva_accesso(db, token, PASSWORD, adesso())
    record.attivo = True
    record.ruolo = "operatore"
    db.flush()
    with pytest.raises(accesso.InvitoNonValido):
        accesso.verifica_invito(db, token, adesso())


def test_attivazione_revoca_le_sessioni(db, posta):
    record, token = _artigiano_invitato(db, posta)
    db.add(Sessione(token_hash="f" * 64, utente_id=record.id, scade_il=adesso()))
    db.flush()
    accesso.attiva_accesso(db, token, PASSWORD, adesso())
    assert db.scalar(select(Sessione).where(Sessione.utente_id == record.id)) is None


# --- Login prima dell'attivazione -------------------------------------------


def test_prima_dell_attivazione_non_si_entra_e_costa_come_gli_altri(
    db, client, posta, monkeypatch
):
    record, _ = _artigiano_invitato(db, posta)
    verificati = []
    originale = accesso.verifica_password

    def spia(password, password_hash):
        verificati.append(password_hash)
        return originale(password, password_hash)

    monkeypatch.setattr(accesso, "verifica_password", spia)
    risposta = client.post(
        "/api/auth/login",
        json={"email": record.email, "password": record.password_hash},
    )
    assert risposta.status_code == 401
    # Si verifica l'hash fittizio (scrypt), non quello in attesa.
    assert verificati and verificati[0].startswith("scrypt$")


# --- Nuovo invio -------------------------------------------------------------


def test_ca119_nuovo_invio_annulla_i_link_precedenti_quando_parte(
    db, client, utente_di_prova, posta, coda, monkeypatch
):
    record, vecchio = _artigiano_invitato(db, posta)
    utente_di_prova("operatore")
    risposta = client.post(f"/api/artigiani/{record.id}/invito")
    assert risposta.status_code == 200
    assert risposta.json() == {"invito_valido_ore": 72}
    assert risposta.headers["cache-control"] == "no-store"
    assert inviti_in_coda(coda) == [{"utente_id": record.id, "nuovo": True}]
    # Finché il job non parte, il link di prima vale ancora.
    assert accesso.verifica_invito(db, vecchio, adesso()).id == record.id
    assert esegui_inviti(coda, db, monkeypatch) == [False]
    nuovo = _token(posta.inviate[-1])
    assert nuovo != vecchio
    with pytest.raises(accesso.InvitoNonValido):
        accesso.verifica_invito(db, vecchio, adesso())
    assert accesso.attiva_accesso(db, nuovo, PASSWORD, adesso()).id == record.id


def test_ca119_nuovo_invio_con_la_posta_guasta_lascia_valido_il_link_di_prima(
    db, posta, coda, monkeypatch
):
    record, vecchio = _artigiano_invitato(db, posta)
    hash_prima = record.password_hash
    accesso.chiedi_invito(db, record.id, nuovo=True)
    posta.fallimenti = 1
    # Il job chiede un altro tentativo e non tocca l'hash.
    assert esegui_inviti(coda, db, monkeypatch) == [True]
    db.refresh(record)
    assert record.password_hash == hash_prima
    assert accesso.verifica_invito(db, vecchio, adesso()).id == record.id


def test_attivazione_durante_l_invio_non_viene_sovrascritta(db, posta):
    record, token = _artigiano_invitato(db, posta)

    class PostaCheAttiva(EmailFinto):
        def invia(self, email):
            # Mentre l'email parte, l'artigiano attiva con il link vecchio.
            accesso.attiva_accesso(db, token, PASSWORD, adesso())
            super().invia(email)

    with usa_email(PostaCheAttiva()):
        assert accesso.manda_invito(db, record.id, adesso(), nuovo=True)
    db.refresh(record)
    assert verifica_password(PASSWORD, record.password_hash)


def test_niente_invio_a_chi_ha_gia_attivato(db, posta):
    record, token = _artigiano_invitato(db, posta)
    accesso.attiva_accesso(db, token, PASSWORD, adesso())
    assert not accesso.manda_invito(db, record.id, adesso(), nuovo=True)
    assert len(posta.inviate) == 1


def test_job_registra_solo_il_tipo_dell_errore_e_rinuncia_al_terzo(
    db, posta, monkeypatch, caplog
):
    record, _ = _artigiano_invitato(db, posta)
    posta.fallimenti = 3

    @contextmanager
    def transazione():
        with db.begin_nested():
            yield db

    monkeypatch.setattr(jobs, "transazione", transazione)
    caplog.set_level(logging.WARNING)
    assert jobs.esegui_invito(record.id, True, 1) is True
    assert jobs.esegui_invito(record.id, True, 2) is True
    assert jobs.esegui_invito(record.id, True, 3) is False
    assert "ErroreInvio" in caplog.text and "rinuncio" in caplog.text
    assert record.email not in caplog.text and "Mario" not in caplog.text


def test_nuovo_invio_dopo_l_attivazione_rifiutato(db, client, utente_di_prova, posta):
    record, token = _artigiano_invitato(db, posta)
    accesso.attiva_accesso(db, token, PASSWORD, adesso())
    utente_di_prova("operatore")
    risposta = client.post(f"/api/artigiani/{record.id}/invito")
    assert risposta.status_code == 409
    assert risposta.json() == {"detail": "L'artigiano ha già attivato l'accesso."}
    db.refresh(record)
    assert verifica_password(PASSWORD, record.password_hash)


def test_nuovo_invio_a_chi_esisteva_prima_rifiutato(db, posta, coda):
    """Gli account creati prima dell'invito hanno una password: non si toccano."""
    record = utente(db, "artigiano")
    with pytest.raises(StatoNonValido):
        accesso.chiedi_invito(db, record.id, nuovo=True)
    assert inviti_in_coda(coda) == []
    assert not accesso.manda_invito(db, record.id, adesso(), nuovo=True)
    assert posta.inviate == []


def test_nuovo_invio_a_un_operatore_o_a_nessuno_404(db, client, utente_di_prova):
    operatore = utente_di_prova("operatore")
    assert client.post(f"/api/artigiani/{operatore.id}/invito").status_code == 404
    with pytest.raises(NonTrovato):
        accesso.chiedi_invito(db, 2**31 - 1, nuovo=True)


def test_scheda_dice_se_l_artigiano_e_in_attesa(db, client, utente_di_prova, posta):
    record, token = _artigiano_invitato(db, posta)
    utente_di_prova("operatore")
    assert client.get(f"/api/artigiani/{record.id}").json()["in_attesa_di_attivazione"]
    accesso.attiva_accesso(db, token, PASSWORD, adesso())
    assert not client.get(f"/api/artigiani/{record.id}").json()[
        "in_attesa_di_attivazione"
    ]


# --- Limite di frequenza e lucchetti (R2) ------------------------------------


def test_ca121_troppe_richieste_dallo_stesso_indirizzo_429(client, monkeypatch):
    monkeypatch.setattr(limite_login, "INVITO_LIMITE", 2)
    for _ in range(2):
        assert (
            client.post("/api/auth/invito", json={"token": "1.2.x"}).status_code == 409
        )
    risposta = client.post(
        "/api/auth/attiva", json={"token": "1.2.x", "password": PASSWORD}
    )
    assert risposta.status_code == 429
    assert "Retry-After" in risposta.headers


def _artigiano_salvato(motore_test) -> tuple[Utente, str, str]:
    """Un artigiano invitato e salvato davvero, per le prove tra connessioni."""
    email = f"{uuid4().hex}@example.test"
    posta = EmailFinto()
    with usa_email(posta), Session(motore_test) as db, db.begin():
        record = accesso.crea_artigiano(db, email, "Referente")
        accesso.manda_invito(db, record.id, adesso(), nuovo=False)
        utente_id = record.id
    return utente_id, _token(posta.inviate[0]), email


def _riga_libera(motore_test, utente_id: int) -> bool:
    with motore_test.connect() as c, c.begin():
        try:
            c.execute(
                text("SELECT id FROM utente WHERE id = :id FOR UPDATE NOWAIT"),
                {"id": utente_id},
            )
            return True
        except OperationalError:
            return False


def test_ca121_un_link_falso_non_blocca_la_riga(motore_test):
    utente_id, token, email = _artigiano_salvato(motore_test)
    falso = f"{utente_id}.9999999999.firma-falsa"
    try:
        with Session(motore_test) as db, db.begin():
            for chiamata in (accesso.verifica_invito, accesso.attiva_accesso):
                argomenti = (
                    (db, falso, PASSWORD)
                    if chiamata is accesso.attiva_accesso
                    else (db, falso)
                )
                with pytest.raises(accesso.InvitoNonValido):
                    chiamata(*argomenti, adesso())
                assert _riga_libera(motore_test, utente_id)
            # Anche il link buono, solo verificato, non blocca niente.
            accesso.verifica_invito(db, token, adesso())
            assert _riga_libera(motore_test, utente_id)
    finally:
        with motore_test.begin() as c:
            c.execute(delete(Utente).where(Utente.email == email))


# --- Due attivazioni insieme (R17) -------------------------------------------


def test_ca118_due_attivazioni_insieme_la_seconda_aspetta_e_perde(motore_test):
    """A attiva e tiene la transazione aperta; B deve aspettare il lucchetto e,
    dopo il commit di A, trovare il link già usato."""
    utente_id, token, email = _artigiano_salvato(motore_test)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with Session(motore_test) as db_a:
                db_a.begin()
                accesso.attiva_accesso(db_a, token, PASSWORD, adesso())

                def attiva_b():
                    with Session(motore_test) as db_b, db_b.begin():
                        accesso.attiva_accesso(
                            db_b, token, "seconda-password-lunga", adesso()
                        )

                futuro = pool.submit(attiva_b)
                time.sleep(1)
                assert not futuro.done(), "B doveva aspettare il lucchetto di A"
                db_a.commit()
            with pytest.raises(accesso.InvitoNonValido):
                futuro.result(timeout=15)
        with Session(motore_test) as db:
            salvato = db.get(Utente, utente_id)
            assert verifica_password(PASSWORD, salvato.password_hash)
    finally:
        with motore_test.begin() as c:
            c.execute(delete(Utente).where(Utente.email == email))
