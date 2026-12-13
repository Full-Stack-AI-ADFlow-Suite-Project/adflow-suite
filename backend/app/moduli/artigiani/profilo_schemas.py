"""Dati del profilo: valori del dominio, nessun identificativo scrivibile."""
from calendar import monthrange
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, JsonValue, ValidationInfo, field_validator

from app.core.testi import verifica_testi

from . import domain


class DatiProfilo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nome: str
    referente: str
    citta: str
    tipo_prodotto: str
    clienti_ideali: str
    obiettivo: str
    canali: list[str]
    anni_attivita: int | None = None
    sito: str | None = None
    storia: str | None = None
    origine: str | None = None
    valori: list[str] | None = None
    gamma: str | None = None
    fascia_prezzo: str | None = None
    stagionalita: str | None = None
    zona: str | None = None
    tono: list[str] | None = None
    cortesia: str | None = None
    vincoli: str | None = None
    frequenza: str | None = None
    social_esistenti: dict[str, JsonValue] | None = None
    foto_policy: dict[str, JsonValue] | None = None
    eventi_ricorrenti: list[dict[str, JsonValue]] | None = None
    # R-51: al posto delle vecchie note libere `orari` e `chiusure`, che restano
    # nella tabella per i profili scritti prima ma non si leggono né si scrivono.
    orari_settimana: dict[str, JsonValue] | None = None
    festivita: list[dict[str, JsonValue]] | None = None


class ProfiloScrittura(DatiProfilo):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def testi_sicuri(cls, valore: Any) -> Any:
        verifica_testi(valore)
        return valore

    @field_validator("nome", "referente", "citta", "clienti_ideali")
    @classmethod
    def obbligatori(cls, valore: str) -> str:
        if not valore:
            raise ValueError("Campo obbligatorio.")
        return valore

    @field_validator("anni_attivita")
    @classmethod
    def anni_validi(cls, valore: int | None) -> int | None:
        if valore is not None and not 0 <= valore <= 2147483647:
            raise ValueError("Anni di attività non validi.")
        return valore

    @field_validator(
        "tipo_prodotto", "obiettivo", "fascia_prezzo", "cortesia", "frequenza"
    )
    @classmethod
    def scelta_valida(cls, valore: str | None, info: ValidationInfo) -> str | None:
        ammessi = {
            "tipo_prodotto": domain.TIPI_PRODOTTO,
            "obiettivo": domain.OBIETTIVI,
            "fascia_prezzo": domain.FASCE_PREZZO,
            "cortesia": domain.CORTESIE,
            "frequenza": domain.FREQUENZE,
        }
        if valore is not None and valore not in ammessi[info.field_name]:
            raise ValueError("Valore non ammesso.")
        return valore

    @field_validator("canali", "valori", "tono")
    @classmethod
    def scelte_valide(
        cls, valore: list[str] | None, info: ValidationInfo
    ) -> list[str] | None:
        ammessi = {
            "canali": domain.CANALI,
            "valori": domain.VALORI,
            "tono": domain.TONI,
        }
        if info.field_name == "canali" and not valore:
            raise ValueError("Selezionare almeno un canale.")
        if valore is not None and (
            len(valore) != len(set(valore))
            or any(v not in ammessi[info.field_name] for v in valore)
        ):
            raise ValueError("Selezione non valida.")
        return valore

    @field_validator("foto_policy")
    @classmethod
    def policy_valida(cls, valore: dict | None) -> dict | None:
        if valore is None:
            return None
        ammessi = {
            "quantita_mese": domain.FOTO_QUANTITA_MESE,
            "chi_scatta": domain.FOTO_CHI_SCATTA,
            "persone": domain.FOTO_PERSONE,
        }
        if any(k not in ammessi or v not in ammessi[k] for k, v in valore.items()):
            raise ValueError("Politica foto non valida.")
        return valore

    @field_validator("social_esistenti")
    @classmethod
    def social_validi(cls, valore: dict | None) -> dict | None:
        if valore is None:
            return None
        if set(valore) - {"canali", "profili", "cosa_funziona"}:
            raise ValueError("Social esistenti non validi.")
        canali = valore.get("canali", [])
        if not isinstance(canali, list) or any(
            c not in domain.CANALI_SOCIAL_ESISTENTI for c in canali
        ):
            raise ValueError("Social esistenti non validi.")
        if len(canali) != len(set(canali)) or ("nessuno" in canali and len(canali) > 1):
            raise ValueError("Social esistenti non validi.")
        if any(
            not isinstance(valore[k], str)
            for k in ("profili", "cosa_funziona")
            if k in valore
        ):
            raise ValueError("Social esistenti non validi.")
        return valore

    @field_validator("eventi_ricorrenti")
    @classmethod
    def eventi_validi(cls, valore: list[dict] | None) -> list[dict] | None:
        for evento in valore or []:
            if (
                set(evento) != {"nome", "quando", "tipo"}
                or evento["tipo"] not in domain.TIPI_EVENTO
            ):
                raise ValueError("Evento ricorrente non valido.")
            if any(
                not isinstance(evento[k], str) or not evento[k].strip()
                for k in ("nome", "quando")
            ):
                raise ValueError("Evento ricorrente non valido.")
        return valore

    @field_validator("orari_settimana")
    @classmethod
    def orari_validi(cls, valore: dict | None) -> dict | None:
        if valore is None:
            return None
        if set(valore) != set(domain.GIORNI_SETTIMANA):
            raise ValueError("Orari non validi: servono tutti i giorni.")
        aperto = False
        for giorno in domain.GIORNI_SETTIMANA:
            fasce = valore[giorno]
            if not isinstance(fasce, list) or len(fasce) > domain.MAX_FASCE_AL_GIORNO:
                raise ValueError("Orari non validi.")
            fine_precedente = None
            for fascia in fasce:
                if not isinstance(fascia, dict) or set(fascia) != {"apre", "chiude"}:
                    raise ValueError("Orari non validi.")
                apre, chiude = _minuti(fascia["apre"]), _minuti(fascia["chiude"])
                if apre is None or chiude is None or apre >= chiude:
                    raise ValueError("Orari non validi: l'apertura viene prima.")
                if fine_precedente is not None and apre <= fine_precedente:
                    raise ValueError("Orari non validi: le fasce si sovrappongono.")
                fine_precedente = chiude
                aperto = True
        if not aperto:
            raise ValueError("Orari non validi: almeno un giorno è aperto.")
        return valore

    @field_validator("festivita")
    @classmethod
    def festivita_valide(cls, valore: list[dict] | None) -> list[dict] | None:
        if valore is None:
            return None
        if len(valore) > domain.MAX_FESTIVITA:
            raise ValueError("Troppe festività.")
        for voce in valore:
            if not isinstance(voce, dict) or set(voce) != {"nome", "dal", "al"}:
                raise ValueError("Festività non valida.")
            nome = voce["nome"]
            if not isinstance(nome, str) or not nome.strip():
                raise ValueError("Festività non valida: manca il nome.")
            if _giorno_dell_anno(voce["dal"]) is None or (
                voce["al"] is not None and _giorno_dell_anno(voce["al"]) is None
            ):
                raise ValueError("Festività non valida: data sbagliata.")
            if voce["al"] is not None and (
                giorni_della_festivita(voce["dal"], voce["al"])
                > domain.MAX_GIORNI_FESTIVITA
            ):
                raise ValueError(
                    f"Festività non valida: dura più di "
                    f"{domain.MAX_GIORNI_FESTIVITA} giorni."
                )
        return valore


