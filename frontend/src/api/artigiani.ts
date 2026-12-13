import { ApiErrore, richiesta } from "./http";
import {
  creaArtigianoEsempio,
  rimandaInvitoEsempio,
} from "./esempi/nuovi-artigiani";
import { schedaArtigianoEsempio } from "./esempi/elenco-artigiani";
import {
  canaliEsempio,
  leggiProfiloEsempio,
  salvaProfiloEsempio,
  USA_ESEMPI,
} from "./esempi/artigiani";

/** POST /artigiani: crea l'artigiano e gli manda l'invito per email (R-37, ADR-128). */
export interface NuovoArtigiano {
  email: string;
  nome: string;
}
export interface ArtigianoCreato extends NuovoArtigiano {
  id: number;
  /** Ore di validità del link (INVITO_VALIDITA_ORE); l'email la manda il worker. */
  invito_valido_ore: number;
}
export interface InvitoMandato {
  invito_valido_ore: number;
}

export function creaArtigiano(dati: NuovoArtigiano): Promise<ArtigianoCreato> {
  const corpo = { email: dati.email.trim(), nome: dati.nome.trim() };
  return USA_ESEMPI
    ? creaArtigianoEsempio(corpo)
    : richiesta<ArtigianoCreato>("POST", "/artigiani", corpo);
}

/** POST /artigiani/{id}/invito: un nuovo link in partenza; quando arriva, quelli di prima non valgono più. */
export function rimandaInvito(id: number): Promise<InvitoMandato> {
  return USA_ESEMPI
    ? rimandaInvitoEsempio(id)
    : richiesta<InvitoMandato>("POST", `/artigiani/${id}/invito`);
}

export interface CanaleCollegato {
  canale: string;
  collegato: boolean;
  /** Il backend ha le chiavi Meta di questo canale: i post escono davvero. */
  pubblicazione_reale: boolean;
}

/** GET /artigiani/{id}: account e profilo in sola lettura (SchedaArtigiano, R-38). */
export interface SchedaArtigiano {
  id: number;
  nome: string;
  email: string;
  attivo: boolean;
  /** Non ha ancora scelto la password dal link dell'invito (ADR-128). */
  in_attesa_di_attivazione: boolean;
  /** Come GET /profilo; `null`: il profilo è da compilare. */
  profilo: ProfiloPubblico | null;
  canali_collegati: string[];
}

export function schedaArtigiano(id: number): Promise<SchedaArtigiano> {
  return USA_ESEMPI
    ? schedaArtigianoEsempio(id)
    : richiesta<SchedaArtigiano>("GET", `/artigiani/${id}`);
}
export type Json =
  string | number | boolean | null | Json[] | { [chiave: string]: Json };
