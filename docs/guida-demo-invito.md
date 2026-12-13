# Guida alla demo · Il nuovo artigiano riceve l'invito

Come presentare la creazione di un artigiano (R-37, ADR-128). Il messaggio è questo: **la password non passa di mano**. L'operatore crea l'account con email e nome. All'artigiano arriva un'email con un link per scegliere la password: il link vale 72 ore e si usa una volta sola, e la password la conosce solo lui.

Nella demo la posta arriva a **Mailpit**, una casella di prova locale che raccoglie tutte le email dell'applicazione. La si presenta come la casella dell'artigiano. In produzione la stessa email parte da un server di posta vero ([`backend/README.md`](../backend/README.md), In produzione): il codice è lo stesso, cambia solo la configurazione.

## Prima della demo

1. Dalla radice `uv run python prepara.py`: tra le righe deve comparire `posta  Mailpit … installato` oppure `presente`.
2. Un database pulito per la demo, con l'admin e l'operatore già pronti (password `password` per entrambi):
   ```bash
   uv run python backend/scripts/nuovo_database.py adflow_demo_invito
   ```
   Poi in `backend/.env` metti `adflow_demo_invito` in fondo a `DATABASE_URL`.
3. In `backend/.env` controlla anche:
   - `CONSORZIO_NOME` e `CONSORZIO_EMAIL`: sono il mittente dell'email;
   - `SMTP_HOST=localhost` e `SMTP_PORT=1025`, o nessuna delle due: sono i valori predefiniti;
   - `URL_PUBBLICO_APP`: in locale `http://localhost:5173` o assente.
4. `uv run python avvia.py`. Nel riepilogo devono esserci `web: http://localhost:5173` e `posta: http://localhost:8025`, poi `✓ API pronta`. Se compare `[avviso] Mailpit non è installato`, rilancia `prepara.py`.
5. Prepara tre finestre del browser:
   - **A, normale**: l'applicazione, con l'accesso dell'operatore (`operatore@example.com`, password `password`);
   - **B, normale**: Mailpit su http://localhost:8025, ancora vuoto;
   - **C, in incognito**: per ora vuota, fa le veci del telefono dell'artigiano.

   L'incognito serve: nella finestra dell'operatore c'è già la sua sessione.
6. Scegli l'artigiano da creare, con un'email **mai usata** in questo database, per esempio `giulia.neri@ceramicheneri.it` e "Giulia Neri". L'email non esce dal computer: la prende tutta Mailpit.
7. Facoltativo, una prova a vuoto: crea un artigiano di prova e attivalo una volta tutto il percorso. Mailpit si svuota quando riavvii `avvia.py`; l'artigiano di prova resta nel database.

## Il copione

| # | Dove | Che cosa fai | Che cosa dici |
|---|---|---|---|
| 1 | A, operatore | Menu **Nuovo artigiano**. Scrivi email e nome del referente, poi **Crea artigiano**. | «Il consorzio crea l'accesso con l'email e il nome. Nessuna password: non la scelgo io e non la vedo.» |
| 2 | A | Compare **Invito in partenza**: l'email, la validità di 72 ore, "si usa una volta sola". Nessun campo password, nessun "copia". | «Da qui la password non passa. Non deve viaggiare su WhatsApp, su un foglio o al telefono.» |
| 3 | B, Mailpit | Dopo qualche secondo aggiorna la pagina: c'è l'email **Attiva il tuo accesso ad AdFlow**. Aprila. | «Questa è la casella dell'artigiano. Il mittente è il consorzio, e c'è un solo link.» |
| 4 | B → C | Copia il link dall'email (tasto destro, *Copia indirizzo link*) e incollalo nella finestra in incognito. | «L'artigiano apre il link dal telefono.» |
| 5 | C, artigiano | La pagina **Attiva il tuo accesso** lo saluta per nome e mostra la sua email. Fai notare che nella barra degli indirizzi il codice del link è sparito. | «Il codice non resta nel browser e non arriva nei log del server.» |
| 6 | C | Scrivi una password corta, per esempio `ciao`, poi **Attiva l'accesso**: compare "almeno 12 caratteri". Poi una frase, per esempio `vaso blu sul tornio`, ripetuta due volte, e **Attiva l'accesso**. | «Una frase di più parole è facile da ricordare e difficile da indovinare.» |
| 7 | C | Si apre la pagina di accesso con **Accesso attivato** e l'email già scritta. Inserisci la password ed **Entra**: si arriva al passo 1 del profilo. | «Da qui in poi è il percorso di sempre: l'artigiano descrive la bottega.» |
| 8 | C, in una scheda nuova | Incolla di nuovo lo stesso link: **Il link non è valido: è scaduto o è già stato usato**. | «Chi trovasse l'email dopo non può farci niente: il link è già stato usato. E dopo 72 ore scade comunque.» |
| 9 | A, operatore | Facoltativo. Crea un secondo artigiano, apri **Vai alla scheda**: c'è il bollino **in attesa di attivazione**. Premi **Manda un nuovo invito**. In Mailpit compare la seconda email; il link della prima non vale più. | «Se l'email si perde o il link scade, il consorzio ne manda uno nuovo, e il vecchio smette di valere.» |

