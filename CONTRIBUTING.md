# Come si lavora su AdFlow Suite

Le regole per chi sviluppa. Le regole che il codice deve rispettare (invarianti, architettura, sicurezza, standard) sono nella costituzione, [`docs/sdd/constitution.md`](docs/sdd/constitution.md); qui c'è il modo di lavorare.

## Prima di cominciare

1. Dalla radice `uv run python prepara.py` (prima installazione e aggiornamenti: [README](README.md)).
2. Leggi [`docs/architettura.md`](docs/architettura.md), almeno la sezione In breve e §6.
3. Se il lavoro è grande (una funzione nuova, la riattivazione di una parte congelata, un cambio di architettura), apri un ciclo in [`docs/sdd/`](docs/sdd/LEGGIMI.md) prima del codice. Una correzione piccola è solo una PR.

## Branch e commit

- Si lavora su un branch `feature/<breve>` (o `fix/<breve>`), mai su `main`. Un lavoro, un branch, una PR.
- Commit in italiano all'imperativo, con il tipo davanti: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`. Per esempio `fix: rifiuta il byte NUL nei filtri dello storico AI`.
- L'hook di `pre-commit` (installato da `prepara.py`) toglie gli spazi in fondo alle righe e formatta il Python con black.

## La PR

- **I controlli devono essere verdi**:
  - da `backend/`: `uv run alembic upgrade head`, `uv run pytest`, `uv run black --check .`;
  - da `frontend/`: `npm run lint` e `npm run build`.

  GitHub li rilancia a ogni PR, con i probe di sicurezza (`.github/workflows/`).
- **Rivista da un'altra persona** prima del merge.
- **I file comuni si dichiarano**: se cambia la composizione (`main.py`, `worker.py`, `cli.py`, `tabelle.py`), `core/`, `alembic/`, `backend/requirements*.txt` o un `domain.py`, la descrizione lo dice. Sono i file da cui dipende tutto il resto.
- **Il changelog**: prima di aprire la PR (e dopo ogni `git merge origin/main`) `uv run python scripts/aggiorna_changelog.py` rigenera la sezione "Non rilasciato" di `CHANGELOG.md` dai messaggi dei commit; si fa commit del risultato. Il controllo `Changelog` della PR fallisce se non è aggiornata. Per questo i messaggi dei commit si scrivono pensando a chi legge il changelog.
- **Una libreria nuova** entra in `backend/requirements.txt` (o in `requirements-dev.txt`, se serve solo a test e sviluppo) con nome, motivo e licenza.
- **Una regola o una decisione che cambia** va nel registro [`docs/sdd/ADR.md`](docs/sdd/ADR.md) e in [`docs/decisioni.md`](docs/decisioni.md); una regola del prodotto anche in [`docs/prodotto.md`](docs/prodotto.md).

## I test

- Su PostgreSQL vero, nel database `adflow_test`, che la suite svuota e riporta all'ultima migrazione a ogni esecuzione. Mai SQLite.
- Nessuna chiamata reale ad AI, Meta o email: si usano gli adattatori finti.
- L'ora si inietta (`core/orologio.py`); i dati di un altro modulo si preparano con la sua `fabbrica.py`.
- Un criterio di accettazione nuovo ha un test con l'ID nel nome (`test_ca117_…`).
- `tests/test_confini.py` controlla che un modulo importi solo i `service` dei moduli che lo precedono: deve restare verde.

## I documenti

- I documenti di `docs/` descrivono il sistema com'è: chi cambia il comportamento aggiorna il documento nella stessa PR.
- Dopo aver scritto un documento si controlla che torni con ciò che vi è legato (altri documenti, codice, test).
- Nei documenti nuovi e nel codice non si scrivono i nomi degli autori.
- `docs/archivio/` è la storia: si aggiunge e non si modifica, salvo la mappa `LEGGIMI.md`.
