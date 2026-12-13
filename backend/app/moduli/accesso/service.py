"""Logica del modulo accesso: l'unica parte che gli altri moduli possono importare."""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import lru_cache
import re
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import leggi_impostazioni
from app.core.db import get_db
from app.core.orologio import adesso
from app.core.errori import (
    DatiNonValidi,
    NonAutenticato,
    NonPermesso,
    NonTrovato,
    StatoNonValido,
)
from app.core.security import genera_token, hash_password, hash_token, verifica_password

from app.adapters.email import Email, ottieni_email
from app.core.coda import INVIA_INVITO, accoda

from . import invito
from .models import Sessione, Utente
from .email import candidati_login, identita_login, normalizza_email


COOKIE_SESSIONE = "adflow_sessione"


def cookie_sicuro(request: Request) -> bool:
    """Unica politica per login, logout e rinnovo; Secure obbligatorio in produzione."""
    impostazioni = leggi_impostazioni()
    if impostazioni.ambiente == "produzione":
        return True
    if impostazioni.cookie_secure is not None:
        return impostazioni.cookie_secure
    return request.url.scheme == "https"


def durata_sessione(ruolo: str) -> timedelta:
    """Durata della sessione per ruolo (R-29); nessun ruolo sconosciuto."""
    impostazioni = leggi_impostazioni()
    if ruolo == "artigiano":
        return timedelta(days=impostazioni.sessione_artigiano_giorni)
    if ruolo in ("operatore", "admin"):
        return timedelta(hours=impostazioni.sessione_operatore_ore)
    raise NonAutenticato("Sessione non valida o scaduta.")


@lru_cache
def _hash_fittizio() -> str:
    """Anche un'email sconosciuta richiede una verifica scrypt."""
    return hash_password(genera_token())


def login(
    db: Session,
    email: str,
    password: str,
    ora: datetime,
    token_precedente: str | None = None,
) -> tuple[Utente, str]:
    """Verifica le credenziali e crea una sessione; ruota il cookie precedente.

    Il token in chiaro torna solo al router. Non revoca le altre sessioni
    dell'utente (ad esempio su un altro dispositivo).
    """
    candidati = list(
        db.scalars(
            select(Utente)
            .where(func.lower(Utente.email).in_(candidati_login(email)))
            .order_by(Utente.id)
            .limit(2)
            .with_for_update()
        )
    )
    # Il vincolo storico distingue maiuscole/minuscole: in presenza di due
    # identità equivalenti non scegliamo arbitrariamente quella con più privilegi.
    record = candidati[0] if len(candidati) == 1 else None
    # Un account in attesa di attivazione costa una verifica scrypt come gli
    # altri: il tempo di risposta non dice chi non ha ancora attivato.
    hash_da_verificare = (
        record.password_hash
        if record is not None and not invito.in_attesa(record.password_hash)
        else _hash_fittizio()
    )
    password_valida = verifica_password(password, hash_da_verificare)
    if (
        record is None
        or not password_valida
        or not record.attivo
        or record.ruolo not in ("artigiano", "operatore", "admin")
    ):
        raise NonAutenticato("Email o password non corrette.")
    logout(db, token_precedente)
    token = genera_token()
    db.add(
        Sessione(
            token_hash=hash_token(token),
            utente_id=record.id,
            scade_il=ora + durata_sessione(record.ruolo),
        )
    )
    db.flush()
    return record, token


def logout(db: Session, token: str | None) -> None:
    """Revoca solo la sessione indicata; è idempotente anche senza cookie."""
    if token:
        db.execute(delete(Sessione).where(Sessione.token_hash == hash_token(token)))


