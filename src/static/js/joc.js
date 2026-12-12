/* Pantalla de joc de Song in a Second (RF-06, RF-07, RF-18).

   El servidor decideix tot l'estat de la partida; aquest fitxer només el
   mostra i reprodueix l'àudio amb la Web Audio API, de manera que el tall de
   cada fragment és exacte (1, 2, 4, 8 i 16 s). */

import { crearCercador } from "./cercador.js";

const DURADA_MAXIMA = 16;
const ICONA_REPRODUIR = "M8 5v14l11-7Z";
const ICONA_ATURAR = "M7 5h4v14H7Zm6 0h4v14h-4Z";
const IDENTIFICADOR_A_URL = /^#partida=(\d+)$/;

const $ = (id) => document.getElementById(id);

const estat = {
  partida: null, // últim estat rebut del servidor
  buffer: null, // àudio decodificat de la cançó solució
  context: null, // AudioContext, creat en el primer gest de l'usuari
  font: null, // font de so que s'està reproduint
  inici: 0, // instant (context.currentTime) en què va començar
  durada: 0, // durada del fragment en reproducció
  cancoEscollida: null,
  ocupat: false,
};

/* ---------- Comunicació amb l'API ---------- */

async function api(ruta, opcions = {}) {
  const resposta = await fetch(ruta, opcions);
  const cos = await resposta.json();
  if (!resposta.ok) throw new Error(cos.error || "Error inesperat.");
  return cos;
}

function enviarJson(ruta, dades) {
  return api(ruta, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dades),
  });
}

/* ---------- Avisos ---------- */

let temporitzadorAvis = null;

function avisar(missatge, tipus = "") {
  const avis = $("avis");
  avis.textContent = missatge;
  avis.className = `avis ${tipus}`;
  avis.hidden = false;
  clearTimeout(temporitzadorAvis);
  temporitzadorAvis = setTimeout(() => (avis.hidden = true), 2600);
}

function tremolar(element) {
  element.classList.remove("tremolor");
  void element.offsetWidth; // reinicia l'animació
  element.classList.add("tremolor");
}

/* ---------- Pintat de l'estat ---------- */

function renderitzar(partida) {
  estat.partida = partida;
  const consumits = 5 - partida.intents_restants;
  const durada = partida.durada_actual;

  $("indicador-intent").textContent = `Intent ${consumits + 1} / 5`;
  $("punts-possibles").textContent = partida.punts_possibles;
  $("caixa-punts").hidden = false;

  [...$("punts-intents").children].forEach((punt, i) => {
    punt.className = i < consumits ? "fallat" : i === consumits ? "actual" : "pendent";
    punt.dataset.numero = String(i + 1);
  });

  document.querySelectorAll("#linia-temps .segment").forEach((segment) => {
    segment.classList.toggle("obert", Number(segment.dataset.durada) <= durada);
  });

  $("seguent-durada").textContent =
    partida.intents_restants > 1 ? `(fragment de ${durada * 2} s)` : "(últim intent)";
  if (!$("btn-reproduir").disabled) {
    $("estat-audio").textContent = `Fragment de ${durada} s`;
  }
  renderitzarHistorial(partida.intents);
  renderitzarPistes(partida);
  $("etiqueta-aleatori").hidden = !partida.fragment_aleatori;
  $("etiqueta-rewind").hidden = !partida.rewind;
}

const ETIQUETES_PISTA = { any: "Any", album: "Àlbum", artista: "Artista" };

/** Mostra les pistes demanades i deshabilita els botons que ja no es poden usar (RF-28). */
function renderitzarPistes(partida) {
  document.querySelectorAll(".boto-pista").forEach((boto) => {
    const disponible = partida.pistes_disponibles.includes(boto.dataset.tipus);
    boto.disabled = !disponible;
    const usada = partida.pistes.some((pista) => pista.tipus === boto.dataset.tipus);
    boto.title = usada ? "Pista ja demanada" : disponible ? "" : "No disponible amb el filtre d'artista";
  });
  $("pistes-demanades").replaceChildren(
    ...partida.pistes.map((pista) => {
      const element = document.createElement("li");
      element.textContent = `${ETIQUETES_PISTA[pista.tipus]}: ${pista.valor}`;
      return element;
    }),
  );
}

function renderitzarHistorial(intents) {
  const llista = $("historial");
  llista.replaceChildren();
  if (intents.length === 0) {
    const buit = document.createElement("li");
    buit.className = "buit";
    buit.textContent = "Encara no has provat cap cançó.";
    llista.append(buit);
    return;
  }
  intents.forEach((intent) => {
    const element = document.createElement("li");
    const simbol = document.createElement("strong");
    if (intent.tipus === "salt") {
      element.className = "salt";
      simbol.textContent = "⏭";
      element.append(simbol, document.createTextNode(` Intent ${intent.numero}: has saltat el torn`));
    } else {
      simbol.textContent = "✕";
      element.append(
        simbol,
        document.createTextNode(` Intent ${intent.numero}: ${intent.titol} — ${intent.artista}`),
      );
    }
    llista.append(element);
  });
}

