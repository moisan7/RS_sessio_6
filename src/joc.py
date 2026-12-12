"""Regles pures del joc: fragments, puntuació, filtres i pistes.

Aquest mòdul no coneix ni Flask ni la base de dades (RF-07, RF-09..RF-13,
RF-20..RF-25).
"""

import unicodedata
from dataclasses import dataclass

from models import ErrorJoc

ESTAT_EN_CURS = "en_curs"
ESTAT_GUANYADA = "guanyada"
ESTAT_PERDUDA = "perduda"

MAX_INTENTS = 5
MAX_SUGGERIMENTS = 8
MIN_CARACTERS_CERCA = 2
PUNTS_MAXIMS = 1000
PUNTS_PERDUTS_PER_INTENT = 200
COST_PISTA = 100

TIPUS_PISTES = ("any", "album", "artista")
NIVELLS = {1: "Recopilatori", 2: "Oient fidel", 3: "B-Sides"}
CAMPS_FILTRE = ("genere", "decada", "artista", "dificultat")
CAMPS_MODE = ("fragment_aleatori", "rewind")


@dataclass(frozen=True)
class ResultatIntent:
    """Resultat d'avaluar un intent.

    `durada_actual` és None quan la partida ha acabat, ja que no cal cap
    fragment més.
    """

    correcte: bool
    estat: str
    punts: int
    intents_restants: int
    durada_actual: int | None


def _validar_numero(numero_intent):
    if not 1 <= numero_intent <= MAX_INTENTS:
        raise ValueError(f"Número d'intent fora de l'interval 1..{MAX_INTENTS}.")


def durada_fragment(numero_intent):
    """Durada en segons del fragment de l'intent N: 2^(N-1) (RF-07)."""
    _validar_numero(numero_intent)
    return 2 ** (numero_intent - 1)


def punts_intent(numero_intent, pistes_usades=0):
    """Punts d'una partida guanyada a l'intent N amb P pistes (RF-13).

    És 1000 - 200·(N-1) - 100·P, amb un mínim de 0.
    """
    _validar_numero(numero_intent)
    punts = (
        PUNTS_MAXIMS
        - PUNTS_PERDUTS_PER_INTENT * (numero_intent - 1)
        - COST_PISTA * pistes_usades
    )
    return max(0, punts)


def avaluar_intent(solucio_id, resposta_id, intents_consumits, pistes_usades=0):
    """Avalua l'intent següent d'una partida en curs (RF-09..RF-12).

    `resposta_id` és l'ID de la cançó enviada, o None si el jugador salta el
    torn. `intents_consumits` és el nombre d'intents ja registrats (0 a 4) i
    `pistes_usades`, el de pistes demanades, que resten punts (RF-13).
    """
    numero_intent = intents_consumits + 1
    _validar_numero(numero_intent)

    if resposta_id is not None and resposta_id == solucio_id:
        return ResultatIntent(
            correcte=True,
            estat=ESTAT_GUANYADA,
            punts=punts_intent(numero_intent, pistes_usades),
            intents_restants=MAX_INTENTS - numero_intent,
            durada_actual=None,
        )

    if numero_intent == MAX_INTENTS:
        return ResultatIntent(
            correcte=False,
            estat=ESTAT_PERDUDA,
            punts=0,
            intents_restants=0,
            durada_actual=None,
        )

    return ResultatIntent(
        correcte=False,
        estat=ESTAT_EN_CURS,
        punts=0,
        intents_restants=MAX_INTENTS - numero_intent,
        durada_actual=durada_fragment(numero_intent + 1),
    )


def normalitzar_text(text):
    """Passa a minúscules i treu els accents per comparar textos (RF-08)."""
    descompost = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in descompost if not unicodedata.combining(c))


def cercar_cancons(cancons, text):
    """Retorna els suggeriments per al text escrit pel jugador (RF-08).

    `cancons` és un iterable d'objectes amb `titol` i `artista`. Cerca el text
    en qualsevol dels dos camps, sense distingir majúscules ni accents, i
    retorna com a màxim 8 cançons ordenades pel títol. Amb menys de 2
    caràcters (un cop eliminats els espais) no retorna res.
    """
    consulta = normalitzar_text(text.strip())
    if len(consulta) < MIN_CARACTERS_CERCA:
        return []
    coincidents = [
        canco
        for canco in cancons
        if consulta in normalitzar_text(canco["titol"])
        or consulta in normalitzar_text(canco["artista"])
    ]
    coincidents.sort(key=lambda canco: normalitzar_text(canco["titol"]))
    return coincidents[:MAX_SUGGERIMENTS]


def _filtre_buit(valor):
    """Un filtre absent, nul o buit (selector «Tots») no restringeix res."""
    return valor is None or valor == ""


