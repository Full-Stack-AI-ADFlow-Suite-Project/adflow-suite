# Ciclo 001 · MVP · i task

**Stato: chiuso** (5 novembre 2026). La storia del lavoro, sprint per sprint. Ogni riga segnata ☑ è completata e unita in `main`; il dettaglio di ogni task, con che cosa leggere, da che cosa dipendeva e quando era fatto, è nelle tabelle originali in archivio.

Il lavoro era diviso in **corsie**: una comune, per le fondamenta e la chiusura di ogni sprint, e una per area (accesso e artigiani, campagne e foto, contenuti e AI, revisione e pubblicazione, frontend), più le corsie aperte da una decisione (6–13). Ogni task aveva un ID `T<sprint>-<corsia><numero>`, per esempio T3-43, e diventava una PR.

## Gli sprint

| | Sprint | Che cosa ha portato | Task |
|---|---|---|---|
| ☑ | **1 · Scheletro che cammina** | Struttura, contratti tra moduli, tabelle e stati, coda e worker, seed; login, profilo, campagna, generazione, revisione e pubblicazione con AI e social finti; il percorso completo provato da capo a fondo | 28 |
| ☑ | **2a · Profilo e Campagna** | Le pagine Profilo (passi 1–9) e Campagna (passi 10–12), la bozza modificabile, l'archivio della bottega | 12 |
| ☑ | **2b · Revisione** | Interventi sul post, decisioni sulla campagna, scadenze, notifiche | 18 |
| ☑ | Follow-up degli sprint 1 e 2 | Sicurezza dell'accesso (issue #16–19), revisione del 9 ottobre (#39–41), limiti del piano (#44–45) | 8 |
| ☑ | **3 · MVP** | AI vera con LiteLLM, immagini AI, pubblicazione reale su Meta, sistemazione delle foto, calendario, nuovo artigiano, perimetro nel codice, proposta tecnica e pitch; poi le corsie 6–9: interventi dopo l'approvazione e richiesta all'artigiano, pagine dei due ruoli e archivio foto, interfaccia, richieste dopo la prova | 76 |
| ☑ | **4 · Simulazione di accettazione** | L'MVP attaccato come prima di una produzione: linea di base, permessi, concorrenza, guasti, input estremi, AI vera, carico; 44 rilievi, nessuna correzione | 9 |
| ☑ | **5 · Corsia rapida** | Le correzioni dei rilievi più gravi: pubblicazione al massimo una volta, operazioni atomiche, guasti ordinati, limite delle azioni AI, immagini AI, foto della demo, dipendenze, intestazioni, input estremi, contrasto | 12 |
| ☑ | Follow-up #17 | Proxy e cookie provati in locale con TLS vero | 1 |

In tutto 164 task completati.

## Che cosa è rimasto fuori

- **La corsia della presentazione** (P-01…P-06): la prova finale del percorso con AI e Meta veri, i dati e il video della demo, la proposta tecnica e il pitch allo stato finale, la prova generale. Aperta dopo la chiusura degli sprint, non è stata svolta. La prova del percorso con i servizi veri è nella [roadmap](../../roadmap.md); la proposta tecnica si rivede a parte (`../../cliente/`).
- **I limiti noti dello sprint 5**, trovati e non corretti: sono nella [roadmap](../../roadmap.md), sezione Limiti noti.
- **L'evidenza del follow-up #17 su uno staging vero**: nella roadmap, Prima della produzione.

## Dopo la chiusura

Fuori dagli sprint, una modifica alla volta:
- la vetrina pubblica e la pagina privacy (PR #170, ADR-124);
- le immagini AI dal profilo dell'attività (ADR-125);
- l'orologio di prova tolto e la pubblicazione immediata per le dimostrazioni (ADR-126, PR #202 e #203);
- lo studio economico;
- il riordino del repository (ADR-127).

## Dove leggere

| Che cosa | Dove |
|---|---|
| I task degli sprint 1, 2a e 2b | `../../archivio/tasks-sprint-1-2.md` |
| I task degli sprint 3, 4 e 5 e la corsia della presentazione | `../../archivio/tasks-sprint-3-5.md` |
| Il testo intero con le regole e le date degli sprint | `../../archivio/completi/tasks.md` |
| I brief delle corsie | `../../archivio/brief/` |
| Le evidenze di QA | `../../archivio/qa/` |
