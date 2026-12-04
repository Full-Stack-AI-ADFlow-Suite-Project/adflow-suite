# Costituzione

Le regole che il codice rispetta: una violazione è un difetto. Valgono per ogni ciclo di sviluppo e cambiano solo con una decisione nel [registro](ADR.md). Il codice le cita per sezione ("constitution §2"). Lo stato di ogni rotta e job (MVP, congelato, fuori MVP) è in [`../architettura.md`](../architettura.md); che cosa fa il prodotto e le regole R-xx in [`../prodotto.md`](../prodotto.md).

## 1. Invarianti del prodotto
1. Si pubblica solo un post `approvato`; si approva solo la campagna intera: tutti i suoi post `da_approvare`. Dopo l'approvazione, la versione che l'operatore scrive o cambia su un post (R-16) nasce approvata da lui.
2. Niente si cancella: versioni di post e foto, decisioni, campagne respinte o scadute restano.
3. La foto originale non si modifica e non si perde mai: la sistemazione (R-42) lavora su una copia.
4. Generazione e rigenerazioni usano `campagna.profilo_snapshot`, mai il profilo corrente.
5. In campagna `attiva` o `sospesa` si interviene sul singolo post solo se è `approvato` ed esce tra almeno 15 minuti: modifica a mano, cambia foto, sposta, annulla (R-16); un post `fallito` si riprogramma. Dopo l'approvazione nessuna AI. Sulla campagna si sospende, si riattiva o si annulla.
6. Ogni versione di un post, scritta dall'AI o dall'operatore, ha un autore e passa il validatore; una modifica a mano con un blocco non si salva.
7. Pubblicazione idempotente: il tentativo si registra prima di chiamare il social; al massimo un `ok` per post.
8. Gli stati cambiano solo nel modulo proprietario e solo con `verifica_transizione()` (transizioni in architettura §2).
9. Nella stessa campagna una foto non esce due volte sullo stesso canale.
10. Il piano di una campagna ha, per ogni canale, esattamente i post chiesti: quelli che le foto non coprono hanno un'immagine AI (R-28).
11. In revisione un post non si toglie: si sistema. I post di una campagna calano solo con un canale tolto, con la scadenza o, dopo l'approvazione, con l'annullamento di un post (R-16, R-33).

## 2. Architettura
Monolite a moduli + worker: stesso codice Python, un database, una catena di migrazioni Alembic. Nessun servizio nuovo.

```
backend/app/  main.py · worker.py · cli.py · tabelle.py            (composizione)
backend/app/core/  config.py · db.py · coda.py · security.py · transizioni.py · errori.py · orologio.py
                   eventi_sicurezza.py · limite_login.py · limite_richiesta.py · log_jsonl.py
                   protezione_csrf.py · tracciamento_richieste.py · intestazioni_sicurezza.py
                   percorsi.py · testi.py
backend/app/adapters/  ai/ · social/ · email/ · archivio/
backend/app/moduli/<modulo>/  router.py · service.py · models.py · schemas.py · domain.py · jobs.py   (solo quelli che servono)
backend/alembic/
backend/  requirements.txt · requirements-dev.txt · .env.example · alembic.ini · pytest.ini
backend/tests/  conftest.py · moduli/<modulo>/ (con fabbrica.py) · adapters/ · percorsi/ · test_confini.py
frontend/src/  api/<modulo>.ts · api/esempi/ · auth.tsx · pages/{artigiano,operatore}/ · components/
```

Ordine dei moduli: `accesso`, `notifiche`, `artigiani`, `campagne`, `contenuti`, `revisione`, `pubblicazione`.

