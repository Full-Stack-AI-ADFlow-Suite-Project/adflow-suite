# Registro di demo-fix

Il registro del lavoro sul branch `demo-fix`, dal 7 al 15 dicembre 2026: le ultime modifiche per la presentazione. Se alla fine tutto funziona, `demo-fix` entra in `main` con una sola PR, e questo registro ne è il riassunto.

## Come si scrive

Una voce per giorno di lavoro, dalla più vecchia alla più recente, con:
- **Fatto**: che cosa è cambiato e perché, con il commit o la decisione (ADR) quando c'è;
- **Prove**: che cosa è stato provato e com'è andata (test, lint, prova a mano, demo);
- **Aperto**: ciò che resta da fare o da verificare. Quando si chiude, si scrive nella voce del giorno in cui si chiude.

```
## GG/12

**Fatto**
- …

**Prove**
- …

**Aperto**
- …
```

## Prima della PR

- [x] `demo-fix` aggiornato con `main` (`git merge origin/main`), se nel frattempo è cambiato: `main` non è cambiato
- [x] Da `backend/`: `uv run alembic upgrade head`, `uv run pytest`, `uv run black --check .`: 4159 passati il 13/12
- [x] Da `frontend/`: `npm run lint`, `npm run build`
- [x] Dalla radice: `uv run python scripts/aggiorna_changelog.py`, e commit del risultato
- [x] Ogni decisione nuova nel registro `docs/sdd/ADR.md` e in `docs/decisioni.md`, con un numero non ancora usato: ADR-128…132
- [x] La sezione Aperto dell'ultima voce vuota, o con ciò che resta portato nella [roadmap](roadmap.md): restano tre cose da fare a mano sui database e sui `.env` di ognuno, che non sono lavori sul codice
- [x] Nella descrizione della PR: che cosa cambia in `core/`, `alembic/`, `requirements*.txt` e nei `domain.py`

---

## 7/12

**Fatto**
- L'operatore crea l'artigiano con email e nome e non vede nessuna password: all'artigiano arriva per email un link di attivazione, firmato, valido 72 ore e una volta sola (ADR-128, supera l'ADR-103; R-37 riscritta, criteri CA-117…CA-121). L'adattatore SMTP accetta cifratura e credenziali; nuovo comando `prova-email`. Cambiano `core/config.py`, `core/coda.py` e `core/limite_login.py`; nessuna migrazione.
- `allinea.py` diventa `prepara.py`: crea i database se mancano e installa Mailpit. `avvia.py` avvia Mailpit quando la posta è locale.
- `backend/scripts/nuovo_database.py NOME` crea un database da demo con admin e operatore pronti.
- Documenti: il ciclo `docs/sdd/002-invito-artigiano/`, raccontato come storia e con la revisione indipendente, e il copione della demo [`guida-demo-invito.md`](guida-demo-invito.md).

## 8/12

**Fatto**
- Tre ritocchi nati provando la demo (ADR-129):
  - un solo avviso sulle immagini AI al passo 12 (R-25);
  - una barra di avanzamento della generazione, nella pagina Campagna dell'artigiano e in Vedi campagna;
  - il prompt dei post v5, con testi meno simili a una didascalia.
- [`cliente/costi-per-la-demo.md`](cliente/costi-per-la-demo.md): che cosa dire in demo su costi e abbonamento.
- `backend/.env.example` aggiornato.

## 10/12

**Fatto**
- Uniti in `demo-fix` i due lavori aperti nelle PR #205 e #206, con i conflitti risolti tenendo le due parti:
  - **PR #205**: la presentazione della demo, versione zero, con il suo generatore, in [`cliente/presentazione-demo.pptx`](cliente/presentazione-demo.pptx) e [`cliente/presentazione-demo/`](cliente/presentazione-demo/LEGGIMI.md); il questionario per l'artigiano in [`cliente/questionario-artigiano.pdf`](cliente/questionario-artigiano.pdf);
  - **PR #206**: il costo delle immagini AI è token × prezzo, con i prezzi di OpenRouter. La decisione diventa l'ADR-130, perché il 128 e il 129 sono già usati qui.
