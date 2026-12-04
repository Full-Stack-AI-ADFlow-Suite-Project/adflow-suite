# AdFlow Suite · Studio economico

**Che cos'è**: la valutazione economica del software per decidere se svilupparlo fino alla produzione: quanto costa farlo funzionare, a quanto si può vendere, quando si rientra, quali rischi lo possono fermare.
**Data**: 7 novembre 2026 · **Base**: codice di `main` (`24885fa`), 209 chiamate AI reali registrate in `chiamata_ai`, listini ufficiali dei fornitori letti il 7/11/2026.
**Cambio usato**: 1 $ = 0,87 € (ipotesi). Prezzi IVA esclusa.

---

## 1. In breve, per chi decide

| Domanda | Risposta |
|---|---|
| Quanto costa l'AI? | **Poco: 0,25–0,50 € al mese per bottega** (una campagna mensile di 26 post). È meno del 2% del prezzo di vendita. Non è questo il costo che decide. |
| Dove va il costo dell'AI? | **Nelle immagini AI: dal 60 al 95%.** I testi costano centesimi. |
| Che cosa decide davvero? | I **costi fissi** (manutenzione, infrastruttura, generali: ~1.100 €/mese), il **supporto** e soprattutto **quante botteghe paganti** si raggiungono. |
| Quanto serve investire per andare in produzione? | **~30.500 €** (510 ore a 45 €/h, più il 20% di riserva, più 3.000 € di consulenza privacy). L'MVP (33.500 €) è già speso. |
| A quanto si vende? | **19 / 29 / 39 € al mese per bottega** (fasce Bottega, Vetrina, Quotidiano) + **150 €/mese** di canone del consorzio + **3.000 €** di attivazione. |
| Margine per bottega | **~21 € al mese su 26 € di prezzo medio (82%).** |
| Pareggio | **~46 botteghe** coprono i costi fissi. **~210 botteghe** pagano una persona a tempo pieno; **~870** pagano un team di 5. |
| Rischio che può fermare tutto | **L'App Review e la verifica aziendale di Meta** per pubblicare sulle pagine di botteghe diverse. Senza, il prodotto non si vende. |

**Raccomandazione: sviluppare, a condizioni.** Il prodotto è economicamente sano per bottega e l'AI non è un rischio di costo. Ma è un prodotto **snello**: con 3 consorzi (150 botteghe) sostiene circa una persona, non un team di cinque. Si procede per **cancelli**: prima un pilota pagato con un consorzio e l'approvazione di Meta, poi l'investimento per la produzione (capitolo 9).

---

## 2. Che cosa si vende e a chi

AdFlow è un **servizio B2B2C**: il cliente che paga è il **consorzio**, chi lo usa sono le **botteghe** (artigiani) e gli **operatori** del consorzio, che rivedono e approvano ogni post. La revisione umana è il valore che distingue AdFlow da un generatore di post qualunque, ed è anche il costo più alto, che resta però al consorzio (§3.6).

Tre modi di venderlo, in ordine di preferenza:

1. **Licenza SaaS al consorzio** (consigliato): il consorzio paga attivazione, canone e una quota per bottega attiva; i suoi operatori fanno la revisione. Fatturazione B2B tra aziende: niente pagamenti con carta da costruire.
2. **Servizio gestito**: come il primo, ma la revisione la fanno operatori di AdFlow, a +25 €/bottega/mese. Più ricavo, ma servono persone e il margine scende (~50%).
3. **Vendita diretta all'artigiano**: richiede abbonamenti, pagamenti, fatturazione e assistenza al singolo (roadmap, «Prodotto e business»). È sconsigliato in partenza: costi di acquisizione alti e nessun operatore che garantisca la qualità.

Mercato: in Italia le imprese artigiane registrate sono **circa 1,24 milioni** (Unioncamere-InfoCamere, marzo 2025). Basta lo 0,1% per avere 1.240 botteghe; il canale naturale sono i consorzi e le associazioni di categoria, che portano decine o centinaia di botteghe alla volta.

