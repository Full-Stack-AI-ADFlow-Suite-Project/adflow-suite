// Scrive i colori e il nome del tema nella presentazione generata.
// pptxgenjs imposta i due font del tema ma lascia la tavolozza di Office:
// finché non si sostituisce, i colori del tema (pres.SchemeColor) escono
// blu e arancio. Questo passo riscrive ppt/theme/theme1.xml.
const fs = require("fs");
const JSZip = require("jszip");

const POSTI = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];

function xmlAttributo(testo) {
  return String(testo).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

async function applicaTema(file, tema) {
  for (const k of POSTI) {
    if (!/^[0-9A-Fa-f]{6}$/.test(String(tema.colors[k]))) {
      throw new Error(`Il colore ${k} del tema non è di sei cifre esadecimali: ${tema.colors[k]}`);
    }
  }
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const parte = "ppt/theme/theme1.xml";
  const nome = xmlAttributo(tema.name);
  const tavolozza =
    `<a:clrScheme name="${nome}">` +
    POSTI.map((k) => `<a:${k}><a:srgbClr val="${tema.colors[k].toUpperCase()}"/></a:${k}>`).join("") +
    "</a:clrScheme>";
  const xml = (await zip.file(parte).async("string"))
    .replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => tavolozza)
    .replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, inizio) => `${inizio}${nome}"`);
  if (!xml.includes(tavolozza)) throw new Error(`${parte} non ha una tavolozza da sostituire.`);
  zip.file(parte, xml);

  // Un colore del tema passato a un'opzione che accetta solo esadecimali
  // diventa un colore non valido, e PowerPoint propone di riparare il file.
  for (const nomeParte of Object.keys(zip.files)) {
    if (!nomeParte.endsWith(".xml")) continue;
    const contenuto = await zip.file(nomeParte).async("string");
    const errato = contenuto.match(/<a:srgbClr val="((?![0-9A-Fa-f]{6}")[^"]*)"/);
    if (errato) throw new Error(`${nomeParte}: colore non valido «${errato[1]}». Serve un esadecimale, non un colore del tema.`);
  }
  // Le voci delle cartelle nello zip non sono parti del documento.
  for (const nomeParte of Object.keys(zip.files)) if (zip.files[nomeParte].dir) delete zip.files[nomeParte];

  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

module.exports = { applicaTema };
