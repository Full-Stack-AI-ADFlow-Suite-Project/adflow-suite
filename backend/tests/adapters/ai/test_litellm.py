"""Adattatore LiteLLM, senza rete (R-35 e R-44).

``litellm.completion`` è sostituito da una funzione che risponde con un JSON,
oppure solleva l'eccezione da provare: un test per ogni riga della tabella degli
errori, uno per ``ultimo_uso``.
"""

import base64
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace

import httpx
import litellm
import pytest
from litellm.types.utils import (
    ImageObject,
    ImageResponse,
    ImageUsage,
    ImageUsageInputTokensDetails,
)
from PIL import Image

import app.adapters.ai.litellm as modulo
from app.adapters.ai import (
    CampagnaAI,
    ErroreAI,
    FotoAI,
    GruppoAI,
    PostAI,
    ottieni_ai,
    prompt_immagine,
)
from app.adapters.ai.litellm import AILiteLLM
from app.adapters.ai.schemi import TipoFoto
from app.adapters.archivio import ArchivioFinto, usa_archivio
from app.core.config import leggi_impostazioni
from app.core.orologio import ROMA
from app.moduli.campagne.domain import TIPI_CONTENUTO
from app.moduli.contenuti import domain
from app.moduli.contenuti.piano import controlla_piano, limiti_per_canale

INIZIO = date(2030, 1, 7)
FINE = date(2030, 1, 20)
ADESSO = datetime(2030, 1, 1, 9, tzinfo=timezone.utc)
CAMPAGNA = CampagnaAI(titolo="Campagna di prova", inizio=INIZIO, fine=FINE)
SNAPSHOT = {
    "nome": "Bottega di prova",
    "referente": "Una Persona",
    "citta": "Deruta",
    "vincoli": "Non parlare di sconti.",
}
ARGOMENTI = dict(model="m", llm_provider="openai")


# --- Strumenti -----------------------------------------------------------------


class Finta:
    """Sostituisce ``litellm.completion``: registra le chiamate e risponde."""

    def __init__(self) -> None:
        self.chiamate: list[dict] = []
        self.risposte: list = []

    def metti(self, *risposte) -> None:
        self.risposte.extend(risposte)

    def __call__(self, **argomenti):
        self.chiamate.append(argomenti)
        risposta = self.risposte.pop(0)
        if isinstance(risposta, Exception):
            raise risposta
        return risposta


def risposta(contenuto, *, fine="stop", rifiuto=None, token=(120, 30)):
    testo = contenuto if isinstance(contenuto, str) else json.dumps(contenuto)
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                finish_reason=fine,
                message=SimpleNamespace(content=testo, refusal=rifiuto),
            )
        ],
        usage=SimpleNamespace(prompt_tokens=token[0], completion_tokens=token[1]),
    )


@pytest.fixture
def completion(monkeypatch) -> Finta:
    finta = Finta()
    monkeypatch.setattr(litellm, "completion", finta)
    monkeypatch.setattr(litellm, "completion_cost", lambda **_: 0.0125)
    return finta


@pytest.fixture
def archivio():
    with usa_archivio(ArchivioFinto()) as finto:
        yield finto


@pytest.fixture
def ai(monkeypatch) -> AILiteLLM:
    impostazioni = leggi_impostazioni().model_copy(
        update={
            "ai_provider": "litellm",
            "ai_modello_visione": "visione-di-prova",
            "ai_modello_testo": "testo-di-prova",
            "ai_modello_immagini": "immagini-di-prova",
            "ai_prezzo_immagine": Decimal("0.04"),
            "openai_api_key": "chiave-di-prova",
            "ai_prezzo_ingresso_milione": Decimal("2"),
            "ai_prezzo_uscita_milione": Decimal("10"),
            # Senza prezzi a token delle immagini, qualunque sia il .env locale:
            # chi li vuole usa ``ai_a_token``.
            "ai_prezzo_immagine_ingresso_milione": Decimal("0"),
            "ai_prezzo_immagine_uscita_testo_milione": Decimal("0"),
            "ai_prezzo_immagine_uscita_milione": Decimal("0"),
        }
    )
    monkeypatch.setattr(modulo, "leggi_impostazioni", lambda: impostazioni)
    return AILiteLLM()


