"""Aiuti dei test dell'invito (ADR-128): il job della coda eseguito sul db del test."""

from contextlib import contextmanager

from app.moduli.accesso import jobs


def token(email) -> str:
    """Il token del link di attivazione nel corpo di un'email."""
    riga = next(r for r in email.corpo.splitlines() if "/attiva#t=" in r)
    return riga.strip().split("#t=", 1)[1]


def inviti_in_coda(coda) -> list[dict]:
    """Gli argomenti dei job ``invia_invito`` ancora da eseguire, in ordine."""
    return [
        job["args"]
        for _, job in sorted(coda.jobs.items())
        if job["task_name"] == "invia_invito" and job["status"] == "todo"
    ]


def esegui_inviti(coda, db, monkeypatch) -> list[bool]:
    """Esegue i job ``invia_invito`` in coda come farebbe il worker.

    Le transazioni del job stanno nella sessione del test. Restituisce, per
    ogni job, se ha chiesto un altro tentativo.
    """

    @contextmanager
    def transazione():
        with db.begin_nested():
            yield db

    monkeypatch.setattr(jobs, "transazione", transazione)
    esiti = []
    for job_id, job in sorted(coda.jobs.items()):
        if job["task_name"] != "invia_invito" or job["status"] != "todo":
            continue
        esiti.append(jobs.esegui_invito(tentativo=1, **job["args"]))
        job["status"] = "succeeded"
    return esiti
