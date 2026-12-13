"""Limiti e controllo del piano di una campagna: funzioni pure, senza database.

I limiti dicono, per ogni canale, quanti post chiede la campagna e quali foto
ha a disposizione (R-05); il controllo dice se un piano scritto dall'AI li
rispetta (R-05, R-08, R-21, R-28). Nessuna funzione legge l'orologio o
la configurazione: periodo, ora e margine arrivano da chi chiama.

Gruppi e foto sono quelli di ``campagne.service.gruppi_della_campagna()``: si
leggono, non si modificano. L'archivio della bottega (R-27) è congelato: chi
genera non lo passa, e ``limiti_per_canale()`` lavora con un archivio vuoto.
Il piano è il JSON come lo ha scritto l'AI (``piano.contenuto``):

    {"strategia": "...",
     "contesto_visivo": {"attivita": "...", "mondo_visivo": "...",
                         "da_non_mostrare": "..."},
     "uscite": [{"numero": 1, "tema": "...", "gruppo_id": 3,
                 "informativa": false,
                 "post": [{"canale": "facebook", "formato": "singola",
                           "foto": [12], "riempitivo": null,
                           "data_ora": "2030-01-07T10:00:00+01:00"}]}]}

Un post con `riempitivo` = `immagine_ai` non ha foto: la sua immagine nasce dopo
il piano (R-28). Gli altri post hanno la loro foto, tra quelle preselezionate.
La `scena` delle uscite con immagine AI e il `contesto_visivo` della
campagna (ADR-125) non si controllano: mancanti o malformati, l'immagine parte
dal tema e dal profilo e il piano resta valido.

`informativa` segna l'uscita su orari e chiusure (R-51): solo nei mesi che chi
chiama ammette, una per mese, e solo tra le uscite con immagine AI. Se manca
vale falso.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import date, datetime, timedelta
from typing import Any, TypedDict

from app.core.orologio import ROMA
from app.moduli.campagne import service as campagne

from .domain import FORMATI_POST, SCHEDE_CANALE

# R-28, ADR-114: l'unico riempitivo che un piano può chiedere. `archivio` e
# `cartolina` restano solo come valori ammessi, per le righe vecchie.
RIEMPITIVI_DEL_PIANO = ("immagine_ai",)

PIANO_MALFORMATO = "piano_malformato"
POST_PER_CANALE = "post_per_canale"
CAROSELLO_CON_RIEMPITIVI = "carosello_con_riempitivi"
FOTO_RIPETUTA = "foto_ripetuta"
FOTO_NON_DISPONIBILE = "foto_non_disponibile"
DATA_FUORI_PERIODO = "data_fuori_periodo"
DATA_NEL_PASSATO = "data_nel_passato"
TROPPE_FOTO = "troppe_foto"
USCITA_INCOMPLETA = "uscita_incompleta"
USCITA_GIORNI_DIVERSI = "uscita_giorni_diversi"
ORARI_MANCANTI = "orari_mancanti"
ORARI_NON_AMMESSI = "orari_non_ammessi"
REGOLE = (
    PIANO_MALFORMATO,
    POST_PER_CANALE,
    CAROSELLO_CON_RIEMPITIVI,
    FOTO_RIPETUTA,
    FOTO_NON_DISPONIBILE,
    DATA_FUORI_PERIODO,
    DATA_NEL_PASSATO,
    TROPPE_FOTO,
    USCITA_INCOMPLETA,
    USCITA_GIORNI_DIVERSI,
    ORARI_MANCANTI,
    ORARI_NON_AMMESSI,
)
# R-51: l'uscita su orari e chiusure c'è solo nelle campagne con almeno questi post.
MIN_POST_PER_ORARI = 4


class LimitiCanale(TypedDict):
    """Limiti di un canale: un dizionario semplice, che si può dare all'AI."""

    post_chiesti: int
    # Le foto preselezionate (R-05): al massimo `post_chiesti`, le migliori.
    foto_disponibili: list[int]
    # Congelato (R-27): sempre vuoto, finché l'archivio non è un rimpiazzo.
    foto_riempitivo: list[int]
    riempitivi: int


