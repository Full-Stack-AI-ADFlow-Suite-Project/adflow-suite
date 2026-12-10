# AdFlow Suite

Prepara e pubblica le campagne social delle botteghe di un consorzio di artigiani. L'artigiano descrive la bottega una volta e carica le foto; l'AI analizza le foto, scrive il piano e i testi e crea le immagini che mancano; un operatore del consorzio rivede, sistema e approva; il sistema pubblica su Facebook e Instagram alle date del piano.

Il progetto è nato come lavoro di fine tirocinio Full Stack AI, costruito con lo sviluppo guidato da specifiche e con agenti AI. L'MVP com'è stato consegnato è il tag `v0.1.0-mvp`; il repository è poi stato riordinato come base per lo sviluppo futuro (ADR-127). Non è in produzione: pubblica su una sola pagina Meta di prova e ciò che manca per un'esposizione pubblica è nella [roadmap](docs/roadmap.md).

**Stack**: Python 3.11, FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL 16, Procrastinate (coda e job dentro PostgreSQL), LiteLLM, API di Meta; React, TypeScript, Vite, Mantine.

## Si parte da qui

Si installano a mano, una volta: [uv](https://docs.astral.sh/uv/getting-started/installation/), PostgreSQL 16 (acceso, con un utente che può creare database) e Node 22+. Tutto il resto lo prepara `prepara.py`: Python 3.11, le dipendenze, i database, Mailpit per la posta locale. Dalla radice, la prima volta e ogni volta che riapri il progetto:

```bash
uv run python prepara.py
```

- **Che cosa fa.** Aggiorna `main` (mai il branch di lavoro né le modifiche non salvate), installa le dipendenze cambiate, scarica Mailpit in `.strumenti/` se manca (versione fissa, impronta SHA-256 verificata), crea i database `adflow` e `adflow_test` se mancano, li porta all'ultima migrazione e installa le dipendenze del frontend se mancano.
- **Solo lo stato.** `--stato` mostra branch, ambiente e migrazione senza toccare nulla.
- **In VS Code.** È il task predefinito (**Ctrl+Shift+B**, su macOS ⇧⌘B).
- **La prima volta.** `prepara.py` crea `.venv`, installa le dipendenze e l'hook di `pre-commit`, copia `backend/.env.example` in `backend/.env` e si ferma: si mettono utente e password di PostgreSQL in `DATABASE_URL` e `DATABASE_URL_TEST` (ed eventualmente le chiavi di AI e Meta) e si rilancia. Al secondo giro crea i database e li migra; poi `avvia.py` parte.

I comandi sono gli stessi su Windows, macOS e Linux e si lanciano uno alla volta.

```bash
uv run python avvia.py
```

- **Che cosa avvia.** API, worker, frontend e Mailpit (la posta locale, http://localhost:8025) insieme; Ctrl+C li ferma. Mailpit parte solo se `SMTP_HOST` è questa macchina. Prima di partire controlla che PostgreSQL risponda e che non ci sia già un altro `avvia.py`, poi aspetta l'API (`✓ API pronta`).
- **I log.** Log e registro degli avvii stanno in `logs/` (non versionata): `app_runtime.log` (ruota a 5 MB) e `registro_avvii.log` (una riga per avvio e per arresto, con PID e motivo). `--no-log` non scrive nulla.

## Per chi rivede il progetto

**Provarlo in 10 minuti.**
1. Prepara l'ambiente con `prepara.py` (sopra).
2. Da `backend/`, lancia `uv run python -m app.cli seed`: chiede a terminale le password e crea `artigiano@example.com`, `operatore@example.com` e `admin@example.com`.
3. Dalla radice, lancia `uv run python avvia.py`.
4. Apri http://localhost:5173. Con i valori predefiniti AI e social sono finti (`AI_PROVIDER=finto`, `SOCIAL_PROVIDER=finto`): il flusso completo gira senza chiavi e senza rete.
5. Entra come artigiano, crea una campagna con qualche foto e inviala; entra come operatore, rivedi e approva.

Il percorso completo della demo, con AI e Meta veri, è in [`backend/README.md`](backend/README.md).

**I controlli.** Da `backend/`: `uv run pytest`, circa 4.000 test in 5 minuti, su PostgreSQL vero e senza rete, poi `uv run black --check .`. Da `frontend/`: `npm run lint` e `npm run build`. GitHub li rilancia a ogni PR.

**Dove guardare per primo.**
- [`docs/architettura.md`](docs/architettura.md): la sezione In breve e §6, i contratti tra moduli.
- `backend/app/core/`: la base comune.
- `backend/app/moduli/revisione/`: un modulo intero, da `router.py` a `service.py` e `jobs.py`.
- `backend/tests/test_confini.py`: le regole di import, controllate dai test.
- `backend/tests/percorsi/test_percorso_base.py`: il flusso da capo a fondo.
- `backend/app/adapters/ai/`: l'interfaccia, il finto e LiteLLM.

**Scelte fatte di proposito**, con la decisione che le spiega in [`docs/decisioni.md`](docs/decisioni.md):
- **Codice e dominio in italiano** (tabelle, funzioni, messaggi), termini tecnici in inglese: il team e il cliente sono italiani (costituzione §4).
- **Un monolite con la coda dentro PostgreSQL**, niente Redis né microservizi: un solo deploy (ADR 01, 03).
- **Sessione lato server con cookie httpOnly** invece di JWT (05).
- **Test solo su PostgreSQL reale**, mai SQLite. Il database dei test deve chiamarsi `adflow_test`, così la suite non svuota per sbaglio quello dell'applicazione (11).
- **Pubblicazione al massimo una volta**: dopo un esito sconosciuto il post resta `fallito` e lo riprogramma l'operatore, invece di rischiare un doppione (13, 121).
- **Codice congelato invece che cancellato**: le parti fuori dall'MVP restano, testate, con un commento che comincia con "Congelato" (114).
- **Nessun tetto di spesa AI nel codice**: ogni chiamata registra il costo (R-44), il tetto è nella roadmap.

**Limiti noti e debito tecnico**: nella [roadmap](docs/roadmap.md), sezioni Limiti noti e Debito tecnico.

## Dove si trova che cosa

| Dove | Che cosa ci trovi |
|---|---|
| [`docs/architettura.md`](docs/architettura.md) | Com'è fatto: moduli, dati, API, job, adattatori, contratti tra moduli, base comune |
| [`docs/prodotto.md`](docs/prodotto.md) | Che cosa fa: flusso, ruoli, regole R-xx e criteri di accettazione CA-xx |
| [`docs/decisioni.md`](docs/decisioni.md) | Le decisioni in vigore, con il perché |
| [`docs/roadmap.md`](docs/roadmap.md) | Che cosa manca: funzioni fuori dall'MVP, produzione, limiti noti, debito tecnico, idee |
| [`docs/sicurezza.md`](docs/sicurezza.md) | Le difese, come si verificano, che cosa manca |
| [`docs/design.md`](docs/design.md) | La guida visiva dell'interfaccia |
| [`docs/sdd/`](docs/sdd/LEGGIMI.md) | Il processo spec-driven: costituzione, registro delle decisioni, i cicli di sviluppo (il primo è l'MVP) |
| [`docs/cliente/`](docs/cliente/LEGGIMI.md) | Proposta tecnica, pitch, studio economico, costi da dire in demo, presentazione della demo e questionario per l'artigiano |
| [`docs/registro-demo-fix.md`](docs/registro-demo-fix.md) | Il registro del lavoro sul branch `demo-fix`, dal 7 al 15 dicembre 2026, prima della PR |
| [`docs/archivio/`](docs/archivio/LEGGIMI.md) | La storia: brief, QA, simulazione di accettazione, testi completi, branch chiusi, i documenti com'erano prima del riordino |
| [`backend/README.md`](backend/README.md) | Comandi del backend, prove a mano, dati e percorso della demo, Meta, produzione |
| [`frontend/README.md`](frontend/README.md) | Avvio del frontend, dati di esempio, struttura |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Come si lavora: branch, commit, PR, controlli |
| [`AGENTS.md`](AGENTS.md) | Le regole per gli agenti AI che lavorano sul repository |
| [`CHANGELOG.md`](CHANGELOG.md) | Le versioni; la sezione "Non rilasciato" si genera dai commit con `scripts/aggiorna_changelog.py` |
