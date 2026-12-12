"""Regles pures del joc: fragments, puntuació i avaluació d'un intent.

Aquest mòdul no coneix ni Flask ni la base de dades (RF-07, RF-09..RF-13).
"""

from dataclasses import dataclass

ESTAT_EN_CURS = "en_curs"
ESTAT_GUANYADA = "guanyada"
ESTAT_PERDUDA = "perduda"

MAX_INTENTS = 5
PUNTS_MAXIMS = 1000
PUNTS_PERDUTS_PER_INTENT = 200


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


def punts_intent(numero_intent):
    """Punts d'una partida guanyada a l'intent N: 1000 - 200·(N-1) (RF-13)."""
    _validar_numero(numero_intent)
    return PUNTS_MAXIMS - PUNTS_PERDUTS_PER_INTENT * (numero_intent - 1)


def avaluar_intent(solucio_id, resposta_id, intents_consumits):
    """Avalua l'intent següent d'una partida en curs (RF-09..RF-12).

    `resposta_id` és l'ID de la cançó enviada, o None si el jugador salta el
    torn. `intents_consumits` és el nombre d'intents ja registrats (0 a 4).
    """
    numero_intent = intents_consumits + 1
    _validar_numero(numero_intent)

    if resposta_id is not None and resposta_id == solucio_id:
        return ResultatIntent(
            correcte=True,
            estat=ESTAT_GUANYADA,
            punts=punts_intent(numero_intent),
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