class Violazione(TypedDict):
    """Una regola non rispettata dal piano; ``canale`` è vuoto se non ne riguarda uno."""

    regola: str
    canale: str | None
    messaggio: str


def _analisi(foto: Any) -> dict[str, Any]:
    return foto.analisi_ai if isinstance(foto.analisi_ai, dict) else {}


def _idonea(foto: Any) -> bool:
    return _analisi(foto).get("idonea") is True


def _caricate(gruppi: Iterable[Any]) -> list[Any]:
    """I gruppi di foto caricate: quelli `create_ai` la generazione li ignora (R-19)."""
    return [gruppo for gruppo in gruppi if gruppo.origine == "caricate"]


def _senza_doppioni(foto: Any) -> bool:
    """Idonea e senza `simile_a`: una foto non ancora analizzata non lo è."""
    return _idonea(foto) and not _analisi(foto).get("simile_a")


def _punteggio(foto: Any) -> float:
    """Il punteggio dell'analisi; una foto senza punteggio vale meno di ogni altra."""
    valore = _analisi(foto).get("punteggio")
    if isinstance(valore, bool) or not isinstance(valore, int | float):
        return float("-inf")
    return float(valore)


def _idonee(gruppi: Iterable[Any]) -> list[Any]:
    """Le foto caricate, idonee e senza `simile_a`, sommate sui gruppi."""
    return [
        foto
        for gruppo in _caricate(gruppi)
        for foto in gruppo.foto
        if _senza_doppioni(foto)
    ]


def foto_disponibili(gruppi: Iterable[Any]) -> list[int]:
    """Id delle foto caricate, idonee e senza `simile_a`, sommate sui gruppi (R-05).

    Sono tutte le foto che la campagna potrebbe usare: il piano ne vede solo
    quelle di ``foto_preselezionate()``.
    """
    return [foto.id for foto in _idonee(gruppi)]


def foto_preselezionate(gruppi: Iterable[Any], post_chiesti: int) -> list[int]:
    """Le foto che vanno all'AI: le migliori per punteggio, fino ai post chiesti (R-05).

    A parità di punteggio vale l'id più basso. Le altre foto restano non usate.
    """
    migliori = sorted(_idonee(gruppi), key=lambda foto: (-_punteggio(foto), foto.id))
    return [foto.id for foto in migliori[:post_chiesti]]


def limiti_per_canale(
    canali: Iterable[str],
    post_a_settimana: int,
    inizio: date,
    fine: date,
    gruppi: Iterable[Any],
    archivio: Mapping[str, Iterable[Any]] | None = None,
) -> dict[str, LimitiCanale]:
    """Post chiesti, foto preselezionate e riempitivi di ogni canale (R-05, R-28).

    ``canali`` sono quelli su cui la campagna esce ancora: un canale tolto non
    si passa. I post chiesti li calcola ``campagne.service.post_chiesti()``;
    le foto sono le migliori per punteggio, fino ai post chiesti
    (``foto_preselezionate()``); i riempitivi sono i post chiesti che quelle
    foto non coprono: ognuno avrà un'immagine AI.

    ``archivio`` (R-27) è congelato: chi genera non lo passa. Se c'è, ha per
    canale le foto di ``campagne.service.foto_di_archivio()``: quelle mai
    uscite lì si aggiungono alle foto disponibili, quelle già uscite vanno in
    ``foto_riempitivo``. Contano solo le foto idonee e senza `simile_a`.
    """
    chiesti = campagne.post_chiesti(post_a_settimana, inizio, fine)
    della_campagna = foto_preselezionate(gruppi, chiesti)
    limiti = {}
    for canale in canali:
        voci = [
            voce
            for voce in (archivio or {}).get(canale, ())
            if _senza_doppioni(voce.foto)
        ]
        disponibili = della_campagna + [v.foto.id for v in voci if v.mai_uscita]
        limiti[canale] = LimitiCanale(
            post_chiesti=chiesti,
            foto_disponibili=disponibili,
            foto_riempitivo=[v.foto.id for v in voci if not v.mai_uscita],
            riempitivi=max(0, chiesti - len(disponibili)),
        )
    return limiti


