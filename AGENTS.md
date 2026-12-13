# AdFlow Suite · istruzioni per gli agenti

Monorepo: `backend/` (FastAPI + worker Procrastinate, PostgreSQL), `frontend/` (React + Vite + Mantine), `docs/`. Le regole per le persone sono in `CONTRIBUTING.md` e valgono anche per te; qui c'è ciò che serve in più a un agente.

## Stato

L'MVP è chiuso (tag `v0.1.0-mvp`) e il repository è stato riordinato come base per lo sviluppo futuro (ADR-127). Non esiste un "prossimo task": ogni lavoro nuovo è una scelta esplicita della persona. I lavori grandi seguono il processo spec-driven di `docs/sdd/` (un ciclo per cartella, `LEGGIMI.md` spiega come); le correzioni piccole sono una PR.

**Il codice è fermo dal 13/12/2026** (tag `v0.3.0`), dopo le correzioni per la demo raccontate in `docs/registro-demo-fix.md`. Resta da sistemare solo la presentazione della demo: si cambia in `docs/cliente/presentazione-demo/genera.js` e si rigenera, con commit `docs:` (`docs/cliente/presentazione-demo/LEGGIMI.md`). Ogni altra modifica, anche piccola, si fa solo se la persona la chiede.

## Come lavori

- Fai ciò che la persona chiede in chat, e solo quello. Non proporre lavori presi dalla documentazione, non cercare nella roadmap o nei task che cosa fare, non riprendere le note di una sessione precedente. Se vedi altro da fare, dillo in una riga e lascia scegliere.
- Se la richiesta non è chiara o manca un'informazione, fermati e chiedi. Non inventare requisiti.
- Un lavoro alla volta, su un branch `feature/<breve>` (o quello che la persona indica), mai su `main`.
- Il codice con un commento che comincia con "Congelato" è fermo al perimetro dell'MVP: non lo estendi e non lo togli senza richiesta. In parte è nascosto e si riattiva dalla roadmap (archivio della bottega, nota interna, togli canale, spunta, caroselli), in parte è attivo così com'è (notifiche agli operatori, email al catcher locale).
- I dati di un altro modulo si leggono solo dal suo `service.py` (architettura §6): niente SQL scritto a mano sulle sue tabelle e niente copie delle sue costanti.
- Una libreria nuova entra in `backend/requirements.txt` (o `requirements-dev.txt`, se serve solo a test e sviluppo) con nome, motivo e licenza.
- Nei test nessuna chiamata reale ad AI, Meta o email.
- Se cambi composizione, `core/`, `alembic/`, `backend/requirements*.txt` o un `domain.py`, scrivilo nella PR.
- Nei documenti nuovi o riscritti e nel codice non si scrivono i nomi degli autori; nei documenti vecchi restano come sono.
- In `docs/archivio/` si aggiunge e non si modifica ciò che c'è, salvo la mappa `LEGGIMI.md`. Prima di riscrivere un documento se ne copia l'originale in `docs/archivio/prima-del-riordino/` (con il suo percorso), se non c'è già.
- Dopo aver scritto o riscritto un documento, controlla che sia coerente con tutto ciò che vi è legato, nella storia e per il futuro (altri documenti, codice, test, archivio), e correggi dove serve.
- Commit in italiano all'imperativo: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`.

## La documentazione

Si consulta quando serve per capire il codice o il perché di una scelta; non dice che cosa fare. Il codice resta la fonte: dove un documento e il codice non tornano, vale il codice, e lo segnali.

| Dove | Che cosa ci trovi |
|---|---|
| `docs/architettura.md` | Moduli, dati, API e job con il loro stato, adattatori, §6 funzioni tra moduli, §7 `core/` e fixture dei test |
| `docs/prodotto.md` | Flusso, ruoli, regole R-xx e criteri CA-xx |
| `docs/decisioni.md`, `docs/sdd/ADR.md` | Le decisioni in vigore per tema; il registro in ordine di tempo, dove si scrive una decisione nuova |
| `docs/roadmap.md` | Fuori dall'MVP, prima della produzione, limiti noti, debito tecnico, idee |
| `docs/sicurezza.md`, `docs/design.md` | Le difese e come si verificano; la guida visiva |
| `docs/sdd/` | Costituzione (le regole che il codice rispetta) e i cicli di sviluppo |
| `backend/README.md` | Comandi, prove a mano, dati e percorso della demo, Meta, produzione |
| `docs/cliente/` | Proposta tecnica, pitch, studio economico, costi da dire in demo, presentazione della demo, questionario per l'artigiano: per il cliente, non per lo sviluppo |
| `docs/archivio/` | La storia (mappa in `LEGGIMI.md`); non fa testo |

## Comandi

Serve `uv`: `uv run` usa `.venv` senza attivarlo, così i comandi sono gli stessi su Windows, macOS e Linux. Si lanciano uno alla volta (`&&` non funziona in ogni shell).

Dalla radice:
- `uv run python prepara.py` prepara l'ambiente, anche la prima volta: aggiorna `main` senza toccare il lavoro in corso, crea `.venv`, installa le dipendenze di `backend/requirements-dev.txt`, copia `backend/.env.example` in `backend/.env`, porta il database all'ultima migrazione.
- `uv run python prepara.py --stato` mostra branch, ambiente e migrazione senza toccare nulla.

Da `backend/`:
- `uv run uvicorn app.main:app --reload` avvia l'API.
- Prima della PR: `uv run alembic upgrade head`, poi `uv run pytest`, poi `uv run black --check .`.

Da `frontend/`: `npm run lint` e `npm run build`.

Prima della PR, dalla radice: `uv run python scripts/aggiorna_changelog.py` rigenera la sezione "Non rilasciato" di `CHANGELOG.md` dai commit.

GitHub rilancia tutti i controlli a ogni PR (`.github/workflows/`).