def _immagine(lato_lungo: int = 2000, formato: str = "PNG") -> bytes:
    uscita = BytesIO()
    Image.new("RGB", (lato_lungo, lato_lungo // 2), (180, 90, 40)).save(uscita, formato)
    return uscita.getvalue()


def _gruppo(archivio: ArchivioFinto, n_foto: int = 2, *, da: int = 1) -> GruppoAI:
    foto = [
        FotoAI(
            id=numero,
            file=archivio.salva(_immagine(), "png"),
            mime="image/png",
        )
        for numero in range(da, da + n_foto)
    ]
    return GruppoAI(id=1, descrizione="Vasi in terracotta", foto=foto)


def _voce(foto_id: int, **campi) -> dict:
    dati = dict(
        foto_id=foto_id,
        soggetto="Un vaso di terracotta",
        descrizione="Un vaso di terracotta rossa su un tavolo di legno chiaro.",
        tipo="pezzo_finito",
        idonea=True,
        motivo=None,
        punteggio=4,
        simile_a=None,
        soggetto_box={"x": 0.2, "y": 0.1, "larghezza": 0.6, "altezza": 0.7},
        persone_riconoscibili=False,
        marchi_visibili=False,
    )
    dati.update(campi)
    return dati


def _analisi_di(*voci: dict) -> dict:
    return {"foto": list(voci)}


def _errore(classe, messaggio="errore", **altro):
    return classe(message=messaggio, **{**ARGOMENTI, **altro})


# --- Errori (R-35): una riga della tabella per test --------------------------


@pytest.mark.parametrize(
    ("eccezione", "tipo"),
    [
        (_errore(litellm.Timeout), "temporaneo"),
        (_errore(litellm.ServiceUnavailableError), "temporaneo"),
        (_errore(litellm.InternalServerError), "temporaneo"),
        (_errore(litellm.BadGatewayError), "temporaneo"),
        (_errore(litellm.RateLimitError, "Rate limit reached"), "temporaneo"),
        (
            litellm.APIConnectionError(
                message="rete", llm_provider="openai", model="m", request=None
            ),
            "temporaneo",
        ),
        (
            litellm.APIError(
                status_code=502, message="x", llm_provider="openai", model="m"
            ),
            "temporaneo",
        ),
        (
            _errore(litellm.AuthenticationError, "Incorrect API key sk-1234"),
            "configurazione",
        ),
        (
            _errore(
                litellm.PermissionDeniedError,
                response=httpx.Response(
                    403, request=httpx.Request("POST", "http://prova")
                ),
            ),
            "configurazione",
        ),
        (_errore(litellm.NotFoundError, "model not found"), "configurazione"),
        (
            _errore(
                litellm.RateLimitError,
                "You exceeded your current quota: insufficient_quota",
            ),
            "configurazione",
        ),
        (
            _errore(litellm.BadRequestError, "LLM Provider NOT provided"),
            "configurazione",
        ),
        (_errore(litellm.ContextWindowExceededError), "richiesta"),
        (_errore(litellm.BadRequestError, "richiesta sbagliata"), "richiesta"),
        (
            litellm.APIError(
                status_code=413, message="x", llm_provider="openai", model="m"
            ),
            "richiesta",
        ),
        (_errore(litellm.ContentPolicyViolationError), "rifiuto"),
    ],
)
def test_ogni_errore_del_provider_diventa_uno_dei_cinque_tipi(
    completion, ai, eccezione, tipo
):
    completion.metti(eccezione)
    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert sollevato.value.tipo == tipo
    assert (ai.ultimo_uso.esito, ai.ultimo_uso.costo_usd) == (tipo, 0)


def test_il_messaggio_per_l_operatore_non_riporta_il_testo_del_provider(completion, ai):
    completion.metti(
        _errore(litellm.AuthenticationError, "Incorrect API key: sk-SEGRETO")
    )
    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert "sk-SEGRETO" not in sollevato.value.messaggio


@pytest.mark.parametrize(
    "ricevuta",
    [
        risposta(""),
        risposta("non è json"),
        risposta({"testo": "manca l'altro campo"}),
        risposta({"testo": 5, "hashtag": []}),
        risposta('{"testo": "Troncato', fine="length"),
        SimpleNamespace(choices=[], usage=None),
    ],
)
def test_una_risposta_vuota_troncata_o_fuori_schema_e_di_tipo_risposta(
    completion, ai, ricevuta
):
    completion.metti(ricevuta)
    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert sollevato.value.tipo == "risposta"


def test_il_filtro_dei_contenuti_nella_risposta_e_un_rifiuto(completion, ai):
    completion.metti(risposta("", fine="content_filter"))
    completion.metti(risposta("", rifiuto="Non posso aiutarti."))
    for _ in range(2):
        with pytest.raises(ErroreAI) as sollevato:
            ai.genera_post(
                SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"]
            )
        assert sollevato.value.tipo == "rifiuto"


def test_un_errore_che_non_e_del_provider_non_si_nasconde(completion, ai):
    completion.metti(KeyError("bug"))
    with pytest.raises(KeyError):
        ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])


# --- Uso e costo (R-44) --------------------------------------------------------


def _post(**campi) -> PostAI:
    dati = dict(
        canale="instagram",
        tema="Vasi in terracotta",
        formato="singola",
        data_ora=datetime(2030, 1, 8, 10, tzinfo=ROMA),
        foto=[
            FotoAI(
                id=1,
                file="1.jpg",
                mime="image/jpeg",
                analisi={"soggetto": "Un vaso", "punteggio": 4},
            )
        ],
    )
    dati.update(campi)
    return PostAI(**dati)


def test_ultimo_uso_ha_modello_token_e_costo_di_litellm(completion, ai):
    completion.metti(risposta({"testo": "Un vaso.", "hashtag": ["#vasi"]}))
    scritto = ai.genera_post(
        SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"]
    )
    uso = ai.ultimo_uso
    assert (uso.tipo, uso.provider, uso.modello) == (
        "testo",
        "litellm",
        "testo-di-prova",
    )
    assert (uso.token_ingresso, uso.token_uscita) == (120, 30)
    assert uso.costo_usd == Decimal("0.0125")
    assert scritto.hashtag == ["vasi"]
    assert (scritto.provider, scritto.modello, scritto.versione_prompt) == (
        "litellm",
        "testo-di-prova",
        "post_v6",
    )


def test_senza_il_prezzo_di_litellm_vale_quello_della_configurazione(
    completion, ai, monkeypatch
):
    def sconosciuto(**_):
        raise litellm.NotFoundError(message="senza prezzo", **ARGOMENTI)

    monkeypatch.setattr(litellm, "completion_cost", sconosciuto)
    completion.metti(
        risposta({"testo": "Un vaso.", "hashtag": []}, token=(1_000_000, 500_000))
    )
    ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    # 1 milione in ingresso a 2 dollari + mezzo milione in uscita a 10
    assert ai.ultimo_uso.costo_usd == Decimal("7")


def test_un_costo_zero_di_litellm_con_dei_token_vale_la_configurazione(
    completion, ai, monkeypatch
):
    # Così LiteLLM risponde per un modello che non ha nel listino, come
    # openrouter/anthropic/claude-sonnet-5.5: 0 e nessun errore.
    monkeypatch.setattr(litellm, "completion_cost", lambda **_: 0.0)
    completion.metti(
        risposta({"testo": "Un vaso.", "hashtag": []}, token=(1_000_000, 500_000))
    )
    ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert ai.ultimo_uso.costo_usd == Decimal("7")


def test_senza_token_un_costo_zero_di_litellm_resta_zero(completion, ai, monkeypatch):
    monkeypatch.setattr(litellm, "completion_cost", lambda **_: 0.0)
    completion.metti(risposta({"testo": "Un vaso.", "hashtag": []}, token=(0, 0)))
    ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert ai.ultimo_uso.costo_usd == Decimal("0")


def test_un_errore_cancella_l_uso_della_chiamata_di_prima(completion, ai):
    completion.metti(
        risposta({"testo": "Un vaso.", "hashtag": []}),
        _errore(litellm.Timeout),
    )
    ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert ai.ultimo_uso is not None
    with pytest.raises(ErroreAI):
        ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    assert ai.ultimo_uso.esito == "temporaneo"


# --- Chiamata ------------------------------------------------------------------