def _intero(valore: Any) -> bool:
    return isinstance(valore, int) and not isinstance(valore, bool)


def _testo(valore: Any) -> bool:
    return isinstance(valore, str) and bool(valore.strip())


def _data_ora(valore: Any) -> datetime | None:
    """Data e ora ISO 8601 con il fuso, oppure `None` se non lo è."""
    if not isinstance(valore, str):
        return None
    try:
        letta = datetime.fromisoformat(valore)
    except ValueError:
        return None
    return letta if letta.utcoffset() is not None else None


def _difetti_del_post(post: Any, dove: str) -> list[str]:
    if not isinstance(post, dict):
        return [f"{dove}: un post non è un oggetto."]
    difetti = []
    if not _testo(post.get("canale")):
        return [f"{dove}: un post non ha il canale."]
    dove = f"{dove}, post {post['canale']}"

    formato = post.get("formato")
    if formato not in FORMATI_POST:
        difetti.append(f"{dove}: il formato deve essere uno tra {list(FORMATI_POST)}.")
    riempitivo = post.get("riempitivo")
    if riempitivo is not None and riempitivo not in RIEMPITIVI_DEL_PIANO:
        difetti.append(
            f"{dove}: il riempitivo deve essere vuoto o uno tra "
            f"{list(RIEMPITIVI_DEL_PIANO)}."
        )
    foto = post.get("foto")
    if not isinstance(foto, list) or not all(_intero(una) for una in foto):
        difetti.append(f"{dove}: le foto devono essere un elenco di id.")
    if _data_ora(post.get("data_ora")) is None:
        difetti.append(
            f"{dove}: data e ora devono essere in formato ISO 8601, con il fuso."
        )
    if difetti:
        return difetti

    if riempitivo is not None:
        if foto or formato != "singola":
            difetti.append(
                f"{dove}: un'immagine AI è un post singolo, senza foto del piano."
            )
    elif formato == "singola" and len(foto) != 1:
        difetti.append(f"{dove}: un post singolo ha una sola foto.")
    elif formato == "carosello" and len(foto) < 2:
        difetti.append(f"{dove}: un carosello ha almeno due foto.")
    return difetti


def _difetti(contenuto: Any, gruppi_ammessi: set[int]) -> list[str]:
    """Ciò che impedisce di leggere il piano o di salvarlo com'è."""
    if not isinstance(contenuto, dict):
        return ["Il piano non è un oggetto."]
    difetti = []
    if not _testo(contenuto.get("strategia")):
        difetti.append("Il piano non ha la strategia.")
    uscite = contenuto.get("uscite")
    if not isinstance(uscite, list):
        return difetti + ["Il piano non ha l'elenco delle uscite."]

    numeri: set[int] = set()
    for posizione, uscita in enumerate(uscite, start=1):
        if not isinstance(uscita, dict):
            difetti.append(f"L'uscita in posizione {posizione} non è un oggetto.")
            continue
        numero = uscita.get("numero")
        if not _intero(numero):
            difetti.append(f"L'uscita in posizione {posizione} non ha il numero.")
            continue
        dove = f"Uscita {numero}"
        if numero in numeri:
            difetti.append(f"{dove}: il numero è ripetuto.")
        numeri.add(numero)
        if not _testo(uscita.get("tema")):
            difetti.append(f"{dove}: manca il tema.")
        if not isinstance(uscita.get("informativa", False), bool):
            difetti.append(f"{dove}: `informativa` deve essere vero o falso.")
        gruppo_id = uscita.get("gruppo_id")
        if gruppo_id is not None and not (
            _intero(gruppo_id) and gruppo_id in gruppi_ammessi
        ):
            difetti.append(
                f"{dove}: il gruppo non è tra i gruppi di foto caricate della "
                f"campagna né tra quelli dell'archivio."
            )
        post = uscita.get("post")
        if not isinstance(post, list) or not post:
            difetti.append(f"{dove}: non ha post.")
            continue
        canali: set[str] = set()
        for uno in post:
            difetti += _difetti_del_post(uno, dove)
            canale = uno.get("canale") if isinstance(uno, dict) else None
            if _testo(canale):
                if canale in canali:
                    difetti.append(f"{dove}: più di un post su {canale}.")
                canali.add(canale)
    return difetti


