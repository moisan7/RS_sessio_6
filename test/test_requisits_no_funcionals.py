"""Tests dels requisits no funcionals: GS-21 i GS-22 (RNF-01, RNF-02, RNF-03, RNF-06)."""

import ast
import random
import sys
import time

import pytest

import cataleg
import db
from app import create_app
from conftest import ARREL, CAPCALERA_CSV

CANCONS_100 = 100
LIMIT_RESPOSTA_S = 0.5


def test_rnf_01_nomes_s_usen_l_estandard_i_flask():
    """RNF-01: cap mòdul de `src/` importa res fora de l'estàndard, Flask i el propi codi."""
    propis = {fitxer.stem for fitxer in (ARREL / "src").glob("*.py")}
    permesos = set(sys.stdlib_module_names) | propis | {"flask", "werkzeug"}
    for fitxer in (ARREL / "src").glob("*.py"):
        arbre = ast.parse(fitxer.read_text(encoding="utf-8"))
        for node in ast.walk(arbre):
            if isinstance(node, ast.Import):
                moduls = [alies.name for alies in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                moduls = [node.module]
            else:
                continue
            for modul in moduls:
                assert modul.split(".")[0] in permesos, f"{fitxer.name} importa {modul}"


def test_rnf_01_requirements_nomes_declara_flask_i_pytest():
    """RNF-01: les dependències autoritzades són només `flask` i `pytest`."""
    linies = (ARREL / "requirements.txt").read_text(encoding="utf-8").split()
    assert sorted(linies) == ["flask", "pytest"]


def test_rnf_02_les_dades_es_guarden_en_un_unic_fitxer_sqlite(ruta_bd, app, client):
    """RNF-02: jugar només crea `song.db`, sense cap altre fitxer de dades."""
    client.post("/api/partides")

    assert sorted(fitxer.name for fitxer in ruta_bd.parent.iterdir()) == ["song.db"]


@pytest.fixture
def app_amb_100_cancons(tmp_path):
    """Aplicació amb un catàleg de 100 cançons i els seus fitxers d'àudio."""
    carpeta = tmp_path / "audio100"
    carpeta.mkdir()
    linies = [CAPCALERA_CSV]
    for numero in range(CANCONS_100):
        fitxer = f"canco{numero:03d}.mp3"
        (carpeta / fitxer).write_bytes(b"audio")
        linies.append(f"Cançó {numero:03d},Artista {numero % 7},Àlbum,{1970 + numero % 50},Rock,{1 + numero % 3},{fitxer}")
    ruta_csv = tmp_path / "cataleg100.csv"
    ruta_csv.write_text("\n".join(linies) + "\n", encoding="utf-8")
    ruta_bd = tmp_path / "data100" / "song.db"
    assert cataleg.carregar_cataleg(ruta_bd, ruta_csv, carpeta) == CANCONS_100
    return create_app({"TESTING": True, "BASE_DADES": ruta_bd, "CARPETA_AUDIO": carpeta, "RNG": random.Random(7)})


def test_gs_21_un_cataleg_de_100_cancons_es_cerca_i_juga_amb_rapidesa(app_amb_100_cancons):
    """GS-21 (RNF-06): cada petició triga menys de 500 ms i la cerca retorna com a molt 8."""
    client = app_amb_100_cancons.test_client()
    temps = []

    def cronometrar(metode, url, **opcions):
        inici = time.perf_counter()
        resposta = metode(url, **opcions)
        temps.append(time.perf_counter() - inici)
        return resposta

    partida_id = cronometrar(client.post, "/api/partides").get_json()["id"]
    suggeriments = cronometrar(client.get, "/api/cancons?q=can").get_json()
    cronometrar(client.get, f"/api/partides/{partida_id}")
    cronometrar(client.post, f"/api/partides/{partida_id}/intents", json={"canco_id": 1})
    cronometrar(client.get, f"/api/partides/{partida_id}/audio")

    assert len(suggeriments) == 8
    assert max(temps) < LIMIT_RESPOSTA_S


def test_gs_21_el_cataleg_de_100_cancons_es_carrega_sencer(app_amb_100_cancons):
    """GS-21 (RNF-06): totes les cançons són a la base de dades."""
    connexio = db.connectar(app_amb_100_cancons.config["BASE_DADES"])
    total = connexio.execute("SELECT COUNT(*) FROM canco").fetchone()[0]
    connexio.close()

    assert total == CANCONS_100


@pytest.mark.parametrize(
    "peticio, codi",
    [
        (lambda client, partida: client.get("/api/partides/99"), 404),
        (lambda client, partida: client.post(f"/api/partides/{partida}/salts"), 409),
        (lambda client, partida: client.post(f"/api/partides/{partida}/intents", json={"canco_id": 9999}), 400),
    ],
    ids=["partida-inexistent", "partida-acabada", "canco-inexistent"],
)
def test_gs_22_els_errors_de_l_api_son_json_amb_l_unica_clau_error(client, nova_partida, peticio, codi):
    """GS-22 (RNF-03): 404, 409 o 400 amb un cos JSON `{"error": ...}`."""
    partida_acabada = nova_partida(estat="perduda")
    partida = partida_acabada if codi == 409 else nova_partida()

    resposta = peticio(client, partida)

    assert resposta.status_code == codi
    assert resposta.mimetype == "application/json"
    cos = resposta.get_json()
    assert list(cos) == ["error"]
    assert cos["error"].startswith("Error: ")


def test_gs_21_les_peticions_de_la_v2_tambe_triguen_menys_de_500_ms(app_amb_100_cancons):
    """GS-21 (RNF-06): filtres, llista de filtres i pistes amb 100 cançons."""
    client = app_amb_100_cancons.test_client()
    temps = []

    def cronometrar(metode, url, **opcions):
        inici = time.perf_counter()
        resposta = metode(url, **opcions)
        temps.append(time.perf_counter() - inici)
        return resposta

    filtres = cronometrar(client.get, "/api/filtres").get_json()
    partida = cronometrar(
        client.post, "/api/partides", json={"decada": 1980, "dificultat": 2}
    )
    assert partida.status_code == 201
    partida_id = partida.get_json()["id"]
    pista = cronometrar(client.post, f"/api/partides/{partida_id}/pistes", json={"tipus": "album"})
    cronometrar(client.get, f"/api/partides/{partida_id}")

    assert len(filtres["artistes"]) == 7
    assert pista.status_code == 200
    assert max(temps) < LIMIT_RESPOSTA_S


def test_gs_21_crear_una_partida_amb_modes_i_consultar_la_tambe_es_rapid(app_amb_100_cancons):
    """GS-21 (RNF-06): amb 100 cançons, els modes de la v3.0 no frenen les peticions."""
    client = app_amb_100_cancons.test_client()

    inici = time.perf_counter()
    creada = client.post("/api/partides", json={"fragment_aleatori": True, "rewind": True})
    estat = client.get(f"/api/partides/{creada.get_json()['id']}")
    temps = time.perf_counter() - inici

    assert creada.status_code == 201
    assert estat.get_json()["rewind"] is True
    assert temps < 2 * LIMIT_RESPOSTA_S