def test_la_chiamata_usa_schema_chiave_e_nessun_tentativo_di_litellm(completion, ai):
    completion.metti(risposta({"testo": "Un vaso.", "hashtag": []}))
    ai.genera_post(SNAPSHOT, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])
    chiamata = completion.chiamate[0]
    assert chiamata["model"] == "testo-di-prova"
    assert chiamata["response_format"].__name__ == "RispostaPost"
    assert chiamata["api_key"] == "chiave-di-prova"
    assert chiamata["num_retries"] == 0
    sistema, utente = chiamata["messages"]
    assert sistema["role"] == "system"
    assert "copywriter" in sistema["content"]
    dati = json.loads(utente["content"])
    assert dati["profilo"] == {
        "nome": "Bottega di prova",
        "citta": "Deruta",
        "vincoli": "Non parlare di sconti.",
    }  # senza il referente
    assert dati["post"]["foto"] == [{"soggetto": "Un vaso", "punteggio": 4}]
    assert "immagine_ai" not in dati["post"]


def test_il_post_con_immagine_ai_manda_cio_che_l_immagine_mostra(completion, ai):
    completion.metti(risposta({"testo": "Il banco.", "hashtag": []}))
    post = _post(foto=[], riempitivo="immagine_ai", immagine_ai="Il banco di lavoro")
    ai.genera_post(SNAPSHOT, CAMPAGNA, post, domain.SCHEDE_CANALE["instagram"])
    dati = json.loads(completion.chiamate[0]["messages"][1]["content"])
    assert dati["post"]["immagine_ai"] == "Il banco di lavoro"
    assert dati["post"]["immagine_creata_con_ai"] is True


ORARI_E_CHIUSURE = ("orari", "chiusure", "orari_settimana", "festivita")


def test_al_profilo_per_l_ai_non_vanno_orari_e_chiusure(completion, ai):
    """R-51: orari e festività li scrive il codice; le vecchie note non si usano.

    Piano e post ricevono il profilo da ``_del_profilo``: qui la richiesta vera
    di un post, e la lista dei campi che vale anche per il piano.
    """
    completion.metti(risposta({"testo": "Un vaso.", "hashtag": []}))
    snapshot = {
        **SNAPSHOT,
        "orari": {"nota": "9-13 e 16-19"},
        "chiusure": "il lunedì",
        "orari_settimana": {"lun": [], "mar": [{"apre": "09:00", "chiude": "13:00"}]},
        "festivita": [{"nome": "Natale", "dal": "12-25", "al": "12-26"}],
    }
    ai.genera_post(snapshot, CAMPAGNA, _post(), domain.SCHEDE_CANALE["instagram"])

    profilo = json.loads(completion.chiamate[0]["messages"][1]["content"])["profilo"]
    assert set(profilo) <= set(modulo.CAMPI_DEL_PROFILO)
    assert not set(ORARI_E_CHIUSURE) & set(profilo)
    assert not set(ORARI_E_CHIUSURE) & set(modulo.CAMPI_DEL_PROFILO)


def test_le_rigenerazioni_mandano_versioni_scartate_proposta_e_nota(completion, ai):
    completion.metti(risposta({"testo": "Nuovo.", "hashtag": []}))
    ai.genera_post(
        SNAPSHOT,
        CAMPAGNA,
        _post(),
        domain.SCHEDE_CANALE["instagram"],
        testo_precedente="Troppo lungo",
        violazioni=[{"messaggio": "Supera i 600 caratteri."}],
        versioni_rifiutate=["Prima versione"],
        testo_proposto="Parti da qui",
        nota="Più caldo",
    )
    dati = json.loads(completion.chiamate[0]["messages"][1]["content"])
    assert dati["testo_precedente"] == "Troppo lungo"
    assert dati["violazioni"] == ["Supera i 600 caratteri."]
    assert dati["versioni_rifiutate"] == ["Prima versione"]
    assert dati["testo_proposto"] == "Parti da qui"
    assert dati["nota"] == "Più caldo"


# --- Analisi -------------------------------------------------------------------


def test_analisi_una_chiamata_per_gruppo_con_foto_ridotte_a_1024(
    completion, ai, archivio
):
    gruppo = _gruppo(archivio, 2)
    completion.metti(risposta(_analisi_di(_voce(1), _voce(2, punteggio=5))))
    analisi = ai.analizza_gruppo(gruppo)

    assert len(completion.chiamate) == 1
    chiamata = completion.chiamate[0]
    assert chiamata["model"] == "visione-di-prova"
    parti = chiamata["messages"][1]["content"]
    immagini = [p["image_url"] for p in parti if p["type"] == "image_url"]
    assert len(immagini) == 2
    for immagine in immagini:
        assert immagine["detail"] == "high"
        assert immagine["url"].startswith("data:image/jpeg;base64,")
    testi = [p["text"] for p in parti if p["type"] == "text"]
    assert "Foto 1:" in testi and "Foto 2:" in testi

    assert set(analisi) == {1, 2}
    assert analisi[1] == {
        "idonea": True,
        "simile_a": None,
        "tipo": "pezzo_finito",
        "punteggio": 4,
        "motivo": None,
        "soggetto": "Un vaso di terracotta",
        "descrizione": "Un vaso di terracotta rossa su un tavolo di legno chiaro.",
        "soggetto_box": {"x": 0.2, "y": 0.1, "larghezza": 0.6, "altezza": 0.7},
        "persone_riconoscibili": False,
        "marchi_visibili": False,
    }
    assert analisi[2]["punteggio"] == 5
    assert ai.ultimo_uso.tipo == "analisi"
    assert ai.ultimo_uso.modello == "visione-di-prova"


def test_la_foto_mandata_all_analisi_e_jpeg_di_al_massimo_1024_px(archivio):
    import base64

    foto = FotoAI(id=1, file=archivio.salva(_immagine(3000), "png"), mime="image/png")
    parte = modulo._foto_per_ai(foto)
    dati = base64.b64decode(parte["image_url"]["url"].split(",", 1)[1])
    with Image.open(BytesIO(dati)) as inviata:
        assert inviata.format == "JPEG"
        assert max(inviata.size) == 1024


def test_il_soggetto_ha_al_massimo_15_parole(completion, ai, archivio):
    gruppo = _gruppo(archivio, 1)
    lungo = " ".join(f"parola{n}" for n in range(30))
    completion.metti(risposta(_analisi_di(_voce(1, soggetto=lungo))))
    assert len(ai.analizza_gruppo(gruppo)[1]["soggetto"].split()) == 15


def test_la_descrizione_ha_al_massimo_60_parole(completion, ai, archivio):
    gruppo = _gruppo(archivio, 1)
    lunga = " ".join(f"parola{n}" for n in range(100))
    completion.metti(risposta(_analisi_di(_voce(1, descrizione=lunga))))
    assert len(ai.analizza_gruppo(gruppo)[1]["descrizione"].split()) == 60


