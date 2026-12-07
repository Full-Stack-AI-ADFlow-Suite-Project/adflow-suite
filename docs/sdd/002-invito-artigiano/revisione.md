# Ciclo 002 · Invito dell'artigiano · la revisione

**Storia.** La revisione indipendente del branch `demo-fix` com'era il 7 dicembre 2026, con i riferimenti ai file e alle righe di quel giorno. Tutti i rilievi sono stati corretti lo stesso giorno; il ciclo è raccontato in [`spec.md`](spec.md), [`plan.md`](plan.md) e [`tasks.md`](tasks.md).


Revisione indipendente in sola lettura del lavoro in `git log main..demo-fix` (5 commit, testa `fd23167`, base `main` `060e69c`, 52 file, +2110/−287). Data: 7 dicembre 2026.

## 1. Esito

**Approvato con correzioni.** Il cuore security dell'invito regge ed è verificato (firma, scadenza, uso singolo anche in gara, annullamento dei link vecchi, nessuna differenza di tempo al login, token che non esce dalla pagina). Nessun rilievo bloccante. Prima del merge vanno chiusi cinque punti importanti (uno dei quali, `.env.example`, è già in correzione nell'albero di lavoro ma non committato), poi i minori.

> **Nota sull'albero di lavoro.** Alle 21:15 di oggi, durante la revisione, `backend/.env.example` è risultato modificato senza commit (non da me: nessuno dei miei comandi scrive su quel file). La modifica aggiunge le sei chiavi nuove e risolve R1 se entra nella PR. Tutto il resto dell'albero coincide con `fd23167`. La revisione si riferisce ai commit del branch.

## 2. Rilievi, dal più grave

### Importanti

**R1 · importante · verificato · `backend/.env.example` (commit `fd23167`), `docs/sdd/constitution.md:49`, `docs/architettura.md:25`**
Le sei variabili nuove (`INVITI_SEGRETO`, `INVITO_VALIDITA_ORE`, `URL_PUBBLICO_APP`, `SMTP_TLS`, `SMTP_UTENTE`, `SMTP_PASSWORD`) non sono in `.env.example` (`git show fd23167:backend/.env.example | grep -cE '^(SMTP_TLS|…)='` → 0). La costituzione §3 dice «ogni nuova variabile va in `.env.example` con un valore finto» e «una violazione è un difetto». In più `docs/architettura.md:25`, riscritta in questa PR, afferma che `.env.example` dà i valori di esempio di posta e invito: oggi è falso.
Scenario: un clone nuovo, `prepara.py` copia `.env.example` e l'operatore non scopre che esistono quelle impostazioni se non leggendo il README di produzione.
Correzione: committare la modifica già presente nell'albero di lavoro; aggiornare il commento a `.env.example:77` («`AMBIENTE=produzione` richiede un segreto…», parla solo del login); aggiungere un test che verifica che ogni campo di `Impostazioni` abbia la sua riga in `.env.example` (oggi non c'è: la suite è verde senza).

**R2 · importante · verificato (esperimento) · `backend/app/moduli/accesso/router.py:108-139`, `backend/app/moduli/accesso/service.py:457-483`**
Le due rotte pubbliche non hanno nessun limite di frequenza (`prenota` compare solo per il login, righe 38 e 67) e `_utente_dell_invito` blocca la riga dell'utente con `FOR UPDATE` (riga 467) **prima** di controllare la firma. Vale anche per `verifica_invito`, che è una sola lettura e non consuma niente.
Scenario verificato: `POST /api/auth/invito` con `"<id vero>.9999999999.firma-falsa"` → 409, ma finché la richiesta non finisce un'altra connessione riceve `OperationalError` su `SELECT … FOR UPDATE NOWAIT` della stessa riga. Gli id sono interi piccoli: chiunque può prendere per un istante il lucchetto di qualsiasi account e scrivere un numero illimitato di righe `invite_invalid` nel log di sicurezza. Non porta a indovinare niente (HMAC con segreto lungo), è un indurimento che al login è già stato fatto.
Correzione: `prenota("ip", …)` come nel login su entrambe le rotte; in `_utente_dell_invito` leggere senza lucchetto, verificare la firma, poi bloccare e riverificare `in_attesa` e firma sulla riga bloccata; `verifica_invito` non deve bloccare.

