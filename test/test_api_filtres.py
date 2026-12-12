"""Tests de `GET /api/filtres`: GS-28 (RF-23)."""

import random

import joc


def test_gs_28_llista_els_filtres_del_cataleg(client):
    """GS-28 (RF-23): gèneres, dècades i artistes ordenats i els tres nivells."""
    resposta = client.get("/api/filtres")

    assert resposta.status_code == 200
    assert resposta.get_json() == {
        "generes": ["Disco", "Pop", "Rock"],
        "decades": [1970],
        "artistes": ["ABBA", "Bee Gees", "Queen"],
        "nivells": [
            {"nivell": 1, "nom": "Recopilatori"},
            {"nivell": 2, "nom": "Oient fidel"},
            {"nivell": 3, "nom": "B-Sides"},
        ],
    }


def test_gs_28_les_llistes_no_tenen_repeticions_i_s_ordenen_sense_accents():
    """RF-23: ordre alfabètic i repeticions insensibles a majúscules i accents."""
    cancons = [
        {"genere": "pop", "artista": "Émile", "any": 1989},
        {"genere": "Pop", "artista": "Zaz", "any": 1981},
        {"genere": "Funk", "artista": "Ana", "any": 1999},
        {"genere": "Funk", "artista": "Ana", "any": 1999},
    ]

    opcions = joc.opcions_de_filtres(cancons)

    assert opcions["generes"] == ["Funk", "pop"]
    assert opcions["artistes"] == ["Ana", "Émile", "Zaz"]
    assert opcions["decades"] == [1980, 1990]


def test_gs_28_amb_el_cataleg_buit_nomes_hi_ha_nivells(ruta_bd, carpeta_audio):
    """RF-23: un catàleg buit retorna llistes buides i els tres nivells fixos."""
    from app import create_app

    client = create_app(
        {"TESTING": True, "BASE_DADES": ruta_bd, "CARPETA_AUDIO": carpeta_audio, "RNG": random.Random(1)}
    ).test_client()

    cos = client.get("/api/filtres").get_json()

    assert (cos["generes"], cos["decades"], cos["artistes"]) == ([], [], [])
    assert len(cos["nivells"]) == 3


def test_gs_28_la_llista_de_filtres_no_revela_cap_titol(client):
    """RNF-05: els filtres només exposen valors agregats, mai cançons."""
    text = client.get("/api/filtres").get_data(as_text=True)

    assert "Bohemian" not in text and "Stayin" not in text
