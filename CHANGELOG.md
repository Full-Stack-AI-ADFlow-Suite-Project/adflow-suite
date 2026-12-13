# Changelog

Le versioni di AdFlow Suite, dalla più recente. Ogni versione è un tag git. La sezione "Non rilasciato" si genera dai messaggi dei commit con `uv run python scripts/aggiorna_changelog.py` e una PR non passa i controlli se non è aggiornata; al rilascio `--rilascia X.Y.Z` le dà numero e data, poi si fa il tag. Le sezioni delle versioni si possono ritoccare a mano. Il dettaglio di ogni modifica è nella storia dei commit e delle PR; le decisioni sono nel registro `docs/sdd/ADR.md`.

## Non rilasciato

### Documentazione
- Correggi nel registro come demo-fix entra in main.

## 0.3.0 · 13 dicembre 2026 · Demo

Le correzioni per la demo, dal 7 al 13 dicembre 2026, raccontate giorno per giorno in `docs/registro-demo-fix.md`: invito dell'artigiano per email (ADR-128), ritocchi nati provando la demo (ADR-129), costo delle immagini a token (ADR-130), orari e chiusure (R-51, ADR-131), profilo a 8 passi (ADR-132), costo dei testi di Sonnet, presentazione della demo e questionario per l'artigiano. Dopo questa versione il codice è fermo; resta da sistemare la presentazione della demo.

### Funzioni
- Genera la sezione Non rilasciato del changelog dai commit.
- Invita il nuovo artigiano per email con un link di attivazione.
- Rinomina allinea.py in prepara.py, che crea i database e installa Mailpit.
- Crea un database da demo con admin e operatore pronti.
- Barra di avanzamento della generazione, un solo avviso sulle immagini AI e prompt dei post v5.
- Mostra nel profilo lo stato dei social letto dalle chiavi Meta.
- Calcola il costo delle immagini AI a token, con i prezzi di OpenRouter.
- Aggiungi orari strutturati e un post al mese su orari e chiusure.
- Porta il profilo a 8 passi e sposta le foto al mese in canali e frequenza.

### Correzioni
- Fissa opentelemetry-api alla 1.45.1.
- Mostra il messaggio del server sui 401 di login e sessione.
- Corregge i rilievi della revisione di orari e chiusure.
- Conta il costo di Sonnet quando LiteLLM risponde 0.
- Corregge i rilievi della revisione sul costo delle immagini e sui test.

### Documentazione
- Aggiunge CHANGELOG.md e workflow di aggiornamento automatico.
- Registra l'ADR-128, il ciclo 002 e la guida della demo dell'invito.
- Aggiungi la presentazione della demo in docs/cliente.
- Aggiungi lo script che genera la presentazione della demo.
- Aggiungi il questionario per l'artigiano in docs/cliente.
- Aggiungi il registro di demo-fix.
- Segna nel registro di demo-fix l'esito dei test del 10/12.
- Segna nel registro di demo-fix la chiusura delle PR #205 e #206.
- Riordina la presentazione della demo sulla traccia dell'esercitazione.
- Riscrivi il questionario per l'artigiano con più domande sui post e sul marketing.
- Aggiorna alla v6 i prompt citati nel generatore della presentazione.
- Rigenera la presentazione della demo a otto passi e prompt v6.
- Aggiunge orari e chiusure alla presentazione della demo.
- Porta al 13/12 la data dei contenuti della presentazione.
- Segna nel registro il ricalcolo del costo della campagna 2.
- Aggiorna i costi per la demo con il conto di OpenRouter e segna il pitch come superato.
- Completa la lista prima della PR e porta in roadmap le vecchie note degli orari.
- Segna in AGENTS.md che il codice è fermo dopo la demo.

### Manutenzione
- Togli l'ultimo ID di task da .env.example (ADR-127).
- Aggiorna backend/.env.example.

## 0.2.0 · 4 dicembre 2026 · Riordino

Il repository diventa la base per la revisione e lo sviluppo futuro (ADR-127). Nessun cambio di comportamento dell'applicazione.

### Documentazione
- Documenti per chi legge da fuori:
  - `docs/architettura.md` e `docs/prodotto.md`, che tengono le sezioni e gli ID citati dal codice;
  - `docs/decisioni.md`, le decisioni in vigore per tema;
  - `docs/roadmap.md`, con limiti noti, debito tecnico e idee;
  - `docs/sicurezza.md` e `docs/design.md`.
- Il processo spec-driven in `docs/sdd/`: costituzione, registro delle decisioni raccontato come storia, il ciclo `001-mvp/` con spec, plan e tasks come storia, e come si apre un ciclo nuovo.
- I documenti per il cliente in `docs/cliente/`.
- `README.md` con la sezione per chi rivede il progetto; `CONTRIBUTING.md` nuovo; `AGENTS.md` riscritto.
- In archivio:
  - le copie dei documenti prima del riordino (`prima-del-riordino/`);
  - i task degli sprint 3–5;
  - il report SAST e DAST;
  - lo script locale di avvio;
  - l'elenco dei branch chiusi con i loro tag (`branch.md`).

### Codice e strumenti
- `allinea.py` prepara solo l'ambiente e non legge più i documenti del processo. `--stato` mostra branch, ambiente e migrazione senza toccare nulla e distingue un database fermo su una migrazione di un altro branch.
- Dipendenze di sviluppo separate in `backend/requirements-dev.txt`: la CI la installa, e i test di proprietà con hypothesis ora girano anche lì.
- Tolti dal codice i riferimenti a task, corsie, sprint e brief: restano gli ID delle regole (R-xx), dei criteri (CA-xx) e delle decisioni (ADR). Il commento del codice congelato rimanda alla roadmap.
- I test dei percorsi hanno il nome della funzione che provano, non della corsia.
- `test_perimetro_mvp.py` passa in archivio: controllava che le funzioni tolte dall'MVP restassero tolte, e avrebbe bloccato chi le riattiva.
- Docstring sulle classi e funzioni pubbliche di `core/` che non l'avevano.
- Tolti gli strumenti di design AI (Impeccable, Devin), la loro configurazione e `PRODUCT.md`, un loro file; `DESIGN.md` resta come `docs/design.md`.
- Cambiano solo come testi, non come comportamento: le descrizioni delle rotte in `/docs` (vengono dalle docstring), una chiave di prova e un messaggio di asserzione nei test di accettazione.

## 0.1.0-mvp · 4 dicembre 2026 · MVP

L'MVP com'è stato consegnato: cinque sprint dal 25 settembre al 5 novembre 2026 e alcune modifiche mirate dopo. La storia è in `docs/sdd/001-mvp/`.

- Profilo della bottega e campagne con foto a gruppi.
- Generazione con AI vera (LiteLLM): analisi delle foto, piano editoriale, testi per canale con il validatore, immagini AI per i post senza foto.
- Revisione dell'operatore con interventi sul singolo post e richiesta all'artigiano; approvazione della campagna intera.
- Pubblicazione su Facebook e Instagram attraverso una pagina Meta di prova, al massimo una volta per post.
- Pagine dei due ruoli, archivio foto, calendario settimanale, storico dell'AI con i costi e i voti.
- Vetrina pubblica e pagina privacy.
- Simulazione di accettazione e correzione dei rilievi più gravi.
