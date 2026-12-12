"""Tests de les cançons amb diversos gèneres: GS-46 i GS-47 (RF-35, RF-20, RF-23)."""

import random

import pytest

import cataleg
import db
import joc
from app import create_app

# (titol, artista, album, any, genere, dificultat, fitxer)
SUPERSTITION = ("Superstition", "Stevie Wonder", "Talking Book", 1972, "Soul / Funk", 1, "su.m4a")
HEY_JUDE = ("Hey Jude", "The Beatles", "Singles", 1968, "Rock", 1, "hj.m4a")
CANNED_HEAT = ("Canned Heat", "Jamiroquai", "Synkronized", 1999, "Funk / Acid Jazz", 1, "ch.m4a")


@pytest.fixture
def app_amb(tmp_path, ruta_bd, escriure_csv):
    """Fàbrica d'aplicacions amb el catàleg indicat (tuples com `CANCONS_PROVA`)."""

    def _crear(cancons):
        carpeta = tmp_path / "media_generes"
        carpeta.mkdir(exist_ok=True)
        for canco in cancons:
            (carpeta / canco[6]).write_bytes(b"audio-de-prova")
        cataleg.carregar_cataleg(ruta_bd, escriure_csv(cancons), carpeta)
        return create_app(
            {"TESTING": True, "BASE_DADES": ruta_bd, "CARPETA_AUDIO": carpeta, "RNG": random.Random(1)}
        )

    return _crear


def _titol_solucio(app, partida_id):
    connexio = db.connectar(app.config["BASE_DADES"])
    fila = connexio.execute(
        "SELECT c.titol FROM partida p JOIN canco c ON c.id = p.canco_id WHERE p.id = ?",
        (partida_id,),
    ).fetchone()
    connexio.close()
    return fila["titol"]


@pytest.mark.parametrize(
    "genere, titol",
    [("Soul", "Superstition"), ("funk", "Superstition"), ("Rock", "Hey Jude")],
)
def test_gs_46_un_genere_coincideix_amb_qualsevol_dels_de_la_canco(app_amb, genere, titol):
    """GS-46 (RF-35, RF-20): la solució és l'única cançó que té aquest gènere."""
    app = app_amb([SUPERSTITION, HEY_JUDE])

    resposta = app.test_client().post("/api/partides", json={"genere": genere})

    assert resposta.status_code == 201
    assert _titol_solucio(app, resposta.get_json()["id"]) == titol


def test_gs_46_el_nom_compost_complet_no_es_un_genere_valid(app_amb):
    """RF-35: «Soul / Funk» no és cap gènere individual, per tant no coincideix amb res."""
    app = app_amb([SUPERSTITION, HEY_JUDE])

    resposta = app.test_client().post("/api/partides", json={"genere": "Soul / Funk"})

    assert resposta.status_code == 409


def test_gs_47_llista_nomes_generes_individuals(app_amb):
    """GS-47 (RF-35, RF-23): cada gènere surt una sola vegada i cap és compost."""
    app = app_amb([SUPERSTITION, HEY_JUDE, CANNED_HEAT])

    generes = app.test_client().get("/api/filtres").get_json()["generes"]

    assert generes == ["Acid Jazz", "Funk", "Rock", "Soul"]


def test_gs_47_una_canco_sense_separador_es_comporta_com_abans():
    """RF-35: un gènere simple és la seva única opció."""
    cancons = [{"genere": "Pop", "artista": "ABBA", "any": 1976}]
    assert joc.opcions_de_filtres(cancons)["generes"] == ["Pop"]


def test_gs_46_els_espais_al_voltant_dels_separadors_s_ignoren():
    """RF-35: «Funk /  Soul/Disco» es llegeix com a tres gèneres."""
    assert joc.generes_de("Funk /  Soul/Disco") == ["Funk", "Soul", "Disco"]
