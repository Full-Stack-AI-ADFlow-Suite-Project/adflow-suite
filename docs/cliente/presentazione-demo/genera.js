// Genera la presentazione della demo: ../presentazione-demo.pptx
// Uso, da questa cartella: npm install (la prima volta), poi node genera.js
// Istruzioni e scelte grafiche: LEGGIMI.md
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const lu = require("react-icons/lu");
const { applicaTema } = require("./tema");

const OUT = process.argv[2] || path.join(__dirname, "..", "presentazione-demo.pptx");

const HEX = {
  testo: "1F2A24", verde: "2F5D46", bianco: "FFFFFF", carta: "F7F5EF",
  noce: "7A5230", verdeChiaro: "B8D5C4", verdeTenue: "EEF5F1",
  ambra: "D97706", muto: "635D52", bordo: "DDD6C7",
};

const THEME = {
  name: "AdFlow Bottega",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: HEX.testo, lt1: HEX.bianco, dk2: HEX.verde, lt2: HEX.carta,
    accent1: HEX.verde, accent2: HEX.noce, accent3: HEX.verdeChiaro,
    accent4: HEX.verdeTenue, accent5: HEX.ambra, accent6: HEX.muto,
    hlink: HEX.verde, folHlink: HEX.noce,
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "AdFlow Suite · presentazione della demo";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const COL = {
  testo: C.text1, verde: C.accent1, bianco: C.background1, carta: C.background2,
  noce: C.accent2, verdeChiaro: C.accent3, verdeTenue: C.accent4, ambra: C.accent5, muto: C.accent6,
};
const MONO = "Courier New";
const W = 13.333;
const MX = 0.6; // margine
const CW = W - 2 * MX; // 12.133

// ---------- icone ----------
async function icon(name, hex, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(
    React.createElement(lu[name], { color: "#" + hex, size: String(size) })
  );
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
const ICONS = {};
async function ic(name, hex) {
  const k = name + hex;
  if (!ICONS[k]) ICONS[k] = await icon(name, hex);
  return ICONS[k];
}

// ---------- layout ----------
pres.defineSlideMaster({
  title: "COPERTINA",
  background: { color: HEX.verde },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: 0.9, y: 2.0, w: 11.5, h: 0.45, fontSize: 14, bold: true, color: COL.verdeChiaro, charSpacing: 3, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 2.5, w: 11.5, h: 1.3, fontSize: 54, bold: true, color: COL.bianco, margin: 0, valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.9, y: 3.85, w: 11.5, h: 0.9, fontSize: 22, color: COL.verdeTenue, margin: 0, valign: "top" }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "CONTENUTO",
  background: { color: HEX.carta },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: MX, y: 0.4, w: CW, h: 0.3, fontSize: 12, bold: true, color: COL.noce, charSpacing: 3, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.72, w: CW, h: 0.8, fontSize: 36, bold: true, color: COL.testo, margin: 0, valign: "top", align: "left" }, text: "" } },
    { text: { text: "AdFlow Suite", options: { x: MX, y: 7.02, w: 3, h: 0.3, fontSize: 10, color: COL.muto, margin: 0 } } },
  ],
  slideNumber: { x: 12.23, y: 7.08, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muto, align: "right", margin: 0 },
});

// ---------- helper ----------
function T(slide, text, o = {}) {
  slide.addText(text, { isTextBox: true, margin: 0, fontSize: 14, color: COL.testo, valign: "top", ...o });
}
function card(slide, x, y, w, h, o = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: o.r ?? 0.12,
    fill: { color: o.fill ?? COL.bianco, transparency: o.transparency ?? 0 },
    line: o.noLine ? { type: "none" } : { color: o.line ?? HEX.bordo, width: o.lineW ?? 1, dashType: o.dash ?? "solid" },
    shadow: o.shadow ? { type: "outer", color: "000000", opacity: 0.08, blur: 8, offset: 2, angle: 90 } : undefined,
    objectName: o.name,
  });
}
async function circleIcon(slide, name, x, y, d, fill, iconHex) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" } });
  const p = d * 0.25;
  slide.addImage({ data: await ic(name, iconHex), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p });
}
function arrow(slide, x1, y1, x2, y2, o = {}) {
  const flipH = x2 < x1, flipV = y2 < y1;
  slide.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH, flipV,
    line: { color: o.color ?? COL.muto, width: o.width ?? 1.75, endArrowType: o.noHead ? undefined : "triangle", dashType: o.dash ?? "solid" },
  });
}
function newSlide(master, section) {
  return pres.addSlide({ masterName: master, sectionTitle: section });
}
function head(slide, kicker, title) {
  slide.addText(kicker, { placeholder: "kicker" });
  slide.addText(title, { placeholder: "title" });
}

