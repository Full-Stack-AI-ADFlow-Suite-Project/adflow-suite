import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Group,
  Stack,
  Text,
  TextInput,
  Title,
} from "@mantine/core";

import {
  creaArtigiano,
  rimandaInvito,
  type ArtigianoCreato,
} from "../../api/artigiani";
import { USA_ESEMPI } from "../../api/esempi/artigiani";
import { ApiErrore } from "../../api/http";
import { Guscio } from "../../components/Guscio";

/**
 * Nuovo artigiano (R-37, ADR-128): email e nome. Nessuna password passa
 * dall'operatore: all'artigiano arriva per email il link per sceglierla,
 * valido qualche ora e una volta sola.
 */
export function NuovoArtigiano() {
  const [email, setEmail] = useState("");
  const [nome, setNome] = useState("");
  const [errore, setErrore] = useState("");
  const [inCorso, setInCorso] = useState(false);
  const [creato, setCreato] = useState<ArtigianoCreato | null>(null);
  const [rinvio, setRinvio] = useState("");
  const [rinvioInCorso, setRinvioInCorso] = useState(false);
  const attesa = useRef(false);
  const montato = useRef(true);

  useEffect(() => {
    montato.current = true;
    return () => {
      montato.current = false;
    };
  }, []);

  async function invia(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (attesa.current) return;
    if (!nome.trim()) {
      setErrore("Inserisci il nome del referente.");
      return;
    }
    attesa.current = true;
    setInCorso(true);
    setErrore("");
    try {
      const risultato = await creaArtigiano({ email, nome });
      if (montato.current) {
        setCreato(risultato);
        setEmail("");
        setNome("");
      }
    } catch (e) {
      if (montato.current)
        setErrore(
          e instanceof ApiErrore
            ? e.dettaglio
            : "Non è stato possibile confermare la creazione. Verifica l'esito prima di riprovare.",
        );
    } finally {
      attesa.current = false;
      if (montato.current) setInCorso(false);
    }
  }

  async function mandaDiNuovo() {
    if (!creato || rinvioInCorso) return;
    setRinvioInCorso(true);
    setRinvio("");
    try {
      await rimandaInvito(creato.id);
      if (!montato.current) return;
      setRinvio(
        "Nuovo invito in partenza: quando arriva, il link di prima non vale più.",
      );
    } catch (e) {
      if (montato.current)
        setRinvio(
          e instanceof ApiErrore
            ? e.dettaglio
            : "Non è stato possibile mandare l'invito. Riprova.",
        );
    } finally {
      if (montato.current) setRinvioInCorso(false);
    }
  }

  return (
    <Guscio titolo="Nuovo artigiano" largo={680}>
      <Stack gap="lg">
        <Text c="dimmed">
          Crea l&apos;accesso dell&apos;artigiano: gli arriva per email il link
          per scegliere la password. Il profilo della bottega lo compilerà al
          primo accesso.
        </Text>
        {USA_ESEMPI && (
          <Alert color="yellow" title="Anteprima">
            Gli account creati qui sono di prova e non permettono l'accesso alla
            piattaforma.
          </Alert>
        )}
        {creato ? (
          <Card withBorder padding="lg">
            <Stack gap="md">
              <div role="status">
                <Title order={2} size="h3">
                  Invito in partenza
                </Title>
                <Text mt="xs">
                  Tra pochi secondi arriva a <b>{creato.email}</b> l&apos;email
                  con il link per scegliere la password. Il link vale{" "}
                  {creato.invito_valido_ore} ore e si usa una volta sola:
                  nessuno, nemmeno il consorzio, conosce la password.
                </Text>
              </div>
              <Text fw={600}>{creato.nome}</Text>
              <Text size="sm" c="dimmed">
                Se l&apos;email non arriva o il link è scaduto, mandane uno
                nuovo: quando parte, quello di prima smette di valere. Lo puoi
                fare anche più tardi dalla sua scheda.
              </Text>
              <Group>
                <Button
                  variant="light"
                  onClick={mandaDiNuovo}
                  loading={rinvioInCorso}
                >
                  Manda di nuovo l&apos;invito
                </Button>
                <Text size="sm" role="status">
                  {rinvio}
                </Text>
              </Group>
              <Group>
                <Button
                  onClick={() => {
                    setCreato(null);
                    setRinvio("");
                  }}
                >
                  Crea un altro artigiano
                </Button>
                {/* In anteprima gli artigiani creati non hanno una scheda. */}
                {!USA_ESEMPI && (
                  <Button
                    variant="default"
                    component={Link}
                    to={`/artigiani/${creato.id}`}
                  >
                    Vai alla scheda
                  </Button>
                )}
              </Group>
            </Stack>
          </Card>
        ) : (
          <Card withBorder padding="lg">
            <form onSubmit={invia}>
              <Stack gap="md">
                <TextInput
                  label="Email di accesso"
                  type="email"
                  required
                  maxLength={320}
                  autoComplete="off"
                  placeholder="nome@bottega.it"
                  value={email}
                  disabled={inCorso}
                  onChange={(e) => setEmail(e.currentTarget.value)}
                />
                <TextInput
                  label="Nome del referente"
                  required
                  autoComplete="off"
                  placeholder="Nome e cognome"
                  value={nome}
                  disabled={inCorso}
                  onChange={(e) => setNome(e.currentTarget.value)}
                />
                {errore && (
                  <Alert color="red" role="alert">
                    {errore}
                  </Alert>
                )}
                <Group justify="space-between">
                  <Button
                    variant="default"
                    component={Link}
                    to="/da-approvare"
                    disabled={inCorso}
                  >
                    Torna alle campagne
                  </Button>
                  <Button type="submit" loading={inCorso}>
                    Crea artigiano
                  </Button>
                </Group>
              </Stack>
            </form>
          </Card>
        )}
      </Stack>
    </Guscio>
  );
}