1. Un modulo importa da un altro modulo solo `service` (e gli schemi che restituisce), e solo se l'altro lo **precede**. Mai `models`, `router`, `jobs` altrui. Ciò che un service altrui restituisce si legge, non si modifica.
2. Dentro il modulo: `router.py` e `jobs.py` chiamano `service.py`, che usa `core` e `adapters`. Nessuna logica di business nei router né nei job.
3. Tra moduli solo `ForeignKey`; `relationship()` solo dentro il modulo.
4. Lo stato della campagna cambia solo in `campagne.service.cambia_stato()`, quello del post solo in `contenuti.service`. Stati, transizioni e valori ammessi stanno nel `domain.py` del modulo proprietario, senza copie.
5. Verso un modulo successivo solo con `core.coda.accoda(nome, …)`.
6. I service non fanno `commit`: la sessione la apre e la chiude il router o il job.
7. Un endpoint o job che usa più moduli vive nel modulo più avanti tra quelli che gli servono.
8. Solo la composizione conosce tutti i moduli.
9. Ogni servizio esterno (AI, social, email, archivio) sta dietro un adattatore con un'implementazione finta.
10. I test preparano i dati di un altro modulo con la sua `fabbrica.py`. `tests/test_confini.py` controlla gli import: deve restare verde.

## 3. Sicurezza
- Segreti solo in `backend/.env` (mai in git); ogni nuova variabile va in `.env.example` con un valore finto.
- Password con scrypt; cookie `adflow_sessione` httpOnly; nel database solo l'hash del token; la sessione scade dopo un periodo senza uso (R-29).
- Permessi controllati sul server a ogni richiesta: 401 senza sessione, 403 ruolo, 404 per risorse di un altro artigiano. L'admin passa dove passa l'operatore.
- Upload: controllo di tipo reale, peso e dimensioni; il nome del file lo genera il server.
- Il token della pagina Meta di prova solo in `backend/.env`; quando gli artigiani collegheranno i propri account, i loro permessi si cifrano (roadmap, Prima della produzione). Nessun dato personale o token nei log.
- Nei test nessuna chiamata reale ad AI, social o email.
- Una libreria nuova si dichiara nella PR (nome, motivo, licenza) ed entra in `backend/requirements.txt` (o in `requirements-dev.txt`, se serve solo allo sviluppo) nella PR che la usa.

## 4. Standard
- Dominio in italiano (tabelle, campi, funzioni, messaggi); termini tecnici in inglese.
- Python 3.11+, type hints, SQLAlchemy 2 (`Mapped`), Pydantic, `black`.
- Date in UTC (`timestamptz`); Europe/Rome solo per slot e scadenze.
- Errori API: `{"detail": "messaggio in italiano"}`; 401 / 403 / 404 / 409 stato non valido / 422 dati non validi / 413 richiesta troppo grande / 429 troppi tentativi di accesso.
- Frontend: TypeScript strict, Mantine, niente stato globale; i tipi di `api/<modulo>.ts` rispecchiano lo `schemas.py` del modulo.
- Test su PostgreSQL reale (`adflow_test`), mai SQLite; l'ora "adesso" si inietta (`core/orologio.py`).

## 5. Revisione
- Ogni PR passa i controlli di GitHub (`backend/README.md`, Comandi) ed è rivista da una persona diversa da chi l'ha scritta prima del merge; mai lavoro diretto su `main`.
- La PR che cambia composizione, `core/`, `alembic/`, `backend/requirements*.txt` o un `domain.py` lo dice nella descrizione: sono i file da cui dipende tutto il resto e vanno riletti con più attenzione.

## Come è nata

La costituzione è nata con il primo sprint dell'MVP (settembre 2026), quando cinque persone lavoravano in parallelo su moduli diversi: le regole di §2 servivano a non pestarsi i piedi, quelle di §1 a non perdere nulla di ciò che l'operatore decide. Durante gli sprint si sono aggiunte le regole sugli interventi dopo l'approvazione (§1.5, ADR-116), sulla pubblicazione al massimo una volta (§1.7, ADR-121) e sulla sicurezza dell'accesso (§3). Il §5 aveva un referente dei file comuni e un admin che univa le PR: con il riordino (ADR-127) diventa la regola generale di revisione. Il testo del 5/11/2026 è in `../archivio/prima-del-riordino/docs/agenti/constitution.md`.
