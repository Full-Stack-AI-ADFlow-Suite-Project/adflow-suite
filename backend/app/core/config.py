"""Configurazione letta da backend/.env (variabili di architettura §1)."""

from decimal import Decimal
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_HOST_LOCALI = {"localhost", "127.0.0.1", "::1"}


def _url_https_pulito(valore: str) -> bool:
    """HTTPS con un host e una porta valida, senza credenziali, query o fragment."""
    try:
        parti = urlsplit(valore.strip())
        parti.port
    except ValueError:
        return False
    return (
        parti.scheme.lower() == "https"
        and bool(parti.hostname)
        and parti.username is None
        and parti.password is None
        and not parti.query
        and not parti.fragment
    )


class Impostazioni(BaseSettings):
    """La configurazione dell'applicazione, letta da ``backend/.env``.

    Ogni campo si imposta con la variabile dello stesso nome in maiuscolo; le
    variabili che non corrispondono a un campo si ignorano. Il codice legge la
    configurazione solo da qui, mai da ``os.environ`` (architettura §7).
    """

    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    database_url: str
    database_url_test: str
    ambiente: Literal["sviluppo", "test", "produzione"] = "sviluppo"
    login_limite_tentativi: int = Field(default=5, ge=1, le=1000)
    login_finestra_secondi: int = Field(default=900, ge=1, le=86400)
    login_limite_segreto: str = "solo-sviluppo-cambiare-in-produzione"
    # Azioni che fanno spendere l'AI (rigenera testo e immagine, invio): per
    # utente, in una finestra (RL-018). Il default lascia lavorare un operatore.
    azioni_ai_limite: int = Field(default=20, ge=1, le=10000)
    azioni_ai_finestra_secondi: int = Field(default=60, ge=1, le=86400)
    email_test_environment: bool = False
    cookie_secure: bool | None = None

    @model_validator(mode="after")
    def sicurezza_produzione(self) -> "Impostazioni":
        """Con ``AMBIENTE=produzione`` rifiuta le impostazioni insicure.

        Segreto del limite login corto o di esempio, email di test, cookie
        non Secure, Instagram senza indirizzo pubblico delle foto, segreto degli
        inviti di esempio, posta in chiaro, mittente mancante, indirizzo
        dell'app non HTTPS. In ogni ambiente: credenziali SMTP in chiaro verso
        un server che non è questa macchina.
        """
        if (
            self.smtp_utente
            and self.smtp_tls == "nessuno"
            and self.smtp_host.strip().lower() not in _HOST_LOCALI
        ):
            raise ValueError(
                "SMTP_UTENTE senza cifratura manderebbe la password in chiaro: "
                "SMTP_TLS starttls o ssl."
            )
        if self.ambiente == "produzione":
            if (
                len(self.login_limite_segreto) < 32
                or self.login_limite_segreto == "solo-sviluppo-cambiare-in-produzione"
            ):
                raise ValueError(
                    "Configurare un segreto per il limite login in produzione."
                )
            if self.email_test_environment or self.cookie_secure is False:
                raise ValueError(
                    "Configurazione di sicurezza non valida in produzione."
                )
            # Invito dell'artigiano (ADR-128): il link firmato viaggia per email.
            if (
                len(self.inviti_segreto) < 32
                or self.inviti_segreto == "solo-sviluppo-cambiare-in-produzione"
            ):
                raise ValueError("Configurare INVITI_SEGRETO in produzione.")
            if self.smtp_tls == "nessuno":
                raise ValueError(
                    "In produzione la posta deve viaggiare cifrata: SMTP_TLS "
                    "starttls o ssl."
                )
            if "@" not in self.consorzio_email.strip():
                raise ValueError(
                    "In produzione CONSORZIO_EMAIL è il mittente degli inviti: "
                    "va configurato."
                )
            if not _url_https_pulito(self.url_pubblico_app):
                raise ValueError(
                    "In produzione URL_PUBBLICO_APP deve essere un URL HTTPS "
                    "valido, senza credenziali, query o fragment."
                )
            if self.social_provider == "meta" and self.meta_instagram_id.strip():
                if not self.foto_url_pubblico.strip():
                    raise ValueError(
                        "Instagram in produzione richiede FOTO_URL_PUBBLICO HTTPS."
                    )
            if self.foto_url_pubblico.strip():
                try:
                    foto_url = urlsplit(self.foto_url_pubblico.strip())
                    foto_url.port
                except ValueError:
                    raise ValueError("FOTO_URL_PUBBLICO non è un URL valido.") from None
                if (
                    foto_url.scheme.lower() != "https"
                    or not foto_url.hostname
                    or foto_url.username is not None
                    or foto_url.password is not None
                    or foto_url.query
                    or foto_url.fragment
                ):
                    raise ValueError(
                        "In produzione FOTO_URL_PUBBLICO deve essere un URL HTTPS "
                        "valido, senza credenziali, query o fragment."
                    )
        return self

    archivio_foto_dir: str = "./archivio_foto"
    # 10 MB di una foto (R-13) più il margine del multipart
    richiesta_max_byte: int = Field(default=12 * 1024 * 1024, ge=1)
    # Indirizzo pubblico da cui Instagram scarica le foto (tunnel o host pubblico)
    foto_url_pubblico: str = ""

    social_provider: Literal["finto", "meta"] = "finto"
    meta_pagina_id: str = ""
    meta_instagram_id: str = ""
    meta_token_pagina: str = ""
    meta_graph_versione: str = "v26.0"

    ai_provider: Literal["finto", "litellm"] = "finto"
    ai_modello_visione: str = ""
    ai_modello_testo: str = ""
    ai_modello_immagini: str = ""
    openai_api_key: str = ""
    openrouter_api_key: str = ""
    # Dollari per milione di token: servono solo se LiteLLM non conosce il
    # prezzo del modello (R-44).
    ai_prezzo_ingresso_milione: Decimal = Decimal(0)
    ai_prezzo_uscita_milione: Decimal = Decimal(0)
    # Dollari per milione di token del modello delle immagini (R-44): in
    # ingresso, in uscita come testo o ragionamento, in uscita come immagine.
    # Se almeno uno non è 0, un'immagine costa i suoi token per questi prezzi
    # (OpenRouter fa pagare così le immagini).
    ai_prezzo_immagine_ingresso_milione: Decimal = Decimal(0)
    ai_prezzo_immagine_uscita_testo_milione: Decimal = Decimal(0)
    ai_prezzo_immagine_uscita_milione: Decimal = Decimal(0)
    # Dollari per immagine creata: senza prezzi a token o senza token nella
    # risposta, se LiteLLM non conosce il prezzo del modello (R-44).
    ai_prezzo_immagine: Decimal = Decimal(0)

    anticipo_minimo_giorni: int = 3
    margine_slot_minuti: int = 15

    sessione_artigiano_giorni: int = Field(default=7, ge=1)
    sessione_operatore_ore: int = Field(default=12, ge=1)
    consorzio_nome: str = ""
    consorzio_telefono: str = ""
    consorzio_email: str = ""

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    # Server di posta vero (produzione): credenziali e cifratura. Vuoti e
    # "nessuno" vanno bene solo per il catcher locale Mailpit.
    smtp_utente: str = ""
    smtp_password: str = ""
    smtp_tls: Literal["nessuno", "starttls", "ssl"] = "nessuno"

    # Invito dell'artigiano (ADR-128): link firmato, valido qualche ora e una
    # volta sola. L'indirizzo è quello da cui le persone aprono l'applicazione.
    inviti_segreto: str = "solo-sviluppo-cambiare-in-produzione"
    invito_validita_ore: int = Field(default=72, ge=1, le=720)
    url_pubblico_app: str = "http://localhost:5173"
    # Solo per la valutazione locale: log JSONL con dati di richiesta redatti.
    registro_richieste_file: str = ""


@lru_cache
def leggi_impostazioni() -> Impostazioni:
    """Le impostazioni correnti, lette da ``backend/.env`` e dalle variabili d'ambiente."""
    return Impostazioni()