- Modelli in `backend/.env.example`: Claude Sonnet 5.5 per visione e testo, Nano Banana 2.1 per le immagini, entrambi via OpenRouter, con il listino del 10/12/2026. Il modello delle immagini scritto l'8/12 aveva `openai/` ripetuto due volte.
- Chiuse senza unirle le PR #205 e #206, con un commento che rimanda qui: il loro lavoro è già in `demo-fix`.

**Prove**
- Backend, dopo l'unione: `uv run alembic upgrade head`, `uv run pytest` (4114 passati, 44 saltati, 1 xfail) e `uv run black --check .` senza errori.
- Frontend: `npm run lint` e `npm run build` senza errori.

**Aperto**
- Ognuno aggiorna il proprio `backend/.env`: modelli, i tre prezzi nuovi delle immagini (`AI_PREZZO_IMMAGINE_*_MILIONE`) e le variabili dell'invito. `prepara.py` copia `.env.example` solo se `.env` manca.
- Una generazione vera con Nano Banana 2.1 via OpenRouter: controllare nello Storico AI i token e il costo di un'immagine (atteso circa 0,034–0,042 $).
- Ricontrollare i prezzi sulla pagina di OpenRouter: da questo ambiente non era raggiungibile.
- La presentazione è la versione zero: si cambia in `cliente/presentazione-demo/genera.js` e si rigenera.

## 12/12

**Fatto**
- Presentazione riordinata sulla traccia dell'esercitazione: copertina, poi la richiesta del cliente (le tre richieste della traccia e la risposta di AdFlow), le quattro scelte (profilo, campagna, human in the loop, l'AI social media manager sotto controllo), web service in due slide, scelte tecnologiche, particolarità, prospettive di sviluppo e passaggio alla demo. Le slide della tutela dell'artigiano e dell'AI sotto controllo diventano una sola; i servizi esterni passano nella prima slide dei web service, gli adattatori veri e finti nelle particolarità. Note del relatore riscritte dove cambia il filo del discorso.

- Questionario per l'artigiano riscritto: 22 domande in otto aree, con più domande sui post (lunghezza, tono, correttezza, prima frase, hashtag), sul piano di marketing, sulla regolarità e sul prezzo (fasce da 20 € in su). Tolta la domanda sul numero dei post, che l'artigiano sceglie liberamente. «Attività» al posto di «bottega», «operatore» senza «del consorzio», sempre con il «Lei».

**Prove**
- Presentazione rigenerata con `node genera.js`: il file supera il controllo di validità; ogni slide guardata dopo la conversione in immagini.
- Questionario: PDF rigenerato da `questionario.html`, tre pagine A4 guardate una per una.

## 13/12