def test_due_foto_che_si_dicono_doppioni_a_vicenda_ne_lasciano_una_libera(
    completion, ai, archivio
):
    gruppo = _gruppo(archivio, 3)
    completion.metti(
        risposta(
            _analisi_di(
                _voce(1, simile_a=2, punteggio=3),
                _voce(2, simile_a=1, punteggio=5),
                _voce(3, simile_a=3),
            )
        )
    )
    analisi = ai.analizza_gruppo(gruppo)
    assert analisi[1]["simile_a"] == 2  # la peggiore punta alla migliore
    assert analisi[2]["simile_a"] is None
    assert analisi[3]["simile_a"] is None  # una foto non è doppione di se stessa


def test_un_doppione_di_una_foto_che_non_c_e_non_conta(completion, ai, archivio):
    gruppo = _gruppo(archivio, 1)
    completion.metti(risposta(_analisi_di(_voce(1, simile_a=99))))
    assert ai.analizza_gruppo(gruppo)[1]["simile_a"] is None


def test_una_foto_non_idonea_ha_sempre_un_motivo(completion, ai, archivio):
    gruppo = _gruppo(archivio, 1)
    completion.metti(risposta(_analisi_di(_voce(1, idonea=False, motivo=None))))
    assert ai.analizza_gruppo(gruppo)[1]["motivo"]


@pytest.mark.parametrize(
    "voci",
    [
        [_voce(1)],  # manca la foto 2
        [_voce(1), _voce(3)],  # una foto che non c'è
        [_voce(1), _voce(1)],  # la stessa due volte
        [_voce(1), _voce(2, punteggio=9)],  # punteggio fuori misura
        [_voce(1), _voce(2, tipo="strano")],  # tipo che non esiste
    ],
)
def test_un_analisi_incompleta_o_fuori_schema_e_di_tipo_risposta(
    completion, ai, archivio, voci
):
    gruppo = _gruppo(archivio, 2)
    completion.metti(risposta(_analisi_di(*voci)))
    with pytest.raises(ErroreAI) as sollevato:
        ai.analizza_gruppo(gruppo)
    assert sollevato.value.tipo == "risposta"


def test_una_foto_mancante_dall_archivio_e_una_richiesta_su_quella_foto(
    completion, ai, archivio
):
    gruppo = _gruppo(archivio, 2)
    archivio.elimina(gruppo.foto[1].file)
    with pytest.raises(ErroreAI) as sollevato:
        ai.analizza_gruppo(gruppo)
    assert (sollevato.value.tipo, sollevato.value.foto_id) == ("richiesta", 2)
    assert completion.chiamate == []


def test_una_foto_illeggibile_e_una_richiesta_su_quella_foto(completion, ai, archivio):
    corrotta = archivio.salva(b"\xff\xd8\xff non e' un jpeg", "jpg")
    gruppo = GruppoAI(
        id=1, descrizione=None, foto=[FotoAI(id=7, file=corrotta, mime="image/jpeg")]
    )
    with pytest.raises(ErroreAI) as sollevato:
        ai.analizza_gruppo(gruppo)
    assert (sollevato.value.tipo, sollevato.value.foto_id) == ("richiesta", 7)


def test_l_errore_di_richiesta_su_un_gruppo_di_una_foto_riguarda_quella_foto(
    completion, ai, archivio
):
    gruppo = _gruppo(archivio, 1, da=5)
    completion.metti(_errore(litellm.ImageFetchError))
    with pytest.raises(ErroreAI) as sollevato:
        ai.analizza_gruppo(gruppo)
    assert (sollevato.value.tipo, sollevato.value.foto_id) == ("richiesta", 5)


def test_un_gruppo_senza_foto_non_chiama_l_ai(completion, ai):
    assert ai.analizza_gruppo(GruppoAI(id=1, descrizione=None)) == {}
    assert completion.chiamate == []
    assert ai.ultimo_uso is None


# --- Piano ---------------------------------------------------------------------


def test_il_piano_arriva_nella_forma_che_il_controllo_si_aspetta(completion, ai):
    foto = [
        FotoAI(id=n, file=f"{n}.jpg", mime="image/jpeg", analisi={"idonea": True})
        for n in (1, 2, 3)
    ]
    gruppo = GruppoAI(id=1, descrizione="Vasi", foto=foto)
    visti = [
        SimpleNamespace(
            id=1,
            origine="caricate",
            foto=[SimpleNamespace(id=f.id, analisi_ai=f.analisi) for f in foto],
        )
    ]
    limiti = limiti_per_canale(
        ["facebook"], 3, INIZIO, INIZIO + timedelta(days=6), visti
    )
    assert limiti["facebook"]["post_chiesti"] == 3
    piano = {
        "strategia": "Raccontare la bottega.",
        "contesto_visivo": None,
        "uscite": [
            {
                "numero": numero,
                "tema": f"Tema {numero}",
                "gruppo_id": 1,
                "informativa": False,
                "scena": None,
                "post": [
                    {
                        "canale": "facebook",
                        "formato": "singola",
                        "foto": [numero],
                        "riempitivo": None,
                        "data_ora": f"2030-01-0{numero + 6}T10:00:00+01:00",
                    }
                ],
            }
            for numero in (1, 2, 3)
        ],
    }
    completion.metti(risposta(piano))
    occupati = [{"canale": "facebook", "data_ora": "2030-01-08T10:00:00+01:00"}]
    scritto = ai.pianifica_campagna(
        SNAPSHOT,
        CAMPAGNA,
        [gruppo],
        limiti,
        domain.SCHEDE_CANALE,
        non_prima_di=ADESSO,
        orari_occupati=occupati,
    )
    assert (scritto.provider, scritto.modello, scritto.versione_prompt) == (
        "litellm",
        "testo-di-prova",
        "piano_v6",
    )
    assert scritto.contenuto == piano
    assert (
        controlla_piano(
            scritto.contenuto,
            limiti=limiti,
            gruppi=visti,
            inizio=INIZIO,
            fine=INIZIO + timedelta(days=6),
            adesso=ADESSO,
            margine_minuti=15,
        )
        == []
    )
    assert ai.ultimo_uso.tipo == "piano"

    dati = json.loads(completion.chiamate[0]["messages"][1]["content"])
    assert dati["canali"]["facebook"]["post_chiesti"] == 3
    assert dati["canali"]["facebook"]["foto_disponibili"] == [1, 2, 3]
    assert "foto_riempitivo" not in dati["canali"]["facebook"]
    assert dati["non_prima_di"] == ADESSO.isoformat()
    assert dati["orari_occupati"] == occupati
    assert "piano_precedente" not in dati