(async () => {
  // =========================================================
  // 1 · Copertina
  pres.addSection({ title: "Apertura" });
  {
    const s = newSlide("COPERTINA", "Apertura");
    s.addText("PRESENTAZIONE E DEMO", { placeholder: "kicker" });
    s.addText("AdFlow Suite", { placeholder: "title" });
    s.addText("La voce della bottega sui social, con la cura del consorzio", { placeholder: "body" });
    const items = [
      ["LuServer", "Un web service"],
      ["LuSparkles", "Un esperto di marketing AI"],
      ["LuUserCheck", "Una persona che decide"],
    ];
    let x = 0.9;
    for (const [n, t] of items) {
      await circleIcon(s, n, x, 5.35, 0.62, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 0.8, y: 5.35, w: 3.0, h: 0.62, fontSize: 16, color: COL.bianco, valign: "middle" });
      x += 3.9;
    }
    s.addNotes(
`Buongiorno a tutti. Vi presento AdFlow Suite, l'applicazione che abbiamo costruito per un consorzio di artigiani.

Il problema è semplice. Un artigiano sa fare il suo mestiere e sa raccontarlo a voce, ma non ha il tempo di pubblicare sui social ogni settimana. E il consorzio non può scrivere a mano i post per decine di botteghe.

AdFlow mette insieme tre cose, che vedete qui sotto. Un web service, cioè un'applicazione che lavora su un server. Un'intelligenza artificiale che fa da esperto di marketing e prepara le campagne. E una persona del consorzio che controlla e approva, prima che qualcosa esca.

Parlerò poco, qualche minuto. Prima la richiesta del cliente e le scelte che abbiamo fatto per rispondere. Poi com'è fatta l'applicazione, le tecnologie, e dove può andare. Il resto lo vediamo dal vivo, nella demo.`);
  }

  // =========================================================
  // 2 · La richiesta del cliente
  pres.addSection({ title: "La richiesta" });
  {
    const s = newSlide("CONTENUTO", "La richiesta");
    head(s, "LA RICHIESTA", "La richiesta del cliente");
    T(s, "Il Consorzio Artigiani Locali vuole essere sui social ogni giorno, con contenuti che valorizzino le sue botteghe.", { x: MX, y: 1.55, w: CW, h: 0.4, fontSize: 16, color: COL.muto, italic: true });
    const cols = [
      ["LuMegaphone", "Piattaforma di advertising", "Creare, programmare e pubblicare post automatici su più canali social.", "Campagne per Facebook e Instagram; il worker pubblica ogni post alla sua data, con le API di Meta."],
      ["LuSparkles", "Contenuti generati con l'AI", "Testi accattivanti, immagini suggerite e hashtag ottimizzati per ogni post.", "L'AI legge le foto, scrive il piano editoriale, i testi e gli hashtag per canale, e crea le immagini che mancano."],
      ["LuCalendar", "Dashboard di monitoraggio", "Calendario editoriale, gestione delle piattaforme, metriche di engagement in tempo reale.", "Calendario, Vedi campagna e Storico AI. Le metriche di engagement sono nelle prospettive di sviluppo."],
    ];
    const cw = 3.84, gx = (CW - 3 * cw) / 2, y = 2.15, h = 3.7;
    for (let i = 0; i < 3; i++) {
      const [n, t, richiesta, risposta] = cols[i];
      const x = MX + i * (cw + gx);
      card(s, x, y, cw, h, { shadow: true, name: "richiesta-" + (i + 1) });
      await circleIcon(s, n, x + 0.3, y + 0.3, 0.62, COL.verdeTenue, HEX.verde);
      T(s, "RICHIESTA " + (i + 1), { x: x + 1.08, y: y + 0.3, w: cw - 1.3, h: 0.62, fontSize: 11, bold: true, color: COL.noce, charSpacing: 1, valign: "middle" });
      T(s, t, { x: x + 0.3, y: y + 1.05, w: cw - 0.6, h: 0.4, fontSize: 18, bold: true });
      T(s, richiesta, { x: x + 0.3, y: y + 1.5, w: cw - 0.6, h: 0.8, fontSize: 14, color: COL.muto });
      card(s, x + 0.2, y + 2.35, cw - 0.4, 1.15, { fill: COL.verdeTenue, noLine: true, r: 0.1 });
      T(s, [
        { text: "IN ADFLOW", options: { bold: true, color: COL.verde, fontSize: 11, charSpacing: 1, breakLine: true } },
        { text: risposta, options: { fontSize: 13 } },
      ], { x: x + 0.38, y: y + 2.45, w: cw - 0.76, h: 0.98 });
    }
    card(s, MX, 6.1, CW, 0.65, { fill: COL.verde, noLine: true, name: "scelta-nostra" });
    await circleIcon(s, "LuHand", MX + 0.2, 6.15, 0.55, COL.verdeTenue, HEX.verde);
    T(s, [
      { text: "In più, una scelta nostra: ", options: { bold: true } },
      { text: "nessun post esce senza il sì di una persona." },
    ], { x: MX + 0.95, y: 6.1, w: CW - 1.2, h: 0.65, fontSize: 16, color: COL.bianco, valign: "middle" });
    s.addNotes(
`Partiamo dalla richiesta del cliente. Il Consorzio Artigiani Locali raggruppa piccole botteghe tradizionali e vuole una cosa precisa: essere presente sui social ogni giorno, con contenuti che valorizzino le creazioni degli artigiani, senza fare tutto a mano.

La traccia chiede tre cose.

Prima: una piattaforma che crei, programmi e pubblichi i post su più canali. In AdFlow le campagne escono su Facebook e Instagram, e il worker pubblica ogni post alla sua data, attraverso le API di Meta.

Seconda: un generatore di contenuti con l'intelligenza artificiale, per testi, immagini e hashtag. Da noi l'AI legge le foto, scrive il piano editoriale, i testi e gli hashtag per ogni canale, e crea le immagini che mancano.

Terza: una dashboard per pianificare il calendario, gestire le piattaforme e vedere le metriche. Abbiamo il calendario, la pagina Vedi campagna e lo storico dell'AI. Le metriche di engagement in tempo reale non sono ancora nell'MVP: le trovate nelle prospettive di sviluppo.

E poi c'è una cosa che la traccia non chiede, ma che per noi è fondamentale: nessun post esce senza il sì di una persona. La vediamo tra poco, tra le nostre scelte.`);
  }

  // =========================================================
  // 3 · Le scelte: il profilo
  pres.addSection({ title: "Le scelte" });
  {
    const s = newSlide("CONTENUTO", "Le scelte");
    head(s, "LE SCELTE · 1", "Il profilo, il centro di tutto");
    const cx = 3.55, cy = 4.35, d = 1.95;
    const pills = [
      [0, "Tono e cortesia"], [40, "Cose da non dire"], [90, "Stagionalità"], [140, "Eventi e chiusure"],
      [180, "Clienti ideali"], [220, "Prodotti e gamma"], [270, "Storia e valori"], [320, "Canali e frequenza"],
    ];
    const rx = 2.15, ry = 1.85, pw = 1.85, ph = 0.5;
    for (const [a] of pills) {
      const rad = (a * Math.PI) / 180;
      arrow(s, cx, cy, cx + rx * Math.cos(rad), cy + ry * Math.sin(rad), { noHead: true, color: COL.verdeChiaro, width: 1.25 });
    }
    s.addShape(pres.shapes.OVAL, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: COL.verde }, line: { type: "none" }, objectName: "profilo" });
    T(s, "Profilo della bottega", { x: cx - d / 2 + 0.15, y: cy - d / 2, w: d - 0.3, h: d, fontSize: 18, bold: true, color: COL.bianco, align: "center", valign: "middle" });
    for (const [a, t] of pills) {
      const rad = (a * Math.PI) / 180;
      const px = cx + rx * Math.cos(rad) - pw / 2, py = cy + ry * Math.sin(rad) - ph / 2;
      card(s, px, py, pw, ph, { r: 0.25, line: HEX.verdeChiaro, name: "campo-" + t });
      T(s, t, { x: px, y: py, w: pw, h: ph, fontSize: 13, bold: true, color: t === "Cose da non dire" ? COL.noce : COL.verde, align: "center", valign: "middle" });
    }
    const x = 7.15, w = W - MX - x;
    const rows = [
      ["LuStore", "Si compila una volta", [{ text: "Otto passi. Ai rientri solo una domanda: «Va bene così» o «Modifica»." }]],
      ["LuSparkles", "Il profilo guida l'AI", [{ text: "Storia, prodotti, tono, forma di cortesia e «cose da non dire» entrano in ogni richiesta all'AI." }]],
      ["LuCamera", "Una fotografia per campagna", [{ text: "All'invio la campagna salva il profilo: AI e operatore lavorano sugli stessi dati." }]],
    ];
    let y = 1.95;
    const hs = [1.35, 1.35, 1.35];
    for (let i = 0; i < 3; i++) {
      const [n, t, body] = rows[i];
      await circleIcon(s, n, x, y + 0.02, 0.6, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 0.8, y, w: w - 0.8, h: 0.38, fontSize: 18, bold: true });
      T(s, body, { x: x + 0.8, y: y + 0.42, w: w - 0.8, h: hs[i] - 0.45, fontSize: 14, color: COL.muto });
      y += hs[i] + 0.15;
    }
    s.addNotes(
`Per rispondere a queste richieste abbiamo fatto alcune scelte. La prima è il profilo della bottega, che è il centro di tutto.

L'artigiano lo compila una volta sola, in otto passi. Racconta la sua storia, i prodotti, i clienti che vuole raggiungere, il tono con cui parla, se dà del tu o del lei, le stagioni, gli eventi, e gli orari con le chiusure dell'anno. E anche le cose da non dire mai. Quando torna, gli chiediamo solo: va bene così, o vuoi modificare?

Su questo profilo lavora l'intelligenza artificiale. La storia, i prodotti, il tono, il tu o il lei, e le cose da non dire entrano in ogni richiesta all'AI. L'artigiano non deve sapere niente di marketing: racconta la sua bottega, e basta. Di come lavora l'AI parliamo tra tre slide.

Un dettaglio importante. Quando la campagna viene inviata, salva una fotografia del profilo. Così, se l'artigiano cambia il profilo dopo, la campagna resta coerente. E l'operatore vede esattamente i dati che ha ricevuto l'AI.`);
  }

  // =========================================================
  // 4 · Le scelte: la campagna
  {
    const s = newSlide("CONTENUTO", "Le scelte");
    head(s, "LE SCELTE · 2", "La campagna: un impegno, non un tentativo");
    // linea del tempo
    const lx = MX + 0.2, lw = CW - 0.4, ly = 3.15;
    card(s, MX, 1.85, CW, 2.45, { name: "linea-del-tempo" });
    s.addShape(pres.shapes.LINE, { x: lx, y: ly, w: lw, h: 0, line: { color: COL.verdeChiaro, width: 3 } });
    T(s, "inizio", { x: lx, y: 2.0, w: 1.2, h: 0.3, fontSize: 12, color: COL.muto });
    T(s, "fine · da 7 a 92 giorni", { x: lx + lw - 2.6, y: 2.0, w: 2.6, h: 0.3, fontSize: 12, color: COL.muto, align: "right" });
    const tipi = ["foto", "ai", "foto", "foto", "ai", "foto"];
    const t0 = lx + 0.95, step = (lw - 1.9) / (tipi.length - 1);
    tipi.forEach((t, i) => {
      const x = t0 + step * i, dd = 0.4;
      s.addShape(pres.shapes.OVAL, { x: x - dd / 2, y: ly - dd / 2, w: dd, h: dd, fill: { color: t === "foto" ? COL.verde : COL.noce }, line: { color: COL.bianco, width: 2 } });
      T(s, "Uscita " + (i + 1), { x: x - 0.8, y: ly - 0.65, w: 1.6, h: 0.3, fontSize: 14, bold: true, align: "center" });
      T(s, [
        { text: t === "foto" ? "foto vera" : "immagine AI", options: { bold: true, color: t === "foto" ? COL.verde : COL.noce, breakLine: true } },
        { text: "Facebook + Instagram", options: { color: COL.muto } },
      ], { x: x - 1.0, y: ly + 0.33, w: 2.0, h: 0.65, fontSize: 13, align: "center" });
    });
    const items = [
      ["LuRepeat", "La frequenza è un impegno", "3 post a settimana su due canali sono 6 post. Escono sempre, anche con poche foto: lo scopo è la presenza costante."],
      ["LuCalendar", "Un piano editoriale", "L'AI scrive la strategia e le uscite: un tema, un post per canale, lo stesso giorno. Si vede perché esiste ogni post."],
      ["LuImage", "Le foto che mancano", "Diventano immagini AI nate dal contesto visivo dell'attività: che cosa si fotografa lì, e che cosa sarebbe fuori luogo."],
    ];
    const cw = 3.84, gx = (CW - 3 * cw) / 2, cy = 4.65, ch = 2.1;
    for (let i = 0; i < 3; i++) {
      const [n, t, d] = items[i];
      const x = MX + i * (cw + gx);
      await circleIcon(s, n, x, cy, 0.6, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 0.78, y: cy, w: cw - 0.8, h: 0.6, fontSize: 18, bold: true, valign: "middle" });
      T(s, d, { x, y: cy + 0.78, w: cw - 0.1, h: ch - 0.8, fontSize: 15, color: COL.muto });
    }
    s.addNotes(
`La seconda scelta riguarda la campagna. L'artigiano sceglie il periodo, i canali, e se vuole carica delle foto, a gruppi, con una descrizione.

La regola chiave è questa: la frequenza è un impegno. Se scegli tre post a settimana su Facebook e Instagram, escono sei post a settimana. Sempre, anche se le foto sono poche. Perché lo scopo del prodotto è la presenza costante: una pagina ferma per mesi è proprio il problema da cui partiamo.

L'AI scrive un vero piano editoriale: una strategia e delle uscite, come vedete sulla linea del tempo. Ogni uscita ha un tema e un post per ogni canale, nello stesso giorno. Così l'operatore capisce perché esiste ogni post.

E dove mancano le foto? Lì l'AI crea un'immagine. Ma non un'immagine a caso. Prima scrive il contesto visivo dell'attività: che cosa si fotografa davvero in quella bottega, e che cosa sarebbe fuori luogo. Una gelateria non deve sembrare una falegnameria. Poi le uscite alternano foto vere e immagini create, e se possibile si comincia con una foto vera.

Una volta al mese, se la campagna è abbastanza lunga, un'uscita con immagine AI ricorda orari e chiusure. Il testo lo scrive l'AI, ma gli orari li aggiunge il codice: così non possono essere inventati.`);
  }

  // =========================================================
  // 5 · Le scelte: human in the loop
  {
    const s = newSlide("CONTENUTO", "Le scelte");
    head(s, "LE SCELTE · 3", "Human in the loop: l'AI propone, una persona decide");
    const lx = MX, lw = 4.2, ly = 1.95, lh = 4.8;
    card(s, lx, ly, lw, lh, { fill: COL.verde, noLine: true, name: "messaggio-chiave" });
    await circleIcon(s, "LuHand", lx + 0.4, ly + 0.4, 0.8, COL.verdeTenue, HEX.verde);
    T(s, "Nessun post esce senza un sì umano", { x: lx + 0.4, y: ly + 1.45, w: lw - 0.8, h: 1.9, fontSize: 32, bold: true, color: COL.bianco });
    T(s, "L'operatore del consorzio rivede, sistema e approva la campagna intera, oppure la respinge con un motivo.", { x: lx + 0.4, y: ly + 3.4, w: lw - 0.8, h: 1.2, fontSize: 15, color: COL.verdeTenue });

    // flusso
    const fx = 5.25, fw = W - MX - fx;
    const steps = [["LuSparkles", "L'AI propone"], ["LuUserCheck", "L'operatore rivede"], ["LuCircleCheck", "Approva"], ["LuSend", "Si pubblica"]];
    const bw = 1.6, bg = (fw - 4 * bw) / 3, by = 1.95, bh = 1.05;
    for (let i = 0; i < 4; i++) {
      const x = fx + i * (bw + bg);
      const strong = i === 1;
      card(s, x, by, bw, bh, { fill: strong ? COL.verdeTenue : COL.bianco, line: strong ? HEX.verde : HEX.bordo, lineW: strong ? 1.5 : 1, name: "passo-" + (i + 1) });
      s.addImage({ data: await ic(steps[i][0], i === 2 ? HEX.noce : HEX.verde), x: x + bw / 2 - 0.19, y: by + 0.14, w: 0.38, h: 0.38 });
      T(s, steps[i][1], { x: x + 0.05, y: by + 0.56, w: bw - 0.1, h: 0.42, fontSize: 13, bold: true, align: "center", valign: "middle" });
      if (i < 3) arrow(s, x + bw + 0.05, by + bh / 2, x + bw + bg - 0.05, by + bh / 2, { color: COL.verde });
    }
    // anello di revisione sotto "rivede"
    const x2 = fx + (bw + bg);
    const lpX = fx, lpW = 3 * bw + 2 * bg, lpY = 3.4, lpH = 0.95;
    card(s, lpX, lpY, lpW, lpH, { fill: COL.carta, line: HEX.verde, dash: "dash", name: "anello-revisione" });
    T(s, [
      { text: "Sistema e ripete:  ", options: { bold: true, color: COL.verde } },
      { text: "modifica a mano · rigenera testo o immagine · cambia foto · sposta · chiede all'artigiano" },
    ], { x: lpX + 0.25, y: lpY, w: lpW - 0.5, h: lpH, fontSize: 13, valign: "middle" });
    arrow(s, x2 + bw / 2 - 0.2, by + bh + 0.05, x2 + bw / 2 - 0.2, lpY - 0.05, { color: COL.verde });
    arrow(s, x2 + bw / 2 + 0.2, lpY - 0.05, x2 + bw / 2 + 0.2, by + bh + 0.05, { color: COL.verde });

    const rules = [
      ["LuBan", "Nessuna modifica fa partire l'AI da sola: è sempre l'operatore a chiederlo."],
      ["LuLock", "Dopo l'approvazione l'AI non tocca più niente: si corregge solo a mano."],
      ["LuShieldCheck", "È il server a dire quali azioni sono ammesse adesso, non l'interfaccia."],
    ];
    let ry = 4.62;
    for (const [n, t] of rules) {
      await circleIcon(s, n, fx, ry, 0.5, COL.verdeTenue, HEX.verde);
      T(s, t, { x: fx + 0.7, y: ry, w: fw - 0.7, h: 0.5, fontSize: 15, valign: "middle" });
      ry += 0.72;
    }
    s.addNotes(
`La terza scelta è il cuore etico del progetto: l'essere umano nel ciclo, in inglese human in the loop.

Nessun post esce senza un sì umano. L'AI propone, l'operatore del consorzio decide.

L'operatore rivede tutta la campagna e può sistemarla: modificare un testo a mano, chiedere all'AI di rigenerare un testo o un'immagine, cambiare la foto, spostare una data. E se serve qualcosa che solo l'artigiano può dare, per esempio una foto migliore o la conferma di un'informazione, glielo chiede direttamente dall'app. Questo è l'anello che vedete: si sistema e si ripete, finché la campagna va bene. Alla fine l'operatore approva la campagna intera, oppure la respinge con un motivo.

Ci sono tre regole che tengono l'AI al suo posto.
Primo: nessuna modifica fa partire l'AI da sola. È sempre l'operatore a chiederlo.
Secondo: dopo l'approvazione l'AI non tocca più niente. Si corregge solo a mano.
Terzo: è il server a dire quali azioni sono possibili in quel momento, non l'interfaccia. Il pulsante che l'operatore vede è quello che il server ammette.`);
  }

  // =========================================================
  // 6 · L'AI social media manager, sotto controllo
  {
    const s = newSlide("CONTENUTO", "Le scelte");
    head(s, "LE SCELTE · 4", "L'AI social media manager, sotto controllo");
    const colW = 5.85, gx = CW - 2 * colW, y = 1.95, h = 4.8;
    // sinistra: il social media manager
    const x1 = MX;
    card(s, x1, y, colW, h, { shadow: true, name: "social-media-manager" });
    await circleIcon(s, "LuSparkles", x1 + 0.35, y + 0.35, 0.62, COL.verdeTenue, HEX.verde);
    T(s, "Il social media manager", { x: x1 + 1.15, y: y + 0.35, w: colW - 1.4, h: 0.62, fontSize: 20, bold: true, valign: "middle" });
    T(s, "«Sei un social media manager esperto di piccole attività locali italiane…»", { x: x1 + 0.35, y: y + 1.15, w: colW - 0.7, h: 0.6, fontSize: 15, italic: true, color: COL.noce });
    const lavori = ["Legge le foto e dà a ognuna un punteggio", "Scrive la strategia e il piano editoriale", "Scrive testi e hashtag per ogni canale", "Crea le immagini che mancano"];
    T(s, lavori.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < lavori.length - 1 } })),
      { x: x1 + 0.35, y: y + 1.85, w: colW - 0.7, h: 1.55, fontSize: 14, paraSpaceAfter: 5 });
    T(s, "Prompt versionati, come il codice:", { x: x1 + 0.35, y: y + 3.55, w: colW - 0.7, h: 0.3, fontSize: 13, color: COL.muto });
    const files = ["analisi_v4", "piano_v6", "post_v6", "immagine_v4"];
    const fw = 1.24, fg = (colW - 0.7 - 4 * fw) / 3;
    files.forEach((f, i) => {
      const fx = x1 + 0.35 + i * (fw + fg);
      card(s, fx, y + 3.95, fw, 0.42, { fill: COL.verdeTenue, noLine: true, r: 0.21 });
      T(s, f, { x: fx, y: y + 3.95, w: fw, h: 0.42, fontSize: 11, fontFace: MONO, bold: true, color: COL.verde, align: "center", valign: "middle" });
    });
    // destra: sotto controllo
    const x2 = MX + colW + gx;
    card(s, x2, y, colW, h, { shadow: true, name: "sotto-controllo" });
    await circleIcon(s, "LuShieldCheck", x2 + 0.35, y + 0.35, 0.62, COL.verde, HEX.bianco);
    T(s, "Sotto controllo", { x: x2 + 1.15, y: y + 0.35, w: colW - 1.4, h: 0.62, fontSize: 20, bold: true, valign: "middle" });
    const controlli = [
      ["LuListChecks", "Il validatore", "Blocca prezzi e premi inventati, «gratis», «garantito» e le «cose da non dire». Fino a 3 riscritture, poi decide l'operatore."],
      ["LuBadgeCheck", "Trasparenza", "«Immagine creata con AI» sotto ogni immagine creata; mai persone riconoscibili, scritte o marchi."],
      ["LuHistory", "Lo storico dell'AI", "Ogni chiamata con prompt, risposta, esito, durata e costo; l'operatore dà un voto da 1 a 5."],
    ];
    let ry = y + 1.2;
    for (const [n, t, d] of controlli) {
      await circleIcon(s, n, x2 + 0.35, ry, 0.5, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x2 + 1.05, y: ry, w: colW - 1.35, h: 0.32, fontSize: 15, bold: true });
      T(s, d, { x: x2 + 1.05, y: ry + 0.34, w: colW - 1.35, h: 0.72, fontSize: 13, color: COL.muto });
      ry += 1.15;
    }
    s.addNotes(
`La quarta scelta riguarda l'intelligenza artificiale: la trattiamo come un social media manager, ma sempre sotto controllo.

Il prompt comincia proprio così: «Sei un social media manager esperto di piccole attività locali italiane». L'artigiano non deve sapere niente di marketing: racconta la sua bottega, e l'esperto la trasforma in una strategia.

L'AI fa quattro lavori: legge le foto e dà a ognuna un punteggio, scrive la strategia e il piano editoriale, scrive testi e hashtag per ogni canale, e crea le immagini che mancano. I prompt sono file di testo nel repository, con un numero di versione, come il codice.

Ma l'AI scrive bene e a volte inventa. E un post sbagliato, sulla pagina di una bottega, è un danno vero. Per questo, a destra, i controlli sono scritti nel codice, non solo chiesti nei prompt.

Il validatore blocca i prezzi e i premi che non sono nei dati, le promesse come gratis o garantito, e le cose da non dire scritte nel profilo. Se trova un errore, rimanda il testo all'AI con l'elenco delle violazioni e le chiede di riscrivere. Al massimo tre volte: poi decide l'operatore.

Sotto ogni immagine creata c'è la scritta «Immagine creata con AI», e le immagini non mostrano persone riconoscibili, scritte o marchi.

Infine lo storico: ogni chiamata viene registrata, con prompt, risposta, esito, durata e costo. L'operatore dà un voto da uno a cinque, così confrontiamo le versioni dei prompt con i numeri, non a sensazione.`);
  }

  // =========================================================
  // 7 · Web service 1: tre livelli
  pres.addSection({ title: "Web service" });
  {
    const s = newSlide("CONTENUTO", "Web service");
    head(s, "WEB SERVICE · 1", "AdFlow è un web service a tre livelli");
    const bw = 3.4, gap = (CW - 3 * bw) / 2, y = 1.95, bh = 2.35;
    const xs = [MX, MX + bw + gap, MX + 2 * (bw + gap)];
    const tiers = [
      ["LuMonitor", "CLIENT · PRESENTAZIONE", "React + Vite", "Le pagine nel browser: mostrano i dati e raccolgono i clic. Non decidono niente."],
      ["LuServer", "WEB SERVICE · LOGICA", "API FastAPI", "Le regole, i permessi, gli stati delle campagne. Risponde su /api."],
      ["LuDatabase", "DATI", "PostgreSQL", "Profili, campagne, post e versioni. Anche la coda dei lavori."],
    ];
    for (let i = 0; i < 3; i++) {
      const [n, k, t, d] = tiers[i];
      const x = xs[i];
      card(s, x, y, bw, bh, { shadow: true, name: "livello-" + (i + 1) });
      await circleIcon(s, n, x + 0.3, y + 0.3, 0.62, i === 1 ? COL.verde : COL.verdeTenue, i === 1 ? HEX.bianco : HEX.verde);
      T(s, k, { x: x + 1.1, y: y + 0.32, w: bw - 1.3, h: 0.25, fontSize: 11, bold: true, color: COL.noce, charSpacing: 1 });
      T(s, t, { x: x + 1.1, y: y + 0.58, w: bw - 1.3, h: 0.4, fontSize: 20, bold: true });
      T(s, d, { x: x + 0.3, y: y + 1.2, w: bw - 0.6, h: 1.0, fontSize: 14, color: COL.muto });
    }
    // frecce orizzontali
    const ay = y + 1.05;
    arrow(s, xs[0] + bw + 0.1, ay, xs[1] - 0.1, ay, { color: COL.verde });
    arrow(s, xs[1] - 0.1, ay + 0.3, xs[0] + bw + 0.1, ay + 0.3, { color: COL.verde });
    T(s, "HTTP + JSON", { x: xs[0] + bw, y: ay - 0.42, w: gap, h: 0.3, fontSize: 12, bold: true, color: COL.verde, align: "center" });
    arrow(s, xs[1] + bw + 0.1, ay, xs[2] - 0.1, ay, { color: COL.verde });
    arrow(s, xs[2] - 0.1, ay + 0.3, xs[1] + bw + 0.1, ay + 0.3, { color: COL.verde });
    T(s, "SQL", { x: xs[1] + bw, y: ay - 0.42, w: gap, h: 0.3, fontSize: 12, bold: true, color: COL.verde, align: "center" });

    // riga sotto: callout, worker, servizi esterni
    const y2 = 5.0, h2 = 1.65;
    card(s, xs[0], y2, bw, h2, { fill: COL.verdeTenue, noLine: true, name: "callout-client" });
    T(s, [
      { text: "Il browser non tocca mai il database. ", options: { bold: true } },
      { text: "Chiede all'API, che a ogni richiesta controlla chi sei e che cosa puoi fare." },
    ], { x: xs[0] + 0.3, y: y2 + 0.25, w: bw - 0.6, h: h2 - 0.5, fontSize: 14 });

    card(s, xs[1], y2, bw, h2, { name: "worker" });
    await circleIcon(s, "LuCog", xs[1] + 0.3, y2 + 0.28, 0.5, COL.verdeTenue, HEX.verde);
    T(s, "Worker", { x: xs[1] + 0.95, y: y2 + 0.3, w: 2.2, h: 0.4, fontSize: 18, bold: true });
    T(s, "Stesso codice, in background: genera con l'AI e ogni minuto pubblica i post arrivati alla loro data.", { x: xs[1] + 0.3, y: y2 + 0.85, w: bw - 0.6, h: 0.75, fontSize: 13, color: COL.muto });
    arrow(s, xs[1] + bw / 2, y + bh + 0.08, xs[1] + bw / 2, y2 - 0.08, { color: COL.verde });
    T(s, "accoda i lavori", { x: xs[1] + bw / 2 + 0.12, y: y + bh + 0.2, w: 1.6, h: 0.3, fontSize: 12, color: COL.verde, bold: true });

    card(s, xs[2], y2, bw, h2, { dash: "dash", fill: COL.carta, line: HEX.muto, name: "servizi-esterni" });
    await circleIcon(s, "LuPlug", xs[2] + 0.3, y2 + 0.28, 0.5, COL.verdeTenue, HEX.verde);
    T(s, "Servizi esterni", { x: xs[2] + 0.95, y: y2 + 0.3, w: 2.3, h: 0.4, fontSize: 18, bold: true });
    T(s, "Il modello AI via LiteLLM, Meta Graph API per Facebook e Instagram, l'email: altri web service.", { x: xs[2] + 0.3, y: y2 + 0.85, w: bw - 0.6, h: 0.75, fontSize: 13, color: COL.muto });
    arrow(s, xs[1] + bw + 0.1, y2 + h2 / 2, xs[2] - 0.1, y2 + h2 / 2, { color: COL.verde });
    T(s, "chiama", { x: xs[1] + bw, y: y2 + h2 / 2 - 0.38, w: gap, h: 0.3, fontSize: 12, bold: true, color: COL.verde, align: "center" });

    s.addNotes(
`Ora vediamo com'è fatta l'applicazione, partendo da quello che abbiamo visto nel corso: l'architettura a tre livelli. AdFlow è fatto esattamente così.

A sinistra c'è il client: un'applicazione React che gira nel browser. È solo l'interfaccia: mostra le pagine e raccoglie i clic, ma non decide niente.

Al centro c'è il web service vero e proprio, scritto in Python con FastAPI. Qui sta la logica: le regole, i permessi, gli stati delle campagne.

A destra c'è il livello dei dati, un database PostgreSQL.

Il punto importante è questo: il browser non parla mai con il database. Chiede tutto all'API, con richieste HTTP e dati in JSON. E l'API, a ogni richiesta, controlla chi sei e che cosa puoi fare.

Sotto l'API c'è un pezzo in più: il worker. È lo stesso codice Python, ma lavora in background. Quando una campagna viene inviata, l'API mette un lavoro in coda e risponde subito. Il worker prende il lavoro, chiama l'intelligenza artificiale, e ogni minuto controlla se c'è un post da pubblicare. Così l'utente non resta ad aspettare davanti allo schermo.

E AdFlow è a sua volta client di altri web service. Il modello di intelligenza artificiale, che chiamiamo attraverso LiteLLM: una libreria che offre la stessa interfaccia per tanti fornitori, così per cambiare modello basta la configurazione. Meta, con la Graph API, per pubblicare su Facebook e Instagram. E l'email, per avvisare gli operatori.

Un dettaglio curioso: Instagram non riceve la foto, la va a prendere lui da un indirizzo pubblico. Allora AdFlow espone un indirizzo firmato, valido solo per quella foto e quel canale. In quel momento è il nostro server a fare da web service per Meta.`);
  }

  // =========================================================
  // 8 · Web service 2: REST, HTTP e JSON
  {
    const s = newSlide("CONTENUTO", "Web service");
    head(s, "WEB SERVICE · 2", "Il contratto: REST, HTTP e JSON");
    // tabella metodi
    const hdr = { bold: true, color: COL.bianco, fill: { color: COL.verde }, fontSize: 13 };
    const m = (t) => ({ text: t, options: { bold: true, color: COL.verde, fontFace: MONO, fontSize: 13 } });
    const r = (t) => ({ text: t, options: { fontFace: MONO, fontSize: 13 } });
    const d = (t) => ({ text: t, options: { fontSize: 14 } });
    const rows = [
      [{ text: "Metodo", options: hdr }, { text: "Rotta", options: hdr }, { text: "Che cosa fa", options: hdr }],
      [m("GET"), r("/api/campagne"), d("elenco delle campagne")],
      [m("POST"), r("/api/campagne"), d("nuova bozza → 201")],
      [m("PATCH"), r("/api/campagne/{id}"), d("modifica la bozza")],
      [m("PUT"), r("/api/profilo"), d("salva il profilo intero")],
      [m("DELETE"), r("/api/foto/{id}"), d("toglie una foto → 204")],
    ];
    s.addTable(rows, {
      x: MX, y: 1.9, w: 6.4, colW: [1.15, 2.65, 2.6], rowH: 0.46,
      border: { type: "solid", color: HEX.bordo, pt: 1 }, fill: { color: COL.bianco },
      valign: "middle", margin: [0, 0.12, 0, 0.12], color: COL.testo,
    });
    // codice
    const cx = 7.35, cw = W - MX - cx;
    card(s, cx, 1.9, cw, 2.76, { fill: COL.testo, noLine: true, r: 0.1, name: "codice" });
    const g = { color: COL.verdeChiaro }, wv = { color: COL.bianco }, am = { color: "F5B85A" }, mu = { color: "A8A196" };
    T(s, [
      { text: "POST /api/campagne/12/approva", options: { ...wv, bold: true, breakLine: true } },
      { text: "Cookie: adflow_sessione=…", options: { ...mu, breakLine: true } },
      { text: " ", options: { breakLine: true } },
      { text: "200 OK", options: { ...g, bold: true, breakLine: true } },
      { text: '{"stato": "attiva"}', options: { ...wv, breakLine: true } },
      { text: " ", options: { breakLine: true } },
      { text: "409 Conflict", options: { ...am, bold: true, breakLine: true } },
      { text: '{"detail": "La campagna non è', options: { ...wv, breakLine: true } },
      { text: '           in revisione."}', options: { ...wv } },
    ], { x: cx + 0.3, y: 2.08, w: cw - 0.5, h: 2.45, fontFace: MONO, fontSize: 13, color: COL.bianco });

    // codici di stato
    T(s, "I codici di stato dicono il perché", { x: MX, y: 5.0, w: 6, h: 0.35, fontSize: 16, bold: true });
    const codes = [
      ["401", "Non so chi sei", "serve l'accesso"],
      ["403", "Non puoi", "il ruolo non lo permette"],
      ["404", "Non esiste", "o è di un altro artigiano"],
      ["409", "Non adesso", "una regola lo vieta"],
      ["422", "Dati non validi", "li controlla Pydantic"],
    ];
    const chw = 2.29, chg = (CW - 5 * chw) / 4;
    codes.forEach(([c, t, sub], i) => {
      const x = MX + i * (chw + chg);
      card(s, x, 5.45, chw, 1.3, { name: "codice-" + c });
      T(s, c, { x: x + 0.2, y: 5.52, w: chw - 0.4, h: 0.5, fontSize: 24, bold: true, color: c === "409" ? COL.noce : COL.verde, fontFace: MONO });
      T(s, t, { x: x + 0.2, y: 6.02, w: chw - 0.4, h: 0.3, fontSize: 14, bold: true });
      T(s, sub, { x: x + 0.2, y: 6.33, w: chw - 0.3, h: 0.3, fontSize: 12, color: COL.muto });
    });

    s.addNotes(
`Come parlano il client e il server? Con REST, HTTP e JSON, proprio come abbiamo visto nel corso.

Nella tabella vedete che AdFlow usa tutti i metodi HTTP che abbiamo studiato. GET per leggere l'elenco delle campagne. POST per crearne una nuova, e il server risponde 201, creato. PATCH per modificare una parte della bozza. PUT per salvare il profilo intero. DELETE per togliere una foto, con risposta 204, nessun contenuto.

A destra c'è una richiesta vera: l'operatore approva la campagna numero 12. La sessione viaggia in un cookie. Se tutto va bene, la risposta è 200 OK, e nel JSON c'è il nuovo stato: attiva. Se invece la campagna non è in revisione, il server risponde 409, conflitto, con una frase in italiano che spiega il motivo.

Questo è un punto che mi piace: i codici di stato non sono messi a caso, ognuno ha un significato preciso.
401: non so chi sei, devi fare l'accesso.
403: so chi sei, ma il tuo ruolo non te lo permette.
404: la risorsa non esiste, oppure è di un altro artigiano. Per te non esiste, così non scopri nemmeno che c'è.
409: in questo momento una regola del prodotto lo vieta.
422: i dati che hai mandato non sono validi. Li controlla Pydantic, la libreria di validazione.

E in più FastAPI genera da solo la documentazione di tutte le rotte, all'indirizzo /docs.`);
  }

  // =========================================================
  // 9 · Scelte tecnologiche
  pres.addSection({ title: "Tecnologia" });
  {
    const s = newSlide("CONTENUTO", "Tecnologia");
    head(s, "TECNOLOGIA", "Le scelte tecnologiche e il perché");
    const items = [
      ["LuCode", "FastAPI + Pydantic", "I modelli dei dati si scrivono una volta: da lì vengono la validazione e la documentazione /docs."],
      ["LuDatabase", "PostgreSQL 16", "Un solo database, solido e diffuso, per i dati e anche per la coda dei lavori."],
      ["LuTimer", "Procrastinate", "Job e ritentativi dentro PostgreSQL: niente Redis, nessun servizio in più da gestire."],
      ["LuGitBranch", "SQLAlchemy 2 + Alembic", "Lo schema cambia con migrazioni numerate, sempre ripetibili da zero."],
      ["LuLayoutGrid", "React + TypeScript + Mantine", "Pagine tipizzate e componenti pronti; Vite per sviluppare e costruire veloce."],
      ["LuBot", "LiteLLM", "Una sola interfaccia verso molti modelli AI: nessun vincolo a un fornitore."],
    ];
    const cw = 3.84, gx = (CW - 3 * cw) / 2, ch = 2.3, gy = 0.3;
    for (let i = 0; i < items.length; i++) {
      const [n, t, d] = items[i];
      const x = MX + (i % 3) * (cw + gx), y = 1.9 + Math.floor(i / 3) * (ch + gy);
      card(s, x, y, cw, ch, { shadow: true, name: "scelta-" + (i + 1) });
      await circleIcon(s, n, x + 0.3, y + 0.3, 0.62, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 1.08, y: y + 0.3, w: cw - 1.3, h: 0.62, fontSize: 17, bold: true, valign: "middle" });
      T(s, d, { x: x + 0.3, y: y + 1.1, w: cw - 0.6, h: 1.05, fontSize: 14, color: COL.muto });
    }
    s.addNotes(
`Due parole sulle scelte tecniche, e soprattutto sul perché.

FastAPI con Pydantic. Scriviamo i modelli dei dati una volta sola, e da lì vengono due cose gratis: la validazione delle richieste e la documentazione delle API.

PostgreSQL. Un solo database, solido e molto diffuso, che usiamo per i dati e anche come coda dei lavori.

Per la coda usiamo Procrastinate, che salva i job proprio dentro PostgreSQL. Così non serve Redis o un altro servizio da installare, e i ritentativi e i blocchi sono già inclusi.

SQLAlchemy e Alembic. Il database cambia con migrazioni numerate: si possono rifare da zero, sempre uguali, su ogni computer.

Nel frontend: React con TypeScript, e Mantine, una libreria di componenti pronti, come tabelle, moduli e finestre. TypeScript ci aiuta a non sbagliare la forma dei dati che arrivano dall'API. Vite serve a sviluppare e costruire l'app velocemente.

Infine LiteLLM per l'intelligenza artificiale, così non siamo legati a un solo fornitore.

In sintesi: poche parti, tutte molto diffuse, e un solo database da gestire.`);
  }

  // =========================================================
  // 10 · Le particolarità
  {
    const s = newSlide("CONTENUTO", "Tecnologia");
    head(s, "TECNOLOGIA", "Le particolarità del progetto");
    const mods = ["accesso", "notifiche", "artigiani", "campagne", "contenuti", "revisione", "pubblicazione"];
    const pg = 0.26, pw = (CW - 6 * pg) / 7, py = 1.95, ph = 0.58;
    mods.forEach((t, i) => {
      const x = MX + i * (pw + pg);
      card(s, x, py, pw, ph, { fill: COL.verde, noLine: true, r: 0.29, name: "modulo-" + t });
      T(s, t, { x, y: py, w: pw, h: ph, fontSize: 14, bold: true, color: COL.bianco, align: "center", valign: "middle" });
      if (i < 6) arrow(s, x + pw + 0.04, py + ph / 2, x + pw + pg - 0.04, py + ph / 2, { color: COL.verde, width: 1.5 });
    });
    T(s, [
      { text: "Un monolite a sette moduli in fila. ", options: { bold: true } },
      { text: "Ognuno usa solo quelli che vengono prima, e solo dal loro service.py: lo controlla un test, test_confini.py." },
    ], { x: MX, y: 2.72, w: CW, h: 0.5, fontSize: 15 });

    const items = [
      ["LuHistory", "Nulla si cancella", "Ogni intervento, dell'AI o dell'operatore, crea una versione nuova con il suo autore: si ricostruisce chi ha fatto cosa."],
      ["LuListChecks", "Generazione a tappe salvate", "Analisi, piano, immagini, testi. Se una tappa fallisce, riprovando non si rifà e non si ripaga ciò che è già salvato."],
      ["LuShieldCheck", "Al massimo una volta", "Il tentativo si registra prima di chiamare Meta: con un esito incerto decide l'operatore. Mai un post uscito due volte."],
      ["LuPlug", "Adattatori: vero e finto", "Ogni servizio esterno ha una versione vera e una finta: i test girano senza rete, senza costi e senza pubblicare niente."],
    ];
    const cw = 2.8, gx = (CW - 4 * cw) / 3, cy = 3.5, ch = 3.25;
    for (let i = 0; i < 4; i++) {
      const [n, t, d] = items[i];
      const x = MX + i * (cw + gx);
      card(s, x, cy, cw, ch, { shadow: true, name: "particolarita-" + (i + 1) });
      await circleIcon(s, n, x + 0.3, cy + 0.3, 0.7, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 0.3, y: cy + 1.1, w: cw - 0.5, h: 0.65, fontSize: 17, bold: true, valign: "top" });
      T(s, d, { x: x + 0.3, y: cy + 1.8, w: cw - 0.5, h: 1.35, fontSize: 14, color: COL.muto });
    }
    s.addNotes(
`Ora le cose particolari, quelle che secondo me rendono il progetto interessante.

Primo. È un monolite, cioè un'unica applicazione, ma divisa in sette moduli in fila: dall'accesso fino alla pubblicazione. Ogni modulo può usare solo quelli che vengono prima, e solo attraverso il suo file service. Non è solo una regola scritta: c'è un test che la controlla. Se qualcuno la viola, il test diventa rosso.

Secondo: nulla si cancella. Ogni volta che qualcuno cambia un post, che sia l'AI o l'operatore, nasce una versione nuova, con il suo autore. Le versioni precedenti restano. Così si può sempre ricostruire chi ha fatto cosa.

Terzo: la generazione è a tappe salvate. Analisi delle foto, piano, immagini, testi. Se una tappa fallisce, quando si riprova non si rifà quello che è già salvato. E quindi non si paga due volte l'intelligenza artificiale.

Quarto: un post esce al massimo una volta. Prima di chiamare Meta, il sistema registra il tentativo. Se qualcosa va storto e non sappiamo com'è andata, il post diventa fallito e decide l'operatore. Un post non uscito si rimedia; un post uscito due volte no.

Quinto: gli adattatori. Ogni servizio esterno, cioè AI, Meta, email e archivio delle foto, sta dietro un'interfaccia con due implementazioni: quella vera e una finta. In sviluppo e nei test usiamo quella finta: i test girano senza rete, senza costi, e senza pubblicare niente per sbaglio.`);
  }

  // =========================================================
  // 11 · Prospettive di sviluppo
  pres.addSection({ title: "Prospettive" });
  {
    const s = newSlide("CONTENUTO", "Prospettive");
    head(s, "PROSPETTIVE DI SVILUPPO", "Tre livelli, un solo prodotto");
    T(s, "Ogni livello porta clienti al successivo", { x: MX, y: 1.5, w: 8, h: 0.35, fontSize: 16, color: COL.muto, italic: true });
    const colW = 3.45, gap = (CW - 3 * colW) / 2;
    const tops = [2.25, 2.07, 1.9], bottom = 5.45;
    const cols = [
      { k: "1 · Fai da te", chip: "20–40 €/mese · approva il titolare", fill: COL.carta, fc: COL.testo, items: [
        "La porta d'ingresso, non il guadagno principale",
        "Deve funzionare senza assistenza",
        "Collegamento guidato, foto dal telefono, approvazione con un tocco",
      ] },
      { k: "2 · Personal manager", chip: "80–150 €/mese · approva il manager", fill: COL.verde, fc: COL.bianco, items: [
        "Il vantaggio vero: una persona a basso costo",
        "Circa 1 ora al mese per cliente",
        "All'inizio 1–2 social media manager partner",
      ] },
      { k: "3 · Suite per manager", chip: "Più avanti · si decide con i dati", fill: COL.carta, fc: COL.muto, items: [
        "I clienti sono già sulla piattaforma",
        "Associazioni e web agency: più operatori",
        "Confronto con Metricool e PostPickr",
      ] },
    ];
    for (let i = 0; i < 3; i++) {
      const c = cols[i], x = MX + i * (colW + gap), y = tops[i], h = bottom - y;
      card(s, x, y, colW, h, { shadow: true, line: i === 1 ? HEX.verde : HEX.bordo, lineW: i === 1 ? 1.5 : 1, name: "livello-" + (i + 1) });
      T(s, c.k, { x: x + 0.25, y: y + 0.2, w: colW - 0.5, h: 0.4, fontSize: 18, bold: true });
      card(s, x + 0.25, y + 0.68, colW - 0.5, 0.45, { fill: c.fill, noLine: i === 1, line: HEX.bordo, r: 0.22 });
      T(s, c.chip, { x: x + 0.25, y: y + 0.68, w: colW - 0.5, h: 0.45, fontSize: 13, bold: true, color: c.fc, align: "center", valign: "middle" });
      T(s, c.items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < c.items.length - 1 } })),
        { x: x + 0.25, y: y + 1.3, w: colW - 0.45, h: h - 1.4, fontSize: 14, paraSpaceAfter: 5 });
    }
    // frecce tra colonne
    const lbl = ["sceglie un manager", "il manager cresce"];
    for (let i = 0; i < 2; i++) {
      const x = MX + (i + 1) * colW + i * gap;
      const yA = tops[i + 1] + 0.9;
      arrow(s, x + 0.08, yA, x + gap - 0.08, yA, { color: COL.verde, width: 2 });
      T(s, lbl[i], { x: x, y: yA + 0.1, w: gap, h: 0.5, fontSize: 11, color: COL.verde, bold: true, align: "center" });
    }
    // da decidere
    // fondamenta
    T(s, "Fondamenta nel codice, da subito", { x: MX, y: 5.6, w: 6, h: 0.3, fontSize: 14, bold: true, color: COL.noce });
    T(s, "Prezzi indicativi di mercato, da verificare", { x: W - MX - 5, y: 5.6, w: 5, h: 0.3, fontSize: 11, italic: true, color: COL.muto, align: "right" });
    const f = [
      "L'attività è proprietaria: account, foto, profilo, storico",
      "Delega al manager, revocabile, con permessi",
      "Regola di approvazione per attività: titolare, manager o entrambi",
      "Funzioni legate al piano: abbonamento più aggiunte",
      "Registro delle azioni: chi ha approvato cosa, e quando",
    ];
    const fg = 0.15, fw = (CW - 4 * fg) / 5;
    f.forEach((t, i) => {
      const x = MX + i * (fw + fg);
      card(s, x, 5.95, fw, 0.85, { fill: COL.verdeTenue, noLine: true, r: 0.1, name: "fondamenta-" + (i + 1) });
      T(s, t, { x: x + 0.12, y: 5.95, w: fw - 0.24, h: 0.85, fontSize: 12, align: "center", valign: "middle" });
    });
    s.addNotes(
`Infine, dove può andare AdFlow.

Oggi il modello è il consorzio: un operatore del consorzio approva per gli artigiani. Domani lo stesso prodotto può crescere su tre livelli, e ogni livello porta clienti a quello successivo.

Il primo livello è il fai da te. L'attività usa AdFlow da sola, e approva il titolare, con un tocco dal telefono. È la porta d'ingresso, non il guadagno principale, e deve funzionare senza assistenza. Parliamo di venti, quaranta euro al mese. Qui i concorrenti sono strumenti come PostPMI, Bynor e RecensioAI.

Il secondo livello è il personal manager. Quando l'attività vuole un aiuto, sceglie un social media manager, ed è lui ad approvare. Con AdFlow gli basta circa un'ora al mese per cliente, quattro minuti a post. Quindi può offrire una persona vera a un prezzo basso, tra ottanta e centocinquanta euro al mese. All'inizio con uno o due manager partner, senza un marketplace. Qui restano da decidere alcune cose: chi fattura, quanto va alla piattaforma, e di chi resta il cliente.

Il terzo livello è una suite per i social media manager che crescono: associazioni e agenzie, con più operatori. Il vantaggio è che i clienti sono già sulla piattaforma; il rischio è che con clienti esterni il confronto diventa con Metricool e PostPickr. Questo si deciderà più avanti, con i dati.

I prezzi sono indicativi, presi dal mercato, e vanno ancora verificati.

La cosa importante è in basso: le fondamenta si mettono nel codice da subito. L'attività è proprietaria dei suoi dati. La delega al manager si può revocare. La regola di approvazione è per attività. Le funzioni dipendono dal piano. E c'è un registro di chi ha approvato cosa e quando. Una parte di questo c'è già: le versioni e le decisioni registrate che abbiamo visto prima.`);
  }

  // =========================================================
  // 12 · Passaggio alla demo
  pres.addSection({ title: "Demo" });
  {
    const s = newSlide("COPERTINA", "Demo");
    s.addText("DEMO", { placeholder: "kicker" });
    s.addText("Ora vediamo AdFlow al lavoro", { placeholder: "title" });
    s.addText("Profilo, campagna, AI, revisione, pubblicazione", { placeholder: "body" });
    const idee = [["LuStore", "Il profilo al centro"], ["LuCalendar", "La campagna"], ["LuUserCheck", "Una persona decide"], ["LuShieldCheck", "L'AI sotto controllo"]];
    let x = 0.9;
    for (const [n, t] of idee) {
      await circleIcon(s, n, x, 5.35, 0.58, COL.verdeTenue, HEX.verde);
      T(s, t, { x: x + 0.72, y: 5.35, w: 2.45, h: 0.58, fontSize: 14, color: COL.bianco, valign: "middle" });
      x += 3.05;
    }
    s.addNotes(
`Bene, basta slide. Adesso vi faccio vedere AdFlow al lavoro.

Vedrete il profilo della bottega, una campagna, il lavoro dell'intelligenza artificiale, la revisione dell'operatore e la pubblicazione.

Tenete a mente le quattro scelte di cui abbiamo parlato: il profilo al centro, la campagna come impegno, una persona che decide, e l'AI sotto controllo. Le ritroverete tutte nelle schermate.`);
  }

  await pres.writeFile({ fileName: OUT });
  await applicaTema(OUT, THEME);
  console.log("scritto", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
