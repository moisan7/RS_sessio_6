"""Tests de la cerca amb autocompletat: GS-03 i GS-04 (RF-08)."""

import pytest

import db
import joc


def _afegir_cancons(app, cancons):
    """Afegeix cançons `(titol, artista)` directament a la base de dades."""
    connexio = db.connectar(app.config["BASE_DADES"])
    with connexio:
        for numero, (titol, artista) in enumerate(cancons):
            connexio.execute(
                "INSERT INTO canco (titol, artista, album, any, genere, dificultat, fitxer) "
                "VALUES (?, ?, 'Àlbum', 2000, 'Pop', 1, ?)",
                (titol, artista, f"extra{numero}.mp3"),
            )
    connexio.close()


def test_gs_03_cerca_amb_coincidencies(client):
    """GS-03 (RF-08): 'queen' troba el títol o l'artista, ordenat pel títol."""
    resposta = client.get("/api/cancons?q=queen")

    assert resposta.status_code == 200
    assert resposta.get_json() == [
        {"id": 1, "titol": "Bohemian Rhapsody", "artista": "Queen"},
        {"id": 2, "titol": "Dancing Queen", "artista": "ABBA"},
    ]


@pytest.mark.parametrize("text", ["zzzz", "b", "", " b ", "  "], ids=["cap", "una-lletra", "buit", "espais", "nomes-espais"])
def test_gs_04_cerca_sense_coincidencies_o_massa_curta(client, text):
    """GS-04 (RF-08): llista buida si no hi ha coincidències o el text és curt."""
    resposta = client.get("/api/cancons", query_string={"q": text})

    assert resposta.status_code == 200
    assert resposta.get_json() == []


def test_gs_04_sense_parametre_q_la_llista_es_buida(client):
    """GS-04 (RF-08): la petició sense `q` equival a un text buit."""
    assert client.get("/api/cancons").get_json() == []


@pytest.mark.parametrize("text", ["BOHEMIAN", "bohemian", "RhApSoDy"])
def test_la_cerca_no_distingeix_majuscules(client, text):
    """RF-08: les majúscules i minúscules són indiferents."""
    resultat = client.get("/api/cancons", query_string={"q": text}).get_json()

    assert [canco["id"] for canco in resultat] == [1]


@pytest.mark.parametrize("text", ["beyonce", "BEYONCÉ", "beyoncé"])
def test_la_cerca_no_distingeix_accents(app, client, text):
    """RF-08: 'beyonce' troba 'Beyoncé' i a l'inrevés."""
    _afegir_cancons(app, [("Halo", "Beyoncé")])

    resultat = client.get("/api/cancons", query_string={"q": text}).get_json()

    assert [canco["titol"] for canco in resultat] == ["Halo"]


def test_la_cerca_retorna_com_a_maxim_vuit_cancons(app, client):
    """RF-08, GS-21: amb moltes coincidències només es retornen 8, ordenades."""
    _afegir_cancons(app, [(f"Tema {lletra}", "Grup") for lletra in "HGFEDCBAIJ"])

    resultat = client.get("/api/cancons?q=tema").get_json()

    assert [canco["titol"] for canco in resultat] == [f"Tema {lletra}" for lletra in "ABCDEFGH"]


def test_cada_suggeriment_nomes_exposa_id_titol_i_artista(client):
    """RF-08, RNF-05: ni el fitxer ni l'any ni l'àlbum surten al cercador."""
    resultat = client.get("/api/cancons?q=alive").get_json()

    assert resultat == [{"id": 3, "titol": "Stayin' Alive", "artista": "Bee Gees"}]


def test_normalitzar_text_treu_accents_i_majuscules():
    """RF-08: unitat de la normalització usada per la cerca."""
    assert joc.normalitzar_text("Beyoncé ÀÇÍ") == "beyonce aci"