def test_il_piano_riscritto_riceve_il_precedente_e_le_violazioni(completion, ai):
    completion.metti(
        risposta({"strategia": "S", "contesto_visivo": None, "uscite": []})
    )
    limiti = {
        "facebook": {
            "post_chiesti": 1,
            "foto_disponibili": [1],
            "foto_riempitivo": [],
            "riempitivi": 0,
        }
    }
    ai.pianifica_campagna(
        SNAPSHOT,
        CAMPAGNA,
        [],
        limiti,
        domain.SCHEDE_CANALE,
        non_prima_di=ADESSO,
        piano_precedente={"strategia": "vecchia", "uscite": []},
        violazioni=[
            {"regola": "post_per_canale", "messaggio": "Su facebook ne servono 1."}
        ],
    )
    dati = json.loads(completion.chiamate[0]["messages"][1]["content"])
    assert dati["piano_precedente"]["strategia"] == "vecchia"
    assert dati["violazioni"] == ["Su facebook ne servono 1."]


def test_al_piano_vanno_solo_le_foto_che_i_limiti_ammettono(completion, ai):
    foto = [
        FotoAI(id=n, file=f"{n}.jpg", mime="image/jpeg", analisi={"punteggio": n})
        for n in (1, 2, 3)
    ]
    limiti = {
        "facebook": {
            "post_chiesti": 1,
            "foto_disponibili": [3],
            "foto_riempitivo": [],
            "riempitivi": 0,
        }
    }
    completion.metti(
        risposta({"strategia": "S", "contesto_visivo": None, "uscite": []})
    )
    ai.pianifica_campagna(
        SNAPSHOT,
        CAMPAGNA,
        [GruppoAI(id=1, descrizione=None, foto=foto)],
        limiti,
        domain.SCHEDE_CANALE,
        non_prima_di=ADESSO,
    )
    dati = json.loads(completion.chiamate[0]["messages"][1]["content"])
    assert [f["id"] for g in dati["gruppi"] for f in g["foto"]] == [3]


# --- Configurazione e coerenza -------------------------------------------------


def test_senza_il_modello_di_testo_l_adattatore_non_parte(monkeypatch):
    impostazioni = leggi_impostazioni().model_copy(
        update={"ai_modello_visione": "v", "ai_modello_testo": " "}
    )
    monkeypatch.setattr(modulo, "leggi_impostazioni", lambda: impostazioni)
    with pytest.raises(ErroreAI) as sollevato:
        AILiteLLM()
    assert sollevato.value.tipo == "configurazione"
    assert "AI_MODELLO_TESTO" in sollevato.value.messaggio


def test_ottieni_ai_con_litellm_crea_l_adattatore_vero(monkeypatch):
    import app.adapters.ai as pacchetto

    impostazioni = leggi_impostazioni().model_copy(
        update={
            "ai_provider": "litellm",
            "ai_modello_visione": "v",
            "ai_modello_testo": "t",
        }
    )
    monkeypatch.setattr(pacchetto, "leggi_impostazioni", lambda: impostazioni)
    monkeypatch.setattr(modulo, "leggi_impostazioni", lambda: impostazioni)
    pacchetto.imposta_ai(None)
    try:
        assert isinstance(ottieni_ai(), AILiteLLM)
    finally:
        pacchetto.imposta_ai(None)


def test_i_tipi_di_foto_dello_schema_sono_quelli_di_campagne():
    assert set(TipoFoto.__args__) == set(TIPI_CONTENUTO)


@pytest.mark.parametrize("nome", ["analisi_v4", "piano_v6", "post_v6"])
def test_i_prompt_esistono_e_hanno_la_versione_nel_nome(nome):
    assert modulo._prompt(nome).strip()


# --- Immagini ----------------------------------------------------------------


def _png(lato: int = 1024, formato: str = "PNG") -> str:
    uscita = BytesIO()
    Image.new("RGB", (lato, lato), (90, 120, 60)).save(uscita, formato)
    return base64.b64encode(uscita.getvalue()).decode()


def _immagine_ai(codificata: str | None, *, usage=None):
    return SimpleNamespace(
        data=[SimpleNamespace(b64_json=codificata, url=None)] if codificata else [],
        usage=usage,
    )


@pytest.fixture
def generazione(monkeypatch) -> Finta:
    finta = Finta()
    monkeypatch.setattr(litellm, "image_generation", finta)
    monkeypatch.setattr(litellm, "completion_cost", lambda **_: 0.0425)
    return finta


def test_l_immagine_si_chiede_quadrata_di_qualita_media_senza_tentativi_di_litellm(
    generazione, ai
):
    generazione.metti(_immagine_ai(_png()))

    immagine = ai.genera_immagine("Un prompt")

    (chiamata,) = generazione.chiamate
    assert chiamata["prompt"] == "Un prompt"
    assert chiamata["model"] == "immagini-di-prova"
    assert (chiamata["size"], chiamata["quality"], chiamata["n"]) == (
        "1024x1024",
        "medium",
        1,
    )
    assert chiamata["api_key"] == "chiave-di-prova"
    assert chiamata["timeout"] == modulo.TIMEOUT_SECONDI
    assert (immagine.mime, immagine.provider, immagine.modello) == (
        "image/png",
        "litellm",
        "immagini-di-prova",
    )
    assert immagine.versione_prompt == "immagine_v4"
    with Image.open(BytesIO(immagine.contenuto)) as aperta:
        assert aperta.size == (1024, 1024)


def test_un_jpeg_resta_un_jpeg(generazione, ai):
    generazione.metti(_immagine_ai(_png(formato="JPEG")))
    assert ai.genera_immagine("Un prompt").mime == "image/jpeg"


def test_ultimo_uso_dell_immagine_ha_modello_token_immagini_e_costo_di_litellm(
    generazione, ai
):
    generazione.metti(
        _immagine_ai(_png(), usage=SimpleNamespace(input_tokens=60, output_tokens=1056))
    )

    ai.genera_immagine("Un prompt")

    uso = ai.ultimo_uso
    assert (uso.tipo, uso.provider, uso.modello) == (
        "immagine",
        "litellm",
        "immagini-di-prova",
    )
    assert (uso.token_ingresso, uso.token_uscita, uso.immagini) == (60, 1056, 1)
    assert uso.costo_usd == Decimal("0.0425")