def _minuti(valore: Any) -> int | None:
    """``"HH:MM"`` in minuti dalla mezzanotte; ``None`` se non è un'ora."""
    if not isinstance(valore, str) or len(valore) != 5 or valore[2] != ":":
        return None
    ore, minuti = valore[:2], valore[3:]
    if not (ore.isdigit() and minuti.isdigit()):
        return None
    if not (0 <= int(ore) <= 23 and 0 <= int(minuti) <= 59):
        return None
    return int(ore) * 60 + int(minuti)


def _giorno_dell_anno(valore: Any) -> tuple[int, int] | None:
    """``"MM-GG"`` come (mese, giorno); ``None`` se non è un giorno dell'anno.

    Il 29 febbraio è ammesso: negli anni che non lo hanno vale il 28.
    """
    if not isinstance(valore, str) or len(valore) != 5 or valore[2] != "-":
        return None
    mese, giorno = valore[:2], valore[3:]
    if not (mese.isdigit() and giorno.isdigit()):
        return None
    mese, giorno = int(mese), int(giorno)
    if not 1 <= mese <= 12:
        return None
    if not 1 <= giorno <= monthrange(2024, mese)[1]:
        return None
    return mese, giorno


def giorni_della_festivita(dal: str, al: str) -> int:
    """Quanti giorni dura un periodo ``dal``–``al`` (``"MM-GG"`` validi).

    Si conta su un anno di 366 giorni; con ``al`` prima di ``dal`` il periodo
    finisce l'anno dopo. Il frontend conta allo stesso modo.
    """
    inizio = date(2024, *_giorno_dell_anno(dal)).timetuple().tm_yday
    fine = date(2024, *_giorno_dell_anno(al)).timetuple().tm_yday
    return (fine - inizio) % 366 + 1


class ProfiloPubblico(DatiProfilo):
    id: int
    aggiornato_il: datetime
