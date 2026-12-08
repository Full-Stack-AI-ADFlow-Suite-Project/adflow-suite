/**
 * Barra di avanzamento della generazione dei post, al posto dell'attesa senza
 * numeri. Rilegge GET /campagne/{id}/avanzamento ogni pochi secondi finché la
 * campagna è `inviata` o `in_generazione`; quando la generazione finisce (o si
 * ferma) chiama `onFine`, così la pagina si rilegge e mostra lo stato nuovo.
 *
 * La percentuale la calcola il server, pesando ogni lavoro per il tempo che
 * richiede: un'immagine AI vale circa venti testi, e conta una volta per
 * uscita anche se la usano due social.
 */
import { useEffect, useRef, useState } from "react";
import { Box, Group, Progress, Text } from "@mantine/core";

import {
  avanzamento as leggiAvanzamento,
  type AvanzamentoGenerazione as Avanzamento,
} from "../api/campagne";

/** Ogni quanto si rilegge l'avanzamento, in millisecondi. */
const INTERVALLO_MS = 3000;
const IN_CORSO = ["inviata", "in_generazione"];

const TAPPE: Record<Avanzamento["tappa"], string> = {
  analisi: "Analisi delle foto",
  piano: "Piano della campagna",
  post: "Testi e immagini dei post",
  fine: "Post pronti",
};

function dettaglio(a: Avanzamento): string {
  if (a.stimato) {
    const immagini =
      a.immagini_totali > 0
        ? ` e circa ${a.immagini_totali} ${
            a.immagini_totali === 1 ? "immagine" : "immagini"
          } AI`
        : "";
    return `Circa ${a.post_totali} post da preparare${immagini}.`;
  }
  const post = `${a.post_scritti} post su ${a.post_totali}`;
  if (a.immagini_totali === 0) return post;
  return `${post} · ${a.immagini_create} ${
    a.immagini_totali === 1 ? "immagine AI" : "immagini AI"
  } su ${a.immagini_totali}`;
}

export function AvanzamentoGenerazione({
  campagnaId,
  onFine,
}: {
  campagnaId: number;
  /** La generazione è finita o si è fermata: la pagina si rilegge. */
  onFine?: () => void;
}) {
  const [dati, setDati] = useState<Avanzamento | null>(null);
  // La funzione più recente, senza far ripartire il conto a ogni render.
  const fine = useRef(onFine);
  useEffect(() => {
    fine.current = onFine;
  }, [onFine]);

  useEffect(() => {
    let attivo = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const leggi = async () => {
      try {
        const nuovo = await leggiAvanzamento(campagnaId);
        if (!attivo) return;
        setDati(nuovo);
        if (!IN_CORSO.includes(nuovo.stato)) {
          fine.current?.();
          return;
        }
      } catch {
        // Un errore di rete non ferma la barra: si riprova al giro dopo.
        if (!attivo) return;
      }
      timer = setTimeout(() => void leggi(), INTERVALLO_MS);
    };
    void leggi();
    return () => {
      attivo = false;
      if (timer) clearTimeout(timer);
    };
  }, [campagnaId]);

  const percentuale = dati?.percentuale ?? 0;
  return (
    <Box
      p="sm"
      style={{
        border: "1px solid var(--mantine-color-default-border)",
        borderRadius: 8,
      }}
    >
      <Group justify="space-between" mb={6} wrap="nowrap">
        <Text size="sm" fw={600}>
          {dati ? TAPPE[dati.tappa] : "Preparazione dei post"}
        </Text>
        <Text size="sm" fw={700} c="verde">
          {percentuale}%
        </Text>
      </Group>
      <Progress
        value={percentuale}
        color="verde"
        size="lg"
        radius="xl"
        striped
        animated={percentuale < 100}
        aria-label={`Preparazione dei post: ${percentuale}%`}
      />
      <Text size="xs" c="dimmed" mt={6}>
        {dati ? dettaglio(dati) : "Calcolo dell'avanzamento…"}
      </Text>
    </Box>
  );
}
