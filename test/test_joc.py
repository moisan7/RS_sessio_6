"""Tests unitaris de les regles pures del joc: GS-02 i GS-06 (RF-07, RF-09..RF-13)."""

import pytest

import joc

SOLUCIO = 7
ALTRA = 8


@pytest.mark.parametrize("numero, durada", [(1, 1), (2, 2), (3, 4), (4, 8), (5, 16)])
def test_gs_02_durada_del_fragment_segons_l_intent(numero, durada):
    """GS-02 (RF-07): la durada es duplica a cada intent."""
    assert joc.durada_fragment(numero) == durada


@pytest.mark.parametrize(
    "numero, punts", [(1, 1000), (2, 800), (3, 600), (4, 400), (5, 200)]
)
def test_gs_06_punts_segons_l_intent_de_l_encert(numero, punts):
    """GS-06 (RF-13): cada intent fallit resta 200 punts."""
    assert joc.punts_intent(numero) == punts


@pytest.mark.parametrize("numero", [0, 6, -1])
def test_els_numeros_d_intent_fora_de_rang_es_rebutgen(numero):
    """RF-07, RF-13: només existeixen els intents 1 a 5."""
    with pytest.raises(ValueError):
        joc.durada_fragment(numero)
    with pytest.raises(ValueError):
        joc.punts_intent(numero)


@pytest.mark.parametrize("consumits, punts", [(0, 1000), (1, 800), (2, 600), (3, 400), (4, 200)])
def test_gs_06_encert_guanya_i_puntua_segons_els_intents_consumits(consumits, punts):
    """GS-05, GS-06 (RF-09, RF-13): encertar tanca la partida amb la puntuació."""
    resultat = joc.avaluar_intent(SOLUCIO, SOLUCIO, consumits)

    assert resultat.correcte is True
    assert resultat.estat == joc.ESTAT_GUANYADA
    assert resultat.punts == punts
    assert resultat.intents_restants == 4 - consumits
    assert resultat.durada_actual is None


def test_gs_07_resposta_incorrecta_amplia_el_fragment():
    """GS-07 (RF-10): un error al primer intent deixa 4 intents i 2 s."""
    resultat = joc.avaluar_intent(SOLUCIO, ALTRA, 0)

    assert resultat.correcte is False
    assert resultat.estat == joc.ESTAT_EN_CURS
    assert resultat.punts == 0
    assert resultat.intents_restants == 4
    assert resultat.durada_actual == 2


def test_gs_08_saltar_es_com_una_resposta_incorrecta():
    """GS-08 (RF-11): amb 1 intent consumit, saltar deixa 3 intents i 4 s."""
    resultat = joc.avaluar_intent(SOLUCIO, None, 1)

    assert resultat.correcte is False
    assert resultat.estat == joc.ESTAT_EN_CURS
    assert resultat.intents_restants == 3
    assert resultat.durada_actual == 4


@pytest.mark.parametrize("resposta", [ALTRA, None], ids=["resposta", "salt"])
def test_gs_09_el_cinque_intent_fallit_perd_la_partida(resposta):
    """GS-09 (RF-12): fallar el cinquè intent, responent o saltant, perd."""
    resultat = joc.avaluar_intent(SOLUCIO, resposta, 4)

    assert resultat.correcte is False
    assert resultat.estat == joc.ESTAT_PERDUDA
    assert resultat.punts == 0
    assert resultat.intents_restants == 0
    assert resultat.durada_actual is None


def test_un_salt_mai_es_considera_encert_encara_que_la_solucio_sigui_none():
    """RF-11: `None` vol dir salt i no pot coincidir amb cap solució."""
    resultat = joc.avaluar_intent(None, None, 0)

    assert resultat.correcte is False


def test_no_es_pot_avaluar_un_intent_si_ja_s_han_consumit_cinc():
    """RF-14: amb 5 intents consumits la partida ja no admet més intents."""
    with pytest.raises(ValueError):
        joc.avaluar_intent(SOLUCIO, ALTRA, 5)
