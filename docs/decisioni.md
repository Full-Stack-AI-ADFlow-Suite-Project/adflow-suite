# Decisioni · AdFlow Suite

Le decisioni in vigore che spiegano il prodotto com'è, una frase ciascuna, con il perché, ordinate per tema. Il numero è l'ID dell'ADR: la storia di ogni decisione, con la data e quelle sostituite, è nel registro [`sdd/ADR.md`](sdd/ADR.md); le alternative scartate fino all'ADR-122 sono in `archivio/completi/ADR.md`. Una decisione nuova si scrive prima nel registro, poi qui nel suo tema.

## Architettura
| ID | Decisione · perché |
|---|---|
| 01, 49 | Monolite a moduli di dominio (accesso, notifiche, artigiani, campagne, contenuti, revisione, pubblicazione) più un worker, stesso codice; un modulo usa solo i precedenti e solo dal loro `service`, controllato da un test. Un deploy, cinque persone in cartelle diverse. |
| 02, 04, 10 | Python 3.11, FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL 16; React + Vite + TypeScript + Mantine; un monorepo. Ecosistema AI ricco, componenti pronti, una modifica in un commit. |
| 03 | Coda e job con Procrastinate dentro PostgreSQL: nessun servizio in più, retry e lock inclusi. |
| 05 | Sessione lato server con cookie httpOnly: più semplice e sicura di JWT per una SPA sullo stesso dominio. |
| 06, 07 | AI dietro un adattatore con LiteLLM (provider finto nei test) e social dietro un adattatore: nessun vincolo a un fornitore, test senza rete. |
| 08, 09 | Un solo consorzio; prima in locale, poi Docker su un server proprio. |
| 11 | Test unitari e di API su PostgreSQL reale, un solo end-to-end. |

## Dati e principi
| ID | Decisione · perché |
|---|---|
| 12, 24 | Ogni intervento crea una versione, nulla si cancella; all'invio la campagna salva la fotografia del profilo. Tracciabilità: l'operatore vede ciò che ha ricevuto l'AI. |
| 13, 121 | Pubblicazione con il tentativo registrato prima della chiamata, e al massimo una volta: dopo un esito sconosciuto il post è `fallito` e l'operatore lo riprogramma. Un post non uscito si rimedia, uno uscito due volte no. |
| 37 | Ogni decisione sulla campagna è una riga di `decisione_campagna`: la storia non dipende dallo stato. |

## Campagna e foto
| ID | Decisione · perché |
|---|---|
| 47, 16 | Due pagine per l'artigiano, Profilo (passi 1–8, ADR-132) e Campagna (passi 10–12), con il Bentornato ai rientri: non si riscrive tutto ogni volta. |
| 35, 25, 119 | Inizio almeno 3 giorni dopo, durata fino a 3 mesi, una sola bozza; dall'ADR-119 campagne sovrapposte ammesse con un avviso. Tempo per generare e rivedere. |
| 57, 58 | Canali dichiarati sulla campagna, solo se collegati; frequenza per canale ("3 a settimana" su due canali sono 6 post). |
| 59, 74 | Foto a gruppi con una descrizione e una data facoltativa, che è un'indicazione per l'AI e non un vincolo. |
| 28 | Al caricamento si controllano formato, peso e lato corto; la qualità la giudica l'AI e la foto non idonea resta fuori, con il motivo. |
| 70, 73, 129 | Avvisi all'artigiano prima dell'invio, calcolati dal server e senza blocco: può aggiungere foto prima di una respinta. Dall'ADR-129 sulle immagini AI un solo avviso, informativo, quando sono almeno metà dei post. |
| 81 | La frequenza è un impegno: escono sempre i post scelti, anche con poche foto. La presenza costante è lo scopo del prodotto. |

