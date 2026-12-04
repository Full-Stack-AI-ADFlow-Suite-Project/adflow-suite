"""Riga di comando: seed dei dati di partenza e creazione di un utente.

Da ``backend/``::

    python -m app.cli seed
    python -m app.cli crea-utente --email E --nome N --ruolo artigiano|operatore|admin
    python -m app.cli cambia-password --email E
    python -m app.cli prova-ai --campagna ID
    python -m app.cli prova-prompt --da-campagna ID
    python -m app.cli demo --foto CARTELLA [--quante N]
    python -m app.cli ricalcola-ritocco [--campagna ID]
    python -m app.cli prova-ritocco --cartella PERCORSO [--verita FILE.json] [--uscita CARTELLA]
    python -m app.cli pubblica-ora

La password si chiede a terminale: non passa dagli argomenti né finisce in git.

``prova-ai`` genera una campagna `inviata` con il provider scelto in
``backend/.env`` (``AI_PROVIDER=litellm`` per quello vero) e stampa cosa ha
fatto e speso l'AI: è la prova su 10 post di T3-32, da ripetere per ogni modello.

``prova-prompt`` (T3-925) clona una campagna di prova (stessa bottega, canali,
descrizione, durata, gruppi e foto vere), la invia e la genera come ``prova-ai``,
poi mette a confronto il suo riepilogo con quello della campagna di partenza.
Va lanciato a worker fermo: l'invio mette in coda anche il job di generazione.

``demo`` prepara da database vuoto i dati della demo (T3-06, percorso della demo in backend/README.md): il
seed, la bottega della demo con il profilo e una campagna in bozza pronta da
inviare, con le foto vere prese dalla cartella. Profilo e testi si cambiano con
un ``demo.json`` nella stessa cartella. Le foto non entrano in git.

``ricalcola-ritocco`` (ADR-124, RT-27) calcola misure e varianti, **senza AI**, per le foto
già analizzate che non le hanno (analisi precedenti alla corsia del ritocco): niente
candidati, quindi niente raddrizzamento né privacy proposta. Si può rilanciare: le foto già
fatte non si toccano.

``pubblica-ora`` è per le prove a mano: pubblica subito tutti i post approvati
delle campagne attive, senza aspettare la loro data, con il provider social di
``backend/.env`` (``SOCIAL_PROVIDER=meta`` per la pagina vera). Non prende il
lock del tick: va lanciato a worker fermo.
"""

import argparse
import json
import sys
import time
import traceback
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from getpass import getpass
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.archivio import ottieni_archivio
from app.core.config import leggi_impostazioni
from app.core.db import transazione
from app.core.errori import DatiNonValidi, ErroreDominio, StatoNonValido
from app.core.orologio import ROMA, adesso
from app.core.security import hash_password
from app.moduli.accesso.models import Utente
from app.moduli.accesso.service import crea_utente, cambia_password
from app.moduli.artigiani.models import ProfiloBottega, AccountSocial
from app.moduli.artigiani.profilo_schemas import ProfiloScrittura
from app.moduli.artigiani.service import post_a_settimana, salva_profilo_personale
from app.moduli.campagne import service as campagne
from app.moduli.campagne.domain import INVIATA, IN_GENERAZIONE
from app.moduli.campagne.schemas import CampagnaCrea, GruppoCrea
from app import prova_ritocco
from app.moduli.contenuti import generazione
from app.moduli.contenuti.schemas import RiepilogoAI
from app.moduli.contenuti.service import post_dovuti, riepilogo_ai_della_campagna
from app.moduli.pubblicazione.service import pubblica_dovuti

UTENTI_SEED = (
    ("artigiano@example.com", "Marta Bianchi", "artigiano"),
    ("operatore@example.com", "Operatore del consorzio", "operatore"),
    ("admin@example.com", "Amministratore", "admin"),
)

