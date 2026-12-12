"""Tests de l'àudio d'una partida: GS-15 (RF-06, RNF-05).

Cançons de prova: la 2 és `dq.m4a` i la 3 és `sa.mp3`.
"""

import pytest


@pytest.mark.parametrize(
    "canco_id, estat, tipus",
    [
        (3, "en_curs", "audio/mpeg"),
        (2, "en_curs", "audio/mp4"),
        (3, "guanyada", "audio/mpeg"),
        (2, "perduda", "audio/mp4"),
    ],
    ids=["en_curs-mp3", "en_curs-m4a", "guanyada-mp3", "perduda-m4a"],
)
def test_gs_15_audio_de_la_partida(client, nova_partida, canco_id, estat, tipus):
    """GS-15 (RF-06): es serveix el fitxer amb el tipus segons l'extensió."""
    partida_id = nova_partida(canco_id=canco_id, estat=estat)

    resposta = client.get(f"/api/partides/{partida_id}/audio")

    assert resposta.status_code == 200
    assert resposta.mimetype == tipus
    assert resposta.data == b"audio-de-prova"


def test_gs_15_l_audio_no_revela_la_canco(client, nova_partida):
    """GS-15 (RF-06, RNF-05): cap capçalera conté el títol ni el nom del fitxer."""
    partida_id = nova_partida(canco_id=3)
    url = f"/api/partides/{partida_id}/audio"

    resposta = client.get(url)

    capcaleres = " ".join(f"{nom}: {valor}" for nom, valor in resposta.headers)
    for dada in ("sa.mp3", "Stayin", "Bee Gees", "Content-Disposition"):
        assert dada not in capcaleres
        assert dada not in url


def test_gs_15_l_audio_admet_peticions_de_rang(client, nova_partida):
    """RF-06: el navegador pot demanar només una part del fitxer."""
    partida_id = nova_partida(canco_id=3)

    resposta = client.get(
        f"/api/partides/{partida_id}/audio", headers={"Range": "bytes=0-4"}
    )

    assert resposta.status_code == 206
    assert resposta.data == b"audio"


def test_gs_11_audio_d_una_partida_inexistent(client):
    """GS-11 (RF-15, RNF-03): sense partida no hi ha àudio."""
    resposta = client.get("/api/partides/99/audio")

    assert resposta.status_code == 404
    assert resposta.get_json() == {"error": "Error: no existeix cap partida amb ID 99."}