**Fatto**
- Corretto in `frontend/src/api/http.ts` l'errore 401 di login e verifica della sessione: si legge il messaggio del server, non più sempre «Sessione scaduta.».
- Sul branch `demo-fix-orari`, nato da `demo-fix`: orari e chiusure (R-51, ADR-131). Al passo «Eventi e chiusure» del profilo l'orario della settimana e le festività prendono il posto delle note libere; una volta al mese, in una campagna con almeno 4 post per canale, un'uscita con immagine AI li comunica, con gli orari scritti dal codice. Migrazione 015, prompt del piano e dei post v6.
- Sullo stesso branch il profilo passa da 9 a 8 passi (ADR-132). «Quante foto puoi preparare al mese?» va in «Canali e frequenza»; «chi scatta» e «persone» non si chiedono più. Solo frontend e documenti; aggiornati anche pitch, proposta tecnica e il generatore della presentazione.
- Corretti i rilievi della revisione indipendente di orari e chiusure (R-51, ADR-131). Al più 20 festività anche nel frontend, e ognuna di al più 60 giorni (una fine prima dell'inizio vale l'anno dopo: «dal 22/08 al 08/08» era quasi un anno). «Cambia foto» verso una foto vera toglie dal post informativo il riquadro degli orari, e il post non conta più nel mese; «Rigenera immagine» lo rimette. La modifica a mano dell'operatore resta com'è scritta, anche senza riquadro: scritto come limite. `architettura.md` §6 elenca `ha_orari`, `testo_degli_orari` e `senza_orari`.
- Rigenerata `cliente/presentazione-demo.pptx` con `node genera.js`: profilo in otto passi e prompt `analisi_v4`, `piano_v6`, `post_v6`, `immagine_v4`. Controllate le 12 slide e le note sul testo estratto dal file, misurati con le metriche di Calibri i riquadri al limite; rotte, codici di errore, validatore e frasi dei prompt tornano con il codice. Poi orari e chiusure (R-51) nella slide del profilo: la pillola «Eventi ricorrenti» diventa «Eventi e chiusure», come il passo 7, e le note delle slide del profilo e della campagna dicono degli orari e del post del mese che li ricorda, con gli orari scritti dal codice.
- Corretto il costo delle chiamate di testo e di analisi in `adapters/ai/litellm.py` (R-44): per `openrouter/anthropic/claude-sonnet-5.5`, che non ha nel listino, LiteLLM risponde 0 invece di un errore, e il costo restava 0. Ora un costo 0 con dei token vale come prezzo sconosciuto e si usano `AI_PREZZO_INGRESSO_MILIONE` e `AI_PREZZO_USCITA_MILIONE`. Nella campagna 3 del database locale le 30 chiamate di Sonnet ricalcolate una volta dai token con gli stessi prezzi: il costo AI della campagna passa da 0,2047 $ (solo le immagini) a 0,6587 $. Poi l'unica chiamata di Sonnet della campagna 2: da 0 a 0,0084 $. Nel database locale non resta nessuna chiamata a costo 0 con dei token.
- Revisione indipendente con GLM dei lavori del 13/12, sui criteri C1–C10 (R-51, documenti, confini tra moduli, validazione, migrazione 015, riquadro degli orari, test, profilo a 8 passi, 401, costo di Sonnet): approvato con correzioni. Corretti i due rilievi da fare prima del merge. `_costo_immagine` non prende più per buono un costo 0 di LiteLLM e passa al prezzo fisso `AI_PREZZO_IMMAGINE`, come `_uso` per i testi (R-44). La fixture `ai` di `test_litellm.py` azzera i prezzi a token delle immagini, che prima arrivavano dal `.env` locale: i due test che fallivano con un `.env` completo ora passano su ogni computer.
- Confrontato il costo della campagna 3 con il conto di OpenRouter del 13/12 (34 chiamate): i testi di Sonnet coincidono chiamata per chiamata (0,454 $); le 4 immagini costano 0,221 $ sul conto e 0,205 $ nello storico. La differenza non è una commissione: OpenRouter conta per ogni immagine 1.680 token d'immagine a 30 $ per milione e 500–650 token di testo a 7,50 $, e la risposta che arriva al codice porta solo i primi. Scritto come limite in `roadmap.md` (T5-131) e in `decisioni.md` (ADR-130 diceva «mai più basso del vero»). `cliente/costi-per-la-demo.md` aggiornato con i numeri del conto: 0,675 $ (≈ 0,60 €) per una campagna di un mese con 24 post, due terzi nei testi.
- Rilievo 2 della revisione: un test in `test_litellm.py` controlla che al profilo per l'AI non vadano `orari`, `chiusure`, `orari_settimana` e `festivita`. Gli altri rilievi nella roadmap: il post informativo con l'immagine non creata e il riquadro troppo lungo tra i limiti noti, il giorno mancante accettato dal frontend nel debito tecnico; il ritocco delle foto, fuori da `main`, dovrà rinumerare la sua migrazione 015. Il rilievo su `sdd/001-mvp/tasks.md` («passi 1–9») resta com'è: è la storia di un ciclo chiuso.
- `cliente/pitch.md` segnato come superato dalla presentazione della demo: è la scaletta del 6/11, con i numeri e i modelli di allora, e non si aggiorna più. In `cliente/LEGGIMI.md` lo stato del pitch, della presentazione (rigenerata il 13/12) e dei costi per la demo (numeri del 13/12).
- Chiusi due aperti del 10/12 con il conto di OpenRouter. I prezzi di `backend/.env` sono quelli fatturati: Sonnet 5.5 a 2 e 10 $ per milione, Nano Banana 2.1 a 1,50, 7,50 e 30 $; il costo di ogni chiamata torna esatto con questi prezzi. La generazione vera con Nano Banana 2.1 è fatta: un'immagine costa circa 0,055 $ sul conto, non 0,034–0,042 $ come atteso, perché ha 1.680 token d'immagine e non 1.120.
- Chiuso l'aperto sulla generazione vera di R-51, con la campagna 3 (dal 17/12 al 15/01, Sonnet 5.5): un'uscita informativa per mese, il 19/12 e il 9/01, mai la prima, con l'immagine AI su Facebook e Instagram. Le quattro introduzioni non scrivono orari né date; il riquadro sta tra il testo e «Immagine creata con AI».
- `demo-fix` unito in `main` con un merge fatto da git, senza PR su GitHub (il comando `gh` non c'era): la descrizione della PR è nel messaggio del merge. Versione 0.3.0 nel changelog e tag `v0.3.0`. In `AGENTS.md`: il codice è fermo, resta da sistemare solo la presentazione della demo.
- Chiuso l'aperto del 10/12 sulla presentazione: non è più la versione zero, riordinata il 12/12 e rigenerata oggi.

**Prove**
- Backend: `uv run alembic upgrade head`; `uv run pytest`: 4144 passati, 44 saltati, 1 xfail, 2 falliti. I due falliti sono i test sul costo delle immagini in `test_litellm.py`: falliscono uguali sul commit di partenza con lo stesso `backend/.env`, perché il costo dipende dai prezzi scritti lì. Test nuovi su profilo, riquadro degli orari, controllo del piano e generazione con l'AI finta; `test_tabelle.py` prova anche la migrazione 015. `uv run black --check .` senza errori.
- Frontend: `npm run lint` e `npm run build` senza errori.
- Profilo a 8 passi: `npm run lint` e `npm run build` senza errori.
- Rilievi della revisione: `uv run pytest`: 4153 passati, 44 saltati, 1 xfail, gli stessi 2 falliti di `test_litellm.py`. Test nuovi su durata e numero delle festività, `senza_orari`, cambio foto e rigenerazione dell'immagine sul post informativo, conteggio del mese. `uv run black --check .`, `npm run lint` e `npm run build` senza errori.
- Costo di Sonnet: `uv run pytest tests/adapters/ai/test_litellm.py`: 105 passati, gli stessi 2 falliti; due test nuovi (costo 0 con token → prezzi della configurazione; senza token resta 0).
- Dopo i rilievi della revisione con GLM: `uv run pytest`: **4159 passati**, 44 saltati, 1 xfail, **nessun fallito**: i due test di `test_litellm.py` non dipendono più dal `.env` locale. `uv run black --check .` senza errori; il frontend non è cambiato.

**Aperto**
- I profili già scritti hanno ancora le vecchie note `orari` e `chiusure`: portato nella [roadmap](roadmap.md), limiti noti. Per la demo, il profilo «Ceramiche d'Autore» del database locale ha la festività «natale» dal 24/08 al 27/08 (forse 24/12–27/12) e il pomeriggio alle 15:30–19:30, mentre la vecchia nota diceva 16–19: da controllare prima della demo.
- Dal 10/12: ognuno aggiorna il proprio `backend/.env` (modelli, i tre prezzi delle immagini `AI_PREZZO_IMMAGINE_*_MILIONE`, le variabili dell'invito); `prepara.py` copia `.env.example` solo se `.env` manca.
- Le chiamate di Sonnet generate prima della correzione in altri database hanno ancora costo 0: si ricalcolano dai token con i prezzi della configurazione.
