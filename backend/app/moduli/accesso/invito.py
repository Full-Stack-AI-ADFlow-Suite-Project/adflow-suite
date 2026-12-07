"""Link di attivazione dell'artigiano: firma, verifica e testo dell'email (ADR-128).

Il token è ``<id>.<scadenza>.<firma>``: la firma è un HMAC-SHA256, con
``INVITI_SEGRETO``, di id, scadenza e ``password_hash`` attuale dell'utente.
Nel database non si salva niente: il link vale finché l'hash resta quello
"in attesa" con cui è stato firmato. Quando l'artigiano sceglie la password
l'hash cambia e il link non vale più (una volta sola); un nuovo invio cambia
l'hash in attesa e annulla i link precedenti.
"""

import base64
from datetime import datetime, timedelta
import hashlib
import hmac
import secrets

from app.core.config import leggi_impostazioni

# Un hash che nessuna password verifica (``verifica_password`` accetta solo
# ``scrypt$``): l'account esiste ma non si entra finché non si attiva.
PREFISSO_IN_ATTESA = "invito$"
LUNGHEZZA_MASSIMA_TOKEN = 200
PASSWORD_MINIMA = 12


def hash_in_attesa() -> str:
    """Un ``password_hash`` nuovo per un account in attesa di attivazione."""
    return PREFISSO_IN_ATTESA + secrets.token_hex(16)


def in_attesa(password_hash: str) -> bool:
    """Vero se l'account non è ancora stato attivato con una password."""
    return password_hash.startswith(PREFISSO_IN_ATTESA)


def _firma(utente_id: int, scadenza: int, password_hash: str) -> str:
    segreto = leggi_impostazioni().inviti_segreto.encode("utf-8")
    messaggio = f"invito|{utente_id}|{scadenza}|{password_hash}".encode("utf-8")
    digest = hmac.new(segreto, messaggio, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def crea_token(utente_id: int, password_hash: str, ora: datetime) -> str:
    """Il token del link, valido ``INVITO_VALIDITA_ORE`` da ``ora``."""
    ore = leggi_impostazioni().invito_validita_ore
    scadenza = int((ora + timedelta(hours=ore)).timestamp())
    return f"{utente_id}.{scadenza}.{_firma(utente_id, scadenza, password_hash)}"


def leggi_token(token: str) -> tuple[int, int, str] | None:
    """Id, scadenza e firma; ``None`` se il token non ha la forma giusta."""
    if not token or len(token) > LUNGHEZZA_MASSIMA_TOKEN:
        return None
    if not token.isascii():
        return None
    parti = token.split(".")
    if len(parti) != 3 or not parti[0].isdigit() or not parti[1].isdigit():
        return None
    utente_id, scadenza = int(parti[0]), int(parti[1])
    # L'id è un INTEGER di PostgreSQL: fuori misura il token non è valido.
    if not 0 < utente_id < 2**31 or not parti[2]:
        return None
    return utente_id, scadenza, parti[2]


def firma_valida(
    utente_id: int, scadenza: int, firma: str, password_hash: str, ora: datetime
) -> bool:
    """Vero se la firma corrisponde all'hash attuale e il link non è scaduto."""
    if scadenza <= ora.timestamp():
        return False
    attesa = _firma(utente_id, scadenza, password_hash)
    return hmac.compare_digest(attesa.encode("ascii"), firma.encode("ascii"))


def link(token: str) -> str:
    """L'indirizzo da aprire: il token sta nel frammento, che il browser non
    manda al server (niente log di accesso, niente Referer)."""
    base = leggi_impostazioni().url_pubblico_app.strip().rstrip("/")
    return f"{base}/attiva#t={token}"


def testo_email(nome: str, indirizzo: str) -> tuple[str, str]:
    """Oggetto e corpo dell'email di invito."""
    impostazioni = leggi_impostazioni()
    consorzio = impostazioni.consorzio_nome or "il consorzio"
    ore = impostazioni.invito_validita_ore
    oggetto = "Attiva il tuo accesso ad AdFlow"
    corpo = (
        f"Ciao {nome},\n\n"
        f"{consorzio} ha creato il tuo accesso ad AdFlow. Per entrare scegli "
        "la tua password da questo link:\n\n"
        f"{indirizzo}\n\n"
        f"Il link vale {ore} ore e si può usare una volta sola. Nessuno, "
        "nemmeno il consorzio, conosce la password che sceglierai.\n\n"
        "Se il link è scaduto o non funziona, chiedi al consorzio di "
        "mandartene uno nuovo. Se non aspettavi questa email, ignorala.\n"
    )
    return oggetto, corpo