export interface DatiProfilo {
  nome: string;
  referente: string;
  citta: string;
  tipo_prodotto: string;
  clienti_ideali: string;
  obiettivo: string;
  canali: string[];
  anni_attivita: number | null;
  sito: string | null;
  storia: string | null;
  origine: string | null;
  valori: string[] | null;
  gamma: string | null;
  fascia_prezzo: string | null;
  stagionalita: string | null;
  zona: string | null;
  tono: string[] | null;
  cortesia: string | null;
  vincoli: string | null;
  frequenza: string | null;
  social_esistenti: Record<string, Json> | null;
  foto_policy: Record<string, Json> | null;
  eventi_ricorrenti: { nome: string; quando: string; tipo: string }[] | null;
  /** R-51: per ogni giorno, chiuso (elenco vuoto) o al più due fasce. */
  orari_settimana: OrariSettimana | null;
  /** R-51: festività e ferie, ogni anno negli stessi giorni ("MM-GG"). */
  festivita: Festivita[] | null;
}
export const GIORNI = [
  "lun",
  "mar",
  "mer",
  "gio",
  "ven",
  "sab",
  "dom",
] as const;
export type Giorno = (typeof GIORNI)[number];
export const NOMI_GIORNI: Record<Giorno, string> = {
  lun: "lunedì",
  mar: "martedì",
  mer: "mercoledì",
  gio: "giovedì",
  ven: "venerdì",
  sab: "sabato",
  dom: "domenica",
};
export interface Fascia {
  apre: string;
  chiude: string;
}
export type OrariSettimana = Record<Giorno, Fascia[]>;
export interface Festivita {
  nome: string;
  dal: string;
  al: string | null;
}
export const MESI = [
  "gennaio",
  "febbraio",
  "marzo",
  "aprile",
  "maggio",
  "giugno",
  "luglio",
  "agosto",
  "settembre",
  "ottobre",
  "novembre",
  "dicembre",
];
/** La settimana proposta quando l'artigiano comincia a indicare gli orari. */
export function settimanaTipo(): OrariSettimana {
  const fasce = () => [
    { apre: "09:00", chiude: "13:00" },
    { apre: "15:30", chiude: "19:30" },
  ];
  return {
    lun: fasce(),
    mar: fasce(),
    mer: fasce(),
    gio: fasce(),
    ven: fasce(),
    sab: fasce(),
    dom: [],
  };
}
const minuti = (ora: string): number | null => {
  const trovata = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(ora);
  return trovata ? Number(trovata[1]) * 60 + Number(trovata[2]) : null;
};
const giornoDellAnno = (valore: string | null): boolean => {
  const trovato = /^(\d{2})-(\d{2})$/.exec(valore ?? "");
  if (!trovato) return false;
  const [mese, giorno] = [Number(trovato[1]), Number(trovato[2])];
  // Il 2024 è bisestile: il 29 febbraio è ammesso.
  return (
    mese >= 1 &&
    mese <= 12 &&
    giorno >= 1 &&
    giorno <= new Date(2024, mese, 0).getDate()
  );
};
/** Come nel backend (`artigiani/domain.py`): al più 20 voci, ognuna al più 60 giorni. */
export const MAX_FESTIVITA = 20;
export const MAX_GIORNI_FESTIVITA = 60;
/** Quanti giorni dura un periodo: con la fine prima dell'inizio finisce l'anno dopo. */
export function giorniDellaFestivita(dal: string, al: string): number {
  // Su un anno di 366 giorni, come il backend.
  const giorno = (valore: string) => {
    const [mese, g] = valore.split("-").map(Number);
    return (Date.UTC(2024, mese - 1, g) - Date.UTC(2024, 0, 1)) / 86_400_000;
  };
  return ((((giorno(al) - giorno(dal)) % 366) + 366) % 366) + 1;
}
/** Le righe degli orari, con i giorni di fila uguali su una riga (come il post). */
export function righeOrari(o: OrariSettimana): string[] {
  const fasce = (g: Giorno) =>
    o[g].length
      ? o[g]
          .map(
            (f) => `${f.apre.replace(/^0/, "")}–${f.chiude.replace(/^0/, "")}`,
          )
          .join(" e ")
      : "chiuso";
  const righe: string[] = [];
  let gruppo: Giorno[] = [];
  const chiudi = () => {
    if (!gruppo.length) return;
    const [primo, ultimo] = [gruppo[0], gruppo[gruppo.length - 1]];
    const quando =
      gruppo.length === 1
        ? NOMI_GIORNI[primo]
        : gruppo.length === 2
          ? `${NOMI_GIORNI[primo]} e ${NOMI_GIORNI[ultimo]}`
          : `da ${NOMI_GIORNI[primo]} a ${NOMI_GIORNI[ultimo]}`;
    righe.push(`${quando}: ${fasce(primo)}`);
    gruppo = [];
  };
  for (const g of GIORNI) {
    if (gruppo.length && fasce(g) !== fasce(gruppo[0])) chiudi();
    gruppo.push(g);
  }
  chiudi();
  return righe;
}
/** "MM-GG" come "15 agosto". */
export function giornoLeggibile(valore: string): string {
  const [mese, giorno] = valore.split("-").map(Number);
  return `${giorno === 1 ? "1°" : giorno} ${MESI[mese - 1] ?? ""}`.trim();
}
export function festivitaLeggibile(f: Festivita): string {
  return f.al
    ? `${f.nome}: dal ${giornoLeggibile(f.dal)} al ${giornoLeggibile(f.al)}`
    : `${f.nome}: ${giornoLeggibile(f.dal)}`;
}
export interface ProfiloPubblico extends DatiProfilo {
  id: number;
  aggiornato_il: string;
}
/** Riepilogo usato dalla pagina Campagna già presente. */
export interface ProfiloBottega {
  bottega: string;
  referente: string;
  citta: string;
  tipo_prodotto: string;
  obiettivo: string;
  canali_preferiti: string[];
  frequenza: string;
  foto_policy: { quantita_mese?: string };
}
export function canali(): Promise<CanaleCollegato[]> {
  return USA_ESEMPI
    ? Promise.resolve(canaliEsempio)
    : richiesta("GET", "/canali");
}
export async function leggiProfilo(): Promise<ProfiloPubblico | null> {
  if (USA_ESEMPI) return leggiProfiloEsempio();
  try {
    return await richiesta<ProfiloPubblico>("GET", "/profilo");
  } catch (e) {
    if (e instanceof ApiErrore && e.stato === 404) return null;
    throw e;
  }
}
export async function salvaProfilo(
  dati: DatiProfilo,
): Promise<ProfiloPubblico> {
  if (USA_ESEMPI) return salvaProfiloEsempio(dati);
  return richiesta<ProfiloPubblico>("PUT", "/profilo", datiScrittura(dati));
}
export async function profilo(): Promise<ProfiloBottega> {
  const p = await leggiProfilo();
  if (!p) throw new Error("Compila prima il profilo della bottega.");
  return {
    bottega: p.nome,
    referente: p.referente,
    citta: p.citta,
    tipo_prodotto:
      SCELTE.tipo_prodotto.find((v) => v.value === p.tipo_prodotto)?.label ??
      p.tipo_prodotto,
    obiettivo:
      SCELTE.obiettivo.find((v) => v.value === p.obiettivo)?.label ??
      p.obiettivo,
    canali_preferiti: p.canali,
    frequenza: p.frequenza ?? "decidete_voi",
    foto_policy:
      typeof p.foto_policy?.quantita_mese === "string"
        ? { quantita_mese: p.foto_policy.quantita_mese }
        : {},
  };
}

