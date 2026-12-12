"""Tests de les respostes i els salts: GS-05..GS-11 i GS-14 (RF-09..RF-17).

Cançons de prova: la 1 és `Bohemian Rhapsody`, la 2 `Dancing Queen` i la 3
`Stayin' Alive`. Per defecte la solució de `nova_partida` és la 3.
"""

import pytest

import db

SOLUCIO = 3


def _enviar(client, partida_id, canco_id):
    return client.post(f"/api/partides/{partida_id}/intents", json={"canco_id": canco_id})


def _saltar(client, partida_id):
    return client.post(f"/api/partides/{partida_id}/salts")


def test_gs_05_encert_al_primer_intent(client, nova_partida):
    """GS-05 (RF-09, RF-13): encertar sense errors dona 1000 punts i revela la cançó."""
    partida_id = nova_partida()

    cos = _enviar(client, partida_id, SOLUCIO).get_json()

    assert cos["correcte"] is True
    assert cos["estat"] == "guanyada"
    assert cos["punts"] == 1000
    assert cos["canco"] == {
        "titol": "Stayin' Alive", "artista": "Bee Gees",
        "album": "Saturday Night Fever", "any": 1977,
    }


@pytest.mark.parametrize("fallits, punts", [(0, 1000), (1, 800), (2, 600), (3, 400), (4, 200)])
def test_gs_06_puntuacio_segons_l_intent_de_l_encert(client, nova_partida, fallits, punts):
    """GS-05, GS-06 (RF-09, RF-13): l'encert guanya amb 1000 - 200 per error."""
    partida_id = nova_partida(intents=[("resposta", 1)] * fallits)

    resposta = _enviar(client, partida_id, SOLUCIO)

    assert resposta.status_code == 200
    cos = resposta.get_json()
    assert cos["correcte"] is True
    assert cos["estat"] == "guanyada"
    assert cos["punts"] == punts
    assert cos["canco"]["titol"] == "Stayin' Alive"
    assert cos["durada_actual"] is None


def test_gs_07_resposta_incorrecta_amb_intents_restants(client, nova_partida):
    """GS-07 (RF-10): un error al primer intent deixa 4 intents i 2 s."""
    partida_id = nova_partida()

    resposta = _enviar(client, partida_id, 1)

    cos = resposta.get_json()
    assert resposta.status_code == 200
    assert cos["correcte"] is False
    assert cos["estat"] == "en_curs"
    assert cos["intents_restants"] == 4
    assert cos["durada_actual"] == 2
    assert "canco" not in cos
    historial = client.get(f"/api/partides/{partida_id}").get_json()["intents"]
    assert historial == [
        {"numero": 1, "tipus": "resposta", "correcte": False,
         "titol": "Bohemian Rhapsody", "artista": "Queen"}
    ]


def test_gs_08_saltar_un_torn(client, nova_partida):
    """GS-08 (RF-11): amb 1 intent consumit, saltar deixa 3 intents i 4 s."""
    partida_id = nova_partida(intents=[("resposta", 1)])

    resposta = _saltar(client, partida_id)

    cos = resposta.get_json()
    assert resposta.status_code == 200
    assert cos["estat"] == "en_curs"
    assert cos["intents_restants"] == 3
    assert cos["durada_actual"] == 4
    assert "canco" not in cos
    historial = client.get(f"/api/partides/{partida_id}").get_json()["intents"]
    assert historial[1] == {"numero": 2, "tipus": "salt", "correcte": False,
                            "titol": None, "artista": None}


@pytest.mark.parametrize("accio", ["resposta", "salt"])
def test_gs_09_el_cinque_intent_fallit_perd_la_partida(client, nova_partida, accio):
    """GS-09 (RF-12): fallar el cinquè intent, responent o saltant, perd."""
    partida_id = nova_partida(intents=[("resposta", 1)] * 4)

    resposta = _enviar(client, partida_id, 2) if accio == "resposta" else _saltar(client, partida_id)

    cos = resposta.get_json()
    assert cos["estat"] == "perduda"
    assert cos["punts"] == 0
    assert cos["intents_restants"] == 0
    assert cos["canco"]["titol"] == "Stayin' Alive"
    guardada = client.get(f"/api/partides/{partida_id}").get_json()
    assert guardada["estat"] == "perduda"