## Generazione
| ID | Decisione · perché |
|---|---|
| 29, 66 | La generazione parte da sola all'invio, a tappe salvate: un errore non fa rifare e ripagare tutto. |
| 62, 63 | Un piano editoriale dell'AI (prompt da social media manager) a uscite: un tema, un gruppo, un post per canale. L'operatore vede perché esistono i post. |
| 69, 91 | Una scheda per canale e un validatore a due livelli: il blocco ferma ciò che non può uscire, l'avviso lascia lo stile all'operatore. |
| 14, 98 | Errori dell'AI con un tipo: temporanei ritentati 3 volte, configurazione subito ferma, una foto o un testo rifiutati non fermano la campagna. L'operatore sa se riprovare serve. |
| 114 | Nell'MVP le foto che mancano diventano immagini AI quadrate, le stesse sui due canali; il codice preseleziona le foto migliori per punteggio. |
| 129 | Una barra mostra l'avanzamento della generazione, con ogni lavoro pesato per il tempo che richiede (un'immagine AI quanto venti testi). Chi aspetta vede quanto manca. |
| 129 | I testi dei post (prompt v5) prendono dalla descrizione della foto uno o due particolari e li raccontano come l'artigiano, fedeli alla descrizione del gruppo: un post, non una didascalia. |
| 130 | Il costo di un'immagine AI è token × prezzo, con tre prezzi del modello delle immagini (ingresso, uscita testo, uscita immagine), come lo fa pagare OpenRouter; se la risposta non separa i token d'uscita, valgono tutti al prezzo dell'immagine. Il costo segue l'uso vero. Via OpenRouter però la risposta porta solo i token dell'immagine, non i 500–650 token di testo che OpenRouter conta in più: il 13/12 ogni immagine è risultata più bassa del conto di circa 0,004 $ (7–8%). |
| 131 | Orari e chiusure (R-51): l'orario della settimana e le festività sono dati strutturati del profilo; un'uscita al mese per bottega li comunica, solo dove c'è già un'immagine AI e con almeno 4 post per canale. Gli orari li scrive il codice, non l'AI: non si inventano. |
| 132 | Il profilo ha 8 passi: il passo «Le fotografie» è tolto. «Quante foto puoi preparare al mese?» passa in «Canali e frequenza», perché serve all'avviso `frequenza_alta` (R-25); «chi scatta» e «persone riconoscibili» non si chiedono più, perché nessuna parte del programma le usava. |

## Revisione e pubblicazione
| ID | Decisione · perché |
|---|---|
| 30, 67, 68 | Si approva o si respinge la campagna intera; l'artigiano vede il piano solo dopo l'approvazione. Una decisione per campagna, stato sempre chiaro. |
| 33, 40 | Respingi chiude la campagna con motivo (`foto` con le foto da rifare, o `altro`) e nota; l'artigiano ne fa una nuova. |
| 89, 90, 99 | In revisione un post non si toglie: si sistema con modifica a mano, rigenerazione, cambia foto, sposta. Il numero di post scelto resta. |
| 93 | Intervento in corso con un limite di 10 minuti: un worker fermo non blocca l'approvazione per sempre. |
| 95 | Scadenza morbida: scade il singolo post, la campagna solo sotto la metà dei post chiesti. Il ritardo dell'operatore non costa tutta la campagna. |
| 96, 97 | Sospendi, riattiva (gli arretrati si scelgono), annulla; un post fallito si riprogramma. |
| 101, 106 | Si decide solo in Vedi campagna, che si apre in ogni stato dopo l'invio; Campagne da approvare ordinate per "entro quando". |
| 77, 78 | Notifiche agli operatori per campagna pronta, generazione fallita e post fallito; il piano approvato si legge dal calendario della campagna. |
| 116 | Dopo l'approvazione l'operatore corregge il singolo post (modifica, cambia foto, sposta, annulla) senza AI; in revisione può chiedere all'artigiano una risposta e fino a 3 foto. Un errore si corregge senza buttare la campagna. |
| 119 | Rigenera immagine, Cambia immagine dalla campagna e dall'archivio, «Rifai il post», storico dell'AI con i voti, foto da 4:5 a 1,91:1 senza deformazioni. Nate provando l'MVP. |
| 125 | Le immagini AI nascono dall'attività del profilo, non da un laboratorio: il piano scrive un contesto visivo (che attività è, che cosa si fotografa, che cosa è fuori luogo) e le scene dentro quel contesto, con sei inquadrature neutre; cade il divieto di mostrare prodotti, restano persone, testi e marchi. Una gelateria o un negozio di oggettistica non si riconoscono in banchi e attrezzi. Prompt immagine v4, piano v5, analisi v4, post v4; nessuna chiamata AI in più, nessuna migrazione. |
| 126 | L'orologio di prova (`OROLOGIO_GIORNI_AVANTI`) è tolto: `adesso()` è sempre l'ora vera. Spostava l'ora di tutta l'applicazione e lasciava nel database date nel futuro che non si annullavano tornando a 0 (contatori del login bloccati per giorni, sessioni valide più a lungo, post e campagne scaduti, generazioni date per ferme). Per la presentazione `app.cli pubblica-campagna --campagna ID --canale facebook` accoda al worker il job `pubblica_campagna`, con lo stesso lock del tick: fa uscire subito i post approvati di quella campagna e di quel canale, con le date vere e senza fermare niente. Al posto di `pubblica-ora`, `pubblica.py` e dell'arresto e riavvio di `avvia.py`. |