def _violazione(regola: str, canale: str | None, messaggio: str) -> Violazione:
    return Violazione(regola=regola, canale=canale, messaggio=messaggio)


def _violazioni_dell_uscita(
    uscita: dict[str, Any], canali: list[str]
) -> list[Violazione]:
    """Una uscita ha un post per ogni canale della campagna, tutti nello stesso giorno."""
    numero = uscita["numero"]
    violazioni: list[Violazione] = []
    presenti = {uno["canale"] for uno in uscita["post"]}
    for canale in canali:
        if canale not in presenti:
            messaggio = (
                f"Uscita {numero}: manca il post su {canale}. Ogni uscita ha un "
                f"post per ciascun canale della campagna."
            )
            violazioni.append(_violazione(USCITA_INCOMPLETA, canale, messaggio))
    giorni = {
        uno["canale"]: _data_ora(uno["data_ora"]).astimezone(ROMA).date()
        for uno in uscita["post"]
    }
    if len(set(giorni.values())) > 1:
        elenco = ", ".join(
            f"{canale} il {giorno.isoformat()}" for canale, giorno in giorni.items()
        )
        messaggio = (
            f"Uscita {numero}: tutti i post di un'uscita devono uscire nello "
            f"stesso giorno (data di Europe/Rome), invece sono {elenco}. "
            f"Gli orari possono essere diversi, il giorno no."
        )
        violazioni.append(_violazione(USCITA_GIORNI_DIVERSI, None, messaggio))
    return violazioni


def mesi_del_periodo(inizio: date, fine: date) -> list[str]:
    """I mesi del periodo come ``"AAAA-MM"``, in ordine."""
    mesi: list[str] = []
    anno, mese = inizio.year, inizio.month
    while (anno, mese) <= (fine.year, fine.month):
        mesi.append(f"{anno:04d}-{mese:02d}")
        anno, mese = (anno + 1, 1) if mese == 12 else (anno, mese + 1)
    return mesi


def _mese_dell_uscita(uscita: Mapping[str, Any]) -> str:
    """Il mese (Europe/Rome) del primo post dell'uscita, come ``"AAAA-MM"``."""
    giorno = _data_ora(uscita["post"][0]["data_ora"]).astimezone(ROMA).date()
    return f"{giorno.year:04d}-{giorno.month:02d}"


def con_immagine_ai(uscita: Mapping[str, Any]) -> bool:
    """Vero se ogni post dell'uscita ha l'immagine AI (R-28)."""
    return all(uno.get("riempitivo") == "immagine_ai" for uno in uscita["post"])