---

## 3. Costo di esercizio

### 3.1 Il costo dell'AI misurato

Ogni chiamata all'AI è registrata in `chiamata_ai` con token, costo e modello (R-44, R-50). Nel database di sviluppo ci sono **209 chiamate riuscite su 6 campagne vere** (108 post, 2,80 $ in tutto, 0,026 $ a post), fatte con `openrouter/openai/gpt-4o` e `openrouter/openai/gpt-5-image-mini`.

| Tipo di chiamata | Chiamate | Token in ingresso (medi) | Token in uscita (medi) | Costo medio | Quante per campagna mensile |
|---|---|---|---|---|---|
| Analisi di un gruppo di foto | 16 | 2.365 (da 916 a 3.395) | 249 | 0,0084 $ | 1 per ogni gruppo nuovo (~3) |
| Piano editoriale | 10 | 3.060 (da 1.543 a 5.425) | 1.312 | 0,0208 $ | 1,5 (riscritture comprese) |
| Testo di un post | 141 | 1.637 | 139 | 0,0055 $ | 1,3 per post (rigenerazioni comprese) |
| Immagine AI 1024×1024 | 39 + 3 | 3.454 | 4.175 (immagine) | 0,040 $ | 1 per ogni uscita senza foto |

Campagne reali: la campagna 4 (30 giorni, 3 post a settimana, Facebook e Instagram: 26 post, 5 foto, 8 immagini AI) è costata **0,571 $**; la 6, uguale ma con più rigenerazioni, **0,786 $**.

**Il modello di calcolo** usato in questo studio riparte da questi token e li moltiplica per i listini. Sulla campagna 4 stima 0,579 $ contro 0,571 $ reali: **errore dell'1,4%**.

> costo campagna = gruppi di foto × analisi + 1,5 × piano + post × 1,3 × testo + uscite senza foto × immagine

### 3.2 I modelli che si possono usare

LiteLLM, già nel codice, parla con tutti i fornitori qui sotto: cambiare modello vuol dire cambiare `AI_MODELLO_VISIONE`, `AI_MODELLO_TESTO` e `AI_MODELLO_IMMAGINI` nella configurazione. `gemini-2.5-flash-image` è già stato provato (3 chiamate nello storico).

**Testo e visione** ($ per milione di token, listino standard):

| Modello | Ingresso | Uscita | Batch (−50%) | Note |
|---|---|---|---|---|
| **gpt-4o** (in uso) | 2,50 | 10,00 | sì | Generazione 2024: costa 10–25 volte i modelli piccoli attuali e rischia il ritiro |
| gpt-4.1-mini | 0,40 | 1,60 | sì | |
| gpt-5-mini | 0,25 | 2,00 | sì | Ragiona: più token in uscita |
| gpt-5.4-mini | 0,75 | 4,50 | sì | |
| gpt-5-nano | 0,05 | 0,40 | sì | Probabilmente troppo debole per il piano |
| **Claude Haiku 5.5** | 0,10 | 0,50 | sì | Prezzo valido per prompt fino a 100K token; ragionamento regolabile |
| **Claude Sonnet 5.5** | 2,00 | 10,00 | sì | Adatto al piano editoriale |
| Claude Opus 5.5 | 4,00 | 20,00 | sì | Sovradimensionato per questo uso |
| Gemini 3.1 Flash-Lite | 0,25 | 1,50 | sì | |
| Gemini 3 Flash (anteprima) | 0,50 | 3,00 | sì | |
| Gemini 3.1 Pro (anteprima) | 2,00 | 12,00 | sì | |
| Mistral Medium 3.1 | 0,40 | 2,00 | — | Fornitore europeo; prezzo da fonti terze |

**Immagini** ($ per immagine 1024 px):

