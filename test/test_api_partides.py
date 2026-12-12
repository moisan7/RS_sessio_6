"""Tests de l'API de partides: crear i consultar (RF-05, RF-15, RF-16, RNF-03, RNF-05).

La cançó solució per defecte és la 3 (`Stayin' Alive`, de Bee Gees, 1977).
"""

import json

import pytest

import db

# Dades de la cançó 3 que no han d'aparèixer mentre la partida és en curs.
DADES_SOLUCIO = ("Stayin' Alive", "Bee Gees", "Saturday Night Fever", "1977", "sa.mp3")


def _partides_a_la_bd(app):
    connexio = db.connectar(app.config["BASE_DADES"])
    total = connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0]
    connexio.close()
    return total


def test_gs_01_creacio_d_una_partida(client):
    """GS-01 (RF-05): la partida nova té 5 intents, 1 s i 1000 punts possibles."""
    resposta = client.post("/api/partides")

    assert resposta.status_code == 201
    cos = resposta.get_json()
    assert set(cos) == {"id", "estat", "intents_restants", "durada_actual", "punts_possibles"}
    assert cos["estat"] == "en_curs"
    assert cos["intents_restants"] == 5
    assert cos["durada_actual"] == 1
    assert cos["punts_possibles"] == 1000


def test_gs_01_la_creacio_no_revela_la_solucio(app, client):
    """GS-01 (RNF-05): cap camp de la resposta pot delatar la cançó."""
    resposta = client.post("/api/partides")

    text = resposta.get_data(as_text=True)
    for canco in ("Bohemian Rhapsody", "Dancing Queen", "Stayin' Alive", "Queen", "ABBA"):
        assert canco not in text
    assert _partides_a_la_bd(app) == 1


def test_gs_01_la_solucio_s_escull_del_cataleg(app, client):
    """RF-05: la cançó solució és una de les del catàleg."""
    client.post("/api/partides")

    connexio = db.connectar(app.config["BASE_DADES"])
    canco_id = connexio.execute("SELECT canco_id FROM partida").fetchone()[0]
    connexio.close()
    assert canco_id in (1, 2, 3)


def test_gs_23_cataleg_buit(app, client):
    """GS-23 (RF-05, RNF-03): sense cançons no es pot crear cap partida."""
    connexio = db.connectar(app.config["BASE_DADES"])
    with connexio:
        connexio.execute("DELETE FROM canco")
    connexio.close()

    resposta = client.post("/api/partides")

    assert resposta.status_code == 409
    assert resposta.get_json() == {"error": "Error: el catàleg està buit."}
    assert _partides_a_la_bd(app) == 0


@pytest.mark.parametrize(
    "consumits, durada",
    [(0, 1), (1, 2), (2, 4), (3, 8), (4, 16)],
)
def test_gs_02_durada_actual_segons_els_intents_consumits(
    client, nova_partida, consumits, durada
):
    """GS-02 (RF-07, RF-16): la durada es duplica a cada intent consumit."""
    partida_id = nova_partida(intents=[("salt", None)] * consumits)

    cos = client.get(f"/api/partides/{partida_id}").get_json()

    assert cos["durada_actual"] == durada
    assert cos["intents_restants"] == 5 - consumits
    assert cos["punts_possibles"] == 1000 - 200 * consumits


def test_gs_12_una_partida_en_curs_no_revela_la_canco(client, nova_partida):
    """GS-12 (RF-16, RNF-05): cap camp ni text de la resposta delata la solució."""
    partida_id = nova_partida(intents=[("resposta", 1)])

    resposta = client.get(f"/api/partides/{partida_id}")

    cos = resposta.get_json()
    assert cos["estat"] == "en_curs"
    assert "canco" not in cos
    assert len(cos["intents"]) == 1
    text = resposta.get_data(as_text=True)
    for dada in DADES_SOLUCIO:
        assert dada not in text


def test_gs_07_l_historial_mostra_el_titol_i_l_artista_enviats(client, nova_partida):
    """GS-07 (RF-16): una resposta apareix amb la cançó enviada; un salt, sense."""
    partida_id = nova_partida(intents=[("resposta", 1), ("salt", None)])

    intents = client.get(f"/api/partides/{partida_id}").get_json()["intents"]

    assert intents == [
        {"numero": 1, "tipus": "resposta", "correcte": False,
         "titol": "Bohemian Rhapsody", "artista": "Queen"},
        {"numero": 2, "tipus": "salt", "correcte": False,
         "titol": None, "artista": None},
    ]


def test_gs_13_una_partida_acabada_revela_la_canco(client, nova_partida):
    """GS-13 (RF-16): en acabar, la cançó solució es mostra i no queda durada."""
    partida_id = nova_partida(
        intents=[("salt", None)] * 4 + [("resposta", 1)], estat="perduda"
    )

    cos = client.get(f"/api/partides/{partida_id}").get_json()

    assert cos["estat"] == "perduda"
    assert cos["canco"] == {
        "titol": "Stayin' Alive",
        "artista": "Bee Gees",
        "album": "Saturday Night Fever",
        "any": 1977,
    }
    assert cos["punts"] == 0
    assert cos["durada_actual"] is None
    assert cos["punts_possibles"] is None
    assert cos["intents_restants"] == 0


def test_gs_13_la_resposta_final_no_inclou_el_fitxer_d_audio(client, nova_partida):
    """RNF-05: ni tan sols en acabar es revela el nom del fitxer d'àudio."""
    partida_id = nova_partida(estat="guanyada", punts=1000)

    text = client.get(f"/api/partides/{partida_id}").get_data(as_text=True)

    assert "sa.mp3" not in text
    assert json.loads(text)["punts"] == 1000


def test_gs_11_partida_inexistent(client):
    """GS-11 (RF-15, RNF-03): consultar una partida que no existeix."""
    resposta = client.get("/api/partides/99")

    assert resposta.status_code == 404
    assert resposta.get_json() == {"error": "Error: no existeix cap partida amb ID 99."}


def test_gs_22_les_rutes_desconegudes_de_l_api_tambe_responen_json(client):
    """GS-22 (RNF-03): un error HTTP genèric a l'API té cos JSON amb `error`."""
    resposta = client.get("/api/no-existeix")

    assert resposta.status_code == 404
    assert list(resposta.get_json()) == ["error"]