def _violazioni_degli_orari(
    uscite: list[dict[str, Any]], mesi_per_orari: Iterable[str]
) -> list[Violazione]:
    """R-51: un'uscita su orari e chiusure in ogni mese ammesso che ha
    un'uscita con immagine AI; nessuna altrove, e mai con foto vere."""
    ammessi = list(dict.fromkeys(mesi_per_orari))
    violazioni: list[Violazione] = []
    per_mese: dict[str, list[int]] = {}
    for uscita in uscite:
        if uscita.get("informativa") is not True:
            continue
        numero, mese = uscita["numero"], _mese_dell_uscita(uscita)
        if not con_immagine_ai(uscita):
            messaggio = (
                f"Uscita {numero}: l'uscita su orari e chiusure deve avere "
                f"l'immagine AI su ogni canale, senza foto."
            )
            violazioni.append(_violazione(ORARI_NON_AMMESSI, None, messaggio))
        if mese not in ammessi:
            messaggio = (
                f"Uscita {numero}: nel mese {mese} non ci va un'uscita su orari "
                f"e chiusure (`informativa` deve essere falso)."
            )
            violazioni.append(_violazione(ORARI_NON_AMMESSI, None, messaggio))
        per_mese.setdefault(mese, []).append(numero)
    for mese, numeri in per_mese.items():
        if len(numeri) > 1:
            elenco = ", ".join(str(n) for n in numeri)
            messaggio = (
                f"Nel mese {mese} le uscite su orari e chiusure sono {len(numeri)} "
                f"(uscite {elenco}): al massimo una al mese."
            )
            violazioni.append(_violazione(ORARI_NON_AMMESSI, None, messaggio))
    for mese in ammessi:
        if mese in per_mese:
            continue
        candidate = [
            uscita["numero"]
            for uscita in uscite
            if _mese_dell_uscita(uscita) == mese and con_immagine_ai(uscita)
        ]
        if candidate:
            elenco = ", ".join(str(n) for n in candidate)
            messaggio = (
                f"Nel mese {mese} serve un'uscita su orari e chiusure: segna "
                f"`informativa` vero su una delle uscite con immagine AI "
                f"(uscite {elenco})."
            )
            violazioni.append(_violazione(ORARI_MANCANTI, None, messaggio))
    return violazioni


