# Ciclo 002 · Invito dell'artigiano · il piano tecnico

**Stato: in prova sul branch `demo-fix`** (dal 7 dicembre 2026). La mappa del codice di oggi è [`../../architettura.md`](../../architettura.md); la decisione completa, con le alternative scartate, è l'ADR-128.

## Le scelte

- **Un link firmato, nessuna tabella.** Il token è `<id>.<scadenza>.<firma>`, con un HMAC-SHA256 (`INVITI_SEGRETO`) di id, scadenza e hash della password dell'account. Finché l'artigiano non attiva, l'hash è un valore "in attesa" (`invito$…`) che nessuna password verifica. Quando sceglie la password l'hash cambia e il link non vale più; un nuovo invito firma su un hash in attesa nuovo. Niente migrazione.
- **Il token nel frammento** (`/attiva#t=…`): il browser non lo manda al server, quindi non finisce nei log né nel Referer. La pagina lo toglie dalla barra degli indirizzi.
- **L'email dal worker.** La richiesta salva l'account e accoda il job `invia_invito`; il worker manda l'email qualche secondo dopo, con tre tentativi come `invia_notifica`. Nessuna connessione o riga resta impegnata durante l'SMTP. Un nuovo invito salva l'hash nuovo solo dopo che il server di posta ha accettato l'email, condizionato all'hash letto.
- **La firma prima del lucchetto.** `/auth/invito` legge e basta; `/auth/attiva` blocca la riga solo dopo aver controllato la firma, e la ricontrolla sulla riga bloccata. Le due rotte hanno un limite per IP, separato da quello del login.
- **L'adattatore email esteso**, su richiesta, solo con cifratura, credenziali e le intestazioni `Date` e `Message-ID`. Il resto resta congelato.

## Che cosa tocca

| Dove | Che cosa |
|---|---|
| `moduli/accesso/` | `invito.py` (firma, verifica, testo dell'email), funzioni `crea_artigiano`, `chiedi_invito`, `manda_invito`, `verifica_invito`, `attiva_accesso`; rotte `POST /auth/invito` e `POST /auth/attiva`; job `invia_invito` |
| `moduli/artigiani/` | `POST /artigiani` accoda l'invito; `POST /artigiani/{id}/invito`; la scheda dice se l'artigiano è in attesa |
| `core/` | impostazioni nuove e controlli di produzione (`config.py`), nome del job (`coda.py`), limite per IP (`limite_login.py`) |
| `adapters/email/smtp.py` | `SMTP_TLS`, `SMTP_UTENTE`, `SMTP_PASSWORD`, `Date`, `Message-ID` |
| `cli.py` | `prova-email` |
| frontend | pagina `/attiva`; Nuovo artigiano e scheda dell'artigiano senza password e con "Manda un nuovo invito"; messaggio dopo l'attivazione nella pagina di accesso |
| radice | `prepara.py` (prima `allinea.py`) crea i database e scarica Mailpit; `avvia.py` lo avvia; `backend/scripts/nuovo_database.py` per un database da demo con admin e operatore |

Nessuna migrazione; nessuna libreria Python nuova. Mailpit (licenza MIT) è un eseguibile scaricato con l'impronta SHA-256 fissa, fuori da git.

## Rischi e come sono stati chiusi

| Rischio | Com'è chiuso |
|---|---|
| Link indovinato o alterato | HMAC con un segreto lungo, confronto a tempo costante, stessa risposta per ogni link non valido |
| Due attivazioni insieme | Lucchetto sulla riga dopo la firma; test deterministico (la seconda aspetta e perde) |
| SMTP lento o giù | Invio nel worker, dopo il salvataggio, con tre tentativi; il link già mandato resta valido se un nuovo invio non parte |
| Chi non ha ancora attivato si scopre dal tempo di risposta del login | Verifica scrypt fittizia anche per gli account in attesa |
| Configurazione sbagliata in produzione | Avvio rifiutato con posta in chiaro, segreto di esempio, mittente mancante, indirizzo dell'app non HTTPS |

## Che cosa resta fuori

- Il recupero della password per email (R-29): potrà usare lo stesso link firmato.
- Un esito dell'invio visibile all'operatore: oggi sa che l'invito è in partenza; se non arriva, il motivo è nel log del worker.
- Con un server di posta vero partono anche le notifiche agli operatori, che restano congelate nel perimetro ma non nell'invio.
