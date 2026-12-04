# Ciclo 001 · MVP · il piano tecnico

**Stato: chiuso** (5 novembre 2026). Questa pagina racconta come si è costruita l'architettura dell'MVP. La mappa del codice di oggi è [`../../architettura.md`](../../architettura.md), che tiene gli stessi numeri di sezione del piano (§1–§7).

## Le scelte di partenza

Il piano nasce il 25 settembre 2026 con le prime decisioni (ADR 01–14):
- un monolite a moduli di dominio più un worker, sullo stesso codice;
- PostgreSQL anche per la coda dei job (Procrastinate);
- AI e social dietro adattatori con un'implementazione finta;
- test su PostgreSQL reale.

L'obiettivo era che cinque persone potessero lavorare in parallelo su moduli diversi senza intralciarsi: da qui l'ordine dei moduli, la regola per cui un modulo usa solo quelli che lo precedono e solo dal loro `service.py`, e il test `test_confini.py` che lo verifica (costituzione §2).

## Come si è costruito

1. **Lo scheletro** (sprint 1). Prima i contratti: le firme delle funzioni tra moduli (§6) scritte e approvate prima del codice, i nomi dei job (§4), le tabelle con le migrazioni 001–006, gli stati nei `domain.py`, la coda e il worker con il tick di pubblicazione, il seed. Poi i moduli in parallelo, con AI e social finti. A metà sprint la migrazione 008 ha riallineato tabelle, stati e contratti al modello completo di inizio ottobre.
2. **Profilo, campagna e revisione** (sprint 2a e 2b). Le pagine Profilo e Campagna, la bozza modificabile, gli interventi sul post, le decisioni sulla campagna, le scadenze, le notifiche (migrazioni 009–011).
3. **L'MVP vero** (sprint 3). L'adattatore LiteLLM con i prompt versionati, le immagini AI, l'adattatore Meta con la pubblicazione reale su una pagina di prova, la sistemazione locale delle foto, l'indirizzo firmato delle foto per Instagram, il calendario, lo storico dell'AI (migrazioni 012–013), le pagine dei due ruoli. Il perimetro (ADR-114) ha congelato le parti fuori dall'MVP lasciandone il codice e i test.
4. **Il collaudo** (sprint 4 e 5). La simulazione di accettazione ha attaccato l'MVP come prima di una produzione: permessi, concorrenza, guasti, input estremi, intestazioni, prompt injection, carico. Ne sono usciti 44 rilievi; la corsia rapida ha corretto i più gravi:
   - la pubblicazione al massimo una volta, con il tentativo registrato prima della chiamata (migrazione 014, ADR-121);
   - approva, respingi e interventi atomici;
   - i guasti ordinati e il limite delle azioni AI;
   - le intestazioni di sicurezza e gli input estremi;
   - le dipendenze vulnerabili.

## Che cosa ha funzionato e che cosa no

- **I contratti prima del codice** hanno permesso il lavoro in parallelo; il riallineamento della 008 è costato, ma una volta sola.
- **Gli adattatori finti** hanno tenuto i test senza rete per tutto il progetto: oltre 4.000 test che girano in pochi minuti.
- **Il congelamento** invece della cancellazione ha salvato il lavoro fuori perimetro, ma ha lasciato nel codice parti nascoste da riattivare o togliere (roadmap).
- **Il collaudo** ha trovato problemi reali (pubblicazioni doppie possibili, corse tra operatori) che i test scritti per i criteri non coprivano.
- **Le PR della corsia rapida** sono state unite dopo i controlli e una revisione incrociata, senza la rilettura di un secondo sviluppatore: è uno dei motivi per cui la costituzione chiede ora una revisione di un'altra persona.

## Dove leggere

| Che cosa | Dove |
|---|---|
| L'architettura di oggi | [`../../architettura.md`](../../architettura.md) |
| Testo completo del piano al 5/11/2026 | `../../archivio/completi/plan.md` |
| Il piano corto prima del riordino | `../../archivio/prima-del-riordino/docs/agenti/plan.md` |
| API e job fuori dall'MVP | `../../archivio/fuori-mvp.md` |
| Piano, report e rilievi della simulazione di accettazione | `../../archivio/accettazione/` |
| I brief di ogni corsia | `../../archivio/brief/` |