def controlla_piano(
    contenuto: Any,
    *,
    limiti: Mapping[str, LimitiCanale],
    gruppi: Iterable[Any],
    inizio: date,
    fine: date,
    adesso: datetime,
    margine_minuti: int,
    archivio: Mapping[str, Iterable[Any]] | None = None,
    mesi_per_orari: Iterable[str] = (),
) -> list[Violazione]:
    """Regole che il piano non rispetta; elenco vuoto se il piano è valido.

    Un piano malformato esce subito, con i soli difetti di forma: le altre
    regole si leggono solo su un piano che ha la forma attesa. L'elenco si può
    salvare in ``piano.esito_controllo`` e ridare all'AI per la riscrittura.

    Args:
        contenuto: il piano come lo ha scritto l'AI.
        limiti: i limiti di ``limiti_per_canale()`` per i canali della campagna.
        gruppi: i gruppi della campagna con le loro foto, già analizzate.
        inizio, fine: il periodo della campagna, estremi compresi (Europe/Rome).
        adesso: l'ora di riferimento, con il fuso.
        margine_minuti: anticipo minimo di un post su ``adesso`` (R-08).
        archivio: congelato (R-27): le foto d'archivio date a
            ``limiti_per_canale()``, se ce ne sono; un'uscita può avere il
            gruppo di una di queste.
        mesi_per_orari: i mesi (``"AAAA-MM"``) in cui la campagna deve avere
            un'uscita su orari e chiusure, se ha un'uscita con immagine AI
            (R-51); vuoto se non ne deve avere nessuna.
    """
    gruppi = list(gruppi)
    gruppi_ammessi = {gruppo.id for gruppo in _caricate(gruppi)} | {
        voce.gruppo.id for voci in (archivio or {}).values() for voce in voci
    }
    difetti = _difetti(contenuto, gruppi_ammessi)
    if difetti:
        return [_violazione(PIANO_MALFORMATO, None, difetto) for difetto in difetti]

    # (numero dell'uscita, post), nell'ordine del piano
    post = [(u["numero"], p) for u in contenuto["uscite"] for p in u["post"]]
    canali = list(limiti) + sorted({p["canale"] for _, p in post} - set(limiti))
    del_canale = {c: [(n, p) for n, p in post if p["canale"] == c] for c in canali}
    violazioni: list[Violazione] = []

    for canale in canali:
        presenti = len(del_canale[canale])
        if canale not in limiti:
            messaggio = f"Il canale {canale} non è tra i canali della campagna."
            violazioni.append(_violazione(POST_PER_CANALE, canale, messaggio))
        elif presenti != limiti[canale]["post_chiesti"]:
            messaggio = (
                f"Su {canale} i post devono essere "
                f"{limiti[canale]['post_chiesti']}: sono {presenti}."
            )
            violazioni.append(_violazione(POST_PER_CANALE, canale, messaggio))

    # Un'uscita è un tema raccontato su tutti i canali della campagna, nello
    # stesso giorno di calendario (Europe/Rome); l'ora può cambiare da un post
    # all'altro. Il piano è fatto solo di uscite.
    for uscita in contenuto["uscite"]:
        violazioni += _violazioni_dell_uscita(uscita, list(limiti))

    # R-28: nessun tetto alle immagini AI. Quante siano non è una regola: un
    # post senza foto è `immagine_ai`, uno con foto la prende tra quelle
    # disponibili (regole sotto), e può non usarle tutte.
    con_riempitivi = {
        canale
        for canale, limite in limiti.items()
        if limite["riempitivi"]
        or any(p["riempitivo"] is not None for _, p in del_canale[canale])
    }

    for canale in limiti:
        if canale not in con_riempitivi:
            continue
        for numero, uno in del_canale[canale]:
            if uno["formato"] == "carosello":
                messaggio = (
                    f"Uscita {numero}: su {canale} ci sono riempitivi, "
                    f"quindi nessun carosello."
                )
                violazioni.append(
                    _violazione(CAROSELLO_CON_RIEMPITIVI, canale, messaggio)
                )

    for canale in limiti:
        usi = Counter(foto for _, p in del_canale[canale] for foto in p["foto"])
        for foto, volte in usi.items():
            if volte > 1:
                messaggio = f"Su {canale} la foto {foto} compare {volte} volte."
                violazioni.append(_violazione(FOTO_RIPETUTA, canale, messaggio))

    for canale, limite in limiti.items():
        disponibili = set(limite["foto_disponibili"])
        for foto in dict.fromkeys(f for _, p in del_canale[canale] for f in p["foto"]):
            if foto not in disponibili:
                messaggio = f"Su {canale} la foto {foto} non è tra le foto disponibili."
                violazioni.append(_violazione(FOTO_NON_DISPONIBILE, canale, messaggio))

    limite_passato = adesso + timedelta(minutes=margine_minuti)
    fuori_periodo, nel_passato = [], []
    for numero, uno in post:
        quando = _data_ora(uno["data_ora"])
        dove = f"Uscita {numero}, post {uno['canale']}"
        if not inizio <= quando.astimezone(ROMA).date() <= fine:
            messaggio = f"{dove}: la data è fuori dal periodo della campagna."
            fuori_periodo.append(
                _violazione(DATA_FUORI_PERIODO, uno["canale"], messaggio)
            )
        if quando < limite_passato:
            messaggio = (
                f"{dove}: data e ora devono essere almeno {margine_minuti} "
                f"minuti dopo adesso."
            )
            nel_passato.append(_violazione(DATA_NEL_PASSATO, uno["canale"], messaggio))
    violazioni += fuori_periodo + nel_passato

    for numero, uno in post:
        scheda = SCHEDE_CANALE.get(uno["canale"])
        if scheda is not None and len(uno["foto"]) > scheda["max_foto"]:
            messaggio = (
                f"Uscita {numero}, post {uno['canale']}: al massimo "
                f"{scheda['max_foto']} foto per post."
            )
            violazioni.append(_violazione(TROPPE_FOTO, uno["canale"], messaggio))

    violazioni += _violazioni_degli_orari(contenuto["uscite"], mesi_per_orari)
    return violazioni
