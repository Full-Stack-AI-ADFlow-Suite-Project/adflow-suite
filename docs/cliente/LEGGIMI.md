# Documenti per il cliente

I documenti scritti per il consorzio, non per chi sviluppa: descrivono il prodotto, i costi e la proposta con il linguaggio del cliente. Per capire il codice servono gli altri documenti di `docs/` (mappa nel [README](../../README.md)).

| Documento | Che cosa | Stato |
|---|---|---|
| [`proposta-tecnica.md`](proposta-tecnica.md) | La proposta per il consorzio: analisi dei requisiti, architettura e piano con costi e tempi | Versione 1.0 del 30/10/2026, da rivedere: date, ore e costi sono quelli di allora |
| [`pitch.md`](pitch.md) | La scaletta della presentazione dell'MVP del 6/11/2026, con le prove cronometrate | Storico, superato dalla presentazione della demo: numeri e modelli sono quelli del 6/11. Le slide sono in `../archivio/pagine/AdFlow-pitch.html` |
| [`studio-economico.md`](studio-economico.md) | La valutazione economica per decidere se portare il software in produzione: costi, prezzo, rientro, rischi | Del 7/11/2026, sul codice di allora |
| [`costi-per-la-demo.md`](costi-per-la-demo.md) | Che cosa dire in demo su costi di esercizio e abbonamento, con i numeri per le domande | Del 7/12/2026, con i numeri dell'AI del 13/12/2026 presi dal conto di OpenRouter; provvisorio fino allo studio sui costi reali in produzione |
| [`presentazione-demo.pptx`](presentazione-demo.pptx) | La presentazione breve che apre la demo: la richiesta del cliente, le scelte (profilo, campagna, approvazione umana, AI sotto controllo), AdFlow come web service, scelte tecnologiche e particolarità, prospettive di sviluppo; con le note del relatore. Si genera con lo script di [`presentazione-demo/`](presentazione-demo/LEGGIMI.md) | Rigenerata il 13/12/2026, sul codice di allora; i prezzi delle prospettive sono indicativi, da verificare |
| [`questionario-artigiano.pdf`](questionario-artigiano.pdf) | Il questionario da dare all'artigiano dopo che ha visto i post: 22 domande in otto aree (presenza sui social, profilo, post, immagini, piano di marketing, regolarità, fiducia, valore e prezzo). Come si usa, come si leggono le risposte e come si cambia: [`questionario-artigiano/`](questionario-artigiano/LEGGIMI.md) | Del 12/12/2026 |

La proposta tecnica e il pitch sono rimasti com'erano prima del riordino (ADR-127); nel pitch sono stati corretti solo i link, perché funzionino dal nuovo posto, e il 13/12/2026 i passi del profilo (ADR-132). I percorsi scritti nel testo sono quelli di allora. Per ritrovarli:
- `docs/agenti/spec.md` oggi è `docs/prodotto.md`;
- `docs/agenti/plan.md` è `docs/architettura.md`;
- `docs/agenti/constitution.md` è `docs/sdd/constitution.md`;
- `docs/agenti/tasks.md` è `docs/archivio/tasks-sprint-3-5.md`;
- `docs/ROADMAP.md` è `docs/roadmap.md`;
- `docs/proposta-tecnica.md` e `docs/pitch.md` sono in questa cartella.
