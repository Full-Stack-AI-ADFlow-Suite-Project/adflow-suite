# Ciclo 002 · Invito dell'artigiano · la specifica

**Stato: in prova sul branch `demo-fix`** (dal 7 dicembre 2026). Il lavoro è nato come correzione per la demo ed è stato scritto prima del ciclo; questa pagina lo racconta come storia. Va su `main` quando la prova sul branch è finita. La specifica viva è [`../../prodotto.md`](../../prodotto.md) (R-37 e i criteri qui sotto).

## Il problema

Nell'MVP l'operatore creava l'artigiano e vedeva una password provvisoria, lunga, da comunicargli (ADR-103). Non c'era un modo sicuro per farla arrivare: passava su un canale qualunque e la conoscevano in due. In una demo, un pulsante "Copia password" insegnava proprio l'abitudine sbagliata.

## Che cosa cambia

- L'operatore crea l'artigiano con email e nome e **non vede nessuna password**.
- All'artigiano arriva un'email con un link per scegliere la password: vale 72 ore e si usa una volta sola.
- Dalla scheda di un artigiano che non ha ancora attivato, l'operatore manda un nuovo link; quando parte, i precedenti non valgono più.
- In sviluppo e nella demo la posta arriva a Mailpit, che si installa e si avvia con il resto; in produzione serve un server di posta cifrato.

Le alternative considerate (password provvisoria con cambio obbligato, Bitwarden Send, email automatica) e la scelta sono nell'ADR-128.

## Regole

| ID | Regola |
|---|---|
| R-37 | Riscritta: nuovo artigiano con email e nome; nessuna password all'operatore; invito per email, valido 72 ore e una volta sola; nuovo invito dalla scheda finché non attiva. Il testo è in `prodotto.md`. |

Restano com'erano R-29 (nessun recupero password per email) e i permessi: le due rotte nuove senza sessione valgono solo con il link firmato.

## Criteri di accettazione

| ID | Criterio | Test |
|---|---|---|
| CA-117 | L'operatore crea un artigiano: la risposta non contiene nessuna password e l'email con il link parte dal worker, dopo il salvataggio. | `test_ca117_…` in `tests/moduli/accesso/test_invito.py` |
| CA-118 | Il link si usa una volta sola e scade dopo `INVITO_VALIDITA_ORE`; un link alterato, scaduto o già usato dà lo stesso 409, e due attivazioni insieme ne fanno riuscire una sola. | `test_ca118_…` |
| CA-119 | Un nuovo invito annulla i link precedenti solo quando l'email parte: con la posta guasta il link già mandato resta valido. | `test_ca119_…` |
| CA-120 | La password scelta ha almeno 12 caratteri e non è fatta solo di spazi; dopo l'attivazione l'artigiano entra con la sua email e arriva al profilo. | `test_ca120_…` |
| CA-121 | Il token non compare nei log del server; un link falso non blocca nessuna riga; le due rotte pubbliche hanno un limite per indirizzo. | `test_ca121_…` |

Il criterio dell'MVP sul nuovo artigiano, CA-79, resta con il suo test (`test_ca79_…` in `tests/moduli/artigiani/test_nuovo_artigiano.py`), aggiornato al flusso con l'invito; il suo testo archiviato parla ancora della password provvisoria.

## La revisione

Il 7 dicembre una revisione indipendente del branch ([`revisione.md`](revisione.md)) ha dato "approvato con correzioni": nessun rilievo bloccante, 5 importanti e 13 minori. Sono stati corretti tutti lo stesso giorno; da lì vengono l'invio dal worker, il nuovo invito che annulla i vecchi solo se parte, il limite di frequenza, i controlli di produzione più stretti e questo ciclo.