# Profilo completo dell'artigiano del seed, con i valori ammessi di plan §2.
PROFILO_SEED = dict(
    nome="Ceramiche Bianchi",
    referente="Marta Bianchi",
    citta="Deruta",
    anni_attivita=28,
    sito="https://ceramichebianchi.example.com",
    storia="Bottega di famiglia: tre generazioni al tornio, ogni pezzo dipinto a mano.",
    origine="Fondata dal nonno nel dopoguerra, nel centro storico di Deruta.",
    valori=["artigianalita", "tradizione", "territorio"],
    tipo_prodotto="ceramica_vetro",
    gamma="Piatti, vasi e servizi da tavola in maiolica decorata.",
    fascia_prezzo="media",
    stagionalita="Più richieste a Natale e nella stagione dei matrimoni.",
    clienti_ideali="Coppie e famiglie che cercano oggetti per la casa fatti a mano.",
    obiettivo="notorieta",
    zona="Umbria e Italia centrale",
    tono=["caldo", "professionale"],
    cortesia="tu",
    vincoli="Non parlare di sconti; non citare altri marchi.",
    canali=["facebook", "instagram"],
    frequenza="f3_4",
    social_esistenti={
        "canali": ["facebook"],
        "profili": "facebook.com/ceramichebianchi.example",
        "cosa_funziona": "Le foto dei pezzi appena usciti dal forno.",
    },
    foto_policy={
        "quantita_mese": "da5_a12",
        "chi_scatta": "artigiano",
        "persone": "con_consenso",
    },
    eventi_ricorrenti=[
        {
            "nome": "Mercatino di Natale",
            "quando": "dicembre",
            "tipo": "fiera_mercatino",
        }
    ],
    chiusure="Due settimane ad agosto.",
)


def esegui_seed(db: Session, password: str) -> list[str]:
    """Crea artigiano (con profilo), operatore e admin; restituisce le email create.

    Si può rilanciare: ciò che esiste già resta com'è, password compresa.
    """
    password_hash = hash_password(password)
    creati = []
    for email, nome, ruolo in UTENTI_SEED:
        utente = db.scalar(select(Utente).where(Utente.email == email))
        if utente is None:
            utente = Utente(
                email=email, password_hash=password_hash, nome=nome, ruolo=ruolo
            )
            db.add(utente)
            db.flush()
            creati.append(email)
        if ruolo == "artigiano":
            profilo = db.scalar(
                select(ProfiloBottega).where(ProfiloBottega.utente_id == utente.id)
            )
            if profilo is None:
                profilo = ProfiloBottega(utente_id=utente.id, **PROFILO_SEED)
                db.add(profilo)
                db.flush()
            for piattaforma in ("facebook", "instagram"):
                account = db.scalar(
                    select(AccountSocial).where(
                        AccountSocial.profilo_id == profilo.id,
                        AccountSocial.piattaforma == piattaforma,
                    )
                )
                if account is None:
                    db.add(
                        AccountSocial(
                            profilo_id=profilo.id,
                            piattaforma=piattaforma,
                            id_pagina=f"{piattaforma}-pagina-seed-finta",
                            stato="collegato",
                        )
                    )
            db.flush()
    return creati


# La bottega della demo (T3-06). Profilo, campagna e descrizione del gruppo
# si possono sostituire con un file demo.json nella cartella delle foto:
#   {"profilo": {...campi da cambiare...}, "campagna": {"titolo": ..., "descrizione": ...},
#    "gruppo": "descrizione delle foto"}
# Senza file valgono il profilo del seed e testi generici: ogni sviluppatore
# prova la demo con le foto e la bottega che vuole.
DEMO_EMAIL = "demo@example.com"
FILE_DEMO = "demo.json"
CAMPAGNA_DEMO = dict(
    titolo="Campagna della demo",
    descrizione="I lavori della bottega, dalle foto vere dell'artigiano.",
    canali=["facebook", "instagram"],
)
GRUPPO_DEMO = "Lavori della bottega fotografati dall'artigiano"


@dataclass
class EsitoDemo:
    """Cosa ha preparato ``demo``: utenti nuovi, campagna, foto caricate e scartate."""

    creati: list[str]
    campagna_id: int
    inizio: date
    post_per_canale: int
    caricate: list[str] = field(default_factory=list)
    scartate: list[tuple[str, str]] = field(default_factory=list)