## Accesso e pagine
| ID | Decisione · perché |
|---|---|
| 102 | Sessione che scade senza uso (7 giorni artigiano, 12 ore operatore); l'admin vale come operatore; nessun recupero password per email. |
| 128 | Nuovo artigiano con un invito per email: un link firmato, valido 72 ore e una volta sola, con cui sceglie lui la password; l'operatore non ne vede nessuna e può mandare un nuovo link, che quando parte annulla i precedenti. L'email la manda il worker dopo il salvataggio, con tre tentativi. Nessuno oltre all'artigiano conosce la password, e nessuna password viaggia per email. |
| 104, 117 | Pagine dell'artigiano (Ingresso, Campagne, Calendario, Archivio foto, Profilo) e dell'operatore (Da approvare, Artigiani, Calendario, Storico AI): ognuno trova in un posto ciò che lo riguarda. |
| 113, 118 | Uno stile unico per app e pagine statiche; le scelte visive le fa chi sviluppa con una guida e criteri (WCAG AA, telefono). |
| 124 | Vetrina pubblica su `/` per chi non ha sessione (hero, benefici, come funziona, contatti del consorzio) e pagina `/privacy` raggiungibile senza account; `/accesso` resta la porta del modulo. Il prodotto si presenta da solo prima del login. Entrata con la PR #170. |

## Perimetro e repository
| ID | Decisione · perché |
|---|---|
| 114 | Perimetro dell'MVP: AI vera, pubblicazione su una pagina di prova Meta; ciò che resta fuori è nella [roadmap](roadmap.md) o è congelato (il codice resta, testato, l'interfaccia lo nasconde). Il dettaglio riga per riga è in `archivio/perimetro-mvp.md`. Un prodotto presentabile in sei settimane, senza buttare il lavoro già fatto. |
| 115, 122, 127 | Un solo archivio, `archivio/`, per ciò che non si usa più e per le copie dei documenti prima di riscriverli; nell'archivio si aggiunge e non si modifica. La storia resta consultabile senza confondersi con i documenti vivi. |
| 127 | Il repository è la base per lo sviluppo futuro: documenti per chi legge da fuori (`architettura.md`, `prodotto.md`, questa pagina, `roadmap.md`, `sicurezza.md`, `design.md`), il processo spec-driven in `sdd/` con un ciclo per cartella, i documenti per il cliente in `cliente/`. L'MVP com'è stato consegnato è il tag `v0.1.0-mvp`. |

Le decisioni superate dal perimetro dell'MVP (ritocco AI delle foto, minimi di foto, immagini AI su richiesta, cartoline, spunta e nota interna, metriche e altre) e quelle sostituite sono elencate nel registro.
