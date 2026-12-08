# AdFlow Suite · Costi e abbonamento, per la demo

**Che cos'è**: che cosa dire, in meno di un minuto, sui costi di esercizio e sul prezzo dell'abbonamento quando si presenta la demo. Con i numeri da avere sotto mano se arrivano domande.
**Data**: 7 dicembre 2026 · **Base**: [`studio-economico.md`](studio-economico.md) del 7/11/2026 e le chiamate AI registrate nel database di sviluppo fino al 13/11/2026.
**Stato**: sono stime fatte sull'MVP. Lo studio sui costi reali e sul posizionamento commerciale si farà quando il software sarà in produzione: fino ad allora i numeri si presentano come ordini di grandezza e il prezzo come una proposta.

---

## Che cosa dire

> «Ogni chiamata all'intelligenza artificiale viene registrata con il suo costo: lo vedete in Vedi campagna e nello Storico AI. Una campagna di un mese, 26 post su Facebook e Instagram, costa dai 50 ai 70 centesimi di AI. Il costo che pesa davvero non è l'AI: sono la manutenzione, il server e l'assistenza, circa 1.100 euro al mese in tutto, più 4 o 5 euro al mese per bottega.
> Per l'abbonamento immaginiamo tre fasce, da 19, 29 e 39 euro al mese per bottega, più un canone per il consorzio. Bastano una cinquantina di botteghe per coprire i costi fissi. Un social media manager costa al consorzio dai 200 ai 600 euro al mese per bottega. I numeri veri li misureremo con un pilota, prima di andare in produzione.»

## I numeri, se chiedono

| Voce | Quanto | Da dove viene |
|---|---|---|
| AI per post | **0,026 $** (≈ 2 centesimi di euro) | 243 chiamate registrate, 124 post, 3,25 $ in tutto |
| AI per una campagna mensile (26 post, 2 canali) | **0,57–0,79 $** (≈ 0,50–0,70 €) | Campagne 4 e 6 del database di sviluppo, con gpt-4o e gpt-5-image-mini |
| Dove va la spesa AI | Per metà e oltre nelle **immagini AI** (0,04 $ l'una); i testi costano mezzo centesimo | Studio §3.1 |
| Con modelli più recenti | **≈ 0,30 €** a campagna | Studio §3.3, stima da confermare con una prova |
| Costi fissi di esercizio | **≈ 1.100 €/mese**: server e servizi ~100, manutenzione ~720, costi generali ~300 | Studio §3.5–3.6 |
| Costo variabile per bottega | **≈ 4,70 €/mese**, quasi tutto assistenza; l'AI pesa 0,60 € | Studio §3.7 |
| Prezzo proposto | **19 / 29 / 39 €** al mese per bottega (Bottega, Vetrina, Quotidiano), **150 €/mese** di canone del consorzio, **3.000 €** di attivazione | Studio §5 |
| Margine e pareggio | ~21 € su un prezzo medio di 26 € (82%); pareggio a **~46 botteghe** | Studio §6 |
| Per il consorzio | 32–43 €/mese a bottega, con il tempo dei suoi operatori, contro 200–600 € di un freelance | Studio §3.6 |

L'AI non è il rischio: anche cinque volte più cara, il margine dello scenario base scende del 15%. Contano il numero di botteghe, l'assistenza e il prezzo (studio §7).

## Dove si vede nel software

- **Vedi campagna**, riquadro del piano: «Costo AI della campagna», il totale in dollari delle sue chiamate, con la nota «Stima del provider (R-44)».
- **Storico AI**: in cima chiamate, costo totale, tempo medio, tasso d'errore e voto medio, poi i numeri per versione del prompt; nel dettaglio di una chiamata, modello, token e costo (R-50).
- Nel codice: ogni chiamata scrive tipo, modello, token e `costo_usd` nella tabella `chiamata_ai`. Il costo lo calcola LiteLLM; se LiteLLM non conosce il prezzo del modello si usano i prezzi della configurazione (`AI_PREZZO_INGRESSO_MILIONE`, `AI_PREZZO_USCITA_MILIONE`, `AI_PREZZO_IMMAGINE`).

Su un database nuovo, come quello della demo dell'invito, lo Storico AI è vuoto e il costo compare solo dopo aver generato una campagna con l'AI vera.

## Da tenere presente

- **«Abbonamento» nell'applicazione è solo la frequenza**: nel profilo l'artigiano sceglie 2, 3 o 5 post a settimana per social, senza prezzo. Le fasce con i prezzi e la fatturazione non esistono ancora (roadmap, «Abbonamento a fasce»). Lo si dice, se qualcuno lo nota.
- **L'abbonamento vale per ogni social, e con due social i post raddoppiano.** Con «3 post a settimana» su Facebook e Instagram escono 6 post a settimana: 3 uscite, ciascuna con un post per social. Il riquadro «Quanti post escono con queste date» fa il conto giusto, ma il bollino «Dentro l'abbonamento» e la frase sotto non dicono che il numero dell'abbonamento si moltiplica per i social: sembra che lo stesso abbonamento copra due canali «gratis». Per i costi cambia poco, perché l'immagine AI si crea una volta per uscita e la usano tutti e due i social: raddoppiano solo i testi, mezzo centesimo l'uno. Le fasce dello studio (§5) contano allo stesso modo: «fino a 3 post a settimana, 2 canali» vuol dire 3 uscite su due social, 26 post al mese. Nella demo conviene dirlo così: «il prezzo è per bottega, i social sono compresi».
- **Il costo delle immagini AI nello storico è il prezzo di configurazione** (0,04 $), non quello fatturato dal provider (roadmap, limiti noti, T5-131). La differenza è di pochi decimi di centesimo.
- **Nel codice non c'è un tetto di spesa** (R-44): oggi il limite si imposta sul conto del provider AI. Un budget per consorzio è tra i lavori prima della produzione (studio §4).
- **Il dato del pitch del 6/11, «meno di 0,80 € al mese per bottega», contava solo AI e server**, con prezzi di hosting poi aumentati. Con manutenzione e assistenza il costo per bottega è quello della tabella: non vanno presentati insieme.
- **Il rischio che può fermare la vendita non è un costo**: è l'approvazione di Meta per pubblicare sulle pagine di ogni bottega (studio §8).