/* ---------- Àudio ---------- */

async function carregarAudio(partidaId) {
  const boto = $("btn-reproduir");
  boto.disabled = true;
  $("estat-audio").textContent = "Carregant l'àudio…";
  const resposta = await fetch(`/api/partides/${partidaId}/audio`);
  if (!resposta.ok) throw new Error("No s'ha pogut carregar l'àudio.");
  const dades = await resposta.arrayBuffer();
  estat.buffer = await estat.context.decodeAudioData(dades);
  boto.disabled = false;
  $("estat-audio").textContent = `Fragment de ${estat.partida.durada_actual} s`;
}

function aturar() {
  if (estat.font) {
    estat.font.onended = null;
    try { estat.font.stop(); } catch { /* ja s'havia aturat */ }
    estat.font = null;
  }
  $("icona-reproduir").setAttribute("d", ICONA_REPRODUIR);
  $("cursor").classList.remove("visible");
}

function animarCursor() {
  if (!estat.font) return;
  const transcorregut = Math.min(estat.context.currentTime - estat.inici, estat.durada);
  const cursor = $("cursor");
  cursor.style.left = `${(transcorregut / DURADA_MAXIMA) * 100}%`;
  cursor.classList.add("visible");
  requestAnimationFrame(animarCursor);
}

/**
 * Segon en què comença el fragment (RF-34): el desplaçament de la partida
 * multiplicat pel marge que deixa el fragment més llarg de 16 s, de manera que
 * mai se surt de la cançó. Sense fragment aleatori el desplaçament és 0.
 */
function iniciFragment(partida, buffer) {
  return partida.desplacament * Math.max(0, buffer.duration - DURADA_MAXIMA);
}

/** Còpia del fragment `[inici, inici + durada]` amb les mostres en ordre invers (Rewind). */
function fragmentInvertit(context, buffer, inici, durada) {
  const primera = Math.floor(inici * buffer.sampleRate);
  const longitud = Math.min(Math.floor(durada * buffer.sampleRate), buffer.length - primera);
  const invertit = context.createBuffer(buffer.numberOfChannels, longitud, buffer.sampleRate);
  for (let canal = 0; canal < buffer.numberOfChannels; canal++) {
    const origen = buffer.getChannelData(canal).subarray(primera, primera + longitud);
    invertit.getChannelData(canal).set(Array.from(origen).reverse());
  }
  return invertit;
}

/** Reprodueix el fragment de la durada vigent segons els modes de la partida (RF-06, RF-07, RF-34). */
async function reproduir() {
  if (!estat.buffer) return;
  await estat.context.resume();
  aturar();
  estat.durada = estat.partida.durada_actual;
  const inici = iniciFragment(estat.partida, estat.buffer);
  const font = estat.context.createBufferSource();
  font.connect(estat.context.destination);
  font.onended = aturar;
  if (estat.partida.rewind) {
    font.buffer = fragmentInvertit(estat.context, estat.buffer, inici, estat.durada);
    font.start();
  } else {
    font.buffer = estat.buffer;
    font.start(0, inici, estat.durada);
  }
  estat.font = font;
  estat.inici = estat.context.currentTime;
  $("icona-reproduir").setAttribute("d", ICONA_ATURAR);
  requestAnimationFrame(animarCursor);
}

/* ---------- Accions del jugador ---------- */

async function ambOcupat(accio) {
  if (estat.ocupat) return;
  estat.ocupat = true;
  try {
    await accio();
  } catch (error) {
    avisar(error.message, "error");
  } finally {
    estat.ocupat = false;
  }
}

function anarAlResultat(partidaId) {
  window.location.href = `/resultat/${partidaId}`;
}

/** Aplica la resposta d'un intent o d'un salt i continua o tanca la partida. */
async function continuar(resposta, elementTremolor) {
  if (resposta.estat !== "en_curs") {
    aturar();
    anarAlResultat(estat.partida.id);
    return;
  }
  avisar(resposta.correcte === false ? "No és aquesta. Escolta un fragment més llarg." : "Torn saltat.");
  if (elementTremolor) tremolar(elementTremolor);
  renderitzar(await api(`/api/partides/${estat.partida.id}`));
  await reproduir();
}

function enviar() {
  return ambOcupat(async () => {
    if (!estat.cancoEscollida) return;
    const resposta = await enviarJson(`/api/partides/${estat.partida.id}/intents`, {
      canco_id: estat.cancoEscollida.id,
    });
    cercador.netejar();
    await continuar(resposta, $("pantalla-joc"));
  });
}

function demanarPista(tipus) {
  return ambOcupat(async () => {
    await enviarJson(`/api/partides/${estat.partida.id}/pistes`, { tipus });
    renderitzar(await api(`/api/partides/${estat.partida.id}`));
  });
}

function saltar() {
  return ambOcupat(async () => {
    const resposta = await enviarJson(`/api/partides/${estat.partida.id}/salts`, {});
    await continuar(resposta, null);
  });
}

/* ---------- Inici de la partida ---------- */

