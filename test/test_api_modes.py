"""Tests dels modes de joc: GS-38..GS-42 (RF-13, RF-16, RF-29..RF-32)."""

import pytest

import db

SOLUCIO = 3  # Stayin' Alive (Disco)
ALTRA = 1


def _crear(client, cos=None):
    return client.post("/api/partides", json=cos) if cos is not None else client.post("/api/partides")


def _estat(client, partida_id):
    return client.get(f"/api/partides/{partida_id}").get_json()


@pytest.mark.parametrize(
    "cos, aleatori, rewind",
    [
        (None, False, False),
        ({"fragment_aleatori": True}, True, False),
        ({"rewind": True}, False, True),
        ({"fragment_aleatori": True, "rewind": True}, True, True),
        ({"rewind": None}, False, False),
        ({"rewind": True, "genere": "Disco"}, False, True),
    ],
)
def test_gs_38_la_partida_recorda_els_modes_demanats(client, cos, aleatori, rewind):
    """GS-38 (RF-29, RF-32): 201 i la consulta retorna els dos modes com a booleans."""
    resposta = _crear(client, cos)

    assert resposta.status_code == 201
    estat = _estat(client, resposta.get_json()["id"])
    assert (estat["fragment_aleatori"], estat["rewind"]) == (aleatori, rewind)


def test_gs_38_els_modes_es_combinen_amb_els_filtres(client):
    """GS-38 (RF-29): el filtre continua manant sobre la cançó solució."""
    partida_id = _crear(client, {"rewind": True, "genere": "Disco"}).get_json()["id"]

    estat = _estat(client, partida_id)

    assert estat["filtres"]["genere"] == "Disco"
    assert estat["rewind"] is True


def test_gs_38_la_resposta_de_creacio_no_canvia_de_format(client):
    """RF-05, RF-29: la creació amb modes retorna els mateixos cinc camps."""
    cos = _crear(client, {"rewind": True, "fragment_aleatori": True}).get_json()

    assert sorted(cos) == ["durada_actual", "estat", "id", "intents_restants", "punts_possibles"]


@pytest.mark.parametrize(
    "cos, camp",
    [
        ({"rewind": "si"}, "rewind"),
        ({"rewind": 1}, "rewind"),
        ({"fragment_aleatori": "true"}, "fragment_aleatori"),
        ({"fragment_aleatori": []}, "fragment_aleatori"),
    ],
)
def test_gs_39_mode_invalid(app, client, cos, camp):
    """GS-39 (RF-30, RNF-03): 400 i sense crear la partida."""
    resposta = _crear(client, cos)

    assert resposta.status_code == 400
    assert resposta.get_json() == {"error": f"Error: mode invàlid ({camp})."}
    connexio = db.connectar(app.config["BASE_DADES"])
    assert connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0] == 0
    connexio.close()


def test_gs_39_un_mode_invalid_no_amaga_un_filtre_invalid_anterior(client):
    """RF-22, RF-30: els filtres es validen primer, així que el seu error surt abans."""
    resposta = _crear(client, {"dificultat": 9, "rewind": "si"})

    assert resposta.get_json() == {"error": "Error: filtre invàlid (dificultat)."}


def test_gs_40_sense_fragment_aleatori_el_desplacament_es_zero(client):
    """GS-40 (RF-31): fins i tot amb Rewind el fragment comença al principi."""
    estats = [_estat(client, _crear(client, {"rewind": True}).get_json()["id"]) for _ in range(5)]

    assert [estat["desplacament"] for estat in estats] == [0.0] * 5


def test_gs_40_amb_fragment_aleatori_el_desplacament_es_a_0_1_i_varia(client):
    """GS-40 (RF-31): 0 ≤ desplaçament < 1 i no sempre el mateix."""
    desplacaments = [
        _estat(client, _crear(client, {"fragment_aleatori": True}).get_json()["id"])["desplacament"]
        for _ in range(40)
    ]

    assert all(0 <= valor < 1 for valor in desplacaments)
    assert len(set(desplacaments)) > 20


def test_gs_41_el_desplacament_no_canvia_durant_la_partida(client):
    """GS-41 (RF-31, RF-32): visible en curs i igual abans i després d'un intent."""
    partida_id = _crear(client, {"fragment_aleatori": True}).get_json()["id"]
    abans = _estat(client, partida_id)
    client.post(f"/api/partides/{partida_id}/salts")
    despres = _estat(client, partida_id)

    assert abans["estat"] == despres["estat"] == "en_curs"
    assert despres["intents_restants"] == 4
    assert abans["desplacament"] == despres["desplacament"]
    assert 0 <= despres["desplacament"] < 1


def test_gs_41_el_desplacament_i_els_modes_son_visibles_tambe_en_acabar(client):
    """RF-32: els camps de mode no depenen de l'estat de la partida."""
    partida_id = _crear(client, {"fragment_aleatori": True, "rewind": True}).get_json()["id"]
    for _ in range(5):
        client.post(f"/api/partides/{partida_id}/salts")

    estat = _estat(client, partida_id)

    assert estat["estat"] == "perduda"
    assert (estat["fragment_aleatori"], estat["rewind"]) == (True, True)


def test_gs_42_els_modes_no_canvien_la_durada_ni_els_punts(client, app):
    """GS-42 (RF-29, RF-13): amb els dos modes, l'intent 2 dura 2 s i val 800."""
    partida_id = _crear(client, {"fragment_aleatori": True, "rewind": True, "genere": "Disco"}).get_json()["id"]
    client.post(f"/api/partides/{partida_id}/intents", json={"canco_id": ALTRA})

    estat = _estat(client, partida_id)
    final = client.post(f"/api/partides/{partida_id}/intents", json={"canco_id": SOLUCIO}).get_json()

    assert (estat["durada_actual"], estat["punts_possibles"]) == (2, 800)
    assert final["punts"] == 800


def test_gs_41_els_modes_no_revelen_la_cancon(client):
    """RNF-05: el desplaçament és una fracció i no porta cap dada de la solució."""
    text = client.get(f"/api/partides/{_crear(client, {'fragment_aleatori': True}).get_json()['id']}").get_data(as_text=True)

    for secret in ("Stayin", "Bohemian", "Dancing", ".mp3", ".m4a"):
        assert secret not in text