## Le domande che possono arrivare

- **Perché non dare la password all'artigiano?** Perché la conoscerebbero in due e dovrebbe viaggiare su un canale qualunque. Con il link la sceglie solo lui, ed è la pratica comune dei servizi online.
- **E se qualcuno intercetta l'email?** Il link si usa una volta: se l'usasse un altro, l'artigiano troverebbe "link già usato" e lo direbbe al consorzio, che rimette a posto l'accesso assegnando subito una password nuova da riga di comando (`app.cli cambia-password`, che chiude anche le sessioni di chi è entrato). Se invece l'email si perde prima di essere usata, il consorzio manda un nuovo invito, che annulla il primo. Il link scade comunque in 72 ore, e in produzione la posta parte cifrata.
- **E se l'email non arriva?** L'artigiano esiste comunque, e il sistema riprova da solo a mandarla per qualche minuto. Poi l'operatore può premere **Manda un nuovo invito**, dalla pagina dopo la creazione o dalla scheda dell'artigiano.
- **E se l'artigiano dimentica la password?** Oggi la rimette un operatore (R-29); il recupero password per email è in roadmap e potrà usare lo stesso meccanismo del link.
- **Che cosa serve per la produzione?** Un server di posta: quello del dominio del consorzio o un servizio europeo di email transazionali. Poi le impostazioni della posta e dell'invito nel file di configurazione (sono elencate in `backend/README.md`, In produzione) e i record SPF, DKIM e DMARC sul dominio. L'applicazione rifiuta di partire con la posta non cifrata o senza il mittente.

## Se qualcosa non va

| Che cosa vedi | Che cosa fare |
|---|---|
| In Mailpit non arriva niente dopo una decina di secondi | L'email la manda il worker: guarda le righe `[worker]` di `avvia.py`. Se Mailpit è spento (riepilogo di `avvia.py`: "Mailpit non è installato", una porta occupata o "Mailpit si è fermato"), sistemalo e riavvia; il worker riprova da solo per qualche minuto, oppure premi **Manda di nuovo l'invito**. |
| `avvia.py` dice "Mailpit non è installato" | `uv run python prepara.py`, poi riavvia. |
| Il link apre un indirizzo che non risponde | `URL_PUBBLICO_APP` in `backend/.env` non è l'indirizzo del frontend (in locale `http://localhost:5173`). |
| Il link dice subito "non è valido" | È già stato usato, è stato mandato un invito più nuovo, oppure `INVITI_SEGRETO` è cambiato dopo l'invio. Manda un nuovo invito. |
| La pagina dice "Questa finestra ha già un accesso" | Il link è stato aperto nella finestra dell'operatore. Usa quella in incognito, oppure premi **Esci e continua**. |
| **Email già registrata** | Quell'email c'è già in questo database: usane un'altra. |
| L'email di prova è sparita da Mailpit | Mailpit tiene le email in memoria e si svuota a ogni riavvio di `avvia.py`. |