def test_senza_il_prezzo_di_litellm_l_immagine_costa_quanto_dice_la_configurazione(
    generazione, ai, monkeypatch
):
    def sconosciuto(**_):
        raise litellm.NotFoundError(message="senza prezzo", **ARGOMENTI)

    monkeypatch.setattr(litellm, "completion_cost", sconosciuto)
    generazione.metti(_immagine_ai(_png()))

    ai.genera_immagine("Un prompt")

    assert ai.ultimo_uso.costo_usd == Decimal("0.04")
    assert (ai.ultimo_uso.token_ingresso, ai.ultimo_uso.token_uscita) == (None, None)


def test_un_costo_zero_di_litellm_per_l_immagine_vale_il_prezzo_fisso(
    generazione, ai, monkeypatch
):
    monkeypatch.setattr(litellm, "completion_cost", lambda **_: 0.0)
    generazione.metti(_immagine_ai(_png()))

    ai.genera_immagine("Un prompt")

    assert ai.ultimo_uso.costo_usd == Decimal("0.04")


def _risposta_openrouter(codificata: str):
    """La risposta vera di litellm per un modello di immagini via OpenRouter.

    ``image_generation`` passa dal chat-completions di OpenRouter e litellm
    riempie ``data[0].b64_json`` con l'immagine; l'``usage`` ha i soli
    ``input_tokens``, ``output_tokens`` e ``total_tokens``.
    """
    return ImageResponse(
        created=1790000000,
        data=[ImageObject(b64_json=codificata, url=None, revised_prompt=None)],
        usage=ImageUsage(
            input_tokens=2593,
            input_tokens_details=ImageUsageInputTokensDetails(
                image_tokens=0, text_tokens=2593
            ),
            output_tokens=4175,
            total_tokens=7747,
        ),
    )


def test_la_risposta_osservata_via_openrouter_si_legge_e_costa_la_configurazione(
    generazione, ai, monkeypatch
):
    """La forma osservata nella prova a mano con gpt-5-image-mini.

    LiteLLM non sa il prezzo del modello: il costo è ``AI_PREZZO_IMMAGINE``
    e i token dell'``usage`` finiscono nello storico (R-44, R-50).
    """

    def sconosciuto(**_):
        raise litellm.NotFoundError(message="senza prezzo", **ARGOMENTI)

    monkeypatch.setattr(litellm, "completion_cost", sconosciuto)
    generazione.metti(_risposta_openrouter(_png()))

    immagine = ai.genera_immagine("Un prompt")

    with Image.open(BytesIO(immagine.contenuto)) as aperta:
        assert aperta.format == "PNG"
        assert aperta.size == (1024, 1024)
    uso = ai.ultimo_uso
    assert (uso.esito, uso.immagini) == ("ok", 1)
    assert (uso.token_ingresso, uso.token_uscita) == (2593, 4175)
    assert uso.costo_usd == Decimal("0.04")


@pytest.fixture
def ai_a_token(monkeypatch) -> AILiteLLM:
    """L'adattatore con i prezzi a token di Nano Banana 2.1 su OpenRouter."""
    impostazioni = leggi_impostazioni().model_copy(
        update={
            "ai_provider": "litellm",
            "ai_modello_visione": "visione-di-prova",
            "ai_modello_testo": "testo-di-prova",
            "ai_modello_immagini": "immagini-di-prova",
            "openai_api_key": "chiave-di-prova",
            "ai_prezzo_immagine": Decimal("0.04"),
            "ai_prezzo_immagine_ingresso_milione": Decimal("1.50"),
            "ai_prezzo_immagine_uscita_testo_milione": Decimal("7.50"),
            "ai_prezzo_immagine_uscita_milione": Decimal("30"),
        }
    )
    monkeypatch.setattr(modulo, "leggi_impostazioni", lambda: impostazioni)
    return AILiteLLM()


def test_con_i_prezzi_a_token_l_immagine_costa_i_suoi_token_non_litellm(
    generazione, ai_a_token
):
    """R-44: token × prezzo, anche se LiteLLM saprebbe un prezzo (0,0425)."""
    generazione.metti(
        _immagine_ai(
            _png(),
            usage=SimpleNamespace(
                input_tokens=100,
                output_tokens=1500,
                output_tokens_details=SimpleNamespace(image_tokens=1120),
            ),
        )
    )

    ai_a_token.genera_immagine("Un prompt")

    uso = ai_a_token.ultimo_uso
    assert (uso.token_ingresso, uso.token_uscita, uso.immagini) == (100, 1500, 1)
    # 100 × 1,50 + 380 × 7,50 + 1120 × 30, per milione
    assert uso.costo_usd == Decimal("0.0366")


def test_senza_i_token_dell_immagine_separati_l_uscita_vale_al_prezzo_dell_immagine(
    generazione, ai_a_token
):
    """La forma osservata via OpenRouter: solo il totale dei token in uscita.

    Tutti al prezzo dell'immagine, il più alto: il costo non risulta mai più
    basso del vero.
    """
    generazione.metti(_risposta_openrouter(_png()))

    ai_a_token.genera_immagine("Un prompt")

    uso = ai_a_token.ultimo_uso
    assert (uso.token_ingresso, uso.token_uscita) == (2593, 4175)
    # 2593 × 1,50 + 4175 × 30, per milione
    assert uso.costo_usd == Decimal("0.1291395")


def test_i_token_dell_immagine_si_leggono_anche_nella_forma_chat_e_da_dizionario(
    generazione, ai_a_token
):
    generazione.metti(
        _immagine_ai(
            _png(),
            usage={
                "prompt_tokens": 100,
                "completion_tokens": 1500,
                "completion_tokens_details": {"image_tokens": 1120},
            },
        )
    )

    ai_a_token.genera_immagine("Un prompt")

    uso = ai_a_token.ultimo_uso
    assert (uso.token_ingresso, uso.token_uscita) == (100, 1500)
    assert uso.costo_usd == Decimal("0.0366")


def test_con_i_prezzi_a_token_ma_senza_token_l_immagine_costa_come_prima(
    generazione, ai_a_token, monkeypatch
):
    """Senza ``usage`` restano LiteLLM e poi il prezzo fisso (R-44)."""
    generazione.metti(_immagine_ai(_png()))
    ai_a_token.genera_immagine("Un prompt")
    assert ai_a_token.ultimo_uso.costo_usd == Decimal("0.0425")

    def sconosciuto(**_):
        raise litellm.NotFoundError(message="senza prezzo", **ARGOMENTI)

    monkeypatch.setattr(litellm, "completion_cost", sconosciuto)
    generazione.metti(_immagine_ai(_png()))
    ai_a_token.genera_immagine("Un prompt")
    assert ai_a_token.ultimo_uso.costo_usd == Decimal("0.04")