| Modello | Prezzo | Batch | Note |
|---|---|---|---|
| **gpt-5-image-mini** (in uso) | ~0,042 | — | 8 $/M token immagine; nello Storico AI il costo è il prezzo di configurazione (0,04 $), non quello reale |
| Nano Banana 2 Lite (Gemini) | 0,0336 | 0,0168 | |
| Nano Banana 2.1 (Gemini) | 0,0336 | 0,0168 | |
| Nano Banana 2 (Gemini 3.1 Flash Image) | 0,067 | — | |
| Nano Banana Pro (Gemini 3 Pro Image) | 0,134 | — | Qualità massima |
| Flux 2 Pro | 0,055 | — | Da fonti terze |

Anthropic non genera immagini: con Claude per i testi, le immagini vengono da un altro fornitore.

### 3.3 Costo di una campagna mensile per combinazione

Campagna di riferimento: 30 giorni, 3 post a settimana, 2 canali = **13 uscite, 26 post**. Tre casi: l'artigiano dà tutte le foto (13), ne dà 5 (il caso reale delle campagne 4 e 6, 8 immagini AI), non ne dà nessuna (13 immagini AI).

| Combinazione (testi e visione · piano · immagini) | Tutte le foto | 5 foto (realistico) | Nessuna foto | Peso delle immagini |
|---|---|---|---|---|
| **A · Attuale**: gpt-4o · gpt-4o · gpt-5-image-mini | 0,24 € | **0,50 €** | 0,67 € | 58% |
| B · gpt-5-mini · gpt-5-mini · gpt-5-image-mini | 0,04 € | 0,33 € | 0,51 € | 90% |
| C · Gemini 3.1 Flash-Lite · idem · Nano Banana 2 Lite | 0,03 € | 0,26 € | 0,40 € | 90% |
| D · Claude Haiku 5.5 · idem · Nano Banana 2 Lite | 0,02 € | 0,25 € | 0,39 € | 95% |
| **E · Consigliata**: Haiku 5.5 · **Sonnet 5.5** · Nano Banana 2.1 | 0,06 € | **0,29 €** | 0,44 € | 80% |
| F · Sonnet 5.5 · Sonnet 5.5 · Nano Banana 2 | 0,31 € | 0,73 € | 0,99 € | 64% |
| G · Opus 5.5 · Opus 5.5 · Nano Banana Pro | 0,61 € | 1,46 € | 1,99 € | 64% |

Con la frequenza cambia poco: la combinazione E costa 0,17 € al mese a 2 post a settimana e 0,80 € a 7 post a settimana; l'attuale 0,31 € e 1,34 €.

**Ipotesi sui modelli non provati**: token di testo +20% per Claude (tokenizzatore diverso); token di una foto 1024 px: 765 per gpt-4o, ~1.400 per Claude, ~1.100 per Gemini, ~1.660 per gpt-5-mini; uscita +20–60% per i modelli che ragionano, con lo sforzo al minimo. Sono stime: vanno confermate con la prova del §9 (costa meno di 5 $).

**Conclusione sui modelli.** Anche la combinazione più cara (G) costa meno di 2 € al mese per bottega. **Il modello si sceglie per la qualità, non per il prezzo.** La raccomandazione:

- **Lasciare gpt-4o**: costa di più, è di una generazione vecchia e il suo ritiro costringerebbe a migrare di corsa.
- **Testi e analisi** con un modello piccolo attuale (Claude Haiku 5.5, Gemini 3.1 Flash-Lite o gpt-5-mini); **il piano**, che è il passaggio che ragiona di più e si fa 1–2 volte per campagna, con un modello di fascia media (Claude Sonnet 5.5).
- **Immagini**: Nano Banana 2.1 o 2 Lite costano il 20% meno di gpt-5-image-mini. La scelta va fatta sul rispetto di R-43 (niente prodotti finiti, persone, testi), che nella prova T3-925 era il punto debole.
- Scegliere dopo una prova comparativa, non da questa tabella (§9, fase 0).

### 3.4 Leve per abbassare il costo dell'AI

In ordine di resa, tutte facoltative perché il costo è già basso:

1. **Meno immagini AI**: usare prima le foto dell'Archivio della bottega come rimpiazzo (roadmap: «Foto d'archivio della bottega come rimpiazzo», codice congelato da riattivare). Ogni immagine evitata vale 3–4 centesimi.
2. **API batch (−50%)** per la generazione iniziale: la campagna inizia almeno 3 giorni dopo l'invio (R-08), quindi un'attesa di qualche ora si può accettare. Cambia però l'esperienza (oggi la barra di avanzamento finisce in circa un minuto) e non vale per le rigenerazioni dell'operatore.
3. **Fornitore diretto invece di OpenRouter**: OpenRouter aggiunge il 5,5% sull'acquisto del credito (8% sul piano Business con instradamento in UE). Il fornitore diretto aiuta anche con il contratto sul trattamento dei dati (DPA) e la residenza in UE.
4. **Cache del prompt di sistema** (~800 token sempre uguali): utile solo sui fornitori che la applicano a prompt corti.

### 3.5 Infrastruttura

La proposta tecnica (§3.5) stimava 16 €/mese con una VPS da 6 €. Nel 2026 Hetzner ha alzato i prezzi due volte (aprile e giugno: CX23 da 3,99 a 5,49 €, CPX22 da 7,99 a 19,49 €), e la fascia CX economica risulta spesso non ordinabile. Per un esercizio vero servono anche staging, backup provati e monitoraggio.

| Voce | Configurazione | €/mese |
|---|---|---|
| Produzione (API, worker, PostgreSQL) | VPS europea 4 vCPU, 8 GB | 30–40 |
| Staging | VPS piccola | 6–10 |
| Foto e backup | Object storage + snapshot cifrati | 10–15 |
| Email transazionali | Fornitore SMTP europeo | 10–15 |
| Monitoraggio e log | Piano base | 0–20 |
| Dominio e HTTPS | Let's Encrypt | 2 |
| Meta Graph API | Gratuita | 0 |
| **Totale** | | **~100** (220 oltre le 300 botteghe) |

Capacità: una campagna mensile di 26 post si genera in circa 8 minuti (T3-925: 460 s, di cui 43 s per immagine). 300 campagne al mese fanno ~40 ore di worker: bastano 2–4 worker in parallelo per non fare code a inizio mese.

### 3.6 Persone (il costo vero)

| Voce | Ipotesi | Costo |
|---|---|---|
| Manutenzione | 16 h/mese (28 oltre le 300 botteghe): sicurezza, dipendenze, versioni di Meta Graph (oggi `v26.0`) e dei modelli AI | 720 €/mese |
| Supporto di secondo livello | 6 minuti al mese per bottega a 40 €/h (il primo livello lo fa il consorzio) | 4 €/bottega/mese |
| Costi generali | Commercialista, assicurazione RC e cyber, PEC, strumenti di sviluppo | 300 €/mese |
| Attivazione di un consorzio | 40 h: configurazione, collegamento Meta, formazione degli operatori | 1.800 € |
| Acquisizione di un consorzio | Demo, trasferte, trattativa | 1.500 € |

**Il supporto pesa più di tutta l'AI** (4 € contro 0,30–0,60 €): dovrà essere misurato nel pilota.

**Lato consorzio**, la revisione di una campagna mensile (26 post) richiede un tempo dell'operatore stimato in **15–40 minuti**. A 25 €/h sono 6–17 € al mese per bottega, che il consorzio paga con il suo personale. Con il canone, il consorzio spende **32–43 € al mese per bottega**, contro i 200–600 € di un social media manager freelance (stima dalle fonti di mercato, §5): **dall'80 al 94% in meno**. È l'argomento di vendita principale, e il tempo dell'operatore è la misura da verificare per prima.

### 3.7 Costo variabile per bottega

| Voce | €/bottega/mese |
|---|---|
| AI (combinazione attuale, con margine) | 0,60 |
| Supporto di secondo livello | 4,00 |
| Storage foto | 0,10 |
| **Totale** | **4,70** |