def validar_filtres(cos):
    """Normalitza el cos de `POST /api/partides` en un diccionari de filtres (RF-20, RF-22).

    Retorna sempre els quatre camps (`genere`, `decada`, `artista` i
    `dificultat`), amb None als que no s'han indicat. Llança `ErrorJoc` (400)
    amb el primer camp invàlid.
    """
    filtres = dict.fromkeys(CAMPS_FILTRE)
    if not isinstance(cos, dict):
        return filtres
    for camp in CAMPS_FILTRE:
        valor = cos.get(camp)
        if _filtre_buit(valor):
            continue
        es_enter = isinstance(valor, int) and not isinstance(valor, bool)
        valid = {
            "genere": isinstance(valor, str),
            "artista": isinstance(valor, str),
            "decada": es_enter and valor % 10 == 0,
            "dificultat": es_enter and valor in NIVELLS,
        }[camp]
        if not valid:
            raise ErrorJoc(f"Error: filtre invàlid ({camp}).", 400)
        filtres[camp] = valor
    return filtres


def generes_de(genere):
    """Gèneres individuals d'un camp `genere`, separats per `/` (RF-35).

    `"Funk / Soul"` dona `["Funk", "Soul"]`; un gènere sense separadors, ell sol.
    """
    return [part.strip() for part in genere.split("/") if part.strip()]


def filtrar_cancons(cancons, filtres):
    """Retorna les cançons que compleixen tots els filtres (RF-20).

    `cancons` són files amb `genere`, `artista`, `any` i `dificultat`. El
    gènere (un dels de la cançó, RF-35) i l'artista es comparen sense majúscules
    ni accents; una dècada inclou els seus deu anys i una dificultat N inclou
    els nivells 1 a N.
    """
    genere = filtres.get("genere")
    artista = filtres.get("artista")
    decada = filtres.get("decada")
    dificultat = filtres.get("dificultat")
    return [
        canco
        for canco in cancons
        if (genere is None or normalitzar_text(genere) in map(normalitzar_text, generes_de(canco["genere"])))
        and (artista is None or normalitzar_text(canco["artista"]) == normalitzar_text(artista))
        and (decada is None or decada <= canco["any"] < decada + 10)
        and (dificultat is None or canco["dificultat"] <= dificultat)
    ]


def pistes_disponibles(tipus_usats, filtres):
    """Tipus de pista que el jugador encara pot demanar (RF-24, RF-25).

    La pista de l'artista no té sentit quan l'artista ja s'ha escollit amb un filtre.
    """
    return [
        tipus
        for tipus in TIPUS_PISTES
        if tipus not in tipus_usats
        and not (tipus == "artista" and filtres.get("artista") is not None)
    ]


def opcions_de_filtres(cancons):
    """Llistes de filtres disponibles per a un catàleg (RF-23).

    Retorna els gèneres, les dècades (any d'inici) i els artistes presents,
    sense repeticions (`Pop` i `pop` compten com un de sol, i es conserva la
    primera grafia) i ordenats sense distingir majúscules ni accents, més els
    tres nivells de dificultat.
    """

    def ordenar(valors):
        unics = {}
        for valor in valors:
            unics.setdefault(normalitzar_text(valor), valor)
        return [unics[clau] for clau in sorted(unics)]

    return {
        "generes": ordenar(g for canco in cancons for g in generes_de(canco["genere"])),
        "decades": sorted({canco["any"] // 10 * 10 for canco in cancons}),
        "artistes": ordenar(canco["artista"] for canco in cancons),
        "nivells": [{"nivell": nivell, "nom": nom} for nivell, nom in NIVELLS.items()],
    }


def validar_modes(cos):
    """Normalitza els modes de joc del cos de `POST /api/partides` (RF-29, RF-30).

    Retorna sempre `fragment_aleatori` i `rewind` com a booleans: un mode
    absent o nul és desactivat. Llança `ErrorJoc` (400) si un valor no és un
    booleà.
    """
    modes = dict.fromkeys(CAMPS_MODE, False)
    if not isinstance(cos, dict):
        return modes
    for camp in CAMPS_MODE:
        valor = cos.get(camp)
        if valor is None:
            continue
        if not isinstance(valor, bool):
            raise ErrorJoc(f"Error: mode invàlid ({camp}).", 400)
        modes[camp] = valor
    return modes


def desplacament_fragment(modes, rng):
    """Desplaçament de l'inici del fragment, de 0 (inclòs) a 1 (exclòs) (RF-31).

    Només és aleatori amb el mode de fragment aleatori; si no, és 0. `rng` és
    un `random.Random`, de manera que els tests són deterministes.
    """
    return rng.random() if modes["fragment_aleatori"] else 0.0