def _leggi_file_demo(cartella: Path) -> dict:
    percorso = cartella / FILE_DEMO
    if not percorso.is_file():
        return {}
    try:
        dati = json.loads(percorso.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as errore:
        raise DatiNonValidi(f"{FILE_DEMO} non è un JSON valido: {errore}") from None
    if not isinstance(dati, dict) or set(dati) - {"profilo", "campagna", "gruppo"}:
        raise DatiNonValidi(
            f"{FILE_DEMO} ammette solo le chiavi profilo, campagna e gruppo."
        )
    return dati


def esegui_demo(
    db: Session, password: str, cartella: Path, quante: int | None, ora: datetime
) -> EsitoDemo:
    """Seed, bottega della demo e campagna in bozza con le foto della cartella.

    Le foto passano per ``campagne.carica_foto()``, con i suoi controlli: quelle
    che non li superano (formato, lato corto sotto i 1080 px, troppi pixel) si
    scartano con il motivo. ``quante`` = None o 0 carica tutte quelle valide: i
    post che le foto non coprono hanno un'immagine AI, quanti che siano.
    La demo si prepara una volta sola, da database vuoto.
    """
    if not cartella.is_dir():
        raise DatiNonValidi(f"La cartella delle foto non esiste: {cartella}")
    if db.scalar(select(Utente.id).where(Utente.email == DEMO_EMAIL)) is not None:
        raise StatoNonValido(
            "La demo è già preparata: per rifarla si parte da un database vuoto."
        )
    file_demo = _leggi_file_demo(cartella)
    try:
        profilo = ProfiloScrittura(**{**PROFILO_SEED, **file_demo.get("profilo", {})})
        dati_campagna = {**CAMPAGNA_DEMO, **file_demo.get("campagna", {})}
        gruppo_demo = GruppoCrea(descrizione=file_demo.get("gruppo", GRUPPO_DEMO))
    except (TypeError, ValidationError) as errore:
        raise DatiNonValidi(f"Dati della demo non validi: {errore}") from None

    creati = esegui_seed(db, password)
    artigiano = crea_utente(db, DEMO_EMAIL, password, profilo.referente, "artigiano")
    creati.append(DEMO_EMAIL)
    salva_profilo_personale(db, artigiano.id, profilo, ora)

    # Inizio tra 4 giorni (uno più dell'anticipo minimo), durata 7 giorni.
    anticipo = leggi_impostazioni().anticipo_minimo_giorni
    inizio = ora.astimezone(ROMA).date() + timedelta(days=anticipo + 1)
    fine = inizio + timedelta(days=6)
    try:
        dati = CampagnaCrea(**dati_campagna, inizio=inizio, fine=fine)
    except (TypeError, ValidationError) as errore:
        raise DatiNonValidi(f"Campagna della demo non valida: {errore}") from None
    campagna = campagne.crea_bozza(db, artigiano.id, dati, ora)
    gruppo = campagne.crea_gruppo(
        db, artigiano.id, "artigiano", campagna.id, gruppo_demo
    )
    post_per_canale = campagne.post_chiesti(
        post_a_settimana(profilo.frequenza), inizio, fine
    )
    esito = EsitoDemo(
        creati=creati,
        campagna_id=campagna.id,
        inizio=inizio,
        post_per_canale=post_per_canale,
    )
    foto = sorted(p for p in cartella.iterdir() if p.is_file() and p.name != FILE_DEMO)
    for percorso in foto:
        if quante and len(esito.caricate) >= quante:
            break
        try:
            campagne.carica_foto(
                db,
                artigiano.id,
                "artigiano",
                campagna.id,
                percorso.read_bytes(),
                gruppo.id,
            )
        except DatiNonValidi as errore:
            esito.scartate.append((percorso.name, errore.messaggio))
        else:
            esito.caricate.append(percorso.name)
    return esito


def rapporto_demo(esito: EsitoDemo) -> str:
    """Il riepilogo di ``demo`` da stampare, senza password."""
    righe = [f"utente creato: {email}" for email in esito.creati]
    righe.append(
        f"campagna {esito.campagna_id} in bozza, dal {esito.inizio:%d/%m/%Y}: "
        f"{len(esito.caricate)} foto caricate per {esito.post_per_canale} post "
        "per canale"
    )
    righe.extend(f"  caricata  {nome}" for nome in esito.caricate)
    righe.extend(f"  scartata  {nome}: {motivo}" for nome, motivo in esito.scartate)
    righe.append(
        f"Entra come {DEMO_EMAIL} e invia la campagna con la dichiarazione (passo 12)."
    )
    return "\n".join(righe)


@dataclass
class EsitoProva:
    """Com'è andata una prova: tempo, stato finale, errore se c'è, riepilogo dell'AI."""

    campagna_id: int
    titolo: str
    secondi: float
    stato: str
    errore: str | None
    riepilogo: RiepilogoAI


def esegui_prova_ai(
    campagna_id: int,
    *,
    ora: Callable[[], datetime] = adesso,
    cronometro: Callable[[], float] = time.monotonic,
) -> EsitoProva:
    """Genera la campagna passo per passo, come il job ma senza ripetizioni.

    Al primo errore si ferma e lo riporta: la campagna resta com'è, con ciò
    che è già salvato e già costato, e un nuovo lancio riparte da lì (R-24).
    Il job riprova da sé fino a 3 volte e potrebbe nascondere un modello
    debole: qui si vede.

    Raises:
        ErroreDominio: la campagna non esiste o non è da generare.
    """
    with transazione() as db:
        campagna = campagne.campagna(db, campagna_id)
        if campagna.stato not in (INVIATA, IN_GENERAZIONE):
            raise ErroreDominio(
                f"La campagna {campagna_id} è {campagna.stato}: la prova parte da "
                f"una campagna {INVIATA}."
            )
        titolo = campagna.titolo

    errore = None
    inizio = cronometro()
    try:
        for _ in range(generazione.MAX_PASSI):
            with transazione() as db:
                if not generazione.passo(db, campagna_id, ora()):
                    break
        else:
            errore = "La generazione non arriva alla fine."
    except generazione.GenerazioneInterrotta as interrotta:
        errore = (
            f"{interrotta.tipo} nella tappa {interrotta.tappa}: {interrotta.messaggio}"
        )
    except Exception as imprevisto:  # noqa: BLE001 - si riporta, non si nasconde
        # Solo il tipo e i punti del codice: il messaggio può contenere dati.
        punti = "".join(traceback.format_tb(imprevisto.__traceback__)).rstrip()
        errore = f"errore imprevisto ({type(imprevisto).__name__})\n{punti}"
    secondi = cronometro() - inizio

    with transazione() as db:
        return EsitoProva(
            campagna_id=campagna_id,
            titolo=titolo,
            secondi=secondi,
            stato=campagne.campagna(db, campagna_id).stato,
            errore=errore,
            riepilogo=riepilogo_ai_della_campagna(db, campagna_id),
        )


def _dollari(valore: Decimal) -> str:
    return f"{valore:.4f} $"


def rapporto_prova_ai(esito: EsitoProva) -> str:
    """Il rapporto della prova, in testo, da riportare nella tabella della PR."""
    impostazioni = leggi_impostazioni()
    riepilogo = esito.riepilogo
    righe = [
        f"Prova AI · campagna {esito.campagna_id} · {esito.titolo}",
        f"  provider          {impostazioni.ai_provider}",
        f"  modello visione   {impostazioni.ai_modello_visione or '-'}",
        f"  modello testo     {impostazioni.ai_modello_testo or '-'}",
        f"  esito             {'completata' if esito.errore is None else 'interrotta'}"
        f" (campagna {esito.stato})",
    ]
    if esito.errore is not None:
        righe.append(f"  errore            {esito.errore}")
    righe += [
        f"  tempo             {esito.secondi:.1f} s (questo lancio)",
        f"  post              {riepilogo.n_post}",
        "",
        "Chiamate per tipo (tutta la campagna)",
        f"  {'tipo':<9}{'n':>4} {'token in':>10} {'token out':>10} {'costo':>12}  modelli",
    ]
    for riga in riepilogo.per_tipo:
        righe.append(
            f"  {riga.tipo:<9}{riga.chiamate:>4} {riga.token_ingresso:>10} "
            f"{riga.token_uscita:>10} {_dollari(riga.costo_usd):>12}  "
            f"{', '.join(riga.modelli)}"
        )
    righe.append(
        f"  {'totale':<9}{'':>4} {'':>10} {'':>10} "
        f"{_dollari(riepilogo.costo_totale_usd):>12}"
    )
    if riepilogo.n_post:
        medio = riepilogo.costo_totale_usd / riepilogo.n_post
        righe.append(f"  costo medio per post: {_dollari(medio)}")
    righe += [
        "",
        f"Riscritture del piano:  {riepilogo.riscritture_piano}",
        f"Riscritture dei testi:  {riepilogo.riscritture_testi}",
        "",
    ]
    if not riepilogo.post_segnalati:
        righe.append("Post con blocchi o avvisi: nessuno")
    else:
        righe.append(f"Post con blocchi o avvisi: {len(riepilogo.post_segnalati)}")
        for post in riepilogo.post_segnalati:
            sigla = "BLOCCO" if post.con_blocco else "avviso"
            righe.append(
                f"  post {post.post_id} · {post.canale} · "
                f"{post.data_ora:%d/%m %H:%M} · {sigla}"
            )
            righe.extend(f"    {voce}" for voce in post.segnalazioni)
    return "\n".join(righe)


@dataclass
class EsitoClone:
    """La campagna nuova di ``prova-prompt``: id, foto caricate e foto scartate."""

    campagna_id: int
    caricate: int = 0
    scartate: list[tuple[int, str]] = field(default_factory=list)


def clona_e_invia(db: Session, da_campagna_id: int, ora: datetime) -> EsitoClone:
    """Copia una campagna in una bozza nuova, con le foto vere, e la invia (T3-925).

    Stessa bottega, canali, descrizione e durata; inizio tra 4 giorni (uno più
    dell'anticipo minimo), gruppi con la loro descrizione e le foto caricate,
    lette dall'archivio. Le immagini AI della campagna di partenza non si
    copiano: la generazione le rifà. Una foto che non supera i controlli di oggi
    si scarta con il motivo.
    """
    origine = campagne.campagna(db, da_campagna_id)
    profilo = db.get(ProfiloBottega, origine.profilo_id)
    anticipo = leggi_impostazioni().anticipo_minimo_giorni
    inizio = ora.astimezone(ROMA).date() + timedelta(days=anticipo + 1)
    spostamento = inizio - origine.inizio
    nuova = campagne.crea_bozza(
        db,
        profilo.utente_id,
        CampagnaCrea(
            titolo=f"{origine.titolo} · prova prompt"[:200],
            inizio=inizio,
            fine=origine.fine + spostamento,
            descrizione=origine.descrizione,
            canali=list(origine.canali or []),
        ),
        ora,
    )
    esito = EsitoClone(campagna_id=nuova.id)
    archivio = ottieni_archivio()
    for gruppo in campagne.gruppi_della_campagna(db, origine.id):
        if not gruppo.foto:
            continue
        copia = campagne.crea_gruppo(
            db,
            profilo.utente_id,
            "artigiano",
            nuova.id,
            GruppoCrea(
                descrizione=gruppo.descrizione,
                da_usare_il=(
                    gruppo.da_usare_il + spostamento if gruppo.da_usare_il else None
                ),
            ),
        )
        for foto in gruppo.foto:
            try:
                campagne.carica_foto(
                    db,
                    profilo.utente_id,
                    "artigiano",
                    nuova.id,
                    archivio.leggi(foto.file),
                    copia.id,
                )
            except DatiNonValidi as errore:
                esito.scartate.append((foto.id, errore.messaggio))
            else:
                esito.caricate += 1
    campagne.invia_campagna(db, profilo.utente_id, nuova.id, ora, dichiarazione=True)
    return esito


@dataclass
class EsitoProvaRitocco:
    """Com'è andata ``prova-ritocco``: la generazione, il rapporto e il foglio di confronto."""

    prova: EsitoProva
    rapporto: str
    foglio: str
    caricate: int
    foto: list[prova_ritocco.FotoProva]


def esegui_prova_ritocco(
    cartella: Path,
    email: str,
    verita: Path | None,
    *,
    ora: Callable[[], datetime] = adesso,
) -> EsitoProvaRitocco:
    """Carica le foto, genera la campagna di prova e prepara rapporto e foglio (RT-32).

    Come ``prova-ai`` si ferma al primo errore della generazione e lo riporta; il rapporto
    c'è comunque, con ciò che è già stato speso e analizzato.
    """
    dati_verita = prova_ritocco.leggi_verita(verita) if verita is not None else None
    with transazione() as db:
        caricate = prova_ritocco.carica_cartella(db, cartella, email, ora())
    prova = esegui_prova_ai(caricate.campagna_id, ora=ora)
    with transazione() as db:
        foto = prova_ritocco.raccogli(db, caricate.caricate)
        riepilogo = riepilogo_ai_della_campagna(db, caricate.campagna_id)
    confronto = (
        prova_ritocco.confronta(foto, dati_verita) if dati_verita is not None else None
    )
    testo = prova_ritocco.rapporto(riepilogo, foto, caricate.scartate, confronto)
    if prova.errore is not None:
        testo += f"\n\nGenerazione interrotta: {prova.errore}"
    return EsitoProvaRitocco(
        prova=prova,
        rapporto=testo,
        foglio=prova_ritocco.foglio_html(foto),
        caricate=len(caricate.caricate),
        foto=foto,
    )


def rapporto_confronto(prima: RiepilogoAI, dopo: RiepilogoAI) -> str:
    """Due campagne a confronto per tipo di chiamata, da riportare nella PR (T3-925)."""

    def riga(riepilogo: RiepilogoAI, tipo: str):
        return next((r for r in riepilogo.per_tipo if r.tipo == tipo), None)

    def chiamate(riepilogo: RiepilogoAI, tipo: str) -> int:
        trovata = riga(riepilogo, tipo)
        return trovata.chiamate if trovata else 0

    def costo(riepilogo: RiepilogoAI, tipo: str) -> Decimal:
        trovata = riga(riepilogo, tipo)
        return trovata.costo_usd if trovata else Decimal(0)

    tipi = sorted({r.tipo for r in prima.per_tipo} | {r.tipo for r in dopo.per_tipo})
    righe = [
        f"Confronto · campagna {prima.campagna_id} (prima) e {dopo.campagna_id} (adesso)",
        f"  {'tipo':<9}{'n prima':>8}{'n adesso':>9}{'costo prima':>14}{'costo adesso':>14}",
    ]
    for tipo in tipi:
        righe.append(
            f"  {tipo:<9}{chiamate(prima, tipo):>8}{chiamate(dopo, tipo):>9}"
            f"{_dollari(costo(prima, tipo)):>14}{_dollari(costo(dopo, tipo)):>14}"
        )
    righe += [
        f"  {'totale':<9}{'':>8}{'':>9}"
        f"{_dollari(prima.costo_totale_usd):>14}{_dollari(dopo.costo_totale_usd):>14}",
        f"Post:                       {prima.n_post} · {dopo.n_post}",
        f"Riscritture del piano:      {prima.riscritture_piano} · {dopo.riscritture_piano}",
        f"Riscritture dei testi:      {prima.riscritture_testi} · {dopo.riscritture_testi}",
        f"Post con blocchi o avvisi:  {len(prima.post_segnalati)} · {len(dopo.post_segnalati)}",
    ]
    return "\n".join(righe)


def _chiedi_password(etichetta: str) -> str:
    password = getpass(f"{etichetta}: ")
    if not password:
        raise SystemExit("La password non può essere vuota.")
    if getpass("Ripeti la password: ") != password:
        raise SystemExit("Le due password non coincidono.")
    return password


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comandi = parser.add_subparsers(dest="comando", required=True)
    comandi.add_parser("seed", help="artigiano con profilo, operatore e admin")
    nuovo = comandi.add_parser("crea-utente", help="crea un utente")
    nuovo.add_argument("--email", required=True)
    nuovo.add_argument("--nome", required=True)
    # I ruoli ammessi li controlla accesso.service.crea_utente(): qui nessuna copia.
    nuovo.add_argument("--ruolo", required=True)
    cambio = comandi.add_parser(
        "cambia-password", help="cambia la password di un utente"
    )
    cambio.add_argument("--email", required=True)
    prova = comandi.add_parser(
        "prova-ai", help="genera una campagna inviata e stampa cosa ha speso l'AI"
    )
    prova.add_argument("--campagna", required=True, type=int, help="id della campagna")
    prompt = comandi.add_parser(
        "prova-prompt",
        help="clona una campagna di prova, la genera e la confronta con l'originale",
    )
    prompt.add_argument(
        "--da-campagna", required=True, type=int, help="id della campagna di partenza"
    )
    demo = comandi.add_parser(
        "demo", help="seed, bottega della demo e campagna in bozza con le foto vere"
    )
    demo.add_argument(
        "--foto", required=True, type=Path, help="cartella con le foto della demo"
    )
    demo.add_argument(
        "--quante",
        type=int,
        default=None,
        help="foto da caricare (default e 0: tutte quelle valide della cartella)",
    )
    ricalcolo = comandi.add_parser(
        "ricalcola-ritocco",
        help="misure e varianti, senza AI, per le foto già analizzate che non le hanno",
    )
    ricalcolo.add_argument(
        "--campagna", type=int, default=None, help="solo le foto di questa campagna"
    )
    prova_r = comandi.add_parser(
        "prova-ritocco",
        help="carica le foto di una cartella, le genera e scrive rapporto e foglio di confronto",
    )
    prova_r.add_argument(
        "--cartella", required=True, type=Path, help="cartella con le foto di prova"
    )
    prova_r.add_argument(
        "--verita",
        type=Path,
        default=None,
        help="file JSON con la verità scritta a mano",
    )
    prova_r.add_argument(
        "--artigiano",
        default=DEMO_EMAIL,
        help="email dell'artigiano la cui bottega ospita la prova (default: la demo)",
    )
    prova_r.add_argument(
        "--uscita",
        type=Path,
        default=Path("prova-ritocco"),
        help="cartella dove scrivere rapporto.txt e confronto.html (default: ./prova-ritocco)",
    )
    comandi.add_parser(
        "pubblica-ora",
        help="pubblica subito i post approvati delle campagne attive (prove a mano)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    argomenti = _parser().parse_args(argv)
    try:
        if argomenti.comando == "seed":
            password = _chiedi_password("Password per gli utenti del seed")
            with transazione() as db:
                creati = esegui_seed(db, password)
            for email, _, ruolo in UTENTI_SEED:
                esito = "creato" if email in creati else "già presente"
                print(f"{ruolo}: {email} ({esito})")
        elif argomenti.comando == "demo":
            password = _chiedi_password("Password per gli utenti della demo")
            with transazione() as db:
                quante = argomenti.quante
                if quante is not None:
                    quante = max(0, quante)
                esito = esegui_demo(db, password, argomenti.foto, quante, adesso())
            print(rapporto_demo(esito))
        elif argomenti.comando == "prova-ai":
            esito = esegui_prova_ai(argomenti.campagna)
            print(rapporto_prova_ai(esito))
            return 0 if esito.errore is None else 1
        elif argomenti.comando == "prova-prompt":
            with transazione() as db:
                clone = clona_e_invia(db, argomenti.da_campagna, adesso())
            print(
                f"Campagna {clone.campagna_id} inviata: {clone.caricate} foto copiate."
            )
            for foto_id, motivo in clone.scartate:
                print(f"  foto {foto_id} scartata: {motivo}")
            esito = esegui_prova_ai(clone.campagna_id)
            print(rapporto_prova_ai(esito))
            with transazione() as db:
                prima = riepilogo_ai_della_campagna(db, argomenti.da_campagna)
            print("\n" + rapporto_confronto(prima, esito.riepilogo))
            return 0 if esito.errore is None else 1
        elif argomenti.comando == "ricalcola-ritocco":
            with transazione() as db:
                fatte = campagne.ricalcola_ritocco(db, argomenti.campagna)
            print(f"Ricalcolate {fatte} foto.")
        elif argomenti.comando == "prova-ritocco":
            esito = esegui_prova_ritocco(
                argomenti.cartella, argomenti.artigiano, argomenti.verita
            )
            argomenti.uscita.mkdir(parents=True, exist_ok=True)
            (argomenti.uscita / "rapporto.txt").write_text(
                esito.rapporto, encoding="utf-8"
            )
            (argomenti.uscita / "confronto.html").write_text(
                esito.foglio, encoding="utf-8"
            )
            scritti = prova_ritocco.scrivi_varianti(
                esito.foto, argomenti.uscita / "varianti"
            )
            print(esito.rapporto)
            print(
                f"\nScritti rapporto.txt e confronto.html in {argomenti.uscita}, "
                f"e {scritti} JPEG in {argomenti.uscita / 'varianti'}."
            )
            return 0 if esito.prova.errore is None else 1
        elif argomenti.comando == "pubblica-ora":
            ora = adesso() + timedelta(days=366)
            with transazione() as db:
                dovuti = post_dovuti(db, ora)
                pubblica_dovuti(db, ora)
                pubblicati = sum(1 for post in dovuti if post.stato == "pubblicato")
            print(f"Pubblicati {pubblicati} post su {len(dovuti)}.")
            return 0 if pubblicati == len(dovuti) else 1
        elif argomenti.comando == "cambia-password":
            password = _chiedi_password("Nuova password")
            with transazione() as db:
                cambia_password(db, argomenti.email, password)
            print("Password cambiata.")
        else:
            password = _chiedi_password("Password del nuovo utente")
            with transazione() as db:
                utente = crea_utente(
                    db, argomenti.email, password, argomenti.nome, argomenti.ruolo
                )
                print(f"{utente.ruolo}: {utente.email} (creato)")
    except ErroreDominio as errore:
        print(errore.messaggio, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
