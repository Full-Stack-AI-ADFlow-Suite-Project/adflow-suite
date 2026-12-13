# Roadmap · AdFlow Suite

Ciò che non c'è ancora o non è finito: le funzioni rimaste fuori dall'MVP, ciò che manca per andare in produzione, i limiti noti, il debito tecnico e le idee. Non è un piano con date: ogni voce si sceglie e, se è grande, diventa un ciclo in [`sdd/`](sdd/LEGGIMI.md).

- **Da riattivare**: il codice esiste ed è testato, ma nell'MVP è congelato: l'interfaccia lo nasconde e nel codice porta un commento che comincia con "Congelato". Notifiche ed email al catcher locale portano lo stesso commento ma sono attive: non si estendono finché non arrivano le email vere (Operatore e account); l'adattatore SMTP è stato esteso solo con cifratura e credenziali per l'invito dell'artigiano (ADR-128).
- **Da costruire**: ci sono solo l'analisi e, a volte, le tabelle già pronte. Le regole (R-xx) e i criteri (CA-xx) di ciò che è da costruire sono in `archivio/fuori-mvp.md`.
- **Origine**: la riga del perimetro dell'MVP (A…J, in `archivio/perimetro-mvp.md`), l'ADR, le regole e i criteri.

## Contenuti e AI

| Voce | Stato | Origine |
|---|---|---|
| Caroselli: più foto in un post | Da riattivare | A8; R-21, R-28 |
| Foto d'archivio della bottega come rimpiazzo, prima dell'immagine AI | Da riattivare | A10; R-27 |
| Ritocco delle foto con l'AI, versioni delle foto, "ritocca di nuovo" e scelta della versione. Un'implementazione mai unita è nel tag `archivio/ritocco-modifiche-locali` (`archivio/branch.md`) | Da costruire | C4; R-03, R-17 |
| Analisi AI della foto che l'artigiano carica con una richiesta del consorzio (oggi la giudica l'operatore) | Da costruire | ADR-116; R-46 |
| Immagini AI chieste dall'artigiano con un gruppo `create_ai` | Da costruire | A4; R-19 |
| Immagini AI che partono da una foto vera (prodotto ambientato, sfondo nuovo) | Da costruire | proposta del team del 12/10 |
| Espansione della foto con l'AI per le proporzioni dei canali (outpainting) | Da costruire | ADR-119 |
| Anteprima della foto sistemata con la scelta «taglia o bordi» per post | Da costruire | ADR-119 |
| Esportazione dello storico dell'AI | Da costruire | ADR-119 |
| Varianti dei post per test A/B sull'engagement | Da costruire | proposta del team del 12/10 |
| Crediti immagine per fascia e pacchetti extra | Da costruire | A12; proposta del team del 12/10 |

## Dashboard e metriche