**R3 · importante · verificato · `CHANGELOG.md:5`**
`python scripts/aggiorna_changelog.py --controlla` esce con 1 («CHANGELOG.md non è aggiornato»). La sezione "Non rilasciato" non contiene nessuno dei cinque commit: il controllo `Changelog` della PR è rosso (`.github/workflows/changelog.yml`).
Correzione: `uv run python scripts/aggiorna_changelog.py` e commit, come chiede CONTRIBUTING. Dettaglio: il messaggio del commit `352c513` nomina ancora `allinea.py`, che non esiste più, e comparirà nel changelog.

**R4 · importante · verificato · limite dichiarato dall'autore · `docs/sdd/` (esiste solo `001-mvp/`), `CONTRIBUTING.md:9`, `docs/sdd/LEGGIMI.md:17`, `AGENTS.md:7`**
Le regole del progetto chiedono un ciclo in `docs/sdd/` «prima del codice» per «una funzione nuova, la riattivazione di una parte congelata»: questo lavoro è entrambe le cose. Senza ciclo non c'è nessun criterio di accettazione nuovo (i test portano ancora l'ID CA-79) e i rischi veri (R2, R5) non sono scritti da nessuna parte se non come limiti di consegna.
Correzione: aprire `docs/sdd/002-invito-artigiano/` con `spec.md`, `plan.md` e `tasks.md` riscritti come storia (come prevede LEGGIMI per un ciclo chiuso), con dentro i limiti e la decisione su R2 e R5; oppure una rinuncia esplicita del proprietario registrata nell'ADR-128.

**R5 · importante · codice verificato, impatto in produzione sospetto · limite dichiarato dall'autore · `backend/app/moduli/accesso/service.py:428-444`, `backend/app/adapters/email/smtp.py:39-52`**
L'email parte dentro la transazione della richiesta, con il lucchetto `FOR UPDATE` sulla riga dell'artigiano (riga 428) tenuto per tutta la durata di SMTP. `smtplib.SMTP(timeout=10)` è un timeout **per ogni operazione di socket**, non totale: connessione, saluto, EHLO, STARTTLS, autenticazione, MAIL, RCPT, DATA, QUIT.
Scenario: il fornitore SMTP risponde ma stenta (ogni risposta a 9 secondi): una creazione d'artigiano tiene una connessione del pool e il lucchetto per oltre un minuto; con 15 richieste di invito in corso il pool di SQLAlchemy è esaurito (valori predefiniti 5 + 10, poi 30 s di attesa ed errore) e a pagare sono tutte le rotte, non solo gli inviti. Oggi è accettabile per demo e sviluppo; prima della produzione va spostato l'invio dopo il commit (il job `invia_notifica` esiste già e ha i tentativi) o va messo un limite di tempo totale.
Che cosa invece regge, verificato: l'unicità dell'email si controlla con un savepoint prima di mandare, quindi un 409 non manda email; se il commit fallisce dopo l'invio il link punta a un id che non esiste (creazione) o resta buono quello vecchio (rinvio): nessuno dei due casi apre una falla.

### Minori

**R6 · minore · verificato (esperimento) · `service.py:433-443`**
Un rinvio con la posta guasta cambia comunque l'hash in attesa: il link precedente muore anche se nessuna email nuova è partita.
Scenario: l'artigiano ha in posta un link valido; l'operatore preme «Manda un nuovo invito» mentre SMTP è giù → `200 {"invito_inviato": false}`, nessuna email, e da quel momento il link in posta dà 409. L'artigiano resta senza link finché la posta non torna.
Correzione: ripristinare l'hash vecchio quando `invia` solleva `ErroreInvio`, oppure scriverlo in ADR-128 come scelta e coprirlo con un test (oggi non c'è).

