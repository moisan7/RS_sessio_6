"""Tests de la creació de partides amb filtres: GS-24..GS-27 (RF-20..RF-22)."""

import random

import pytest

import db
from conftest import CANCONS_PROVA

ID_BR, ID_DQ, ID_SA = 1, 2, 3


def _crear(client, cos=None):
    return client.post("/api/partides", json=cos) if cos is not None else client.post("/api/partides")


def _solucio(app, partida_id):
    connexio = db.connectar(app.config["BASE_DADES"])
    fila = connexio.execute("SELECT canco_id FROM partida WHERE id = ?", (partida_id,)).fetchone()
    connexio.close()
    return fila["canco_id"]


@pytest.mark.parametrize(
    "filtres, solucio",
    [
        ({"genere": "disco"}, ID_SA),
        ({"genere": "POP"}, ID_DQ),
        ({"artista": "queen"}, ID_BR),
        ({"decada": 1970, "genere": "Pop"}, ID_DQ),
        ({"decada": 1970, "artista": "Queen"}, ID_BR),
    ],
)
def test_gs_24_la_solucio_compleix_els_filtres(app, client, filtres, solucio):
    """GS-24 (RF-20): amb un únic candidat, la solució és sempre aquesta cançó."""
    resposta = _crear(client, filtres)

    assert resposta.status_code == 201
    assert _solucio(app, resposta.get_json()["id"]) == solucio


def test_gs_24_amb_filtres_la_resposta_te_el_mateix_format(client):
    """RF-05, RF-20: la creació amb filtres retorna els mateixos camps que sense."""
    cos = _crear(client, {"genere": "Disco"}).get_json()

    assert cos == {
        "id": 1, "estat": "en_curs", "intents_restants": 5,
        "durada_actual": 1, "punts_possibles": 1000,
    }


@pytest.mark.parametrize("cos", [None, {}, {"genere": ""}, {"genere": None, "decada": None}])
def test_gs_24_sense_filtres_es_pot_escollir_qualsevol_canco(app, client, cos):
    """GS-24 (RF-20): sense filtres reals la partida es crea amb tot el catàleg."""
    resposta = _crear(client, cos)

    assert resposta.status_code == 201
    assert _solucio(app, resposta.get_json()["id"]) in (ID_BR, ID_DQ, ID_SA)


def test_gs_24_amb_diversos_candidats_s_escull_entre_ells(app, client):
    """RF-20: amb la dècada 1970 totes tres cançons són possibles, i només aquestes."""
    solucions = {_solucio(app, _crear(client, {"decada": 1970}).get_json()["id"]) for _ in range(30)}

    assert solucions == {ID_BR, ID_DQ, ID_SA}


@pytest.mark.parametrize(
    "nivell, permesos", [(1, {ID_BR}), (2, {ID_BR, ID_DQ}), (3, {ID_BR, ID_DQ, ID_SA})]
)
def test_gs_25_el_nivell_limita_la_dificultat_de_la_solucio(app, client, nivell, permesos):
    """GS-25 (RF-20): Recopilatori, Oient fidel i B-Sides són acumulatius."""
    solucions = {
        _solucio(app, _crear(client, {"dificultat": nivell}).get_json()["id"]) for _ in range(30)
    }

    assert solucions <= permesos
    assert solucions == permesos  # amb 30 partides surten totes les possibles


def test_gs_24_els_filtres_es_guarden_a_la_partida(app, client):
    """RF-20: la partida recorda els filtres per poder-los aplicar a les pistes."""
    partida_id = _crear(
        client, {"genere": "Disco", "decada": 1970, "artista": "Bee Gees", "dificultat": 3}
    ).get_json()["id"]

    connexio = db.connectar(app.config["BASE_DADES"])
    fila = connexio.execute("SELECT * FROM partida WHERE id = ?", (partida_id,)).fetchone()
    connexio.close()
    assert (fila["filtre_genere"], fila["filtre_decada"], fila["filtre_artista"], fila["filtre_dificultat"]) == (
        "Disco", 1970, "Bee Gees", 3,
    )


@pytest.mark.parametrize(
    "cos",
    [{"decada": 1990}, {"genere": "Jazz"}, {"genere": "Pop", "artista": "Queen"}, {"artista": "Prince"}],
)
def test_gs_26_cap_canco_coincideix_amb_els_filtres(app, client, cos):
    """GS-26 (RF-21, RNF-03): 409 amb missatge i sense crear la partida."""
    resposta = _crear(client, cos)

    assert resposta.status_code == 409
    assert resposta.get_json() == {"error": "Error: cap cançó coincideix amb els filtres."}
    connexio = db.connectar(app.config["BASE_DADES"])
    assert connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0] == 0
    connexio.close()


def test_gs_26_el_cataleg_buit_te_prioritat_sobre_els_filtres(ruta_bd, carpeta_audio):
    """GS-23, RF-05: sense cançons el missatge continua sent el del catàleg buit."""
    from app import create_app

    client = create_app(
        {"TESTING": True, "BASE_DADES": ruta_bd, "CARPETA_AUDIO": carpeta_audio, "RNG": random.Random(1)}
    ).test_client()

    resposta = _crear(client, {"genere": "Pop"})

    assert resposta.status_code == 409
    assert resposta.get_json() == {"error": "Error: el catàleg està buit."}


@pytest.mark.parametrize(
    "cos, camp",
    [
        ({"decada": 1975}, "decada"),
        ({"decada": "setanta"}, "decada"),
        ({"dificultat": 4}, "dificultat"),
        ({"dificultat": 0}, "dificultat"),
        ({"genere": 7}, "genere"),
        ({"artista": ["Queen"]}, "artista"),
    ],
)
def test_gs_27_filtre_invalid(app, client, cos, camp):
    """GS-27 (RF-22, RNF-03): 400 amb el camp invàlid i sense crear la partida."""
    resposta = _crear(client, cos)

    assert resposta.status_code == 400
    assert resposta.get_json() == {"error": f"Error: filtre invàlid ({camp})."}
    connexio = db.connectar(app.config["BASE_DADES"])
    assert connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0] == 0
    connexio.close()


def test_la_conftest_te_les_dades_de_l_especificacio():
    """GS-24: les cançons de prova són les de l'especificació."""
    assert [(c[0], c[1], c[4], c[3]) for c in CANCONS_PROVA] == [
        ("Bohemian Rhapsody", "Queen", "Rock", 1975),
        ("Dancing Queen", "ABBA", "Pop", 1976),
        ("Stayin' Alive", "Bee Gees", "Disco", 1977),
    ]
