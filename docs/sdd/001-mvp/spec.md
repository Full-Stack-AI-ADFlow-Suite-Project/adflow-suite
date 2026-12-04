# Ciclo 001 · MVP · la specifica

**Stato: chiuso** (5 novembre 2026). Questa pagina racconta com'è nata e com'è cambiata la specifica dell'MVP. La specifica viva, cioè le regole e i criteri che il codice rispetta oggi, è [`../../prodotto.md`](../../prodotto.md).

## Il problema

I consorzi di artigiani vogliono che le loro botteghe abbiano una presenza costante sui social, ma gli artigiani non hanno il tempo di scrivere i post e il consorzio non può farlo a mano per tutti. L'idea: l'artigiano descrive la bottega una volta e carica le foto di una campagna; l'AI scrive il piano e i testi; un operatore del consorzio rivede, sistema e approva; il sistema pubblica alle date giuste.

## Com'è cresciuta

1. **Le note sul flusso** (fine settembre 2026). Prima della specifica c'erano le note sul flusso, nelle versioni 4.1–4.4, con le decisioni di prodotto D-xx (tipo di prodotto nel form, foto reali analizzate dall'AI, pubblicazione automatica, pagina social dell'artigiano). Sono in `../../archivio/appunti/`.
2. **La specifica a regole e criteri** (fine settembre – inizio ottobre). Ogni regola ha un ID R-xx con i suoi numeri; ogni criterio di accettazione un ID CA-xx e un test che porta l'ID nel nome. Il flusso è diviso in profilo, campagna, generazione, revisione e pubblicazione, con ciò che vede ogni ruolo.
3. **Il modello completo** (6–7 ottobre, ADR 52–112). Piano editoriale a uscite, scheda per canale, validatore a due livelli, interventi in revisione, scadenza morbida, pagine dei due ruoli.
4. **Il perimetro dell'MVP** (13 ottobre, ADR-114). Con la consegna fissata, parte della specifica è uscita dall'MVP: il ritocco AI delle foto, i minimi di foto, le immagini AI su richiesta, le cartoline, la spunta e la nota interna, le metriche. Le regole tolte sono in `../../archivio/fuori-mvp.md`; quelle con il codice già scritto sono rimaste congelate.
5. **Le aggiunte dopo il perimetro** (16–28 ottobre, ADR 116–119):
   - gli interventi dopo l'approvazione e la richiesta all'artigiano (R-16, R-46);
   - le pagine dei due ruoli, l'archivio foto e il calendario settimanale (R-38, R-47, R-48);
   - le richieste nate provando l'MVP: Rigenera immagine, Cambia immagine, lo storico dell'AI (R-49, R-50).
6. **La versione corta** (5 novembre, ADR-122). A sprint chiusi la specifica è stata ridotta a una pagina con gli stessi ID e gli stessi numeri di sezione; il testo completo è in `../../archivio/completi/spec.md`.

## Com'è finita

Alla chiusura la specifica conta 42 righe di regole (R-01…R-50, con alcune unite e alcune tolte dal perimetro) e i criteri da CA-01 a CA-116. Nei test ci sono circa 100 criteri con il loro `test_caNN`. Tre criteri riguardano parti congelate e restano verdi: CA-23, CA-53 e CA-65.

Dopo la chiusura ci sono state due modifiche mirate: R-43, con le immagini AI che nascono dall'attività del profilo (ADR-125), e l'orologio di prova tolto, per cui l'ora è sempre quella vera (ADR-126).

## Dove leggere

| Che cosa | Dove |
|---|---|
| Regole e criteri di oggi | [`../../prodotto.md`](../../prodotto.md) |
| Testo completo al 5/11/2026 | `../../archivio/completi/spec.md` |
| La versione corta prima del riordino | `../../archivio/prima-del-riordino/docs/agenti/spec.md` |
| Regole e criteri fuori dall'MVP | `../../archivio/fuori-mvp.md` |
| Il perimetro riga per riga | `../../archivio/perimetro-mvp.md` |
