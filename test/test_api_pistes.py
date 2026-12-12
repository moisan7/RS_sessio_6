"""Tests de les pistes: GS-29..GS-33 (RF-13, RF-14, RF-15, RF-16, RF-24..RF-26, RNF-05)."""

import json

import pytest

import db

SOLUCIO = 3  # Stayin' Alive, Bee Gees, Saturday Night Fever, 1977
ALTRA = 1


def _pista(client, partida_id, cos):
    return client.post(f"/api/partides/{partida_id}/pistes", json=cos)


def _partida_amb_filtre_d_artista(client):
    """Crea una partida real amb el filtre d'artista `Bee Gees` (la solució és la 3)."""
    return client.post("/api/partides", json={"artista": "Bee Gees"}).get_json()["id"]


@pytest.mark.parametrize(
    "tipus, valor", [("any", 1977), ("album", "Saturday Night Fever"), ("artista", "Bee Gees")]
)
def test_gs_29_una_pista_revela_el_valor_i_costa_cent_punts(client, nova_partida, tipus, valor):
    """GS-29 (RF-24): retorna el valor de la solució i `punts_possibles` 900."""
    partida_id = nova_partida()

    resposta = _pista(client, partida_id, {"tipus": tipus})

    assert resposta.status_code == 200
    assert resposta.get_json() == {"tipus": tipus, "valor": valor, "punts_possibles": 900}


def test_gs_29_la_consulta_de_la_partida_inclou_la_pista_pero_no_el_titol(client, nova_partida):
    """GS-29 (RF-24, RNF-05): es veu l'any demanat, però no el títol ni el fitxer."""
    partida_id = nova_partida()
    _pista(client, partida_id, {"tipus": "any"})

    resposta = client.get(f"/api/partides/{partida_id}")
    cos = resposta.get_json()
    text = resposta.get_data(as_text=True)

    assert cos["pistes"] == [{"tipus": "any", "valor": 1977}]
    assert cos["punts_possibles"] == 900
    assert "canco" not in cos
    for secret in ("Stayin", "sa.mp3", "Saturday", "Bee Gees"):
        assert secret not in text


def test_gs_29_les_pistes_no_es_cobren_per_intent_ni_per_partida_nova(client, nova_partida):
    """RF-24: el cost depèn de les pistes de cada partida, no d'una altra."""
    una = nova_partida()
    altra = nova_partida()
    _pista(client, una, {"tipus": "any"})

    assert client.get(f"/api/partides/{altra}").get_json()["punts_possibles"] == 1000


def test_gs_29_les_pistes_s_acumulen_de_cent_en_cent(client, nova_partida):
    """RF-24: cada pista nova resta 100 punts possibles."""
    partida_id = nova_partida()

    punts = [
        _pista(client, partida_id, {"tipus": tipus}).get_json()["punts_possibles"]
        for tipus in ("any", "album", "artista")
    ]

    assert punts == [900, 800, 700]


def test_gs_30_una_pista_repetida_no_es_cobra_dues_vegades(client, nova_partida):
    """GS-30 (RF-24): mateix valor i mateixos punts possibles."""
    partida_id = nova_partida()
    primera = _pista(client, partida_id, {"tipus": "any"}).get_json()

    segona = _pista(client, partida_id, {"tipus": "any"})

    assert segona.status_code == 200
    assert segona.get_json() == primera
    assert client.get(f"/api/partides/{partida_id}").get_json()["pistes"] == [
        {"tipus": "any", "valor": 1977}
    ]


def test_gs_31_amb_filtre_d_artista_la_pista_d_artista_es_rebutja(client):
    """GS-31 (RF-25, RNF-03): 409, sense cost i sense oferir-la a `pistes_disponibles`."""
    partida_id = _partida_amb_filtre_d_artista(client)

    resposta = _pista(client, partida_id, {"tipus": "artista"})
    estat = client.get(f"/api/partides/{partida_id}").get_json()

    assert resposta.status_code == 409
    assert resposta.get_json() == {
        "error": "Error: la pista de l'artista no està disponible amb el filtre d'artista."
    }
    assert estat["pistes_disponibles"] == ["any", "album"]
    assert estat["punts_possibles"] == 1000
    assert estat["pistes"] == []


def test_gs_31_amb_filtre_d_artista_les_altres_pistes_funcionen(client):
    """RF-25: només l'artista queda bloquejat."""
    partida_id = _partida_amb_filtre_d_artista(client)

    resposta = _pista(client, partida_id, {"tipus": "album"})

    assert resposta.status_code == 200
    assert resposta.get_json()["valor"] == "Saturday Night Fever"


@pytest.mark.parametrize("cos", [{"tipus": "titol"}, {"tipus": 7}, {"tipus": None}, {}, []])
def test_gs_32_un_tipus_de_pista_invalid_dona_400(client, nova_partida, cos):
    """GS-32 (RF-26, RNF-03): `titol` no és una pista permesa."""
    partida_id = nova_partida()

    resposta = _pista(client, partida_id, cos)

    assert resposta.status_code == 400
    assert resposta.get_json() == {"error": "Error: tipus de pista invàlid."}
    assert client.get(f"/api/partides/{partida_id}").get_json()["pistes"] == []


