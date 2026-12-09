"""Nuovo artigiano: creazione e invito per email, nessuna password (R-37, CA-79, ADR-128)."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core import limite_login
from app.core.config import leggi_impostazioni
from app.core.errori import StatoNonValido
from app.main import app
from app.moduli.accesso import service as accesso
from app.moduli.accesso.models import Utente
from app.moduli.artigiani.models import AccountSocial, ProfiloBottega
from tests.moduli.artigiani.test_profilo import DATI


@pytest.fixture(autouse=True)
def credenziali_di_test(monkeypatch, motore_test):
    monkeypatch.setattr(leggi_impostazioni(), "email_test_environment", True)
    monkeypatch.setattr(leggi_impostazioni(), "login_limite_tentativi", 1000)
    monkeypatch.setattr(limite_login, "motore", lambda: motore_test)
    with motore_test.begin() as c:
        c.execute(text("DELETE FROM limite_login"))
    yield
    with motore_test.begin() as c:
        c.execute(text("DELETE FROM limite_login"))


def dati(**altri):
    return {
        "email": f"{uuid4().hex}@example.test",
        "nome": "Referente di prova",
        **altri,
    }


from tests.moduli.accesso.inviti import esegui_inviti


def _link(email) -> str:
    """Il link di attivazione dal corpo dell'email finta."""
    riga = next(r for r in email.corpo.splitlines() if "/attiva#t=" in r)
    return riga.strip()


@pytest.mark.parametrize("ruolo", ["operatore", "admin"])
def test_ca79_crea_invito_attivazione_login_profilo_e_account_come_seed(
    db, client, utente_di_prova, ruolo, posta, coda, monkeypatch, caplog
):
    utente_di_prova(ruolo)
    payload = dati(nome="  Referente  ")
    risposta = client.post("/api/artigiani", json=payload)
    assert risposta.status_code == 201
    risultato = risposta.json()
    assert set(risultato) == {"id", "email", "nome", "invito_valido_ore"}
    assert risultato["invito_valido_ore"] == 72
    assert risultato["nome"] == "Referente"
    assert risposta.headers["cache-control"] == "no-store"
    record = accesso.utente(db, risultato["id"])
    assert record.ruolo == "artigiano" and record.attivo
    assert accesso.in_attesa_di_attivazione(record)
    # Una sola email, all'artigiano, con il link; il link non esce altrove.
    assert esegui_inviti(coda, db, monkeypatch) == [False]
    assert [e.destinatario for e in posta.inviate] == [record.email]
    link = _link(posta.inviate[0])
    token = link.split("#t=", 1)[1]
    assert link.startswith("http://localhost:5173/attiva#t=")
    assert token not in risposta.text + caplog.text
    assert (
        db.scalar(
            select(ProfiloBottega.id).where(ProfiloBottega.utente_id == record.id)
        )
        is None
    )
    assert client.post("/api/artigiani", json=payload).status_code == 409
    app.dependency_overrides.pop(accesso.utente_corrente, None)
    password = "una-password-lunga-scelta"
    attivazione = client.post(
        "/api/auth/attiva", json={"token": token, "password": password}
    )
    assert attivazione.status_code == 200
    assert attivazione.json() == {"nome": "Referente", "email": record.email}
    login = client.post(
        "/api/auth/login", json={"email": record.email, "password": password}
    )
    assert login.status_code == 200 and password not in login.text
    assert client.get("/api/auth/me").status_code == 200
    assert client.get("/api/profilo").status_code == 404
    assert client.put("/api/profilo", json=DATI).status_code == 200
    assert client.get("/api/canali").json() == [
        {"canale": "facebook", "collegato": True, "pubblicazione_reale": False},
        {"canale": "instagram", "collegato": True, "pubblicazione_reale": False},
    ]
    assert (
        client.put(
            "/api/profilo", json=dict(DATI, nome="Bottega aggiornata")
        ).status_code
        == 200
    )
    bottega = db.scalar(
        select(ProfiloBottega).where(ProfiloBottega.utente_id == record.id)
    )
    accounts = list(
        db.scalars(select(AccountSocial).where(AccountSocial.profilo_id == bottega.id))
    )
    assert len(accounts) == 2
    assert {a.id_pagina for a in accounts} == {
        "facebook-pagina-seed-finta",
        "instagram-pagina-seed-finta",
    }
    assert all(a.permesso is None for a in accounts)


