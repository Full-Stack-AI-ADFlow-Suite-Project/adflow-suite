# Branch chiusi

I branch che non sono entrati in `main` e sono stati chiusi. Di ognuno resta un tag `archivio/<nome>` sull'ultimo commit: il lavoro non si perde e si riprende con `git switch -c <nuovo-branch> <tag>`. Qui sono elencati tutti i tag d'archivio, compresi quelli nati prima del riordino. ADR-127.

Situazione al 4 dicembre 2026. Nella colonna "Sul remoto", *sì* vuol dire che il tag è già pubblicato su GitHub, *no* che esiste solo nella copia locale da cui è stato creato.

## I tag

| Tag | Commit | Data | Branch di origine | Che cosa contiene | Sul remoto |
|---|---|---|---|---|---|
| `v0.1.0-mvp` | `915493f` | 4/12/2026 | `feature/studio-economico` | Non è un tag d'archivio: segna l'MVP come consegnato, cioè `main` al merge della PR #203 più lo studio economico (`docs/studio-economico.md`). Il commit è entrato nel branch del riordino | no |
| `archivio/T3-43-nil87ai` | `bc8ca1f` | 15/10/2026 | — | Lo script `backend/scripts/pubblica_reale.py` e la proposta `docs/agenti/pubblicazione-reale.md` della prima pubblicazione reale su Meta (T3-43). La pubblicazione è poi entrata in `main` per un'altra strada | no |
| `archivio/pr-189-profili-prove-reali` | `6f72aaa` | 6/11/2026 | PR #189 | `docs/prove-reali/`: profili di botteghe inventati e l'elenco delle foto da raccogliere per provare l'MVP con dati realistici | sì |
| `archivio/ritocco-foto` | `dd762e2` | 9/11/2026 | `feature/ritocco-foto` e `worktree-ritocco-locale-supportato-ai` (stesso commit) | Lo studio e il piano del ritocco delle foto: `docs/ritocco-locale-supportato-ai.md` e `docs/ritocco-corsia.md`, dove sono definiti gli ID RT-xx | no |
| `archivio/ritocco/ondata-a` | `3e2cfca` | 9/11/2026 | `ritocco/ondata-a` | Il piano più la prima ondata: le colonne del ritocco con la migrazione `015_ritocco_foto` (RT-05) | sì |
| `archivio/ritocco/ondata-b` | `7ad87c5` | 9/11/2026 | `ritocco/ondata-b` | Ondata a più la seconda: render delle foto come file derivati, pubblicati dal file e mostrati come escono (RT-06…RT-08), test dei componenti del frontend con Vitest, Testing Library e MSW (RT-09), test end-to-end in CI (RT-10) | sì |
| `archivio/ritocco/ondata-c` | `d0fbe08` | 9/11/2026 | `ritocco/ondata-c` | Ondata b più la terza, fino alle zone di privacy oscurate (RT-18) | sì |
| `archivio/ritocco/ondata-d` | `bf3a8da` | 9/11/2026 | `ritocco/ondata-d` | Ondata c più la quarta, fino al ricalcolo locale del ritocco delle foto già analizzate (RT-27) | sì |
| `archivio/ritocco/ondata-e` | `1e238d8` | 10/11/2026 | `ritocco/ondata-e` | Ondata d più l'ultima: lo strumento `prova-ritocco` (RT-32), il percorso end-to-end e README, spec e plan riallineati (RT-33) | sì |
| `archivio/fotoritocco` | `1e238d8` | 10/11/2026 | — | Lo stesso commit di `archivio/ritocco/ondata-e` | sì |
| `archivio/ritocco-modifiche-locali` | `5d4d048` | 4/12/2026 | `archivio/ritocco-modifiche-locali` | Ondata e più le modifiche rimaste non salvate nel worktree del ritocco (`cli.py`, `preanalisi.py`, `prova_ritocco.py`, lo script `backend/scripts/prova_ritocco_isolata.py` e un test). È il punto più avanzato del ritocco | no |
| `archivio/automazione-changelog` | `4596f09` | 14/11/2026 | `feature/automazione-changelog` (su GitHub) | `CHANGELOG.md`, lo script `scripts/aggiorna_changelog.py` e il workflow `.github/workflows/aggiorna-changelog.yml`, che lo aggiorna da solo | no |

## Il ritocco delle foto

I nove tag del ritocco sono una sola catena: ogni tag contiene il precedente, dallo studio (`archivio/ritocco-foto`) al punto più avanzato (`archivio/ritocco-modifiche-locali`). Partono tutti da `24885fa` (5/11/2026) e arrivano a 44 commit e 130 file, con circa 17.800 righe aggiunte.

L'implementazione tocca anche:
- `backend/requirements.txt`;
- `backend/requirements-accettazione.txt`;
- i workflow di GitHub (`backend.yml` e `frontend.yml`, più un `e2e.yml` nuovo).

In `main` il ritocco resta "da costruire" (`docs/ROADMAP.md`). Le decisioni sul ritocco dell'MVP (41, 43, 100) sono superate dal perimetro dell'ADR-114 e si leggono in `docs/archivio/completi/ADR.md`.

Per riprenderlo:
1. Si parte da `archivio/ritocco-modifiche-locali` e si porta su `main`.
2. La migrazione `015_ritocco_foto` presuppone che `main` arrivi alla 014: oggi è così, ma se nel frattempo `main` ha avuto altre migrazioni va rinumerata.
3. Gli ID RT-xx vanno ricondotti alle regole e ai criteri del prodotto.

## Che cosa manca

- Il branch `feature/automazione-changelog` esiste ancora su GitHub: chiuderlo richiede un push.
- I tag con *no* nella colonna "Sul remoto" vanno pubblicati su GitHub: anche questo richiede un push.
- Il contenuto di `archivio/automazione-changelog` è un punto di partenza per il `CHANGELOG.md` del riordino.
- Il frontend di `main` non ha test dei componenti: quelli con Vitest dell'ondata b (RT-09) si possono riprendere anche senza il ritocco.
