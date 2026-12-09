/**
 * Stato degli account social nel passo "Canali e frequenza" del profilo.
 *
 * Nell'MVP l'artigiano non collega i propri account (D3, roadmap): si pubblica
 * sulla pagina di prova configurata dal consorzio in backend/.env. Il riquadro
 * dice, canale per canale, se quella configurazione c'è davvero, così la
 * pagina non fa credere che il collegamento si faccia qui.
 */
import { useEffect, useState } from "react";
import { Badge, Group, Paper, Stack, Text } from "@mantine/core";

import {
  canali as apiCanali,
  type CanaleCollegato,
} from "../../../api/artigiani";

const NOMI: Record<string, string> = {
  facebook: "Facebook",
  instagram: "Instagram",
};

// Conta solo pubblicazione_reale: `collegato` nell'MVP è vero per ogni profilo
// salvato (gli account si preparano al primo salvataggio), quindi al primo
// giro del profilo sarebbe falso anche con le chiavi in .env.
function stato(c: CanaleCollegato): {
  etichetta: string;
  colore: string;
  nota: string;
} {
  if (c.pubblicazione_reale)
    return {
      etichetta: "Collegato",
      colore: "green",
      nota: "I post approvati escono sulla pagina collegata dal consorzio.",
    };
  return {
    etichetta: "In prova",
    colore: "yellow",
    nota: "Il collegamento con Meta non è configurato: i post non escono davvero.",
  };
}

export function StatoAccountSocial() {
  const [canali, setCanali] = useState<CanaleCollegato[] | null>(null);

  useEffect(() => {
    apiCanali()
      .then(setCanali)
      .catch(() => setCanali([]));
  }, []);

  if (canali === null || canali.length === 0) return null;

  return (
    <Paper withBorder radius="md" p="md">
      <Text size="sm" fw={500} mb="xs">
        I tuoi account social
      </Text>
      <Stack gap="xs">
        {canali.map((c) => {
          const s = stato(c);
          return (
            <Group key={c.canale} gap="sm" wrap="nowrap" align="flex-start">
              <Badge color={s.colore} variant="light" miw={110}>
                {s.etichetta}
              </Badge>
              <div>
                <Text size="sm" fw={500}>
                  {NOMI[c.canale] ?? c.canale}
                </Text>
                <Text size="xs" c="dimmed">
                  {s.nota}
                </Text>
              </div>
            </Group>
          );
        })}
      </Stack>
      <Text size="xs" c="dimmed" mt="sm">
        Il collegamento degli account lo gestisce il consorzio.
      </Text>
    </Paper>
  );
}