---

## 4. Investimento per andare in produzione

L'MVP funziona su una sola Pagina Facebook di prova, con Instagram simulato (D1). Per vendere servono le voci di «Prima della produzione» della roadmap e, soprattutto, il collegamento delle pagine di ogni bottega.

| Lavoro | Ore |
|---|---|
| Rilascio: container, staging, proxy HTTPS/HSTS, rollback (RL-032, RL-033) | 40 |
| Segreti in un secret manager, database a privilegi minimi, backup cifrati con ripristino provato (RL-038) | 30 |
| Sessioni: MFA per gli operatori, reset della password, revoca, cambio password al primo accesso | 50 |
| Abuso e spesa: rate limit, budget e interruttore dell'AI per consorzio | 30 |
| Osservabilità: log centralizzati, allarmi, prove di carico (RL-031) | 40 |
| CI: lock delle dipendenze, scansione dei segreti, E2E (RL-001…RL-030) | 20 |
| Storage foto condiviso, token social cifrati (RL-017, RL-034, RL-039) | 30 |
| **Meta: OAuth per bottega, App Review, verifica aziendale, sospensione se un permesso scade (D3, D5)** | **110** |
| Email transazionali vere (D4) | 10 |
| Migrazione del modello AI e prova comparativa (§9) | 30 |
| Privacy e AI Act: inventario dei dati, conservazione e cancellazione, registro (parte tecnica, RL-019, RL-040…RL-044) | 40 |
| Pilota con 10 botteghe: correzioni e ritocchi d'uso (RL-045…RL-055) | 80 |
| **Totale** | **510** |