**R7 · minore · verificato (esperimento) · `service.py:497-504`, `service.py:245-247`**
La regola della password è la sola lunghezza. `"            "` (dodici spazi) e `"aaaaaaaaaaaa"` attivano l'account e accedono (200 in entrambi i casi). La stessa regola non esiste per `app.cli cambia-password` e `crea-utente`, che accettano una password di un carattere: due misure per lo stesso account.
Correzione: rifiutare le password fatte solo di spazi e unificare la regola in una funzione sola usata da tutti e tre i percorsi.

**R8 · minore · verificato (esperimento) · `core/config.py:68-70`**
Il controllo di produzione di `URL_PUBBLICO_APP` è più debole di quello di `FOTO_URL_PUBBLICO` (righe 76-93): accetta credenziali, query, frammento e porta non numerica.
Scenario: `URL_PUBBLICO_APP=https://utente:password@host/app?x=1#frammento` passa la validazione e l'email contiene `…/app?x=1#frammento/attiva#t=<token>`: la pagina non trova `t` («Il link non è completo») e le credenziali finiscono in ogni email.
Correzione: le stesse verifiche di `FOTO_URL_PUBBLICO` (niente credenziali, query, frammento; porta valida).

**R9 · minore · verificato (esperimento) · `core/config.py:63-67`, `smtp.py:70-71`**
`SMTP_UTENTE` con `SMTP_TLS=nessuno` verso un host remoto è accettato fuori produzione: `smtp.login` manda le credenziali in chiaro.
Correzione: rifiutare `smtp_utente` non vuoto senza cifratura, a meno che l'host non sia locale.

**R10 · minore · fatto verificato, effetto sulla consegna sospetto · `smtp.py:55-59`**
L'email dell'invito non ha né `Date` né `Message-ID` (`EmailMessage` non li aggiunge). Era già così per le notifiche al catcher, ma ora la posta va a caselle vere e i filtri anti-spam penalizzano entrambe le mancanze.
Correzione: `messaggio["Date"] = formatdate()` e `make_msgid()`; controllarlo in un test.

**R11 · minore · verificato · `service.py:438-443`**
`invia_invito` ingoia `ErroreInvio` senza lasciare traccia: nel modulo accesso non c'è nessun logger, mentre `notifiche/jobs.py` registra. L'adattatore passa apposta il tipo dell'errore (`ErroreInvio(type(errore).__name__)`) e nessuno lo scrive.
Scenario: in produzione gli inviti non partono; l'operatore vede «La posta non è partita», ma nei log del server non c'è niente che dica se era autenticazione, certificato o connessione.
Correzione: un `logger.warning` con il solo tipo dell'errore e l'id della richiesta (nessun nome, email né token).