def test_la_risposta_chat_senza_immagini_in_data_resta_un_errore_risposta(
    generazione, ai
):
    """La forma del difetto RL-037, se litellm non riempie ``data``.

    L'immagine arriva (se arriva) in ``choices[0].message.images`` e ``data``
    resta vuota: l'adattatore non crasha e non perde silenziosamente la
    chiamata: solleva l'errore di tipo ``risposta`` per l'operatore.
    """
    chat = SimpleNamespace(
        choices=[
            SimpleNamespace(
                finish_reason="stop",
                message=SimpleNamespace(
                    content="Ecco l'immagine.",
                    images=[
                        {
                            "image_url": {"url": "data:image/png;base64," + _png()},
                            "index": 0,
                            "type": "image_url",
                        }
                    ],
                ),
            )
        ],
        usage=SimpleNamespace(input_tokens=2593, output_tokens=4175, total_tokens=7747),
    )
    generazione.metti(chat)

    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_immagine("Un prompt")

    assert sollevato.value.tipo == "risposta"
    assert sollevato.value.messaggio == "L'AI non ha restituito nessuna immagine."
    assert ai.ultimo_uso.esito == "risposta"


@pytest.mark.parametrize(
    ("eccezione", "tipo"),
    [
        (_errore(litellm.Timeout), "temporaneo"),
        (_errore(litellm.RateLimitError, "Rate limit reached"), "temporaneo"),
        (_errore(litellm.ServiceUnavailableError), "temporaneo"),
        (_errore(litellm.AuthenticationError, "Incorrect API key"), "configurazione"),
        (_errore(litellm.NotFoundError, "model not found"), "configurazione"),
        (_errore(litellm.BadRequestError, "prompt non accettato"), "richiesta"),
        (_errore(litellm.ContentPolicyViolationError), "rifiuto"),
        (
            _errore(
                litellm.BadRequestError,
                "Your request was rejected by the safety system. moderation_blocked",
            ),
            "rifiuto",
        ),
    ],
)
def test_ogni_errore_dell_immagine_diventa_uno_dei_cinque_tipi(
    generazione, ai, eccezione, tipo
):
    generazione.metti(eccezione)

    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_immagine("Un prompt")

    assert sollevato.value.tipo == tipo
    assert sollevato.value.foto_id is None
    assert (ai.ultimo_uso.esito, ai.ultimo_uso.costo_usd) == (tipo, 0)
    assert "Incorrect API key" not in sollevato.value.messaggio


@pytest.mark.parametrize(
    "risposta_sbagliata",
    [
        _immagine_ai(None),
        _immagine_ai("non è base64!"),
        _immagine_ai(base64.b64encode(b"non e un immagine").decode()),
        _immagine_ai(_png(formato="WEBP")),
    ],
    ids=["vuota", "non_base64", "non_immagine", "formato_non_ammesso"],
)
def test_un_immagine_vuota_illeggibile_o_di_un_altro_formato_e_di_tipo_risposta(
    generazione, ai, risposta_sbagliata
):
    generazione.metti(risposta_sbagliata)

    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_immagine("Un prompt")

    assert sollevato.value.tipo == "risposta"
    assert ai.ultimo_uso.esito == "risposta"


def test_senza_il_modello_delle_immagini_la_chiamata_e_di_configurazione(
    generazione, ai, monkeypatch
):
    monkeypatch.setattr(ai, "_modello_immagini", " ")

    with pytest.raises(ErroreAI) as sollevato:
        ai.genera_immagine("Un prompt")

    assert sollevato.value.tipo == "configurazione"
    assert generazione.chiamate == []


def test_il_prompt_dell_immagine_esiste_con_la_versione_nel_nome():
    assert modulo._prompt("immagine_v4").strip()


# --- Prompt dell'immagine (R-43) -----------------------------------------------------

PROFILO = {
    "nome": "Ceramiche Bianchi",
    "citta": "Deruta",
    "tipo_prodotto": "ceramica_vetro",
    "tono": ["caldo", "professionale"],
}


def test_il_prompt_dell_immagine_senza_scena_parte_dal_tema():
    prompt = prompt_immagine(PROFILO, "Il tornio al lavoro", date(2030, 1, 7))

    assert prompt == (
        "Fotografia realistica, quadrata, per Ceramiche Bianchi, un'attività "
        "artigiana di ceramica e vetro a Deruta.\n"
        "Soggetto: Il tornio al lavoro.\n"
        "Stagione: inverno.\n"
        "Tono: caldo, professionale.\n"
        "Vincoli: nessuna persona riconoscibile, nessun testo, logo o marchio."
    )


CONTESTO = {
    "attivita": "gelateria artigianale a Perugia",
    "mondo_visivo": "la vetrina dei gusti, i coni, la frutta fresca, il dehors",
    "da_non_mostrare": "attrezzi da laboratorio, banchi da lavoro",
}


def test_il_contesto_visivo_dice_che_attivita_e_e_che_cosa_si_fotografa():
    prompt = prompt_immagine(
        {**PROFILO, "gamma": "Gelati, sorbetti e granite."},
        "Tema",
        date(2030, 7, 1),
        contesto=CONTESTO,
    )

    righe = prompt.splitlines()
    assert righe[0] == (
        "Fotografia realistica, quadrata, per gelateria artigianale a Perugia a Deruta."
    )
    assert "Che cosa si fotografa in questa attività: la vetrina dei gusti" in prompt
    assert "Prodotti dell'attività: Gelati, sorbetti e granite." in prompt
    assert "Fuori luogo, da non mostrare: attrezzi da laboratorio" in prompt
    # Il soggetto viene subito dopo l'attività, prima del resto del contesto.
    assert righe[1] == "Soggetto: Tema."


def test_il_prompt_non_dice_piu_bottega_ne_vieta_i_prodotti():
    prompt = prompt_immagine(
        PROFILO,
        "Tema",
        date(2030, 1, 7),
        contesto=CONTESTO,
        scena={**SCENA, "inquadratura": "dettaglio"},
    )

    assert "bottega" not in prompt.lower()
    assert "attrezzi della lavorazione" not in prompt
    assert "prodotto finito" not in prompt
    assert "nessuna persona riconoscibile" in prompt


def test_senza_contesto_l_attivita_si_ricava_dal_profilo():
    assert prompt_immagine(
        {"tipo_prodotto": "alimentare"}, "Tema", date(2030, 1, 7)
    ).splitlines()[0] == (
        "Fotografia realistica, quadrata, per un'attività artigiana di prodotti "
        "alimentari."
    )


