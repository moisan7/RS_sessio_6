"""Tests unitaris de les regles de les v2.0 i v3.0: filtres, pistes i modes (RF-13, RF-20..RF-31)."""

import random

import pytest

import joc
from models import ErrorJoc

CANCONS = [
    {"id": 1, "titol": "Bohemian Rhapsody", "artista": "Queen", "genere": "Rock", "any": 1975, "dificultat": 1},
    {"id": 2, "titol": "Dancing Queen", "artista": "ABBA", "genere": "Pop", "any": 1976, "dificultat": 2},
    {"id": 3, "titol": "Stayin' Alive", "artista": "Bee Gees", "genere": "Disco", "any": 1977, "dificultat": 3},
    {"id": 4, "titol": "Dos Años", "artista": "Sílvia", "genere": "Pop", "any": 1989, "dificultat": 3},
]


def _ids(filtres):
    return [c["id"] for c in joc.filtrar_cancons(CANCONS, {**dict.fromkeys(joc.CAMPS_FILTRE), **filtres})]


@pytest.mark.parametrize(
    "filtres, ids",
    [
        ({"genere": "disco"}, [3]),
        ({"genere": "POP"}, [2, 4]),
        ({"artista": "queen"}, [1]),
        ({"artista": "silvia"}, [4]),
        ({"decada": 1970}, [1, 2, 3]),
        ({"decada": 1980}, [4]),
        ({"decada": 1970, "genere": "Pop"}, [2]),
        ({"decada": 1970, "artista": "Queen"}, [1]),
        ({"genere": "Pop", "artista": "Queen"}, []),
        ({"decada": 1990}, []),
        ({}, [1, 2, 3, 4]),
    ],
)
def test_gs_24_filtrar_per_genere_decada_i_artista(filtres, ids):
    """GS-24 (RF-20): els filtres es combinen amb «i» i no distingeixen majúscules ni accents."""
    assert _ids(filtres) == ids


def test_gs_24_l_artista_es_compara_sencer_no_per_fragment():
    """RF-20: l'artista `Queen` no inclou 'Dancing Queen' (que és d'ABBA)."""
    assert 2 not in _ids({"artista": "queen"})


@pytest.mark.parametrize("nivell, ids", [(1, [1]), (2, [1, 2]), (3, [1, 2, 3, 4])])
def test_gs_25_un_nivell_inclou_els_nivells_inferiors(nivell, ids):
    """GS-25 (RF-20): Recopilatori, Oient fidel i B-Sides són acumulatius."""
    assert _ids({"dificultat": nivell}) == ids


def test_gs_25_els_noms_dels_nivells():
    """GS-25 (RF-20, RF-23): els nivells 1, 2 i 3 tenen els noms de l'especificació."""
    assert joc.NIVELLS == {1: "Recopilatori", 2: "Oient fidel", 3: "B-Sides"}


@pytest.mark.parametrize(
    "cos, camp",
    [
        ({"decada": 1975}, "decada"),
        ({"decada": "setanta"}, "decada"),
        ({"decada": True}, "decada"),
        ({"decada": 1970.0}, "decada"),
        ({"dificultat": 4}, "dificultat"),
        ({"dificultat": 0}, "dificultat"),
        ({"dificultat": "1"}, "dificultat"),
        ({"genere": 7}, "genere"),
        ({"artista": ["Queen"]}, "artista"),
    ],
)
def test_gs_27_els_filtres_invalids_es_rebutgen(cos, camp):
    """GS-27 (RF-22): 400 amb el nom del camp invàlid."""
    with pytest.raises(ErrorJoc) as error:
        joc.validar_filtres(cos)
    assert error.value.codi == 400
    assert error.value.missatge == f"Error: filtre invàlid ({camp})."


@pytest.mark.parametrize("cos", [None, {}, [], "x", {"genere": None, "artista": ""}, {"altre": 1}])
def test_sense_filtres_utils_tots_els_camps_son_nuls(cos):
    """RF-20: un cos absent, buit o amb valors nuls o buits no restringeix res."""
    assert joc.validar_filtres(cos) == dict.fromkeys(joc.CAMPS_FILTRE)


def test_els_filtres_valids_es_conserven():
    """RF-20: el cos vàlid es retorna amb els quatre camps."""
    cos = {"genere": "Pop", "decada": 1970, "artista": "ABBA", "dificultat": 2}
    assert joc.validar_filtres(cos) == cos


@pytest.mark.parametrize(
    "numero, pistes, punts",
    [(1, 0, 1000), (1, 1, 900), (1, 3, 700), (3, 2, 400), (5, 1, 100), (5, 2, 0), (5, 3, 0), (4, 3, 100)],
)
def test_gs_33_les_pistes_resten_cent_punts_amb_un_minim_de_zero(numero, pistes, punts):
    """GS-33 (RF-13): 1000 − 200·(N−1) − 100·P, mai per sota de 0."""
    assert joc.punts_intent(numero, pistes) == punts