def utente_della_sessione(db: Session, token: str | None, ora: datetime) -> Utente:
    """Verifica account e sessione e rinnova atomicamente la scadenza (R-29).

    Il rinnovo condizionale non ricrea una sessione revocata o scaduta.
    La transazione resta del chiamante; nessun commit nel service.
    """
    if not token:
        raise NonAutenticato("Sessione non valida o scaduta.")
    digest = hash_token(token)
    record = db.scalar(
        select(Utente)
        .join(Sessione, Sessione.utente_id == Utente.id)
        .where(
            Sessione.token_hash == digest,
            Sessione.scade_il > ora,
            Utente.attivo.is_(True),
            Utente.ruolo.in_(("artigiano", "operatore", "admin")),
        )
        .execution_options(populate_existing=True)
    )
    if record is None:
        raise NonAutenticato("Sessione non valida o scaduta.")
    rinnovata = db.scalar(
        update(Sessione)
        .where(
            Sessione.token_hash == digest,
            Sessione.utente_id == record.id,
            Sessione.scade_il > ora,
            Sessione.utente_id.in_(
                select(Utente.id).where(
                    Utente.attivo.is_(True), Utente.ruolo == record.ruolo
                )
            ),
        )
        .values(scade_il=ora + durata_sessione(record.ruolo))
        .returning(Sessione.id)
    )
    if rinnovata is None:
        raise NonAutenticato("Sessione non valida o scaduta.")
    return record


