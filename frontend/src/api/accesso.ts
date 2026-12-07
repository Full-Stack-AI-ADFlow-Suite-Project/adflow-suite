/**
 * Modulo accesso (architettura §3): POST /auth/login, POST /auth/logout, GET /auth/me,
 * POST /auth/invito e POST /auth/attiva (invito dell'artigiano, ADR-128).
 * I tipi rispecchiano backend/app/moduli/accesso/schemas.py.
 */
import { richiesta } from "./http";
import {
  attivaEsempio,
  invitoEsempio,
  loginEsempio,
  logoutEsempio,
  meEsempio,
  USA_ESEMPI,
} from "./esempi/accesso";

export type Ruolo = "artigiano" | "operatore" | "admin";

export interface Login {
  email: string;
  password: string;
}

export interface UtentePubblico {
  id: number;
  email: string;
  nome: string;
  ruolo: Ruolo;
}

/** Il contatto del consorzio si legge senza sessione (main.py, GET /consorzio). */
export interface Consorzio {
  nome: string;
  telefono: string;
  email: string;
}

export function login(dati: Login): Promise<UtentePubblico> {
  if (USA_ESEMPI) return loginEsempio(dati.email, dati.password);
  return richiesta<UtentePubblico>("POST", "/auth/login", dati, {
    gestisci401: false,
  });
}

export function logout(): Promise<void> {
  if (USA_ESEMPI) return logoutEsempio();
  return richiesta<void>("POST", "/auth/logout", undefined, {
    gestisci401: false,
  });
}

export function me(): Promise<UtentePubblico> {
  if (USA_ESEMPI) return meEsempio();
  return richiesta<UtentePubblico>("GET", "/auth/me", undefined, {
    gestisci401: false,
  });
}

/** Chi ha ricevuto il link di attivazione: il nome per salutarlo, l'email per entrare. */
export interface InvitoValido {
  nome: string;
  email: string;
}

/** Il link vale ancora? Non lo consuma (409 se scaduto, già usato o alterato). */
export function verificaInvito(token: string): Promise<InvitoValido> {
  if (USA_ESEMPI) return invitoEsempio(token);
  return richiesta<InvitoValido>(
    "POST",
    "/auth/invito",
    { token },
    { gestisci401: false },
  );
}

/** L'artigiano sceglie la password: il link non vale più. Si entra poi da /accesso. */
export function attivaAccesso(
  token: string,
  password: string,
): Promise<InvitoValido> {
  if (USA_ESEMPI) return attivaEsempio(token, password);
  return richiesta<InvitoValido>(
    "POST",
    "/auth/attiva",
    { token, password },
    { gestisci401: false },
  );
}
