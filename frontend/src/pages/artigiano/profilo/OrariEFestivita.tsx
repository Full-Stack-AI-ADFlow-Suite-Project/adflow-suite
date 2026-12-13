/**
 * Passo 7 «Eventi e chiusure» · orari di apertura e festività (R-51). Prendono il posto delle note
 * libere «orari» e «chiusure». Servono solo al post su orari e chiusure: il
 * sistema li riporta così come sono, al più una volta al mese, in un post con
 * immagine AI.
 */
import {
  Alert,
  Button,
  Checkbox,
  Group,
  Paper,
  Select,
  SimpleGrid,
  Stack,
  Text,
  TextInput,
  Title,
} from "@mantine/core";

import {
  GIORNI,
  MAX_FESTIVITA,
  MESI,
  NOMI_GIORNI,
  settimanaTipo,
  type DatiProfilo,
  type Fascia,
  type Festivita,
  type Giorno,
} from "../../../api/artigiani";

type Cambia = <K extends keyof DatiProfilo>(
  campo: K,
  valore: DatiProfilo[K],
) => void;

const OPZIONI_MESI = MESI.map((nome, i) => ({
  value: String(i + 1).padStart(2, "0"),
  label: nome,
}));
const OPZIONI_GIORNI = Array.from({ length: 31 }, (_, i) => ({
  value: String(i + 1).padStart(2, "0"),
  label: String(i + 1),
}));

/** Giorno e mese ("MM-GG"), senza anno: vale ogni anno. */
function GiornoDellAnno({
  etichetta,
  valore,
  cambia,
}: {
  etichetta: string;
  valore: string;
  cambia: (valore: string) => void;
}) {
  const [mese, giorno] = valore ? valore.split("-") : ["", ""];
  return (
    <Group gap="xs" align="flex-end" wrap="nowrap">
      <Select
        label={`${etichetta}: giorno`}
        data={OPZIONI_GIORNI}
        value={giorno || null}
        onChange={(g) => cambia(`${mese || "01"}-${g ?? "01"}`)}
        w={110}
      />
      <Select
        label="mese"
        data={OPZIONI_MESI}
        value={mese || null}
        onChange={(m) => cambia(`${m ?? "01"}-${giorno || "01"}`)}
        w={150}
      />
    </Group>
  );
}