def utente_corrente(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db, scope="function")],
    ora: Annotated[datetime, Depends(adesso)],
) -> Utente:
    """Dipendenza reale: valida la sessione e rinnova anche il cookie browser."""
    token = request.cookies.get(COOKIE_SESSIONE)
    record = utente_della_sessione(db, token, ora)
    response.set_cookie(
        COOKIE_SESSIONE,
        token,
        max_age=int(durata_sessione(record.ruolo).total_seconds()),
        httponly=True,
        secure=cookie_sicuro(request),
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return record


def richiede_ruolo(*ruoli: str) -> Callable[..., Utente]:
    """Dipendenza FastAPI: verifica che l'utente abbia uno dei ruoli ammessi.

    Factory che restituisce una dipendenza costruita su ``utente_corrente``.
    Si usa nei router::

        @router.get("/riservato")
        def endpoint(
            utente: Annotated[Utente, Depends(richiede_ruolo("operatore", "admin"))]
        ):
            ...

    La factory funziona già: chi sostituisce ``utente_corrente`` (fixture
    ``utente_di_prova``) ottiene anche il controllo del ruolo.

    Args:
        *ruoli: uno o più ruoli ammessi (es. ``"operatore"``, ``"admin"``).

    Returns:
        Funzione dipendenza che restituisce l'utente se il ruolo è ammesso
        e solleva ``NonPermesso`` (403) altrimenti.
    """

    def controlla(utente: Annotated[Utente, Depends(utente_corrente)]) -> Utente:
        if utente.ruolo not in ruoli and not (
            utente.ruolo == "admin" and "operatore" in ruoli
        ):
            raise NonPermesso("Non hai i permessi per questa operazione.")
        return utente

    return controlla


RUOLI_AMMESSI = ("artigiano", "operatore", "admin")


class EmailGiaRegistrata(DatiNonValidi):
    """Identità duplicata: i chiamanti scelgono il proprio esito API."""


def _testo_valido(testo: str, *, campo_postgres: bool = False) -> bool:
    if campo_postgres and "\x00" in testo:
        return False
    try:
        testo.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _normalizza_email(email: str) -> str:
    email = email.strip().lower()
    if (
        not _testo_valido(email, campo_postgres=True)
        or len(email) > 320
        or re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is None
    ):
        raise DatiNonValidi("Indirizzo email non valido.")
    return identita_login(email)


def _valida_password(password: str) -> None:
    if not _testo_valido(password) or not password or len(password) > 1024:
        raise DatiNonValidi("La password deve contenere da 1 a 1024 caratteri.")


def crea_utente(
    db: Session,
    email: str,
    password: str,
    nome: str,
    ruolo: str,
) -> Utente:
    """Crea un nuovo utente con password protetta da un hash scrypt.

    Usata da ``cli.py`` per il comando ``crea-utente``. Il seed esistente
    continua a inserire direttamente gli utenti.
    Non espone mai la password in chiaro nei log o nelle eccezioni.

    Args:
        db: sessione del database (aperta e chiusa dal chiamante).
        email: indirizzo email univoco nel sistema.
        password: password in chiaro — viene trasformata in hash prima del salvataggio.
        nome: nome visualizzato dell'utente.
        ruolo: uno tra ``artigiano``, ``operatore``, ``admin``.

    Returns:
        Il record utente appena creato.

    Raises:
        DatiNonValidi: se l'email è già registrata o il ruolo non è ammesso.
    """
    email = normalizza_email(email)
    nome = nome.strip()
    if not _testo_valido(email, campo_postgres=True):
        raise DatiNonValidi("Indirizzo email non valido.")
    if not _testo_valido(nome, campo_postgres=True):
        raise DatiNonValidi("Nome non valido.")
    if not _testo_valido(password):
        raise DatiNonValidi("Password non valida.")
    if ruolo not in RUOLI_AMMESSI:
        raise DatiNonValidi("Ruolo non ammesso.")
    if not nome:
        raise DatiNonValidi("Il nome non può essere vuoto.")
    if not password or len(password) > 1024:
        raise DatiNonValidi("La password deve contenere da 1 a 1024 caratteri.")
    if any(
        identita_login(precedente) == email
        for precedente in db.scalars(select(Utente.email))
    ):
        raise EmailGiaRegistrata("Email già registrata.")
    record = Utente(
        email=email,
        nome=nome,
        ruolo=ruolo,
        password_hash=hash_password(password),
        attivo=True,
    )
    # Il vincolo DB risolve anche la gara tra due creazioni della stessa email.
    # Il savepoint mantiene utilizzabile la transazione del chiamante.
    # begin_nested fa flush anche sotto no_autoflush: gli errori dei record
    # già pendenti devono propagarsi fuori dalla gestione del nuovo utente.
    db.flush()
    try:
        with db.begin_nested():
            db.add(record)
            db.flush()
    except IntegrityError as errore:
        if (
            getattr(errore.orig, "sqlstate", None) == "23505"
            and getattr(getattr(errore.orig, "diag", None), "constraint_name", None)
            == "utente_email_key"
        ):
            raise EmailGiaRegistrata("Email già registrata.") from None
        raise
    return record


def cambia_password(db: Session, email: str, password: str) -> None:
    """Cambia l'hash scrypt e revoca tutte le sessioni, senza commit.

    Il blocco sull'utente coordina questa operazione con il login.
    Un'identità legacy ambigua non viene selezionata arbitrariamente.
    """
    candidati_email = candidati_login(email)
    email = _normalizza_email(email)
    _valida_password(password)
    nuovo_hash = hash_password(password)
    candidati = list(
        db.scalars(
            select(Utente)
            .where(func.lower(Utente.email).in_(candidati_email))
            .order_by(Utente.id)
            .limit(2)
            .with_for_update()
        )
    )
    if not candidati:
        raise NonTrovato("Utente non trovato.")
    if len(candidati) != 1:
        raise DatiNonValidi("Identità utente ambigua.")
    record = candidati[0]
    record.password_hash = nuovo_hash
    record.deve_cambiare_password = False
    db.execute(delete(Sessione).where(Sessione.utente_id == record.id))
    db.flush()


def utente(db: Session, utente_id: int) -> Utente:
    """L'utente con quell'id.

    Usata da ``notifiche`` per l'indirizzo e il nome di un destinatario
    (architettura §6). Non controlla ``attivo``: lo fa chi ne ha bisogno.

    Raises:
        NonTrovato: se non esiste nessun utente con quell'id.
    """
    record = db.get(Utente, utente_id)
    if record is None:
        raise NonTrovato("Utente non trovato.")
    return record


def operatori(db: Session) -> list[Utente]:
    """Gli utenti che ricevono le notifiche degli operatori: operatori e admin attivi.

    Usata da ``notifiche`` (architettura §6, R-29: l'admin passa dove passa
    l'operatore). Ordinati per id. Un utente non attivo non c'è.
    """
    return list(
        db.scalars(
            select(Utente)
            .where(Utente.attivo.is_(True), Utente.ruolo.in_(("operatore", "admin")))
            .order_by(Utente.id)
        )
    )


def artigiani(db: Session) -> list[Utente]:
    """Gli utenti con ruolo artigiano, anche non attivi, in ordine di id.

    Usata da ``revisione`` per l'elenco degli artigiani dell'operatore
    (architettura §6, R-38). Un artigiano non attivo c'è: la riga lo segnala.
    """
    return list(
        db.scalars(
            select(Utente).where(Utente.ruolo == "artigiano").order_by(Utente.id)
        )
    )


def crea_artigiano(db: Session, email: str, nome: str) -> Utente:
    """Crea l'utente artigiano in attesa di attivazione (R-37, ADR-128).

    Nessuna password: l'account ha un hash che nessuna password verifica,
    finché l'artigiano non ne sceglie una dal link dell'invito. Il profilo
    sarà compilato al primo accesso. Nessun commit.
    """
    try:
        record = crea_utente(db, email, genera_token(), nome, "artigiano")
    except EmailGiaRegistrata:
        raise StatoNonValido("Email già registrata.") from None
    record.password_hash = invito.hash_in_attesa()
    db.flush()
    return record


def in_attesa_di_attivazione(record: Utente) -> bool:
    """Vero se l'artigiano non ha ancora scelto la password dall'invito."""
    return invito.in_attesa(record.password_hash)


def chiedi_invito(db: Session, utente_id: int, *, nuovo: bool) -> None:
    """Mette in coda l'email con il link di attivazione (ADR-128).

    L'email la manda il job ``invia_invito`` dopo il salvataggio della
    richiesta: nessuna connessione o riga resta impegnata durante l'SMTP, e il
    job riprova se la posta non risponde. Con ``nuovo`` il job manda un link
    nuovo e, solo se l'email parte, annulla i precedenti.

    Raises:
        NonTrovato: l'id non è di un artigiano.
        StatoNonValido: l'artigiano ha già attivato l'accesso.
    """
    record = db.get(Utente, utente_id)
    if record is None or record.ruolo != "artigiano":
        raise NonTrovato("Artigiano non trovato.")
    if not invito.in_attesa(record.password_hash):
        raise StatoNonValido("L'artigiano ha già attivato l'accesso.")
    accoda(INVIA_INVITO, utente_id=utente_id, nuovo=nuovo)


def manda_invito(db: Session, utente_id: int, ora: datetime, *, nuovo: bool) -> bool:
    """Manda l'email dell'invito; la chiama il job ``invia_invito``.

    Restituisce ``False`` se non c'è niente da mandare (l'account non esiste
    più, non è un artigiano attivo o ha già attivato). Con ``nuovo`` il link è
    firmato su un hash in attesa nuovo, che si salva solo dopo che il server di
    posta ha accettato l'email: se la posta non parte, il link già mandato
    resta valido. Il cambio è condizionato all'hash letto, così un'attivazione
    nel frattempo non viene sovrascritta. Nessuna riga resta bloccata durante
    l'invio.

    Raises:
        ErroreInvio: il server di posta non ha accettato l'email; il job riprova.
    """
    record = db.get(Utente, utente_id, populate_existing=True)
    if (
        record is None
        or record.ruolo != "artigiano"
        or not record.attivo
        or not invito.in_attesa(record.password_hash)
    ):
        return False
    hash_letto = record.password_hash
    hash_del_link = invito.hash_in_attesa() if nuovo else hash_letto
    indirizzo = invito.link(invito.crea_token(record.id, hash_del_link, ora))
    oggetto, corpo = invito.testo_email(record.nome, indirizzo)
    ottieni_email().invia(
        Email(destinatario=record.email, oggetto=oggetto, corpo=corpo)
    )
    if nuovo:
        db.execute(
            update(Utente)
            .where(Utente.id == record.id, Utente.password_hash == hash_letto)
            .values(password_hash=hash_del_link)
            .execution_options(synchronize_session=False)
        )
    return True


MESSAGGIO_INVITO_NON_VALIDO = (
    "Il link non è valido: è scaduto o è già stato usato. "
    "Chiedi al consorzio di mandartene uno nuovo."
)


class InvitoNonValido(StatoNonValido):
    """Il link è sbagliato, scaduto o già usato: la stessa risposta per tutti."""


def _valido_per(record: Utente | None, letto: tuple[int, int, str], ora) -> bool:
    utente_id, scadenza, firma = letto
    return (
        record is not None
        and record.ruolo == "artigiano"
        and record.attivo
        and invito.in_attesa(record.password_hash)
        and invito.firma_valida(utente_id, scadenza, firma, record.password_hash, ora)
    )


def _utente_dell_invito(
    db: Session, token: str, ora: datetime, *, blocca: bool
) -> Utente:
    """L'artigiano del link; altrimenti l'errore.

    La firma si controlla prima di prendere qualsiasi lucchetto: un link falso
    non blocca nessuna riga. Con ``blocca`` la riga si blocca solo dopo, e la
    firma si ricontrolla sulla riga bloccata (un'attivazione o un nuovo invio
    arrivati nel frattempo la rendono non valida). Link alterato, scaduto, già
    usato, di un account disattivato o di chi non è artigiano danno lo stesso
    messaggio: il link non rivela niente.
    """
    letto = invito.leggi_token(token)
    if letto is None:
        raise InvitoNonValido(MESSAGGIO_INVITO_NON_VALIDO)
    record = db.get(Utente, letto[0], populate_existing=True)
    if not _valido_per(record, letto, ora):
        raise InvitoNonValido(MESSAGGIO_INVITO_NON_VALIDO)
    if blocca:
        record = db.scalar(
            select(Utente)
            .where(Utente.id == letto[0])
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if not _valido_per(record, letto, ora):
            raise InvitoNonValido(MESSAGGIO_INVITO_NON_VALIDO)
    return record


def verifica_invito(db: Session, token: str, ora: datetime) -> Utente:
    """L'artigiano a cui è stato mandato il link, se il link vale ancora.

    Sola lettura: non blocca niente e non consuma il link.
    """
    return _utente_dell_invito(db, token, ora, blocca=False)


def attiva_accesso(db: Session, token: str, password: str, ora: datetime) -> Utente:
    """L'artigiano sceglie la password dal link: il link non vale più (ADR-128).

    Il blocco sulla riga dell'utente, preso dopo il controllo della firma, fa
    vincere una sola attivazione anche con due richieste insieme. Nessun
    commit; la sessione si apre con il login.

    Raises:
        InvitoNonValido: link alterato, scaduto o già usato.
        DatiNonValidi: password più corta di 12 caratteri, fatta solo di spazi
            o non valida.
    """
    record = _utente_dell_invito(db, token, ora, blocca=True)
    if (
        not _testo_valido(password)
        or len(password) < invito.PASSWORD_MINIMA
        or len(password) > 1024
        or not password.strip()
    ):
        raise DatiNonValidi(
            f"La password deve avere almeno {invito.PASSWORD_MINIMA} caratteri, "
            "non solo spazi."
        )
    record.password_hash = hash_password(password)
    record.deve_cambiare_password = False
    db.execute(delete(Sessione).where(Sessione.utente_id == record.id))
    db.flush()
    return record