| Voce | Stato | Origine |
|---|---|---|
| Metriche di engagement per post, campagna e canale, lette ogni giorno | Da costruire | E2; R-39; CA-44, CA-75 |
| Report settimanale agli operatori e riepilogo di fine campagna all'artigiano | Da costruire | R-39 |
| Calendario mensile, con trascinamento dei post (nell'MVP la settimana, ADR-117) | Da costruire | E1; R-48 |
| Orari dei post scelti dalle metriche della pagina | Da costruire | appunti in archivio (sfasamento e orari) |

## Operatore e account

| Voce | Stato | Origine |
|---|---|---|
| Spunta "va bene", nota interna, togli canale | Da riattivare | B4; R-30, R-32 |
| Richiesta all'artigiano con un link a tempo, da telefono e senza password (nell'MVP passa dal suo account) | Da costruire | ADR-116; R-46 |
| Indicatore di recuperabilità della campagna in revisione (chiedere all'artigiano o respingere) | Da costruire | ADR-116 |
| Motivi codificati della sospensione e misure per motivo (nell'MVP una nota libera) | Da costruire | ADR-116; R-33 |
| Ingresso dell'operatore con "Da sistemare"; nell'elenco artigiani codice, iscrizione e stato degli account per canale; pagina a parte delle campagne chiuse (elenco, pagina e campagne dell'artigiano sono nell'MVP, ADR-117) | Da costruire | R-29, R-38 |
| Archivio foto modificabile: caricare, eliminare e organizzare le foto della bottega (nell'MVP in sola lettura, ADR-117); rotte `/archivio` e pagina del profilo già scritte | Da riattivare | R-27, R-47 |
| Anagrafica completa: codice ART, codice consorzio, telefono, iscrizione sospesa | Da costruire | R-37 |
| Collegamento degli account social di ogni artigiano (OAuth), con Advanced Access, App Review e verifica aziendale di Meta | Da costruire | D3 |
| Campagna sospesa quando un permesso scade o un account si scollega | Da costruire | D5; R-07; CA-40 |
| Promemoria agli operatori 48 ore prima dell'inizio | Da costruire | B7; R-06; CA-42 |
| Email vere al posto del catcher locale: un server SMTP del consorzio con SPF, DKIM e DMARC sul dominio (l'adattatore con cifratura e credenziali e `app.cli prova-email` ci sono già, ADR-128). Con il server configurato partono davvero sia gli inviti sia le notifiche agli operatori: le notifiche restano congelate nel perimetro, non nell'invio | Da configurare | D4 |

## Prodotto e business

| Voce | Stato | Origine |
|---|---|---|
| Abbonamento a fasce (es. Bottega, Vetrina, Quotidiano), prezzi e fatturazione; chi paga tra artigiano e consorzio | Da costruire | R-26; proposta del team del 12/10 |
| Approvazione dei post da parte dell'artigiano | Da costruire | appunti in archivio (note sul flusso) |
| Anagrafica e accesso dal sito del consorzio | Da costruire | ADR-05 |
| Altri canali (LinkedIn, TikTok, X) e video | Da costruire | appunti in archivio (note sul flusso) |
| Più consorzi; app mobile; calendario con trascinamento | Da costruire | appunti in archivio (note sul flusso) |

## Prima della produzione

Ciò che la valutazione di sicurezza del 30/10/2026 (`archivio/valutazione-sicurezza.md`) e la simulazione di accettazione (`archivio/accettazione/sintesi.md`, rilievi RL-xxx) hanno lasciato aperto. MFA, recupero password e tetto di spesa AI cambiano il perimetro del prodotto. Il riepilogo della sicurezza di oggi è in [`sicurezza.md`](sicurezza.md).

| Voce | Rilievi |
|---|---|
| Prova finale del percorso della demo con AI e Meta veri, da database vuoto, con il costo registrato (era la voce P-01 della corsia della presentazione, in `archivio/tasks-sprint-3-5.md`) | — |
| Rilascio e staging: container, compose, proxy, rollback; la prova di TLS e proxy (oggi solo locale) ripetuta su uno staging vero, backend raggiungibile solo dal proxy, redirect HTTPS e HSTS, access log senza query string | RL-032, RL-033, issue #17 |
| Segreti in un secret manager, con rotazione e revoca coordinate; chiave dedicata per le foto firmate, distinta da quella dei contatori del login; token Meta con i permessi minimi; utente del database con privilegi minimi; backup cifrati con un ripristino provato | RL-038 |
| CSRF e CORS: caso del sottodominio non autorizzato, API same-origin o allowlist esatta | — |
| Sessioni: MFA per operatore e admin, durata massima assoluta, revoca di tutte le sessioni di un utente, reset della password con token monouso (può riusare il link firmato dell'invito, ADR-128) | — |
| Abuso e spesa: rate limit per endpoint su upload e job, limiti di concorrenza, budget e interruttore sul provider AI, limiti al proxy sulle foto pubbliche | — |
| Osservabilità: log centralizzati con allarmi, eventi anche per ruoli, approvazioni e pubblicazioni, procedura di risposta agli incidenti; prove di carico complete | RL-031 |
| CI: aggiornamenti automatici e lock delle dipendenze transitive, scansione dei segreti, mypy, copertura, E2E, Actions fissate a uno SHA | RL-001, RL-002, RL-003, RL-008, RL-030 |
| Privacy e AI Act: inventario dei dati, che cosa va al provider AI, conservazione e cancellazione (anche dello storico AI), registro, DPA, DPIA | RL-019, RL-040…RL-044 |
| Storage delle foto condiviso tra le istanze, token social cifrati | RL-017, RL-034, RL-039 |

## Limiti noti

Trovati durante la simulazione di accettazione e la corsia rapida, e non corretti. Il contesto di ognuno è nella nota dello sprint 5 in `archivio/tasks-sprint-3-5.md`.

| Limite | Dove |
|---|---|
| Disco pieno non gestito nelle immagini AI (e nell'archivio foto, congelato), con il file troncato lasciato su disco | T5-123 |
| Byte NUL nei filtri di ricerca, nei campi dei form, nella `pagina` dello storico AI, in `GET /foto/{id}/pubblica` e nelle rotte `/archivio` congelate; il test di accettazione del NUL va riletto | T5-135 |
| Il registro eventi segna i 429 e i 503 delle azioni AI come `login_*` | T5-124 |
| `cambia_foto` con «Riscrivi anche il testo» scrive l'intervento sul post senza bloccarlo | T5-122 |
| I 500 non gestiti escono senza le intestazioni di sicurezza | T5-134 |
| Dipendenze vulnerabili: `filelock` (la correzione richiede `litellm` 4.x) e `black` (solo sviluppo) | T5-133 |
| Il costo delle immagini AI nello storico è token × listino dal 10/12/2026 (ADR-130), ma resta una stima: i prezzi sono quelli scritti in `backend/.env`, non l'importo che il provider addebita, e via OpenRouter la risposta porta solo i token dell'immagine (1.680 per un'immagine di Nano Banana 2.1), senza i 500–650 token di testo che OpenRouter conta a 7,50 $ per milione: confrontato con il conto del 13/12, ogni immagine risulta più bassa di circa 0,004 $ (7–8%). Per i testi lo storico coincide con il conto | T5-131 |
| Con 1 foto e 3 post il piano ha dato l'immagine AI a tutti e tre: da capire se è un difetto | T5-131 |
| Orari e chiusure (R-51): i profili scritti prima del 13/12/2026 hanno ancora le note libere `orari` e `chiusure`, che non si usano più, e vanno riportati a mano nei campi nuovi; il seed di `app/cli.py` non tocca un profilo che esiste già. Una migrazione che li legga non c'è: le note sono testo libero | ADR-131 |
| Orari e chiusure (R-51): se l'immagine AI del post informativo non si crea, il post tiene il riquadro degli orari e conta nel mese per le altre campagne della bottega finché «Rigenera immagine» non riesce; il blocco `immagine_non_creata` intanto non lo lascia approvare | ADR-131, revisione del 13/12/2026 |
| Orari e chiusure (R-51): con molti giorni diversi e molte festività il riquadro degli orari può superare la lunghezza consigliata del canale; il validatore lo segna come avviso, non come blocco | ADR-131, revisione del 13/12/2026 |
| Il contrasto è stato misurato su porte diverse dalla 8000: `npm run test:e2e` va rilanciato dove è libera | T5-136 |
| Le foto della demo non sono nel repository e non ne sono scritti autore e posto; la cartella usata contiene un mosaico con attori riconoscibili, da togliere o tenere con una scelta esplicita | T5-132 |
| `test_api_download_foto_pubblica_firma_alterata_restituisce_404` fallisce circa una volta su 256: se la firma finisce già con `99`, cambiarla in `99` la lascia valida. La correzione tocca solo il test | — |
| La suite parte solo se il database dei test si chiama `adflow_test` su `localhost:5432`: è voluto (protegge i dati), ma impedisce database isolati per più copie di lavoro | RL-012 |

## Interfaccia

Rilievi dell'audit dell'interfaccia del 4/11/2026 ancora aperti (RL-047, RL-048 e RL-049 sono corretti nella PR #170). Continuano la numerazione dei 44 rilievi della simulazione di accettazione ma non sono nel suo registro: il loro elenco è questo. Il report con gli screenshot è nel tag `v0.1.0-mvp`, in `.impeccable/critique/`.

Da correggere:

- **RL-045**: le foto caricate si vedono come nomi file, non miniature (`Passo11.tsx`): l'artigiano non può verificare l'upload. `urlFotoFile()` esiste ed è già usata in `VistaStato` e `RichiestaConsorzio`.
- **RL-046**: il calendario della campagna mostra un segnaposto «AI 1:1» al posto dell'immagine AI, mentre `ArchivioFoto` allo stesso ruolo mostra l'immagine vera (`CalendarioCampagnaView.tsx` contro `ArchivioFoto.tsx`).
- **RL-050**: resti della demo: link morto «Post su {canale}» (`PostCard.tsx`), «operatore n. 7» con l'ID invece del nome, errore grezzo «Stato non previsto: {stato}» (`VistaStato.tsx`), `Badge` dentro `Text` in `Artigiani.tsx`.
- **RL-052**: attriti d'uso: il date picker di `Passo10` ammette una data che il validatore poi rifiuta; gli errori di upload si sovrascrivono e resta solo l'ultimo; «Rimuovi queste foto» elimina serie e descrizione senza conferma; la dichiarazione del passo 12 è rossa prima di toccarla; «Chiama il consorzio» non è un link `tel:`/`mailto:`; i tooltip degli stati ci sono solo per l'operatore; `aria-expanded` mancante sui toggle; 3 `<img>` dell'operatore senza `loading="lazy"`; `Guscio` ricarica il profilo a ogni pagina.
- **RL-053**: select di filtro in «Campagne da approvare» senza etichetta visibile né valore selezionato leggibile, soprattutto da telefono.
- **RL-055**: le tile foto non danno feedback se l'immagine non si carica: resta un riquadro grigio vuoto, indistinguibile da un caricamento lento.

Proposte:

- **RL-051**: lo stesso stato appare «inviata» (`SceltaCampagna`) e «In lavorazione» (`ElencoCampagne`); tre schemi colore diversi per i canali e tre per le immagini AI; `Passo12` salta da h2 a h4; grigi freddi `#e9ecef` fuori palette in 5 file.
- **RL-054**: le barre «Entro quando» sono gialle identiche su ogni riga: l'urgenza non si legge nella barra e si accavalla col bordo rosso di «Preparazione non riuscita».

## Debito tecnico

| Voce | Perché conta |
|---|---|
| Il frontend non ha test dei componenti: c'è solo il percorso end-to-end con Playwright (`frontend/e2e/`) | Ogni modifica all'interfaccia si verifica a mano. Una base con Vitest, Testing Library e MSW è già scritta nell'ondata b del ritocco (`archivio/branch.md`, RT-09) |
| `backend/app/moduli/campagne/service.py` supera le 1.700 righe; `contenuti/service.py` e `contenuti/interventi.py` le 800 | Sono i file più toccati: dividerli per tema (bozza, foto, decisioni, richiesta) li renderebbe più facili da rivedere |
| Il codice congelato (archivio come rimpiazzo, notifiche ed email, nota interna, togli canale, spunta) resta nel prodotto e nei test | Va riattivato con un ciclo o tolto con una decisione: tenerlo per sempre costa manutenzione |
| Orari della settimana (R-51) con un giorno mancante: il frontend (`api/artigiani.ts`) lo accetta e il server risponde con un errore generico. Dal form non succede, che scrive sempre i sette giorni | I due controlli devono dire la stessa cosa; oggi la differenza si vede solo passando dall'API (revisione del 13/12/2026) |
| Il ritocco delle foto (44 commit, migrazione 015) non è mai entrato in `main` | Più resta fuori, più costa riportarlo: `archivio/branch.md` dice come. Dal 13/12/2026 la 015 di `main` è orari e chiusure (ADR-131): riportandolo, la sua migrazione va rinumerata |

## Idee

Non sono lavori decisi: si possono fare, fare in parte o lasciare.

- **Interfaccia oltre i rilievi**: ritocchi d'uso e di stile, le pagine che la prova con le persone ha segnalato, il telefono. Si può fermare a singole pagine.
- **Sistema di log**: oggi ci sono il log JSONL e il tracciamento delle richieste (`core/log_jsonl.py`, `tracciamento_richieste.py`). Un posto unico dove leggere errori, job del worker, pubblicazioni e chiamate AI, con livelli e filtri: da un visore dei file fino a uno strumento esterno.
- **Prompt dell'AI**: migliorare i prompt del piano, dei testi e delle immagini (`adapters/ai/prompts/`, `moduli/contenuti/generazione.py`), confrontando le versioni con i numeri e i voti dello storico dell'AI, un prompt alla volta.
- **Trattamento delle foto**: migliorare la sistemazione (`moduli/campagne/sistemazione_foto.py`): ritaglio sul soggetto, bordi, esposizione, qualità del JPEG; più avanti l'espansione con l'AI (in Contenuti e AI).
