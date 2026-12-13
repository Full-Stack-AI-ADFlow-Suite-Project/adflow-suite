# Il processo di sviluppo (SDD)

AdFlow Suite è stato costruito con lo sviluppo guidato da specifiche (spec-driven development): prima si scrive che cosa deve fare il prodotto, poi come costruirlo, poi i task, e il codice segue. Questa cartella contiene il processo: le regole comuni, il registro delle decisioni e un ciclo di lavoro per cartella.

Chi vuole solo capire il sistema com'è oggi ha bisogno di questa cartella solo per la costituzione, che il codice cita spesso; per il resto bastano [`../architettura.md`](../architettura.md), [`../prodotto.md`](../prodotto.md), [`../decisioni.md`](../decisioni.md) e [`../roadmap.md`](../roadmap.md).

## Che cosa c'è

| File | Che cosa | Come si usa |
|---|---|---|
| [`constitution.md`](constitution.md) | Le regole che il codice rispetta | Valgono per ogni ciclo; cambiano solo con una decisione nel registro |
| [`ADR.md`](ADR.md) | Il registro delle decisioni, in ordine di tempo | Ogni decisione nuova è una riga in fondo, con il numero successivo |
| `001-mvp/` | Il primo ciclo: l'MVP, da settembre a novembre 2026 | È storia: spec, plan e tasks raccontano com'è andata, tutto chiuso |
| `002-invito-artigiano/` | L'invito dell'artigiano per email al posto della password provvisoria (ADR-128), dicembre 2026 | Scritto come storia; in prova sul branch `demo-fix` prima di andare su `main` |

## Un ciclo

Un ciclo è un lavoro che merita una specifica: una funzione nuova, la riattivazione di una parte congelata, un cambio di architettura. Le correzioni piccole non hanno bisogno di un ciclo: bastano una PR e, se cambiano una regola, la riga nel registro.

Ogni ciclo ha la sua cartella `NNN-<nome>/`, numerata in ordine, con tre file:

1. **`spec.md`**: che cosa deve fare, per chi e perché; le regole nuove o cambiate con il loro ID (R-xx e CA-xx, dopo gli ultimi usati: oggi R-51 e CA-122), ciascuno verificabile da un test che porta l'ID nel nome (`test_ca122_…`).
2. **`plan.md`**: come si costruisce. Moduli toccati, tabelle e migrazioni, rotte, job, funzioni tra moduli (`../architettura.md` §6), rischi e le decisioni prese, che vanno anche nel registro.
3. **`tasks.md`**: i task in ordine, ciascuno con che cosa tocca, da che cosa dipende e quando è fatto. Un task è una PR.

Quando il ciclo è chiuso:
- regole e criteri entrano in `../prodotto.md`;
- architettura, decisioni e roadmap si aggiornano;
- spec, plan e tasks del ciclo si riscrivono come storia, come in `001-mvp/`.

I documenti fuori da `sdd/` descrivono sempre il sistema com'è; quelli dentro raccontano come ci si è arrivati.

## Il prossimo ciclo

La cartella del prossimo ciclo è `003-<nome>/`; le regole nuove partono da R-51 e i criteri da CA-122. La roadmap elenca ciò che si può scegliere; in archivio, `branch.md` elenca il lavoro già iniziato e mai unito, come il ritocco delle foto. Prima di scrivere la specifica conviene rileggere la costituzione e le decisioni del tema.

## Com'era

Durante l'MVP questa cartella si chiamava `docs/agenti/` e conteneva costituzione, spec, plan e tasks di tutto il progetto, con i brief di ogni corsia. Il riordino (ADR-127) l'ha divisa: le versioni vive sono diventate `architettura.md` e `prodotto.md`, la storia è in `001-mvp/`, i testi di prima sono in `../archivio/prima-del-riordino/docs/agenti/`.
