/** Creazioni di prova: si ricordano le sole email; l'invito "parte" sempre. */
import { ApiErrore } from "../http";
import type {
  ArtigianoCreato,
  InvitoMandato,
  NuovoArtigiano,
} from "../artigiani";

const emailUsate = new Set([
  "mario@falegnameriabianchi.it",
  "laura@consorzio.example",
  "admin@consorzio.example",
]);
let prossimoId = 100;

export async function creaArtigianoEsempio(
  dati: NuovoArtigiano,
): Promise<ArtigianoCreato> {
  const email = dati.email.trim().toLowerCase();
  const nome = dati.nome.trim();
  if (!nome || !/^\S+@\S+\.\S+$/.test(email) || email.length > 320)
    throw new ApiErrore(422, "Compilare email e nome con dati validi.");
  if (emailUsate.has(email)) throw new ApiErrore(409, "Email già registrata.");
  emailUsate.add(email);
  return {
    id: prossimoId++,
    email,
    nome,
    invito_valido_ore: 72,
  };
}

export async function rimandaInvitoEsempio(id: number): Promise<InvitoMandato> {
  if (id < 100)
    throw new ApiErrore(409, "L'artigiano ha già attivato l'accesso.");
  return { invito_valido_ore: 72 };
}