**R12 · minore · traceback verificato, regressione sospetta · `backend/scripts/crea_database.py:39-47`, `prepara.py:413-414`**
(a) Nessun test esegue `crea_database.py`: `test_prepara.py` controlla solo che venga lanciato. (b) `make_url` e `create_engine` stanno fuori dal `try`: con `DATABASE_URL` malformato esce un traceback (`ValueError: invalid literal for int() with base 10: 'porta'`, `NoSuchModuleError`) invece del messaggio di `prepara.py`. Le credenziali non compaiono (SQLAlchemy non stampa l'URL: verificato). (c) Su `main` `allinea.py` migrava sempre; ora la migrazione è condizionata alla connessione al database `postgres`, quindi in un ambiente dove quell'accesso è negato ma `adflow` c'è, `prepara.py` non migra più.
Correzione: portare `make_url`/`create_engine` nel `try`; se i database esistono già migrare comunque; un test con un `DATABASE_URL` malformato.

**R13 · minore · verificato per lettura · `avvia.py:572-582`**
Se un servizio si ferma, `avvia.py` ferma anche gli altri. Mailpit è nuovo tra i servizi: un eseguibile rotto o bloccato dal sistema (per esempio su macOS) fa chiudere API, worker e frontend, cosa che prima del branch non accadeva.
Correzione: la morte di `posta` deve essere un avviso, non un arresto.

**R14 · minore · verificato nel browser (modalità esempi) · `frontend/src/pages/Attiva.tsx`, `frontend/src/pages/Accesso.tsx:57-64`**
(a) `Attiva.tsx:136-139`: durante la `POST /auth/invito` la pagina mostra un `Loader` senza `role="status"` né `aria-busy`: chi usa uno screen reader non sa che sta aspettando (misurato: 0 elementi di annuncio).
(b) `Attiva.tsx:64-72`: se il controllo iniziale fallisce per un errore di rete o un 503, il messaggio dice «Riprova tra poco» ma non c'è nessun pulsante e il token è già stato tolto dalla barra: si può solo riaprire l'email.
(c) Link aperto in una finestra dove c'è già una sessione: nessun avviso, l'attivazione riesce e la pagina salta alla home dell'operatore senza conferma (`Accesso.tsx:57-64` reindirizza chi è autenticato). La guida lo segnala come cosa che può succedere, la pagina non lo previene.
Correzione: `role="status"` con testo durante l'attesa; in caso di errore temporaneo un pulsante «Riprova» che rifà il controllo col token in memoria; su `/attiva` un avviso bloccante se `useAuth().utente` non è nullo.

**R15 · minore · verificato nel browser (modalità esempi) · `NuovoArtigiano.tsx:165-171`, `frontend/src/api/esempi/elenco-artigiani.ts:148-152`, `frontend/README.md`**
Il pulsante «Vai alla scheda», nuovo in questa PR, in modalità esempi porta a `/artigiani/100` e mostra «Artigiano non trovato» (gli esempi conoscono solo gli id da 1 a 5). Il link di prova `/attiva#t=prova` non è documentato da nessuna parte. Inoltre in esempi il «già usato» non sopravvive a un ricaricamento (sta in memoria, `esempi/accesso.ts:84-105`): va detto, altrimenti in anteprima sembra che il link si riutilizzi.
Correzione: nascondere il pulsante in esempi o far trovare gli id creati; una riga nel README del frontend.

**R16 · minore · verificato (lettura) · `docs/guida-demo-invito.md:41,44`, `docs/roadmap.md:48`**
(a) Guida, riga 44: «tre impostazioni nel file di configurazione»; `backend/README.md` (In produzione) ne elenca sette. (b) Guida, riga 41: se uno intercetta il link e lo usa «il consorzio manderebbe un invito nuovo»: dopo l'attivazione il rinvio è rifiutato (409 «ha già attivato l'accesso», coperto da test) e la strada è `app.cli cambia-password`. (c) Roadmap: «Email vere… poi le notifiche»; con un SMTP vero le notifiche partono davvero già adesso, perché passano dallo stesso adattatore.
Correzione: riscrivere le tre frasi.