@pytest.mark.parametrize("estat", ["guanyada", "perduda"])
@pytest.mark.parametrize("accio", ["resposta", "salt"])
def test_gs_10_una_partida_acabada_no_admet_intents(client, nova_partida, estat, accio):
    """GS-10 (RF-14, RNF-03): resposta o salt a una partida acabada donen 409."""
    partida_id = nova_partida(estat=estat, punts=1000 if estat == "guanyada" else 0)
    abans = client.get(f"/api/partides/{partida_id}").get_json()

    resposta = _enviar(client, partida_id, 1) if accio == "resposta" else _saltar(client, partida_id)

    assert resposta.status_code == 409
    assert resposta.get_json() == {"error": "Error: la partida ja ha acabat."}
    assert client.get(f"/api/partides/{partida_id}").get_json() == abans


def test_gs_11_partida_inexistent_en_respostes_i_salts(client):
    """GS-11 (RF-15, RNF-03): resposta i salt a una partida que no existeix."""
    for resposta in (_enviar(client, 99, 1), _saltar(client, 99)):
        assert resposta.status_code == 404
        assert resposta.get_json() == {"error": "Error: no existeix cap partida amb ID 99."}


@pytest.mark.parametrize(
    "cos, missatge",
    [
        ({"canco_id": 9999}, "Error: no existeix cap cançó amb ID 9999."),
        ({}, "Error: cal indicar el canco_id (enter)."),
        ({"canco_id": "abc"}, "Error: cal indicar el canco_id (enter)."),
        ({"canco_id": True}, "Error: cal indicar el canco_id (enter)."),
    ],
    ids=["inexistent", "buit", "text", "booleà"],
)
def test_gs_14_resposta_amb_canco_inexistent_o_sense_identificador(
    client, nova_partida, cos, missatge
):
    """GS-14 (RF-17, RNF-03): la resposta es rebutja sense consumir cap intent."""
    partida_id = nova_partida()

    resposta = client.post(f"/api/partides/{partida_id}/intents", json=cos)

    assert resposta.status_code == 400
    assert resposta.get_json() == {"error": missatge}
    consulta = client.get(f"/api/partides/{partida_id}").get_json()
    assert consulta["intents"] == []
    assert consulta["intents_restants"] == 5


def test_gs_14_un_cos_que_no_es_json_tambe_es_rebutja(client, nova_partida):
    """RF-17: un cos que no és JSON és com un cos sense `canco_id`."""
    partida_id = nova_partida()

    resposta = client.post(f"/api/partides/{partida_id}/intents", data="no és json")

    assert resposta.status_code == 400
    assert resposta.get_json() == {"error": "Error: cal indicar el canco_id (enter)."}


def test_una_partida_completa_acaba_amb_la_puntuacio_guardada(app, client):
    """GS-05, GS-07, GS-08 (RF-09..RF-13): partida de punta a punta per l'API."""
    partida_id = client.post("/api/partides").get_json()["id"]
    connexio = db.connectar(app.config["BASE_DADES"])
    solucio = connexio.execute(
        "SELECT canco_id FROM partida WHERE id = ?", (partida_id,)
    ).fetchone()[0]
    connexio.close()
    altra = 1 if solucio != 1 else 2

    assert _enviar(client, partida_id, altra).get_json()["durada_actual"] == 2
    assert _saltar(client, partida_id).get_json()["durada_actual"] == 4
    final = _enviar(client, partida_id, solucio).get_json()

    assert final["correcte"] is True
    assert final["punts"] == 600
    consulta = client.get(f"/api/partides/{partida_id}").get_json()
    assert consulta["estat"] == "guanyada"
    assert consulta["punts"] == 600
    assert [intent["tipus"] for intent in consulta["intents"]] == ["resposta", "salt", "resposta"]