export function OrariEFestivita({
  dati,
  cambia,
  errori,
}: {
  dati: DatiProfilo;
  cambia: Cambia;
  errori: Record<string, string>;
}) {
  const orari = dati.orari_settimana;
  const festivita = dati.festivita ?? [];

  const cambiaGiorno = (giorno: Giorno, fasce: Fascia[]) =>
    orari && cambia("orari_settimana", { ...orari, [giorno]: fasce });
  const cambiaFascia = (
    giorno: Giorno,
    i: number,
    campo: keyof Fascia,
    valore: string,
  ) =>
    orari &&
    cambiaGiorno(
      giorno,
      orari[giorno].map((f, n) => (n === i ? { ...f, [campo]: valore } : f)),
    );
  const cambiaFestivita = (i: number, voce: Festivita) =>
    cambia(
      "festivita",
      festivita.map((f, n) => (n === i ? voce : f)),
    );

  return (
    <Stack gap="md">
      <Title order={3}>Orari di apertura</Title>
      <Text size="sm" c="dimmed">
        Se li indichi, una volta al mese esce un post che li ricorda ai tuoi
        clienti, con i giorni di chiusura e le prossime festività. Esce solo
        quando nella campagna c&apos;è un&apos;immagine creata con l&apos;AI.
      </Text>
      {errori.orari_settimana && (
        <Alert color="red">{errori.orari_settimana}</Alert>
      )}
      {orari === null ? (
        <Group>
          <Button
            variant="light"
            onClick={() => cambia("orari_settimana", settimanaTipo())}
          >
            Indica gli orari
          </Button>
        </Group>
      ) : (
        <>
          {GIORNI.map((giorno) => {
            const fasce = orari[giorno] ?? [];
            const chiuso = fasce.length === 0;
            return (
              <Paper key={giorno} withBorder p="sm" radius="sm">
                <Group justify="space-between" align="center" mb="xs">
                  <Text fw={500} tt="capitalize">
                    {NOMI_GIORNI[giorno]}
                  </Text>
                  <Checkbox
                    label="Chiuso"
                    checked={chiuso}
                    onChange={(e) =>
                      cambiaGiorno(
                        giorno,
                        e.currentTarget.checked
                          ? []
                          : [{ apre: "09:00", chiude: "13:00" }],
                      )
                    }
                  />
                </Group>
                {!chiuso && (
                  <Stack gap="xs">
                    {fasce.map((f, i) => (
                      <SimpleGrid
                        key={i}
                        cols={{ base: 2, sm: 3 }}
                        spacing="sm"
                      >
                        <TextInput
                          type="time"
                          label={`${i === 0 ? "Apre" : "Riapre"} (${NOMI_GIORNI[giorno]})`}
                          value={f.apre}
                          onChange={(e) =>
                            cambiaFascia(
                              giorno,
                              i,
                              "apre",
                              e.currentTarget.value,
                            )
                          }
                        />
                        <TextInput
                          type="time"
                          label={`Chiude (${NOMI_GIORNI[giorno]})`}
                          value={f.chiude}
                          onChange={(e) =>
                            cambiaFascia(
                              giorno,
                              i,
                              "chiude",
                              e.currentTarget.value,
                            )
                          }
                        />
                        {i === 1 && (
                          <Group align="flex-end">
                            <Button
                              variant="subtle"
                              color="red"
                              size="xs"
                              onClick={() =>
                                cambiaGiorno(giorno, fasce.slice(0, 1))
                              }
                            >
                              Togli la pausa
                            </Button>
                          </Group>
                        )}
                      </SimpleGrid>
                    ))}
                    {fasce.length === 1 && (
                      <Group>
                        <Button
                          variant="subtle"
                          size="xs"
                          onClick={() =>
                            cambiaGiorno(giorno, [
                              ...fasce,
                              { apre: "15:30", chiude: "19:30" },
                            ])
                          }
                        >
                          Aggiungi il pomeriggio
                        </Button>
                      </Group>
                    )}
                  </Stack>
                )}
              </Paper>
            );
          })}
          <Group>
            <Button
              variant="subtle"
              color="red"
              size="xs"
              onClick={() => cambia("orari_settimana", null)}
            >
              Togli gli orari
            </Button>
          </Group>
        </>
      )}

      <Title order={3}>Festività e ferie</Title>
      <Text size="sm" c="dimmed">
        I giorni in cui la bottega resta chiusa ogni anno: feste, patrono,
        ferie. Nel post escono quelle del mese e del mese dopo.
      </Text>
      {errori.festivita && <Alert color="red">{errori.festivita}</Alert>}
      {festivita.map((f, i) => (
        <Paper key={i} withBorder p="md" radius="sm">
          <Stack gap="xs">
            <TextInput
              label={`Come si chiama la chiusura ${i + 1}?`}
              placeholder="Ferragosto, ferie estive…"
              value={f.nome}
              onChange={(e) =>
                cambiaFestivita(i, { ...f, nome: e.currentTarget.value })
              }
            />
            <Group gap="lg" align="flex-end">
              <GiornoDellAnno
                etichetta={f.al ? "Dal" : "Il"}
                valore={f.dal}
                cambia={(dal) => cambiaFestivita(i, { ...f, dal })}
              />
              {f.al !== null && (
                <GiornoDellAnno
                  etichetta="Al"
                  valore={f.al}
                  cambia={(al) => cambiaFestivita(i, { ...f, al })}
                />
              )}
            </Group>
            <Group justify="space-between">
              <Checkbox
                label="Dura più giorni"
                checked={f.al !== null}
                onChange={(e) =>
                  cambiaFestivita(i, {
                    ...f,
                    al: e.currentTarget.checked ? f.dal : null,
                  })
                }
              />
              <Button
                variant="subtle"
                color="red"
                size="xs"
                onClick={() =>
                  cambia(
                    "festivita",
                    festivita.length > 1
                      ? festivita.filter((_, n) => n !== i)
                      : null,
                  )
                }
              >
                Rimuovi la chiusura {i + 1}
              </Button>
            </Group>
          </Stack>
        </Paper>
      ))}
      {festivita.length < MAX_FESTIVITA ? (
        <Group>
          <Button
            variant="light"
            onClick={() =>
              cambia("festivita", [
                ...festivita,
                { nome: "", dal: "08-15", al: null },
              ])
            }
          >
            Aggiungi una festività o le ferie
          </Button>
        </Group>
      ) : (
        <Text size="sm" c="dimmed">
          Hai indicato {MAX_FESTIVITA} chiusure, il massimo.
        </Text>
      )}
    </Stack>
  );
}
