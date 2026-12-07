import layout from "../components/Layout.module.css";
import stili from "./Accesso.module.css";
/**
 * Attiva l'accesso (ADR-128): la pagina del link che arriva per email
 * all'artigiano. Il token sta nel frammento (`/attiva#t=…`), che il browser
 * non manda al server: la pagina lo legge, lo toglie dalla barra degli
 * indirizzi e lo manda solo nel corpo di POST /auth/invito e /auth/attiva.
 * Il link si usa una volta: dopo si entra dalla pagina di accesso.
 */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Alert,
  Button,
  Center,
  Container,
  Loader,
  Paper,
  PasswordInput,
  Stack,
  Text,
  Title,
  VisuallyHidden,
} from "@mantine/core";

import { Wordmark } from "../components/Wordmark";
import { useAuth } from "../contesto-auth";
import {
  attivaAccesso,
  verificaInvito,
  type InvitoValido,
} from "../api/accesso";
import { ApiErrore } from "../api/http";

const MINIMO = 12;

/** Il token del frammento `#t=…`, letto una volta all'apertura della pagina. */
function tokenDalFrammento(): string {
  const parametri = new URLSearchParams(window.location.hash.slice(1));
  return parametri.get("t") ?? "";
}

export function Attiva() {
  const naviga = useNavigate();
  const { utente, esci } = useAuth();
  const [token] = useState(tokenDalFrammento);
  const [invito, setInvito] = useState<InvitoValido | null>(null);
  const [linkNonValido, setLinkNonValido] = useState(() =>
    token
      ? ""
      : "Il link non è completo. Aprilo di nuovo dall'email che hai ricevuto.",
  );
  const [password, setPassword] = useState("");
  const [conferma, setConferma] = useState("");
  const [errore, setErrore] = useState("");
  const [inCorso, setInCorso] = useState(false);
  // Errore di rete o servizio giù: il link può essere buono, si riprova.
  const [erroreTemporaneo, setErroreTemporaneo] = useState("");
  const [tentativo, setTentativo] = useState(0);

  useEffect(() => {
    // Il token non resta nella barra degli indirizzi né nella cronologia.
    if (window.location.hash)
      window.history.replaceState(
        window.history.state,
        "",
        window.location.pathname,
      );
  }, []);

  useEffect(() => {
    if (!token) return;
    let attiva = true;
    verificaInvito(token)
      .then((valido) => {
        if (attiva) setInvito(valido);
      })
      .catch((e: unknown) => {
        if (!attiva) return;
        if (e instanceof ApiErrore && e.stato === 409)
          setLinkNonValido(e.dettaglio);
        else
          setErroreTemporaneo(
            "Non è stato possibile controllare il link. Controlla la connessione e riprova.",
          );
      });
    return () => {
      attiva = false;
    };
  }, [token, tentativo]);

  const invia = async (evento: React.FormEvent) => {
    evento.preventDefault();
    setErrore("");
    // Caratteri come li conta il server (un'emoji è uno solo).
    if ([...password].length < MINIMO || !password.trim()) {
      setErrore(
        `La password deve avere almeno ${MINIMO} caratteri, non solo spazi.`,
      );
      return;
    }
    if (password !== conferma) {
      setErrore("Le due password non coincidono.");
      return;
    }
    setInCorso(true);
    try {
      const attivato = await attivaAccesso(token, password);
      naviga("/accesso", {
        replace: true,
        state: { attivato: true, email: attivato.email },
      });
    } catch (e) {
      if (e instanceof ApiErrore && e.stato === 409) {
        setLinkNonValido(e.dettaglio);
      } else {
        setErrore(
          e instanceof ApiErrore
            ? e.dettaglio
            : "Impossibile completare l’operazione. Riprova.",
        );
      }
      setPassword("");
      setConferma("");
    } finally {
      setInCorso(false);
    }
  };

  return (
    <main className={`${layout.accesso} ${stili.pagina}`}>
      <Container className={stili.contenuto} size={420} px={0}>
        <Paper
          className={stili.card}
          radius="lg"
          shadow="xl"
          p={{ base: "lg", sm: "xl" }}
        >
          <Stack gap={10} align="center">
            <Wordmark dimensione={34} />
            <Text className={stili.sottotitolo}>Consorzio artigiani</Text>
          </Stack>
          <Title order={1} size="h3" ta="center" mt="lg">
            Attiva il tuo accesso
          </Title>

          {linkNonValido ? (
            <Stack mt="md" gap="md">
              <Alert color="red" variant="light" role="alert">
                {linkNonValido}
              </Alert>
              <Button component={Link} to="/accesso" variant="default">
                Vai alla pagina di accesso
              </Button>
            </Stack>
          ) : utente ? (
            <Stack mt="md" gap="md">
              <Alert
                color="yellow"
                variant="light"
                role="alert"
                title="Questa finestra ha già un accesso"
              >
                Qui è aperta la sessione di <b>{utente.nome}</b>. Il link è per
                l&apos;artigiano: aprilo in una finestra privata o su un altro
                dispositivo, oppure esci prima da questo account.
              </Alert>
              <Button variant="default" onClick={() => void esci()}>
                Esci da {utente.nome} e continua
              </Button>
            </Stack>
          ) : erroreTemporaneo ? (
            <Stack mt="md" gap="md">
              <Alert color="red" variant="light" role="alert">
                {erroreTemporaneo}
              </Alert>
              <Button
                variant="default"
                onClick={() => {
                  setErroreTemporaneo("");
                  setTentativo((n) => n + 1);
                }}
              >
                Riprova
              </Button>
            </Stack>
          ) : !invito || utente === undefined ? (
            <Center py="lg" role="status" aria-busy="true">
              <Loader color="verde" aria-hidden />
              <VisuallyHidden>Controllo il link…</VisuallyHidden>
            </Center>
          ) : (
            <form onSubmit={invia}>
              <Stack mt="md" gap="sm">
                <Text>
                  Ciao <b>{invito.nome}</b>, scegli la password con cui entrerai
                  con <b>{invito.email}</b>. La conosci solo tu: il consorzio
                  non la vede.
                </Text>
                {/* Per i gestori di password: l'email accanto alla nuova password. */}
                <input
                  type="email"
                  name="username"
                  autoComplete="username"
                  value={invito.email}
                  readOnly
                  hidden
                />
                <PasswordInput
                  label="Nuova password"
                  description={`Almeno ${MINIMO} caratteri. Una frase di più parole è facile da ricordare e difficile da indovinare.`}
                  required
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.currentTarget.value);
                    setErrore("");
                  }}
                />
                <PasswordInput
                  label="Ripeti la password"
                  required
                  autoComplete="new-password"
                  value={conferma}
                  onChange={(e) => {
                    setConferma(e.currentTarget.value);
                    setErrore("");
                  }}
                />
                {errore && (
                  <Alert color="red" variant="light" role="alert">
                    {errore}
                  </Alert>
                )}
                <Button
                  type="submit"
                  color="verde"
                  fullWidth
                  loading={inCorso}
                  mt="xs"
                >
                  Attiva l&apos;accesso
                </Button>
              </Stack>
            </form>
          )}
        </Paper>
        <Text className={stili.didascalia}>
          <Link to="/privacy" className={stili.linkChiaro}>
            Privacy
          </Link>
        </Text>
      </Container>
    </main>
  );
}
