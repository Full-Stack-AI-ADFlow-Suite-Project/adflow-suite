"""Il job ``pubblica_campagna`` nel worker: accodato per nome, lock del tick, esito."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app import worker
from app.core.coda import PUBBLICA_CAMPAGNA, TICK_PUBBLICAZIONE, accoda
from app.core.coda import app as coda_app
from app.moduli.artigiani.models import ProfiloBottega
from app.moduli.pubblicazione.models import Pubblicazione
from tests.moduli.artigiani.fabbrica import account_social
from tests.moduli.campagne.fabbrica import campagna_attiva, campagna_in_revisione
from tests.moduli.contenuti.fabbrica import post_approvato
from tests.moduli.pubblicazione.test_service import (  # noqa: F401 (fixture)
    _archivia_foto,
    archivio,
    social,
)

ADESSO = datetime(2020, 1, 1, 13, tzinfo=timezone.utc)
FUTURO = datetime(2020, 1, 9, 12, tzinfo=timezone.utc)


@pytest.fixture
def sul_db(db, monkeypatch) -> Iterator[None]:
    """Il worker lavora sulla sessione del test, con commit a ogni fase come davvero."""

    @contextmanager
    def transazione():
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise

    monkeypatch.setattr(worker, "transazione", transazione)
    monkeypatch.setattr(worker, "adesso", lambda: ADESSO)
    # Solo i job accodati dal test: niente tick periodico.
    monkeypatch.setattr(coda_app.periodic_registry, "periodic_tasks", {})
    yield


def _esegui_worker() -> None:
    coda_app.run_worker(wait=False, install_signal_handlers=False, listen_notify=False)


def test_accodato_per_nome_ha_il_lock_del_tick_e_pubblica(
    db, coda, sul_db, social, archivio
):
    campagna = campagna_attiva(db)
    account_social(db, db.get(ProfiloBottega, campagna.profilo_id))
    post = post_approvato(
        db, campagna_id=campagna.id, data_ora=FUTURO, canale="facebook"
    )
    _archivia_foto(db, archivio, campagna.id)
    db.commit()

    job_id = accoda(PUBBLICA_CAMPAGNA, campagna_id=campagna.id, canali=["facebook"])
    assert coda.jobs[job_id]["lock"] == TICK_PUBBLICAZIONE

    _esegui_worker()

    assert coda.jobs[job_id]["status"] == "succeeded"
    db.expire_all()
    assert post.stato == "pubblicato"
    assert post.data_ora == FUTURO
    [tentativo] = db.scalars(
        select(Pubblicazione).where(Pubblicazione.post_id == post.id)
    ).all()
    assert (tentativo.stato, tentativo.creata_il) == ("ok", ADESSO)
    assert len(social.pubblicazioni) == 1


def test_non_parte_mentre_gira_il_tick(db, coda, sul_db, social, archivio):
    """Stesso lock: finché un tick è in corso, la pubblicazione subito aspetta."""
    campagna = campagna_attiva(db)
    post_approvato(db, campagna_id=campagna.id, data_ora=FUTURO, canale="facebook")
    _archivia_foto(db, archivio, campagna.id)
    db.commit()
    tick = coda_app.configure_task(TICK_PUBBLICAZIONE, lock=TICK_PUBBLICAZIONE)
    tick_id = tick.defer(timestamp=0)
    coda.jobs[tick_id]["status"] = "doing"

    job_id = accoda(PUBBLICA_CAMPAGNA, campagna_id=campagna.id, canali=["facebook"])
    _esegui_worker()

    assert coda.jobs[job_id]["status"] == "todo"
    assert social.pubblicazioni == []


def test_campagna_non_attiva_fa_fallire_il_job_senza_pubblicare(
    db, coda, sul_db, social, archivio
):
    campagna = campagna_in_revisione(db)
    post = post_approvato(
        db, campagna_id=campagna.id, data_ora=FUTURO, canale="facebook"
    )
    _archivia_foto(db, archivio, campagna.id)
    db.commit()

    job_id = accoda(PUBBLICA_CAMPAGNA, campagna_id=campagna.id, canali=["facebook"])
    _esegui_worker()

    assert coda.jobs[job_id]["status"] == "failed"
    db.expire_all()
    assert post.stato == "approvato"
    assert social.pubblicazioni == []