| Voce | Importo |
|---|---|
| 510 h × 45 €/h (tariffa media; l'MVP era a 30 €/h junior) | 22.950 € |
| Riserva per imprevisti (20%) | 4.590 € |
| Consulenza privacy (DPIA, DPA con i fornitori, informative, contratto col consorzio) | 3.000 € |
| **Investimento** | **30.540 €** |

Le fasce di abbonamento e la fatturazione al singolo artigiano **non** servono nel modello B2B (§2): risparmio stimato 60–80 ore.

---

## 5. Prezzo di vendita

**Riferimenti di mercato** (fonti in fondo; prezzi in dollari, per lo più da fonti terze):

| Alternativa per la bottega | Costo mensile | Che cosa fa |
|---|---|---|
| Social media manager freelance o piccola agenzia | ~100–1.000 $ (la gran parte delle piccole imprese) | Tutto, con una persona |
| Strumenti AI di generazione | 29–99 $ (dato di un fornitore) | Genera, senza revisione |
| Buffer / Metricool / Later | 5–6 $ a canale / ~20–25 $ / ~19–25 $ | Programma; i contenuti li fai tu |
| Hootsuite | 99–199 $ | Programma, per utente |

AdFlow sta tra lo strumento e la persona: **genera e pubblica come uno strumento, con la revisione di una persona del consorzio**.

**Listino proposto** (al consorzio, IVA esclusa; i nomi delle fasce sono quelli della roadmap):

| Voce | Prezzo | Che cosa comprende |
|---|---|---|
| Attivazione | 3.000 € una volta | Configurazione, collegamento delle pagine Meta, formazione degli operatori, caricamento delle botteghe |
| Canone del consorzio | 150 €/mese | Piattaforma, aggiornamenti, supporto di secondo livello |
| **Bottega** | 19 €/bottega/mese | Fino a 3 post a settimana, 2 canali, 6 immagini AI al mese |
| **Vetrina** | 29 €/bottega/mese | Fino a 5 post a settimana, 15 immagini AI |
| **Quotidiano** | 39 €/bottega/mese | Fino a 7 post a settimana, 30 immagini AI |
| Servizio gestito (facoltativo) | +25 €/bottega/mese | Revisione fatta da operatori AdFlow |
| Pagamento annuale | 2 mesi in omaggio | |

Mix ipotizzato 45% Bottega, 40% Vetrina, 15% Quotidiano: **prezzo medio 26 €/bottega/mese**. Il consorzio può girare la quota agli artigiani associati.

Anche nel caso peggiore (Quotidiano, 30 immagini AI con il modello più caro della tabella) l'AI costa meno di 5 € su 39 € di prezzo: i tetti di immagini servono a dare valore alle fasce, non a proteggere il margine.

---

## 6. Conto economico

Margine di contribuzione: **26,00 − 4,70 = 21,30 € per bottega al mese (82%)**. Costi fissi: **1.120 €/mese** fino a 300 botteghe (infrastruttura 100, manutenzione 720, generali 300); 1.780 € oltre.

**Pareggio operativo**: ~46 botteghe con un consorzio.

| Scenario, primo anno a regime | Consorzi | Botteghe | Ricavi | Costi | Margine | Persone a tempo pieno pagabili | Rientro dell'investimento | Rientro con l'MVP |
|---|---|---|---|---|---|---|---|---|
| Prudente | 1 | 40 | 17.280 € | 18.996 € | **−1.716 €** | 0 | mai | mai |
| Base | 3 | 150 | 61.200 € | 31.800 € | **29.400 €** | 0,7 | 12 mesi | 25 mesi |
| Espansione | 10 | 600 | 235.200 € | 88.200 € | **147.000 €** | 3,3 | 2,4 mesi | 5 mesi |

Persona a tempo pieno = 45.000 €/anno di costo aziendale. Rientro = investimento ÷ margine mensile a regime. I costi comprendono attivazione e acquisizione dei consorzi.

**Quante botteghe servono** (50 botteghe a consorzio): **1 persona ≈ 210 botteghe (4 consorzi) · 2 persone ≈ 390 (8) · 3 persone ≈ 550 (11) · 5 persone ≈ 870 (17).**

È il dato centrale per la decisione: **il prodotto si regge, ma il team di 5 dell'MVP si regge solo con 17 consorzi**. Si parte con 1–2 persone e si cresce con i contratti.

---

## 7. Sensibilità

Effetto sul margine annuo dello scenario Base (29.400 €):

| Variazione | Margine | Differenza |
|---|---|---|
| Botteghe −50% (75) | 10.230 € | −19.170 € |
| Supporto ×3 (18 min al mese per bottega) | 15.000 € | −14.400 € |
| Prezzo −30% | 15.360 € | −14.040 € |
| Costi fissi ×2 | 15.960 € | −13.440 € |
| **Costo dell'AI ×5** | **25.080 €** | **−4.320 €** |
| Prezzo +30% | 43.440 € | +14.040 € |
| Botteghe +50% (225) | 48.570 € | +19.170 € |

Contano, in ordine: **il numero di botteghe, il supporto, il prezzo, i costi fissi**. L'AI, anche cinque volte più cara, sposta poco.

---

## 8. Rischi

| Rischio | Probabilità | Impatto | Che cosa si fa |
|---|---|---|---|
| **Meta non approva l'app** (App Review, verifica aziendale, permessi `pages_manage_posts` e `instagram_content_publish` in Advanced Access) | Media | **Blocca la vendita** | È il primo cancello (§9). La verifica aziendale può richiedere settimane e precede l'App Review: si avvia subito, con la società che venderà il servizio |
| Il tempo dell'operatore è più alto del previsto | Media | Alto: il risparmio per il consorzio sparisce | Si misura nel pilota; validatore, prompt migliori, spunta per post (codice congelato da riattivare) |
| Ciclo di vendita lento con i consorzi | Alta | Alto: i ricavi arrivano tardi | Pilota pagato, canale delle associazioni di categoria, attivazione che copre l'onboarding |
| Ritiro o rincaro dei modelli (gpt-4o è del 2024; Google ha annunciato rincari dal 1/12/2026 e dall'1/1/2027 su più modelli Gemini; gpt-image-1-mini si ritira il 1/12/2026) | Alta | Basso sul costo, medio sul lavoro | Adattatore LiteLLM già pronto; prova comparativa ripetibile (`prova-prompt`); margine ampio |
| GDPR: foto e dati della bottega a fornitori extra-UE | Media | Medio | DPA con il fornitore, regioni UE dove ci sono, inventario dei dati (RL-040…RL-044) |
| AI Act (art. 50): obblighi di trasparenza sui contenuti generati, in vigore da agosto 2026 | Certa | Basso | Già rispettato: dicitura «Immagine creata con AI» sui post (CA-80); da confermare con il legale |
| Supporto più costoso del previsto | Media | Medio | Si misura nel pilota; primo livello al consorzio, scritto nel contratto |
| Rincari dell'infrastruttura | Già successi nel 2026 | Basso | 100 €/mese di base; si cambia fornitore senza toccare il codice |

---

## 9. Decisione e percorso

**Sviluppare, a condizioni**: si procede a fasi, e ogni fase si apre solo se la precedente ha superato il suo cancello.

| Fase | Durata | Costo | Che cosa si fa | Cancello per andare avanti |
|---|---|---|---|---|
| **0 · Verifica** | 4–6 settimane | ~4.000 € (80 h) + < 50 $ di AI | Verifica aziendale e App Review di Meta; prova comparativa dei modelli con `uv run python -m app.cli prova-prompt --da-campagna <id>` (3–4 combinazioni del §3.3, voti 1–5 nello Storico AI); colloqui con 3 consorzi | Meta approva i permessi; almeno un consorzio firma una lettera d'intenti per il pilota pagato; una combinazione ha voto medio ≥ 4 e rispetta R-43 |
| **1 · Pilota** | 2–3 mesi | ~8.000 € (compresi nell'investimento) | 1 consorzio, 10 botteghe, prezzo scontato; si misurano tempo dell'operatore, supporto, voti e costo reale | Operatore ≤ 25 min a campagna; supporto ≤ 10 min al mese a bottega; il consorzio rinnova a prezzo pieno |
| **2 · Produzione** | 3–4 mesi | resto dell'investimento (~18.500 €) | Le voci del §4 | Prove di sicurezza superate; ripristino dei backup provato; secondo consorzio firmato |
| **3 · Crescita** | continua | a contratto | Riattivazione del codice congelato, metriche Meta Insights, nuovi consorzi | 4 consorzi = 1 persona pagata (§6) |

**Si ferma** se: Meta nega i permessi e non c'è una via alternativa; nessun consorzio paga il pilota; il tempo dell'operatore supera i 40 minuti a campagna anche dopo le correzioni (il consorzio spenderebbe più di 45 € a bottega e il vantaggio sul freelance si riduce).

Spesa massima prima di sapere se il prodotto si vende: **circa 4.000 €** (fase 0). Il resto dell'investimento si spende solo con un consorzio pagante.

---

## 10. Come presentarlo

Otto passaggi, uno per diapositiva, per una presentazione di 10–12 minuti a chi decide:

1. **La domanda**: sviluppiamo AdFlow fino alla produzione? Il verdetto subito: sì, a condizioni.
2. **Che cosa vendiamo e a chi**: B2B2C, il consorzio paga, la revisione umana è il valore.
3. **L'AI costa poco**: dati misurati (209 chiamate, 0,026 $ a post); 0,25–0,50 € al mese per bottega; il grafico del peso delle immagini.
4. **I modelli**: la tabella del §3.3 e perché si sceglie per la qualità; proposta di lasciare gpt-4o.
5. **Il prezzo**: le tre fasce e il confronto con il freelance (32–43 € contro 200–600 €).
6. **Il conto**: pareggio a 46 botteghe; le persone che il margine paga; i tre scenari.
7. **Rischi**: Meta per primo; poi tempo dell'operatore e vendita.
8. **La richiesta**: 4.000 € e 6 settimane per la fase 0, con i cancelli; il resto solo con un consorzio pagante.

Per le domande dal vivo si usa la pagina con il simulatore (ricalcola pareggio e margini cambiando botteghe, prezzo, modelli e foto).

---

## 11. Ipotesi da verificare, e dove i documenti non tornano col codice

**Ipotesi** (tutte nel simulatore, tutte da misurare nel pilota): una campagna mensile per bottega; 5 foto su 13 uscite; tempo dell'operatore 15–40 minuti; supporto 6 minuti al mese per bottega; mix delle fasce 45/40/15; 50 botteghe per consorzio; 45 €/h di tariffa; cambio 0,87.

**Dove la documentazione non torna con il codice o con i dati** (vale il codice):

- `docs/cliente/proposta-tecnica.md` §3.5 indica 0,030 $ per immagine AI: lo Storico AI registra 0,040 $ (il prezzo di configurazione), e il listino a token di `gpt-5-image-mini` porta a ~0,042 $.
- La stessa sezione stima 0,42–0,55 $ per una campagna mensile «senza foto» con 12 immagini AI: le campagne reali 4 e 6 (26 post, solo 8 immagini AI) sono costate 0,57 e 0,79 $; con 13 immagini il modello stima 0,77 $.
- La proposta indica Meta Graph API `v22.0`; il codice usa `v26.0` come predefinita (`backend/app/core/config.py`, `adapters/social/meta.py`).
- L'hosting a 16 €/mese con una VPS da 6 € non è più valido dopo i rincari Hetzner del 2026 (§3.5).

---

## Fonti

Dati interni: tabella `chiamata_ai` del database di sviluppo (209 chiamate, 6 campagne), `docs/archivio/qa/corsia9/T3-925/README.md`, `docs/archivio/qa/corsia9/T3-927/demo-reale-rapporto.md`, `docs/cliente/proposta-tecnica.md`, `docs/roadmap.md`, `backend/app/adapters/ai/litellm.py`.

Listini (letti il 7/11/2026):
- OpenAI, prezzi API: <https://developers.openai.com/api/docs/pricing>
- Google, prezzi dell'API Gemini: <https://aistudio.google.com/docs/pricing>
- Anthropic, listino dei modelli Claude (documentazione ufficiale dell'API)
- OpenRouter, `gpt-5-image-mini`: <https://openrouter.ai/openai/gpt-5-image-mini>
- Mistral (fonti terze): <https://pricepertoken.com/compare/mistral-ai-mistral-medium-3.1-vs-mistral-ai-mistral-small-3.2-24b-instruct>, <https://developer.puter.com/tutorials/mistral-api-pricing/>
- Immagini (fonti terze): <https://www.developersdigest.tech/blog/image-video-generation-api-pricing-2026>, <https://www.modellix.ai/blog/openai-image-generation-api-pricing>
- Commissioni OpenRouter: <https://dupple.com/learn/openrouter-pricing>, <https://www.truefoundry.com/blog/openrouter-pricing>

Infrastruttura: <https://findstack.com/resources/hetzner-price-increase-2026>, <https://wz-it.com/en/blog/hetzner-price-increase-june-2026-cpx-ccx-alternatives/>, <https://www.tomshardware.com/tech-industry/hetzner-to-raise-prices-by-up-to-37-percent-from-april-1>

Mercato: <https://infocamere.it/dam/jcr:c4caf927-a575-441d-8118-8df7b440232b/mestieri_artigiani_luglio2025.2025-07-21-09-31-21.pdf>, <https://socialbu.com/blog/social-media-management-pricing>, <https://www.twine.net/blog/cost-of-social-media-management-for-small-businesses/>, <https://buffer.com/resources/buffer-vs-metricool/>, <https://dupple.com/learn/best-social-media-management-tools>

Meta: <https://developers.facebook.com/documentation/instagram-platform/app-review>, <https://communityforums.atmeta.com/discussions/Questions_Discussions/business-verification-in-review-10-days-%E2%80%94-blocking-app-review-submission/1372323>
