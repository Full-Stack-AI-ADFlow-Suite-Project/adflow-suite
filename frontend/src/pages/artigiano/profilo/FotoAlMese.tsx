/**
 * «Quante foto puoi preparare al mese?», nel passo «Canali e frequenza»
 * (ADR-132): è la sola risposta sulle foto che il programma usa, per l'avviso
 * `frequenza_alta` del passo 12 (R-25). Le altre due di `foto_policy` (chi
 * scatta, persone) non si chiedono più: le risposte già date restano.
 */
import { Select } from "@mantine/core";

import { SCELTE, type DatiProfilo } from "../../../api/artigiani";

export function FotoAlMese({
  dati,
  cambia,
}: {
  dati: DatiProfilo;
  cambia: <K extends keyof DatiProfilo>(
    campo: K,
    valore: DatiProfilo[K],
  ) => void;
}) {
  const valore = dati.foto_policy?.quantita_mese;
  return (
    <Select
      label="Quante foto puoi preparare al mese?"
      description="Se i post a settimana sono più delle tue foto, prima dell'invio te lo segnaliamo."
      data={SCELTE.quantita_mese}
      clearable
      value={typeof valore === "string" ? valore : null}
      onChange={(v) => {
        // Le altre risposte di foto_policy, se ci sono, restano come sono.
        const p = { ...dati.foto_policy };
        if (v) p.quantita_mese = v;
        else delete p.quantita_mese;
        cambia("foto_policy", Object.keys(p).length ? p : null);
      }}
    />
  );
}
