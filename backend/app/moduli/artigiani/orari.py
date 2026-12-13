"""Orari di apertura, chiusura settimanale e festività del profilo (R-51).

Funzioni pure sui dati del profilo (anche sulla fotografia salvata all'invio):
dicono se la bottega ha indicato i suoi orari e scrivono il riquadro che il
codice, non l'AI, mette in fondo al post su orari e chiusure. Gli altri moduli
le usano da ``service``.
"""

from calendar import isleap, monthrange
from collections.abc import Mapping
from datetime import date
from typing import Any

from .domain import GIORNI_SETTIMANA, NOMI_GIORNI

_MESI = (
    "gennaio",
    "febbraio",
    "marzo",
    "aprile",
    "maggio",
    "giugno",
    "luglio",
    "agosto",
    "settembre",
    "ottobre",
    "novembre",
    "dicembre",
)


_ORARI = "I nostri orari:"
_CHIUSURE = "Chiusure in arrivo:"


def ha_orari(dati: Mapping[str, Any] | None) -> bool:
    """Vero se il profilo ha la tabella degli orari, con almeno un giorno aperto."""
    orari = (dati or {}).get("orari_settimana")
    if not isinstance(orari, Mapping):
        return False
    return any(
        isinstance(orari.get(giorno), list) and orari[giorno]
        for giorno in GIORNI_SETTIMANA
    )


def _ora(valore: str) -> str:
    """``"09:00"`` come ``"9:00"``."""
    ore, minuti = valore.split(":")
    return f"{int(ore)}:{minuti}"


def _fasce(fasce: list[Mapping[str, str]]) -> str:
    if not fasce:
        return "chiuso"
    return " e ".join(f"{_ora(f['apre'])}–{_ora(f['chiude'])}" for f in fasce)


def _giorni(primo: str, ultimo: str, quanti: int) -> str:
    if quanti == 1:
        return NOMI_GIORNI[primo]
    if quanti == 2:
        return f"{NOMI_GIORNI[primo]} e {NOMI_GIORNI[ultimo]}"
    return f"da {NOMI_GIORNI[primo]} a {NOMI_GIORNI[ultimo]}"


def righe_degli_orari(orari: Mapping[str, Any]) -> list[str]:
    """Una riga per ogni gruppo di giorni di fila con gli stessi orari."""
    righe: list[str] = []
    gruppo: list[str] = []
    for giorno in GIORNI_SETTIMANA + (None,):
        if gruppo and (giorno is None or orari.get(giorno) != orari.get(gruppo[0])):
            quando = _giorni(gruppo[0], gruppo[-1], len(gruppo))
            righe.append(f"{quando}: {_fasce(orari.get(gruppo[0]) or [])}")
            gruppo = []
        if giorno is not None:
            gruppo.append(giorno)
    return righe


def _nell_anno(mese_giorno: str, anno: int) -> date:
    mese, giorno = int(mese_giorno[:2]), int(mese_giorno[3:])
    if mese == 2 and giorno == 29 and not isleap(anno):
        giorno = 28
    return date(anno, mese, min(giorno, monthrange(anno, mese)[1]))


def _quando(dal: date, al: date) -> str:
    def giorno(d: date) -> str:
        return "1°" if d.day == 1 else str(d.day)

    if dal == al:
        return f"{giorno(dal)} {_MESI[dal.month - 1]}"
    if dal.month == al.month:
        return f"dal {giorno(dal)} al {giorno(al)} {_MESI[al.month - 1]}"
    return (
        f"dal {giorno(dal)} {_MESI[dal.month - 1]} "
        f"al {giorno(al)} {_MESI[al.month - 1]}"
    )


def festivita_nel_periodo(
    festivita: Any, dal: date, al: date
) -> list[tuple[date, date, str]]:
    """Le festività e ferie che toccano il periodo, ordinate per data.

    Ogni voce vale ogni anno: si cerca nell'anno di ``dal`` e in quello dopo,
    e un periodo con la fine prima dell'inizio (24/12–06/01) finisce l'anno dopo.
    """
    trovate: list[tuple[date, date, str]] = []
    if not isinstance(festivita, list):
        return trovate
    for voce in festivita:
        if not isinstance(voce, Mapping):
            continue
        nome = " ".join(str(voce.get("nome") or "").split())
        if not nome or not isinstance(voce.get("dal"), str):
            continue
        for anno in (dal.year - 1, dal.year, dal.year + 1):
            inizio = _nell_anno(voce["dal"], anno)
            fine = inizio
            if isinstance(voce.get("al"), str):
                fine = _nell_anno(voce["al"], anno)
                if fine < inizio:
                    fine = _nell_anno(voce["al"], anno + 1)
            if inizio <= al and fine >= dal:
                trovate.append((inizio, fine, nome))
    return sorted(set(trovate))


def _fine_del_mese_dopo(giorno: date) -> date:
    anno, mese = (
        (giorno.year + 1, 1)
        if giorno.month == 12
        else (
            giorno.year,
            giorno.month + 1,
        )
    )
    return date(anno, mese, monthrange(anno, mese)[1])


def testo_degli_orari(dati: Mapping[str, Any] | None, giorno: date) -> str | None:
    """Il riquadro di orari e chiusure per un post che esce ``giorno``.

    Le festività sono quelle che cadono dal giorno del post alla fine del mese
    dopo. ``None`` se il profilo non ha gli orari (R-51).
    """
    if not ha_orari(dati):
        return None
    righe = [_ORARI] + righe_degli_orari(dati["orari_settimana"])
    chiusure = festivita_nel_periodo(
        dati.get("festivita"), giorno, _fine_del_mese_dopo(giorno)
    )
    if chiusure:
        righe += ["", _CHIUSURE]
        righe += [f"{nome}: {_quando(dal, al)}" for dal, al, nome in chiusure]
    return "\n".join(righe)


def senza_orari(testo: str) -> str:
    """Il testo senza il riquadro di orari e chiusure (R-51).

    Toglie l'ultimo paragrafo che comincia con «I nostri orari:» e, se lo
    segue, quello che comincia con «Chiusure in arrivo:»; il resto non cambia.
    Il riquadro si riconosce dalle intestazioni e non dal testo intero, che
    dipende dal giorno del post. Senza riquadro il testo resta com'è.
    """
    paragrafi = testo.split("\n\n")
    inizio = next(
        (
            i
            for i in range(len(paragrafi) - 1, -1, -1)
            if paragrafi[i].strip().startswith(_ORARI)
        ),
        None,
    )
    if inizio is None:
        return testo
    fine = inizio + 1
    if fine < len(paragrafi) and paragrafi[fine].strip().startswith(_CHIUSURE):
        fine += 1
    resto = paragrafi[:inizio] + paragrafi[fine:]
    return "\n\n".join(resto).rstrip()
