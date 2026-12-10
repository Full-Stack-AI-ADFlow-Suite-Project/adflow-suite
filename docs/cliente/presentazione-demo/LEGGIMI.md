# Presentazione della demo · il generatore

Lo script che genera [`../presentazione-demo.pptx`](../presentazione-demo.pptx). La presentazione si cambia qui e si rigenera, così testo, grafica e note restano in un solo posto. Una modifica fatta solo in PowerPoint si perde alla generazione successiva.

## Come si genera

Serve Node.js (provato con la 22). Da questa cartella:

1. `npm install`, la prima volta: installa le librerie in `node_modules/`, che git ignora.
2. `node genera.js` (oppure `npm run genera`): riscrive `../presentazione-demo.pptx`.

Con un percorso dopo il nome dello script, `node genera.js prova.pptx`, la presentazione si scrive lì e quella in `docs/cliente/` non cambia.

Prima di fare commit, apri il file in PowerPoint e guarda ogni slide: testi che escono dai riquadri, elementi sovrapposti, note del relatore.

## Com'è fatto

| File | Che cosa |
|---|---|
| `genera.js` | Tema, layout e un blocco per slide, nell'ordine della presentazione; ogni blocco finisce con le note del relatore (`s.addNotes`) |
| `tema.js` | Scrive i colori del tema nel file generato: pptxgenjs da solo lascia la tavolozza di Office |
| `package.json`, `package-lock.json` | Le librerie, con le versioni fissate |

- **Formato** 16:9 largo, 13,33 × 7,5 pollici; margini di 0,6.
- **Due layout**: `COPERTINA`, verde, per l'apertura e il passaggio alla demo; `CONTENUTO`, chiaro, con l'etichetta della sezione, il titolo, il piede e il numero della slide.
- **Colori** dalla guida visiva [`docs/design.md`](../../design.md): verde bottega `2F5D46`, noce `7A5230`, carta `F7F5EF`. Si cambiano in `HEX` e `THEME`, all'inizio di `genera.js`.
- **Font** Calibri: c'è in ogni installazione di Office e non cambia larghezza da un computer all'altro. Il codice è in Courier New.
- **Icone** Lucide, da `react-icons/lu`, trasformate in immagini PNG.

## Attenzione con pptxgenjs

- I colori esadecimali si scrivono senza `#` e con sei cifre: con `#` o con otto cifre il file si rovina.
- I colori del tema (`COL.verde`, ...) vanno bene quasi ovunque; in `shadow.color` e nelle linee della griglia dei grafici serve l'esadecimale (`HEX.verde`). `tema.js` si ferma con un errore se ne trova uno sbagliato.
- pptxgenjs modifica gli oggetti di opzioni che riceve: per ogni forma se ne crea uno nuovo, come fanno le funzioni `card`, `arrow` e `circleIcon`.

## Contenuti

Rotte, codici di errore, regole del validatore e frasi dei prompt sono presi dal codice al 10/12/2026: se il codice cambia, vanno ricontrollati. I prezzi della slide delle prospettive sono indicativi di mercato, da verificare.

## Librerie

| Libreria | Perché | Licenza |
|---|---|---|
| pptxgenjs | Scrive il file PowerPoint | MIT |
| jszip | Apre il file generato per scrivere il tema | MIT o GPL-3.0 |
| react, react-dom | Trasformano le icone in SVG | MIT |
| react-icons | Le icone Lucide | MIT (icone Lucide: ISC) |
| sharp | Trasforma le icone SVG in PNG | Apache-2.0 |