@pytest.mark.parametrize("fallits, pistes, punts", [(0, 1, 900), (0, 3, 700), (2, 2, 400), (4, 1, 100), (4, 3, 0)])
def test_gs_33_avaluar_un_encert_aplica_les_pistes(fallits, pistes, punts):
    """GS-33 (RF-13): l'encert dona els punts de l'intent menys les pistes."""
    resultat = joc.avaluar_intent(7, 7, fallits, pistes)
    assert resultat.estat == joc.ESTAT_GUANYADA
    assert resultat.punts == punts


def test_avaluar_sense_pistes_es_comporta_com_a_la_v1():
    """RF-13: el quart paràmetre és opcional i val 0 per defecte."""
    assert joc.avaluar_intent(7, 7, 1).punts == 800


def test_les_pistes_no_canvien_el_resultat_d_un_error():
    """RF-10, RF-12: una resposta incorrecta continua donant 0 punts."""
    assert joc.avaluar_intent(7, 8, 4, 2).punts == 0
    assert joc.avaluar_intent(7, 8, 0, 2).durada_actual == 2


def test_gs_29_totes_les_pistes_estan_disponibles_al_principi():
    """RF-24: sense pistes usades ni filtre d'artista es poden demanar les tres."""
    sense_filtres = dict.fromkeys(joc.CAMPS_FILTRE)
    assert joc.pistes_disponibles([], sense_filtres) == ["any", "album", "artista"]


def test_gs_30_una_pista_usada_ja_no_esta_disponible():
    """RF-24: el botó d'una pista ja demanada es deshabilita."""
    sense_filtres = dict.fromkeys(joc.CAMPS_FILTRE)
    assert joc.pistes_disponibles(["any", "artista"], sense_filtres) == ["album"]


def test_gs_31_amb_filtre_d_artista_no_hi_ha_pista_d_artista():
    """RF-25: l'artista ja es coneix, així que la pista no s'ofereix."""
    filtres = {**dict.fromkeys(joc.CAMPS_FILTRE), "artista": "Queen"}
    assert joc.pistes_disponibles([], filtres) == ["any", "album"]


@pytest.mark.parametrize(
    "cos, aleatori, rewind",
    [
        (None, False, False),
        ({}, False, False),
        ([], False, False),
        ({"fragment_aleatori": True}, True, False),
        ({"rewind": True}, False, True),
        ({"fragment_aleatori": True, "rewind": True}, True, True),
        ({"rewind": None, "fragment_aleatori": False}, False, False),
        ({"rewind": True, "genere": "Disco"}, False, True),
    ],
)
def test_gs_38_els_modes_es_normalitzen_a_booleans(cos, aleatori, rewind):
    """GS-38 (RF-29): un mode absent o nul és desactivat; els altres camps s'ignoren."""
    assert joc.validar_modes(cos) == {"fragment_aleatori": aleatori, "rewind": rewind}


@pytest.mark.parametrize(
    "cos, camp",
    [
        ({"rewind": "si"}, "rewind"),
        ({"rewind": 1}, "rewind"),
        ({"rewind": 0}, "rewind"),
        ({"fragment_aleatori": "true"}, "fragment_aleatori"),
        ({"fragment_aleatori": []}, "fragment_aleatori"),
    ],
)
def test_gs_39_un_mode_que_no_es_boolea_es_rebutja(cos, camp):
    """GS-39 (RF-30): 400 amb el nom del camp invàlid (1 i 0 no són booleans)."""
    with pytest.raises(ErrorJoc) as error:
        joc.validar_modes(cos)
    assert (error.value.codi, error.value.missatge) == (400, f"Error: mode invàlid ({camp}).")


def test_gs_40_sense_el_mode_aleatori_el_desplacament_es_zero():
    """GS-40 (RF-31): el fragment comença al principi."""
    rng = random.Random(1)
    modes = {"fragment_aleatori": False, "rewind": True}

    assert joc.desplacament_fragment(modes, rng) == 0.0


def test_gs_40_amb_el_mode_aleatori_el_desplacament_es_a_l_interval_mig_obert():
    """GS-40 (RF-31): 0 ≤ desplaçament < 1 i no sempre el mateix."""
    rng = random.Random(3)
    modes = {"fragment_aleatori": True, "rewind": False}

    valors = [joc.desplacament_fragment(modes, rng) for _ in range(200)]

    assert all(0 <= valor < 1 for valor in valors)
    assert len(set(valors)) > 100


def test_gs_40_el_desplacament_depen_nomes_del_generador_injectat():
    """GS-40 (RF-31): amb la mateixa llavor, el mateix desplaçament."""
    modes = {"fragment_aleatori": True, "rewind": False}

    assert joc.desplacament_fragment(modes, random.Random(5)) == joc.desplacament_fragment(modes, random.Random(5))