**R17 · minore · verificato (lettura e test alternativo) · `backend/tests/moduli/accesso/test_invito.py:294-325`**
Il test di gara allinea con una `Barrier` l'inizio dei due thread, non l'arrivo sul lucchetto: se il primo finisce prima che il secondo faccia la `SELECT`, il test passa senza aver provato la concorrenza. Il comportamento del codice è giusto: l'ho provato con un'interleaving forzata (A attiva e tiene la transazione, B resta bloccata, dopo il commit di A B riceve `InvitoNonValido`).
Casi che mancano: rinvio con posta guasta (R6), attivazione su account disattivato (c'è solo per `verifica_invito`), estrazione da `.zip`, `crea_database.py`.
Correzione: la forma deterministica (A tiene, B si blocca, poi commit).

**R18 · minore · verificato (lettura) · `smtp.py:33`, `core/config.py:45-70`**
In produzione `CONSORZIO_EMAIL` non è richiesto: se manca, il mittente dell'invito è `AdFlow <adflow@localhost>` e un server vero lo rifiuta o lo segna come spam.
Correzione: richiederlo in produzione insieme a `SMTP_TLS`.

### Note

- **N1** `deve_cambiare_password` (`models.py:28-30`) è solo scritto, mai letto. Un account in attesa ha `attivo=True` e il campo `True` (default del database), dopo l'attivazione `False`; gli account del seed e di `crea-utente` restano `True` per sempre. Nessun effetto oggi; la riga tolta dalla roadmap è coerente. [verificato]
- **N2** La riga ADR-127, datata 4/12, è stata riscritta nel merge `fd23167` per dire `prepara.py` (rinominato il 7/12), mentre il messaggio di `d0e58ed` dice che il registro è rimasto com'era. [verificato]
- **N3** Il validatore di produzione solleva un errore alla volta: con tre variabili mancanti servono tre avvii per scoprirle. [verificato]
- **N4** `backend/README.md` dice di `LOGIN_LIMITE_SEGRETO` «uguale su tutte le istanze»; di `INVITI_SEGRETO` non lo dice, e vale lo stesso. [verificato]
- **N5** `crea_artigiano` (`service.py:403`) calcola uno scrypt per una password che subito butta via (circa 50 ms per creazione). [verificato]
- **N6** Il minimo di 12 si conta in punti di codice in Python e in unità UTF-16 nella pagina: sei emoji passano il controllo della pagina e vengono rifiutate dal backend, che mostra il suo messaggio. [verificato per lettura]
- **N7** In sviluppo (StrictMode) la pagina fa due `POST /auth/invito` all'apertura; innocuo, l'operazione non consuma il link. [verificato per lettura]
- **N8** «Accesso attivato» ricompare dopo un F5 su `/accesso`, perché lo stato viaggia in `history.state`. [verificato nel browser]
- **N9** `avvia.py:179` legge `.env` a mano anche per `SMTP_HOST`/`SMTP_PORT`: è il schema che già usava per `DATABASE_URL`, ma è un secondo lettore della configurazione fuori da `core/config.py`. [verificato]
- **N10** `docs/cliente/proposta-tecnica.md` dice «1.997 test»; oggi la suite ne ha 4068. Era già così su `main`: non è di questo branch. [verificato]
- **N11** `adapters/email/__init__.py`, `base.py` e `finto.py` tengono «non si estende»: coerente, non sono stati estesi. Il file esteso (`smtp.py`) conserva l'intestazione «Congelato» e dice perché. [verificato]
- **N12** Ambiente, non branch: Playwright in `frontend/` si aspetta la revisione 1248 di Chromium, in cache ci sono la 1228 e la 1255. `npm run test:e2e` non parte senza `PLAYWRIGHT_CHROMIUM`.

## 3. Domande per l'autore

1. La modifica a `backend/.env.example` comparsa nell'albero di lavoro entra nella PR? Da chi arriva?
2. La descrizione della PR dichiara i file comuni che cambia (`core/config.py`, `cli.py`), come chiede la costituzione §5?
3. R6 è una scelta o un effetto non voluto? Il link vecchio deve morire anche quando la posta non parte?
4. L'estensione dell'adattatore «Congelato» è stata chiesta esplicitamente dal proprietario? E per le notifiche: in produzione devono uscire davvero insieme agli inviti?
5. Il server della demo con il tunnel usa `AMBIENTE=produzione`? In quel caso oggi non riparte finché non aggiunge `INVITI_SEGRETO`, `SMTP_TLS` e `URL_PUBBLICO_APP`.
6. Perché il flusso dell'invito non ha un criterio di accettazione nuovo, visto che CA-79 nel testo archiviato parla ancora della password provvisoria?

## 4. Che cosa ho controllato e come

**Controlli del progetto** (tutti da `/home/giova/Dev/adflow-suite`, albero pulito prima e dopo):

| Comando | Esito |
|---|---|
| `uv run pytest -q` da `backend/` | 4068 passed, 44 skipped, 1 xfailed in 310,55 s |
| `uv run black --check .` da `backend/` | 295 file invariati |
| `npm run lint` da `frontend/` | nessun rilievo |
| `npm run build` da `frontend/` | ok (avviso preesistente: bundle 799 kB) |
| `uv run python prepara.py --stato` | esce con 0; «database non leggibile: migrazione di un altro branch» è lo stato del database dell'utente, non del branch |
| `python scripts/aggiorna_changelog.py --controlla` | esce con 1 (R3) |
| `test_confini.py` (nella suite) | verde; `artigiani` usa solo `accesso.service`, `accesso` usa `core` e l'adattatore |
| `git diff --stat main...demo-fix -- docs/archivio` | vuoto: l'archivio non è toccato |
| `git grep` di `allinea.py`, `password provvisoria`, `password_provvisoria` fuori da archivio e CHANGELOG | nessun resto |
| nomi di autori nelle righe aggiunte | nessuno |

**Sicurezza dell'invito.** Lettura di `invito.py`, `service.py`, `router.py`, `schemas.py`, `smtp.py`, `config.py` e prova sul database dei test, con file temporanei fuori dal repository (`/tmp/opencode/…`, lanciati con `-p tests.conftest`, quindi su `adflow_test` soltanto):
- firma HMAC-SHA256 su `id|scadenza|hash`, confronto con `hmac.compare_digest`, parse stretto (solo ASCII, lunghezza massima, id nell'intervallo di PostgreSQL): regge;
- uso singolo con due richieste insieme: verificato con interleaving forzata (A tiene il lucchetto, B attende, B viene rifiutata); `test_invito.py` più `test_nuovo_artigiano.py` rilanciati 3 volte: sempre 57 passed;
- scadenza a 72 ore, link alterato in ognuna delle tre parti, firma con un altro segreto: coperti dai test, verdi;
- stesso messaggio 409 per link alterato, scaduto, usato, di un account disattivato o non artigiano;
- tempi del login (TestClient, indicativi): email sconosciuta 50,6 ms, account in attesa 46,0 ms, password sbagliata 44,3 ms: una verifica scrypt in tutti i casi;
- account creati prima: hanno un hash `scrypt$`, `invia_invito` li rifiuta, nessun altro chiamante di `accesso.crea_artigiano` al di fuori di `artigiani/service.py`; seed e demo passano da `crea_utente` o inseriscono direttamente;
- token nei log: `test_nessun_token_nei_log` copre davvero anche il logger `adflow.sicurezza` (l'ho provato: `caplog` lo cattura). Nel database non c'è: il token non è mai un parametro SQL, e nemmeno la password in chiaro;
- CSRF: in produzione `ProtezioneCSRF` chiede `Origin` uguale, il corpo è solo JSON, e in ogni caso il token è un segreto di chi lo possiede;
- nel browser (Chromium headless, Vite in modalità esempi su una porta a parte): dopo l'apertura di `/attiva#t=prova` l'indirizzo è `/attiva`, `history.state` è `{"idx":0}`, `document.referrer` è vuoto, nessuna chiamata di rete esce dalla pagina; tornando indietro non riappare l'URL col token; nessun errore in console.

**Transazioni.** Analisi dei tre casi (SMTP giù, lento, commit fallito dopo l'invio) su `get_db` e `invia_invito`; R5 e R6 sono il risultato.

**Adattatore SMTP.** `STARTTLS` e `SSL` usano `ssl.create_default_context()` (verifica del certificato), il fallimento di `starttls` chiude la connessione, gli errori escono come `ErroreInvio` con il solo nome della classe, `prova-email` non stampa credenziali. Invio vero con `EmailSmtp` a Mailpit v1.34.1 avviato su porte alternative: riuscito; il log di Mailpit non contiene né oggetto né corpo. Controlli di produzione provati costruendo `Impostazioni(...)`: rifiutano segreto corto o di esempio, `SMTP_TLS=nessuno`, URL non HTTPS; accettano gli URL di R8.

**`prepara.py`, `crea_database.py`, `avvia.py`.**
- Impronte: le sei coincidono con i `digest` che l'API di GitHub pubblica per gli asset di `v1.34.1`; tre asset (`linux-amd64`, `windows-amd64`, `windows-arm64`) scaricati e ricalcolati: identici. L'elenco ha tutte le piattaforme per cui esiste un pacchetto a 64 bit.
- Archivio: i membri reali sono `LICENSE`, `README.md` e `mailpit` (tar) o `mailpit.exe` (zip) nella radice; `estrai_mailpit` provato su entrambi i pacchetti veri: estrae il solo eseguibile, modo 755, atomico. Nessun percorso preso dall'archivio, quindi nessuna via di uscita dalla cartella.
- `CREATE DATABASE` con `sql.Identifier`, nome mai costruito concatenando; `.strumenti/` è in `.gitignore`.
- `crea_database.py` con URL finti: host irreperibile e porta chiusa danno una riga per database (ed esito 1, per come è scritto il codice); URL malformato dà traceback (R12). Nessuna password nell'output. Due di questi tentativi hanno raggiunto il PostgreSQL locale con credenziali finte e sono stati rifiutati: nessun dato toccato.
- `avvia.py`: Mailpit parte solo con `SMTP_HOST` locale, lega `127.0.0.1`, le porte occupate danno un avviso; i test nuovi non toccano la rete.

**Frontend.** Oltre alle prove già dette: `axe` (WCAG 2.2 AA) su `/attiva` nello stato del modulo e in quello di errore: nessuna violazione; `h1`, etichette e `autocomplete="new-password"` a posto; password corta e password diverse fermate in pagina; dopo l'attivazione `/accesso` con «Accesso attivato» (`role="status"`) e l'email già scritta. Pagine dell'operatore in esempi: dopo la creazione compare «Invito inviato… 72 ore», nessun token o password a schermo, «Manda di nuovo l'invito» dà esito in `role="status"`; l'unica violazione `axe` di «Nuovo artigiano» è il contrasto del titolo «Anteprima», che c'è già su `main`.

## 5. Che cosa non ho potuto controllare e perché

- **Un server SMTP vero**: `STARTTLS`, `SSL`, autenticazione, certificato rifiutato, server che stenta. Non ne ho uno: dei test usano adattatori finti e Mailpit non cifra né autentica. R5 è per questo «sospetto» nell'impatto.
- **Windows e macOS**: esecuzione di Mailpit, Gatekeeper, SmartScreen, `.cmd` di npm, Windows su ARM64. Ho potuto solo leggere il codice e provare l'estrazione sugli archivi reali.
- **Il flusso completo nel browser col backend vero** (il percorso della demo). Avrebbe richiesto il database `adflow_e2e` sul PostgreSQL dell'utente, che non era tra le cose permesse, e la revisione di Chromium che Playwright si aspetta. Le mie prove in browser sono in modalità esempi.
- **`prepara.py` senza `--stato`**: non lanciato per regola; il flusso dalla prima volta è letto, non provato.
- **I valori di `backend/.env`**: non letto. Non so se il server della demo ha `AMBIENTE=produzione` (domanda 5).
- **La descrizione della PR e l'esecuzione di GitHub Actions**: controllati solo in locale.
- **I tempi del login** sono misurati con `TestClient` su una macchina sola: dicono che il costo è lo stesso ordine, non una garanzia su rete e carico.
