"""Stato pubblico dei canali, senza permessi o identificativi social."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.testi import verifica_testi

from .profilo_schemas import ProfiloPubblico


class CanaleCollegato(BaseModel):
    canale: str
    collegato: bool
    # Il backend ha le chiavi Meta di questo canale (da .env): i post escono
    # davvero sulla pagina di prova. Senza, la pubblicazione è simulata.
    pubblicazione_reale: bool


class NuovoArtigiano(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=1, max_length=320)
    nome: str = Field(min_length=1)

    @field_validator("email", "nome")
    @classmethod
    def testo_rappresentabile(cls, valore: str) -> str:
        valore = valore.strip()
        if not valore:
            raise ValueError("Compilare email e nome con dati validi.")
        verifica_testi(valore)
        return valore


class ArtigianoCreato(BaseModel):
    """L'artigiano creato, con l'invito in partenza: nessuna password (ADR-128)."""

    id: int
    email: str
    nome: str
    # Quante ore vale il link (INVITO_VALIDITA_ORE), per dirlo all'operatore.
    invito_valido_ore: int


class InvitoMandato(BaseModel):
    """``POST /artigiani/{id}/invito``: il nuovo link è in partenza."""

    invito_valido_ore: int


class SchedaArtigiano(BaseModel):
    """``GET /artigiani/{id}``: account e profilo in sola lettura (R-38)."""

    id: int
    nome: str
    email: str
    attivo: bool
    # Non ha ancora scelto la password dal link dell'invito (ADR-128).
    in_attesa_di_attivazione: bool
    # Lo schema di GET /profilo; None se l'artigiano non l'ha ancora compilato.
    profilo: ProfiloPubblico | None
    canali_collegati: list[str]