def test_gs_32_un_cos_que_no_es_json_tambe_es_invalid(client, nova_partida):
    """RF-26: un cos de text pla no és un tipus de pista."""
    partida_id = nova_partida()

    resposta = client.post(f"/api/partides/{partida_id}/pistes", data="any")

    assert resposta.status_code == 400


def test_gs_32_una_partida_acabada_no_admet_pistes(client, nova_partida):
    """GS-32 (RF-14, RNF-03): 409 `la partida ja ha acabat`."""
    partida_id = nova_partida(estat="guanyada", punts=1000)

    resposta = _pista(client, partida_id, {"tipus": "any"})

    assert resposta.status_code == 409
    assert resposta.get_json() == {"error": "Error: la partida ja ha acabat."}


def test_gs_32_una_partida_inexistent_dona_404(client):
    """GS-32 (RF-15, RNF-03): igual que la resta de rutes de partida."""
    resposta = _pista(client, 99, {"tipus": "any"})

    assert resposta.status_code == 404
    assert resposta.get_json() == {"error": "Error: no existeix cap partida amb ID 99."}


@pytest.mark.parametrize(
    "fallits, pistes, punts", [(0, 1, 900), (0, 3, 700), (2, 2, 400), (4, 1, 100), (4, 3, 0)]
)
def test_gs_33_la_puntuacio_final_descompta_les_pistes(client, nova_partida, fallits, pistes, punts):
    """GS-33 (RF-13): encertar amb pistes dona 1000 − 200·fallits − 100·pistes (mínim 0)."""
    partida_id = nova_partida(intents=[("resposta", ALTRA)] * fallits)
    for tipus in ("any", "album", "artista")[:pistes]:
        _pista(client, partida_id, {"tipus": tipus})

    cos = client.post(
        f"/api/partides/{partida_id}/intents", json={"canco_id": SOLUCIO}
    ).get_json()

    assert cos["estat"] == "guanyada"
    assert cos["punts"] == punts
    assert client.get(f"/api/partides/{partida_id}").get_json()["punts"] == punts


def test_gs_33_perdre_continua_donant_zero_punts_amb_pistes(client, nova_partida):
    """RF-12, RF-13: les pistes no donen punts a una partida perduda."""
    partida_id = nova_partida(intents=[("resposta", ALTRA)] * 4)
    _pista(client, partida_id, {"tipus": "any"})

    cos = client.post(f"/api/partides/{partida_id}/salts").get_json()

    assert (cos["estat"], cos["punts"]) == ("perduda", 0)


def test_gs_33_els_punts_possibles_baixen_amb_els_intents_i_les_pistes(client, nova_partida):
    """RF-13, RF-16: 1000 − 200·intents consumits − 100·pistes."""
    partida_id = nova_partida(intents=[("resposta", ALTRA), ("salt", None)])
    _pista(client, partida_id, {"tipus": "album"})

    assert client.get(f"/api/partides/{partida_id}").get_json()["punts_possibles"] == 500


def test_gs_12_les_dades_de_la_partida_inclouen_filtres_i_pistes_disponibles(client):
    """RF-16: una partida nova mostra els filtres aplicats i les tres pistes."""
    partida_id = client.post(
        "/api/partides", json={"genere": "Disco", "decada": 1970}
    ).get_json()["id"]

    cos = client.get(f"/api/partides/{partida_id}").get_json()

    assert cos["filtres"] == {"genere": "Disco", "decada": 1970, "artista": None, "dificultat": None}
    assert cos["pistes"] == []
    assert cos["pistes_disponibles"] == ["any", "album", "artista"]


def test_gs_13_una_partida_acabada_mostra_les_pistes_i_cap_pista_disponible(client, nova_partida):
    """RF-16: en acabar, la solució és pública i ja no es poden demanar pistes."""
    partida_id = nova_partida()
    _pista(client, partida_id, {"tipus": "any"})
    client.post(f"/api/partides/{partida_id}/intents", json={"canco_id": SOLUCIO})

    cos = client.get(f"/api/partides/{partida_id}").get_json()

    assert cos["estat"] == "guanyada"
    assert cos["pistes_disponibles"] == []
    assert cos["pistes"] == [{"tipus": "any", "valor": 1977}]
    assert cos["canco"]["titol"] == "Stayin' Alive"


def test_gs_12_cap_resposta_en_curs_revela_el_titol_encara_que_hi_hagi_pistes(client, nova_partida):
    """RNF-05: ni el títol ni el fitxer surten mai amb una pista."""
    partida_id = nova_partida()
    totes = [_pista(client, partida_id, {"tipus": t}).get_data(as_text=True) for t in ("any", "album", "artista")]
    totes.append(client.get(f"/api/partides/{partida_id}").get_data(as_text=True))
    totes.append(json.dumps(client.get(f"/api/partides/{partida_id}").get_json()))

    for text in totes:
        assert "Stayin" not in text
        assert "sa.mp3" not in text


def test_les_pistes_viatgen_amb_la_partida_en_arrencar_de_nou(app, client, nova_partida):
    """RF-24: les pistes es guarden a la base de dades, no a la memòria."""
    partida_id = nova_partida()
    _pista(client, partida_id, {"tipus": "album"})

    connexio = db.connectar(app.config["BASE_DADES"])
    assert db.pistes_de_partida(connexio, partida_id) == ["album"]
    connexio.close()