const opzioni = (coppie: [string, string][]) =>
  coppie.map(([value, label]) => ({ value, label }));
export const SCELTE = {
  tipo_prodotto: opzioni([
    ["legno_mobili", "Legno e mobili"],
    ["ceramica_vetro", "Ceramica e vetro"],
    ["gioielli_metalli", "Gioielli e metalli"],
    ["tessile_pelle", "Tessuti e pelle"],
    ["alimentare", "Alimentare"],
    ["altro", "Altro"],
  ]),
  valori: opzioni([
    ["artigianalita", "Artigianalità"],
    ["sostenibilita", "Sostenibilità"],
    ["tradizione", "Tradizione"],
    ["innovazione", "Innovazione"],
    ["territorio", "Territorio"],
    ["su_misura", "Su misura"],
  ]),
  fascia_prezzo: opzioni([
    ["accessibile", "Accessibile"],
    ["media", "Media"],
    ["alta", "Alta"],
  ]),
  obiettivo: opzioni([
    ["vendere", "Vendere di più"],
    ["negozio", "Portare persone in bottega"],
    ["notorieta", "Farmi conoscere"],
    ["fidelizzare", "Mantenere il rapporto con i clienti"],
  ]),
  tono: opzioni([
    ["caldo", "Caldo"],
    ["elegante", "Elegante"],
    ["diretto", "Diretto"],
    ["ironico", "Ironico"],
    ["professionale", "Professionale"],
  ]),
  cortesia: opzioni([
    ["tu", "Do del tu"],
    ["lei", "Do del lei"],
    ["dipende", "Dipende dalla situazione"],
  ]),
  canali: opzioni([
    ["facebook", "Facebook"],
    ["instagram", "Instagram"],
  ]),
  frequenza: opzioni([
    ["f1_2", "2 post a settimana"],
    ["f3_4", "3 post a settimana"],
    ["f5_piu", "5 post a settimana"],
    ["decidete_voi", "Decidete voi (3 post a settimana)"],
  ]),
  quantita_mese: opzioni([
    ["meno_5", "Meno di 5"],
    ["da5_a12", "Da 5 a 12"],
    ["da12_a20", "Da 12 a 20"],
    ["oltre_20", "Più di 20"],
  ]),
  tipo_evento: opzioni([
    ["fiera_mercatino", "Fiera o mercatino"],
    ["festivita", "Festività"],
    ["lancio_prodotto", "Lancio di un prodotto"],
    ["promozione", "Promozione"],
    ["chiusura", "Chiusura"],
    ["altro", "Altro"],
  ]),
};
export const PASSI = [
  "La bottega",
  "La tua storia",
  "Prodotti e valori",
  "Clienti e obiettivo",
  "Come parlare",
  "Canali e frequenza",
  "Eventi e chiusure",
  "Riepilogo",
];
export const PASSO_CAMPO: Record<string, number> = {
  nome: 0,
  referente: 0,
  citta: 0,
  anni_attivita: 0,
  tipo_prodotto: 2,
  clienti_ideali: 3,
  obiettivo: 3,
  canali: 5,
  eventi_ricorrenti: 6,
  orari_settimana: 6,
  festivita: 6,
};
export const ETICHETTE: Record<string, string> = {
  nome: "Nome della bottega",
  referente: "Referente",
  citta: "Città",
  tipo_prodotto: "Tipo di prodotto",
  clienti_ideali: "Clienti ideali",
  obiettivo: "Obiettivo",
  canali: "Canali preferiti",
  anni_attivita: "Anni di attività",
  eventi_ricorrenti: "Eventi ricorrenti",
  orari_settimana: "Orari di apertura",
  festivita: "Festività e ferie",
};
export function profiloVuoto(): DatiProfilo {
  return {
    nome: "",
    referente: "",
    citta: "",
    tipo_prodotto: "",
    clienti_ideali: "",
    obiettivo: "",
    canali: [],
    anni_attivita: null,
    sito: null,
    storia: null,
    origine: null,
    valori: null,
    gamma: null,
    fascia_prezzo: null,
    stagionalita: null,
    zona: null,
    tono: null,
    cortesia: null,
    vincoli: null,
    frequenza: null,
    social_esistenti: null,
    foto_policy: null,
    eventi_ricorrenti: null,
    orari_settimana: null,
    festivita: null,
  };
}
export function erroriProfilo(p: DatiProfilo): Record<string, string> {
  const e: Record<string, string> = {};
  for (const k of ["nome", "referente", "citta", "clienti_ideali"] as const)
    if (!p[k].trim()) e[k] = "Campo obbligatorio.";
  for (const k of ["tipo_prodotto", "obiettivo"] as const)
    if (!SCELTE[k].some((s) => s.value === p[k])) e[k] = "Scegli una voce.";
  if (
    !p.canali.length ||
    p.canali.some((c) => !SCELTE.canali.some((s) => s.value === c))
  )
    e.canali = "Scegli almeno un canale.";
  if (
    p.anni_attivita !== null &&
    (!Number.isInteger(p.anni_attivita) ||
      p.anni_attivita < 0 ||
      p.anni_attivita > 2147483647)
  )
    e.anni_attivita = "Inserisci un numero intero di anni, da zero in su.";
  if (
    p.eventi_ricorrenti?.some(
      (v) =>
        !v.nome.trim() ||
        !v.quando.trim() ||
        !SCELTE.tipo_evento.some((s) => s.value === v.tipo),
    )
  )
    e.eventi_ricorrenti =
      "Per ogni evento indica nome, quando e tipo, oppure rimuovilo.";
  const o = p.orari_settimana;
  if (o) {
    const giornoValido = (fasce: Fascia[]) => {
      let fine = -1;
      for (const f of fasce) {
        const [apre, chiude] = [minuti(f.apre), minuti(f.chiude)];
        if (apre === null || chiude === null || apre >= chiude || apre <= fine)
          return false;
        fine = chiude;
      }
      return fasce.length <= 2;
    };
    if (!GIORNI.every((g) => giornoValido(o[g] ?? [])))
      e.orari_settimana =
        "Controlla gli orari: ogni fascia apre prima di chiudere e la seconda viene dopo la prima.";
    else if (GIORNI.every((g) => !o[g]?.length))
      e.orari_settimana =
        "Indica almeno un giorno di apertura, oppure togli gli orari.";
  }
  if (
    p.festivita?.some(
      (f) =>
        !f.nome.trim() ||
        !giornoDellAnno(f.dal) ||
        (f.al !== null && !giornoDellAnno(f.al)),
    )
  )
    e.festivita =
      "Per ogni festività indica nome e giorno (e la fine, se dura più giorni), oppure rimuovila.";
  else if ((p.festivita?.length ?? 0) > MAX_FESTIVITA)
    e.festivita = `Al massimo ${MAX_FESTIVITA} festività: rimuovine qualcuna.`;
  else if (
    p.festivita?.some(
      (f) =>
        f.al !== null &&
        giorniDellaFestivita(f.dal, f.al) > MAX_GIORNI_FESTIVITA,
    )
  )
    e.festivita = `Un periodo di chiusura dura al più ${MAX_GIORNI_FESTIVITA} giorni: controlla l'inizio e la fine.`;
  return e;
}
export function datiScrittura(p: DatiProfilo): DatiProfilo {
  // Elenco esplicito: id e aggiornato_il letti dal server non sono scrivibili.
  const vuoto = profiloVuoto();
  return Object.fromEntries(
    Object.keys(vuoto).map((k) => {
      const v = p[k as keyof DatiProfilo];
      return [
        k,
        typeof v === "string" ? v.trim() || vuoto[k as keyof DatiProfilo] : v,
      ];
    }),
  ) as unknown as DatiProfilo;
}
