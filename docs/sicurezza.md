# Sicurezza · AdFlow Suite

Le difese che il codice ha oggi, come si verificano e che cosa manca prima di un'esposizione pubblica. Le regole di sicurezza che il codice deve rispettare sono la costituzione §3 ([`sdd/constitution.md`](sdd/constitution.md)); la configurazione per la produzione, con proxy, cookie e variabili, è in [`../backend/README.md`](../backend/README.md), sezione In produzione.

## Le difese

| Area | Che cosa fa il codice | Dove |
|---|---|---|
| Accesso | Password con scrypt; sessione lato server con cookie `adflow_sessione` httpOnly, `SameSite=Lax`, Secure in produzione; nel database solo l'hash del token; scadenza senza uso, 7 giorni per l'artigiano e 12 ore per operatore e admin (R-29); nessun recupero password per email | `core/security.py`, `moduli/accesso/` |
| Invito dell'artigiano | Nessuna password passa dall'operatore: link firmato HMAC-SHA256 (`INVITI_SEGRETO`) su id, scadenza e hash della password, valido 72 ore e una volta sola, annullato da un nuovo invio solo quando questo parte; token nel frammento dell'indirizzo, mai nei log, nel Referer o nel database; stessa risposta per link alterato, scaduto o usato; firma controllata prima di bloccare la riga; limite per IP sulle due rotte pubbliche; password scelta di almeno 12 caratteri, non solo spazi; l'account in attesa costa al login la stessa verifica scrypt degli altri; email mandata dal worker dopo il salvataggio; in produzione posta solo cifrata, mittente obbligatorio e `URL_PUBBLICO_APP` HTTPS senza credenziali (ADR-128) | `moduli/accesso/invito.py`, `moduli/accesso/jobs.py`, `adapters/email/smtp.py` |
| Permessi | Controllati sul server a ogni richiesta: 401 senza sessione, 403 per ruolo, 404 per le risorse di un altro artigiano | `accesso.service.richiede_ruolo` |
| Tentativi di accesso | 5 per IP e 5 per account ogni 15 minuti, poi 429 con `Retry-After`; contatori con chiavi HMAC, senza IP né email in chiaro | `core/limite_login.py` |
| Richieste da altre origini | Con `AMBIENTE=produzione` le richieste che cambiano stato (POST, PUT, PATCH, DELETE) da un'origine diversa sono rifiutate; in sviluppo il controllo è spento | `core/protezione_csrf.py` |
| Dimensione delle richieste | Oltre 12 MiB, 413 | `core/limite_richiesta.py` |
| Upload delle foto | Tipo controllato sui byte reali, peso e dimensioni; nome del file generato dal server | `moduli/campagne/` |
| Foto per Instagram | Indirizzo pubblico firmato con HMAC per canale; senza firma valida, 404 | `GET /foto/{id}/pubblica` |
| Intestazioni | CSP, HSTS, `nosniff`, `Referrer-Policy` e `X-Frame-Options` su ogni risposta di `/api` | `core/intestazioni_sicurezza.py` |
| Azioni AI | Limite per utente su rigenerazioni e invio (20 al minuto di default), poi 429 | `core/config.py` (`azioni_ai_*`) |
| AI e contenuti | Nessun post esce senza l'approvazione di un operatore; il validatore blocca prezzi non nei dati, parole vietate e "cose da non dire" (R-09); la prompt injection è provata in `tests/accettazione/test_prompt_injection.py` | costituzione §1.1, §1.6 |
| Pubblicazione | Al massimo una volta per post: il tentativo si registra prima della chiamata al social | costituzione §1.7, ADR-121 |
| Log e segreti | Eventi di sicurezza in JSON senza corpo, URL, IP, email, password, token o cookie; segreti solo in `backend/.env`, mai in git | `core/eventi_sicurezza.py`, costituzione §3 |

## Come si verifica

- **Test di sicurezza** nella suite di ogni PR:
  - `tests/test_security.py`;
  - `tests/test_sast_security.py`: analisi del codice sorgente, cerca primitive a rischio come `eval`, `exec` e `shell=True`;
  - `tests/test_dast_security.py`: prove sulle rotte HTTP.
- **Test della simulazione di accettazione** in `tests/accettazione/`: permessi, concorrenza, guasti, input estremi, upload ostili, prompt injection, intestazioni, origine delle richieste.
- **Probe di sicurezza**: `uv run python scripts/esegui_valutazione_sicurezza.py --security-only`, da `backend/`, solo sul database `adflow_test`. La CI lo lancia a ogni PR prima dei test e scrive il log in `security-assessment-logs/`, ignorata da git.

## Che cosa manca

Le voci aperte sono nella [roadmap](roadmap.md):
- **Prima della produzione**: staging con TLS e proxy veri, secret manager, MFA, rate limit per endpoint, budget sul provider AI, osservabilità, privacy e AI Act;
- **Limiti noti**: byte NUL, disco pieno, intestazioni sui 500, dipendenze vulnerabili.

## Storia

| Che cosa | Dove |
|---|---|
| Valutazione di sicurezza del 30/10/2026, con le caselle com'erano | `archivio/valutazione-sicurezza.md` |
| Procedura di sicurezza completa, con l'esempio di Nginx | `archivio/sicurezza-accesso.md` |
| Report SAST e DAST del 4/11/2026 | `archivio/report-sicurezza-sast-dast.md` |
| Simulazione di accettazione: piano, report e 44 rilievi | `archivio/accettazione/` |