def test_posta_che_non_parte_lascia_l_artigiano_in_attesa_e_si_riprova(
    db, client, utente_di_prova, posta, coda, monkeypatch
):
    utente_di_prova("operatore")
    risposta = client.post("/api/artigiani", json=dati())
    assert risposta.status_code == 201
    record = accesso.utente(db, risposta.json()["id"])
    posta.fallimenti = 1
    assert esegui_inviti(coda, db, monkeypatch) == [True]
    assert accesso.in_attesa_di_attivazione(record)
    assert posta.inviate == []
    rimandato = client.post(f"/api/artigiani/{record.id}/invito")
    assert rimandato.status_code == 200
    assert rimandato.json() == {"invito_valido_ore": 72}
    assert esegui_inviti(coda, db, monkeypatch) == [False]
    assert len(posta.inviate) == 1


@pytest.mark.parametrize("campo", ["email", "nome"])
@pytest.mark.parametrize("valore", [None, "", " ", "a\x00b", "a\ud800b"])
def test_dati_non_validi_non_creano_utenti(db, client, utente_di_prova, campo, valore):
    import json

    utente_di_prova("operatore")
    numero = db.scalar(select(func.count()).select_from(Utente))
    risposta = client.post(
        "/api/artigiani",
        content=json.dumps(dati(**{campo: valore})),
        headers={"Content-Type": "application/json"},
    )
    assert risposta.status_code == 422
    assert db.scalar(select(func.count()).select_from(Utente)) == numero


@pytest.mark.parametrize("email", ["senza-chiocciola", "a@", "a b@example.test"])
def test_email_non_valida_422(client, utente_di_prova, email):
    utente_di_prova("operatore")
    assert client.post("/api/artigiani", json=dati(email=email)).status_code == 422


def test_ca79_email_duplicata_normalizzata_non_manda_un_secondo_invito(
    db, client, utente_di_prova, coda
):
    utente_di_prova("operatore")
    payload = dati()
    assert client.post("/api/artigiani", json=payload).status_code == 201
    seconda = client.post(
        "/api/artigiani",
        json={**payload, "email": " " + payload["email"].upper() + " "},
    )
    assert seconda.status_code == 409
    assert seconda.json() == {"detail": "Email già registrata."}
    assert len([j for j in coda.jobs.values() if j["task_name"] == "invia_invito"]) == 1


def test_ca79_artigiano_403_e_anonimo_401(client, utente_di_prova):
    assert client.post("/api/artigiani", json=dati()).status_code == 401
    utente_di_prova("artigiano")
    assert client.post("/api/artigiani", json=dati()).status_code == 403


def test_campi_privilegiati_non_accettati(client, utente_di_prova):
    utente_di_prova("operatore")
    assert (
        client.post(
            "/api/artigiani", json=dati(ruolo="admin", password="SceltaClient")
        ).status_code
        == 422
    )


def test_due_creazioni_concorrenti_stessa_email_una_sola_riesce(motore_test):
    email = f"{uuid4().hex}@example.test"
    barriera = Barrier(2)

    def crea():
        barriera.wait(timeout=15)
        try:
            with Session(motore_test) as db, db.begin():
                record = accesso.crea_artigiano(db, email, "Referente")
                return record.id
        except StatoNonValido:
            return None

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futuri = [pool.submit(crea) for _ in range(2)]
            risultati = [f.result(timeout=25) for f in futuri]
        assert risultati.count(None) == 1
        with Session(motore_test) as db:
            assert (
                db.scalar(
                    select(func.count())
                    .select_from(Utente)
                    .where(Utente.email == email)
                )
                == 1
            )
    finally:
        with motore_test.begin() as c:
            c.execute(delete(Utente).where(Utente.email == email))