function mostrarJoc() {
  $("pantalla-inici").hidden = true;
  $("pantalla-joc").hidden = false;
}

async function obrirPartida(partida) {
  estat.context ??= new AudioContext();
  renderitzar(partida);
  mostrarJoc();
  history.replaceState(null, "", `#partida=${partida.id}`);
  await carregarAudio(partida.id);
}

/* ---------- Filtres de l'inici (RF-27) ---------- */

const CAMPS_FILTRE = ["genere", "decada", "artista", "nivell"];
const MODES = { "mode-aleatori": "fragment_aleatori", "mode-rewind": "rewind" };

function etiquetaDecada(decada) {
  return decada < 2000 ? `Anys ${decada % 100}` : `Anys ${decada}`;
}

function afegirOpcions(select, opcions) {
  for (const [valor, text] of opcions) select.append(new Option(text, valor));
}

/** Omple els selectors amb els valors del catàleg. */
async function carregarFiltres() {
  const filtres = await api("/api/filtres");
  afegirOpcions($("filtre-genere"), filtres.generes.map((g) => [g, g]));
  afegirOpcions($("filtre-decada"), filtres.decades.map((d) => [d, etiquetaDecada(d)]));
  afegirOpcions($("filtre-artista"), filtres.artistes.map((a) => [a, a]));
}

/** Cos de `POST /api/partides` amb només els filtres i modes que el jugador ha triat. */
function opcionsEscollides() {
  const cos = {};
  for (const [casella, mode] of Object.entries(MODES)) {
    if ($(casella).checked) cos[mode] = true;
  }
  for (const camp of CAMPS_FILTRE) {
    const valor = $(`filtre-${camp}`).value;
    if (valor === "") continue;
    const nom = camp === "nivell" ? "dificultat" : camp;
    cos[nom] = ["decada", "nivell"].includes(camp) ? Number(valor) : valor;
  }
  return cos;
}

function mostrarAvisFiltres(missatge) {
  const avis = $("avis-filtres");
  avis.textContent = missatge ?? "";
  avis.hidden = !missatge;
}

const CLAU_OPCIONS = "ultimes-opcions";

/** Filtres i modes de l'última partida creada, perquè «Nova cançó» els mantingui (RF-19). */
function ultimesOpcions() {
  try {
    return JSON.parse(sessionStorage.getItem(CLAU_OPCIONS)) ?? {};
  } catch {
    return {};
  }
}

/** Crea una partida; només reprodueix el fragment si l'ha demanat un gest del jugador. */
function novaPartida({ reproduirAlInici = true, opcions = {} } = {}) {
  return ambOcupat(async () => {
    estat.context ??= new AudioContext();
    mostrarAvisFiltres(null);
    let creada;
    try {
      creada = await enviarJson("/api/partides", opcions);
    } catch (error) {
      mostrarAvisFiltres(error.message); // p. ex. cap cançó coincideix amb els filtres
      return;
    }
    sessionStorage.setItem(CLAU_OPCIONS, JSON.stringify(opcions));
    await obrirPartida(await api(`/api/partides/${creada.id}`));
    if (reproduirAlInici) await reproduir();
    else $("estat-audio").textContent = "Prem ▶ per escoltar el primer segon.";
  });
}

/** Si l'adreça porta `#partida=<id>`, reprèn aquesta partida (p. ex. en recarregar). */
async function reprendre() {
  const coincidencia = IDENTIFICADOR_A_URL.exec(location.hash);
  if (!coincidencia) return;
  try {
    const partida = await api(`/api/partides/${coincidencia[1]}`);
    if (partida.estat !== "en_curs") return anarAlResultat(partida.id);
    await obrirPartida(partida);
  } catch {
    history.replaceState(null, "", location.pathname);
  }
}

/* ---------- Connexió dels elements ---------- */

const cercador = crearCercador({
  entrada: $("cerca"),
  llista: $("suggeriments"),
  alSeleccionar: (canco) => {
    estat.cancoEscollida = canco;
    $("btn-enviar").disabled = canco === null;
  },
});

$("btn-nova-partida").addEventListener("click", () =>
  novaPartida({ opcions: opcionsEscollides() }),
);
$("btn-reproduir").addEventListener("click", () => (estat.font ? aturar() : reproduir()));
$("btn-enviar").addEventListener("click", enviar);
$("btn-saltar").addEventListener("click", saltar);
document.querySelectorAll(".boto-pista").forEach((boto) =>
  boto.addEventListener("click", () => demanarPista(boto.dataset.tipus)),
);
$("cerca").addEventListener("keydown", (event) => {
  // El cercador ja consumeix l'Enter que escull un suggeriment.
  if (event.key === "Enter" && !event.defaultPrevented && estat.cancoEscollida) enviar();
});

carregarFiltres().catch((error) => mostrarAvisFiltres(error.message));

if (new URLSearchParams(location.search).has("nova")) {
  // Ve del botó «Nova cançó» de la pantalla de resultat (RF-19).
  history.replaceState(null, "", location.pathname);
  novaPartida({ reproduirAlInici: false, opcions: ultimesOpcions() });
} else {
  reprendre();
}
