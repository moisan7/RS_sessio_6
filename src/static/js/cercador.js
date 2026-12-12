/* Cercador amb autocompletat de cançons (RF-08, RF-18).

   Escriu a la llista `<ul role="listbox">` els suggeriments de
   `GET /api/cancons?q=` i avisa amb `alSeleccionar` quan el jugador
   n'escull un (o null si torna a editar el text). */

const RETARD_MS = 150;
const MIN_CARACTERS = 2;

export function crearCercador({ entrada, llista, alSeleccionar }) {
  let suggeriments = [];
  let indexActiu = -1;
  let temporitzador = null;
  let peticio = 0;

  function amagar() {
    llista.hidden = true;
    entrada.setAttribute("aria-expanded", "false");
    entrada.removeAttribute("aria-activedescendant");
    indexActiu = -1;
  }

  function marcarActiu(index) {
    indexActiu = index;
    [...llista.children].forEach((element, i) => {
      element.setAttribute("aria-selected", String(i === index));
    });
    const actiu = llista.children[index];
    if (actiu) {
      entrada.setAttribute("aria-activedescendant", actiu.id);
      actiu.scrollIntoView({ block: "nearest" });
    }
  }

  function escollir(canco) {
    entrada.value = `${canco.titol} — ${canco.artista}`;
    amagar();
    alSeleccionar(canco);
  }

  function mostrar(resultats, text) {
    suggeriments = resultats;
    llista.replaceChildren();
    if (resultats.length === 0) {
      const buit = document.createElement("li");
      buit.className = "buit";
      buit.textContent = `Cap cançó coincideix amb «${text}».`;
      llista.append(buit);
    }
    resultats.forEach((canco, i) => {
      const element = document.createElement("li");
      element.id = `suggeriment-${i}`;
      element.setAttribute("role", "option");
      const titol = document.createElement("strong");
      titol.textContent = canco.titol;
      const artista = document.createElement("small");
      artista.textContent = canco.artista;
      element.append(titol, artista);
      // `mousedown` s'executa abans que l'entrada perdi el focus.
      element.addEventListener("mousedown", (event) => {
        event.preventDefault();
        escollir(canco);
      });
      llista.append(element);
    });
    llista.hidden = false;
    entrada.setAttribute("aria-expanded", "true");
    indexActiu = -1;
  }

  async function cercar(text) {
    const numero = ++peticio;
    const resposta = await fetch(`/api/cancons?q=${encodeURIComponent(text)}`);
    const resultats = await resposta.json();
    // Es descarten les respostes endarrerides d'una cerca anterior.
    if (numero === peticio) mostrar(resultats, text);
  }

  entrada.addEventListener("input", () => {
    alSeleccionar(null);
    clearTimeout(temporitzador);
    const text = entrada.value.trim();
    if (text.length < MIN_CARACTERS) {
      peticio += 1;
      amagar();
      return;
    }
    temporitzador = setTimeout(() => cercar(text), RETARD_MS);
  });

  entrada.addEventListener("keydown", (event) => {
    if (llista.hidden || suggeriments.length === 0) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      marcarActiu((indexActiu + 1) % suggeriments.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      marcarActiu((indexActiu - 1 + suggeriments.length) % suggeriments.length);
    } else if (event.key === "Enter") {
      event.preventDefault();
      escollir(suggeriments[indexActiu >= 0 ? indexActiu : 0]);
    } else if (event.key === "Escape") {
      amagar();
    }
  });

  entrada.addEventListener("blur", amagar);

  return {
    /** Buida el camp i oblida la selecció. */
    netejar() {
      peticio += 1;
      entrada.value = "";
      amagar();
      alSeleccionar(null);
    },
  };
}
