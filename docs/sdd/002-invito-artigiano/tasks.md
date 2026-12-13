# Ciclo 002 · Invito dell'artigiano · i task

**Stato: in prova sul branch `demo-fix`** (dal 7 dicembre 2026). La storia del lavoro, commit per commit. Il branch resta separato da `main` per una settimana di prove; poi si porta su `main` con una PR.

| | Task | Commit |
|---|---|---|
| ☑ | Invito per email con link firmato, mandato dal worker; pagina `/attiva`; adattatore SMTP con cifratura e credenziali; `prova-email`; controlli di produzione | `feat: invita il nuovo artigiano per email con un link di attivazione` |
| ☑ | `allinea.py` diventa `prepara.py`, che crea i database e scarica Mailpit; `avvia.py` avvia Mailpit | `feat: rinomina allinea.py in prepara.py, che crea i database e installa Mailpit` |
| ☑ | Database da demo con admin e operatore pronti | `feat: crea un database da demo con admin e operatore pronti` |
| ☑ | ADR-128, documenti, guida della demo e questo ciclo, scritto come storia, con la revisione | `docs: registra l'ADR-128, il ciclo 002 e la guida della demo dell'invito` |
| ☐ | Prove della settimana sul branch, poi PR verso `main` con il changelog rigenerato | — |

Il lavoro è stato fatto in più passi lo stesso giorno, con una revisione indipendente in mezzo ([`revisione.md`](revisione.md)); prima della pubblicazione del branch i commit sono stati riordinati per argomento, e le correzioni della revisione stanno nei commit qui sopra.

Ogni task è stato verificato con la suite del backend, black, lint e build del frontend e una prova completa nel browser: database nuovo, API, worker, frontend e Mailpit veri, con Playwright.