@pytest.mark.parametrize(
    ("giorno", "stagione"),
    [
        (date(2030, 3, 1), "primavera"),
        (date(2030, 6, 30), "estate"),
        (date(2030, 9, 1), "autunno"),
        (date(2030, 12, 31), "inverno"),
    ],
)
def test_la_stagione_viene_dalla_data_del_post(giorno, stagione):
    assert f"Stagione: {stagione}." in prompt_immagine(PROFILO, "Tema", giorno)


def test_il_prompt_semplice_non_ha_ne_tono_ne_stagione_ma_tiene_i_vincoli():
    prompt = prompt_immagine(PROFILO, "Tema", date(2030, 1, 7), semplice=True)

    assert "Stagione" not in prompt and "Tono" not in prompt
    assert "Soggetto: Tema." in prompt
    assert "Vincoli: nessuna persona riconoscibile" in prompt


def test_il_prompt_senza_citta_tono_o_tipo_di_prodotto_esce_comunque():
    prompt = prompt_immagine(
        {"tipo_prodotto": "altro", "tono": []}, "Tema", date(2030, 7, 1)
    )

    assert prompt.splitlines()[0] == (
        "Fotografia realistica, quadrata, per un'attività artigiana di prodotti "
        "artigianali."
    )
    assert "Tono" not in prompt
    assert "Stagione: estate." in prompt


def test_un_tema_lungo_o_su_piu_righe_non_rompe_il_prompt():
    prompt = prompt_immagine(PROFILO, "Una\nriga  " * 100, date(2030, 1, 7))

    soggetto = next(r for r in prompt.splitlines() if r.startswith("Soggetto:"))
    assert len(soggetto) < 400
    assert len(prompt.splitlines()) == 5


SCENA = {
    "soggetto": "argilla sul banco",
    "inquadratura": "ambiente_interno",
    "luce": "luce del mattino",
    "colori": "terra e ocra",
}
CAMPAGNA_IMMAGINE = {
    "titolo": "Autunno in bottega",
    "descrizione": "Le lavorazioni di ottobre.",
    "obiettivo": "notorieta",
}


def test_ca113_il_prompt_parte_dalla_scena_e_dalla_campagna():
    """CA-113: scena, campagna, stile e nota entrano nel prompt."""
    prompt = prompt_immagine(
        PROFILO,
        "Tema",
        date(2030, 1, 7),
        campagna=CAMPAGNA_IMMAGINE,
        scena=SCENA,
        stile="fondale chiaro, luce laterale, toni caldi",
        nota="più luce",
    )

    for atteso in (
        "argilla sul banco",
        "ambiente_interno",
        "luce del mattino",
        "terra e ocra",
        "Autunno in bottega",
        "Le lavorazioni di ottobre.",
        "notorieta",
        "fondale chiaro, luce laterale, toni caldi",
        "più luce",
    ):
        assert atteso in prompt
    # Le righe fisse di v2 non ci sono più.
    assert "sfondo semplice e leggermente sfocato" not in prompt
    assert "colori fedeli e caldi" not in prompt
    # Con la scena il soggetto non è più il tema.
    assert "Soggetto: Tema" not in prompt


def test_ca113_due_scene_con_inquadrature_diverse_danno_prompt_diversi():
    """CA-113: due inquadrature diverse producono due prompt diversi."""
    prima = prompt_immagine(
        PROFILO,
        "Tema",
        date(2030, 1, 7),
        scena={**SCENA, "inquadratura": "dettaglio"},
    )
    dopo = prompt_immagine(
        PROFILO,
        "Tema",
        date(2030, 1, 7),
        scena={**SCENA, "inquadratura": "ambiente_esterno"},
    )

    assert prima != dopo
    assert "dettaglio" in prima
    assert "ambiente_esterno" in dopo


def test_ca113_la_versione_semplice_toglie_stagione_e_tono_ma_tiene_la_scena():
    """CA-113, R-35: la seconda prova resta senza stagione e tono."""
    prompt = prompt_immagine(
        PROFILO,
        "Tema",
        date(2030, 1, 7),
        semplice=True,
        campagna=CAMPAGNA_IMMAGINE,
        scena=SCENA,
        stile="fondale chiaro",
    )

    assert "Stagione" not in prompt and "Tono" not in prompt
    assert "argilla sul banco" in prompt
    assert "Autunno in bottega" in prompt
    assert "fondale chiaro" in prompt


def test_gli_eventi_ricorrenti_entrano_solo_nel_periodo_giusto():
    """Gli eventi ricorrenti del mese o della stagione del post."""
    profilo = {
        **PROFILO,
        "eventi_ricorrenti": [
            {
                "nome": "Mercatino di Natale",
                "quando": "dicembre",
                "tipo": "fiera_mercatino",
            }
        ],
    }

    assert "Mercatino di Natale" in prompt_immagine(profilo, "Tema", date(2030, 12, 1))
    assert "Mercatino di Natale" not in prompt_immagine(
        profilo, "Tema", date(2030, 7, 1)
    )


@pytest.mark.parametrize(
    "riquadro",
    [
        {"x": 0.5, "y": 0.1, "larghezza": 0.8, "altezza": 0.5},  # esce a destra
        {"x": -0.1, "y": 0.1, "larghezza": 0.5, "altezza": 0.5},
        {"x": 0.1, "y": 0.1, "larghezza": 0, "altezza": 0.5},
        {"x": 0.1, "y": 0.1, "larghezza": 1.5, "altezza": 0.5},
        {"x": 0.1, "y": 0.1, "larghezza": 0.5},  # manca un lato
        {"x": "a", "y": 0.1, "larghezza": 0.5, "altezza": 0.5},
        {"x": True, "y": 0.1, "larghezza": 0.5, "altezza": 0.5},
        [0.1, 0.1, 0.5, 0.5],
        "centro",
    ],
)
def test_ca108_un_riquadro_fuori_misura_o_malformato_vale_none(
    ai, completion, archivio, riquadro
):
    gruppo = _gruppo(archivio, 1)
    completion.metti(risposta(_analisi_di(_voce(1, soggetto_box=riquadro))))

    assert ai.analizza_gruppo(gruppo)[1]["soggetto_box"] is None


def test_ca108_senza_soggetto_chiaro_il_riquadro_e_none(ai, completion, archivio):
    gruppo = _gruppo(archivio, 1)
    completion.metti(risposta(_analisi_di(_voce(1, soggetto_box=None))))

    assert ai.analizza_gruppo(gruppo)[1]["soggetto_box"] is None
