"""Tests de la càrrega del catàleg: GS-16, GS-17 i GS-20 (RF-02, RF-03, RF-04)."""

import os
import subprocess
import sys

import pytest

import cataleg
import db
from conftest import ARREL, CANCONS_PROVA


def _cancons_a_la_bd(ruta_bd):
    connexio = db.connectar(ruta_bd)
    files = connexio.execute(
        "SELECT titol, artista, album, any, genere, dificultat, fitxer "
        "FROM canco ORDER BY id"
    ).fetchall()
    connexio.close()
    return [tuple(fila) for fila in files]


def _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys):
    """Executa `cataleg.main` i retorna (codi, stdout, stderr)."""
    codi = cataleg.main(
        ["carregar", "--bd", str(ruta_bd), "--csv", str(ruta_csv),
         "--audio", str(carpeta_audio)]
    )
    sortida = capsys.readouterr()
    return codi, sortida.out, sortida.err


@pytest.mark.parametrize(
    "separador, codificacio",
    [(",", "utf-8"), (",", "utf-8-sig"), (";", "utf-8")],
    ids=["comes", "bom-i-comes", "punts-i-coma"],
)
def test_gs_16_carrega_correcta_del_cataleg(
    ruta_bd, carpeta_audio, escriure_csv, capsys, separador, codificacio
):
    """GS-16 (RF-01, RF-02, RNF-04): càrrega vàlida en tres formats de CSV."""
    ruta_csv = escriure_csv(separador=separador, codificacio=codificacio)

    codi, sortida, errors = _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys)

    assert codi == 0
    assert sortida.strip() == "Catàleg carregat: 3 cançons."
    assert errors == ""
    assert _cancons_a_la_bd(ruta_bd) == CANCONS_PROVA


def test_gs_16_la_segona_carrega_substitueix_el_cataleg(
    ruta_bd, carpeta_audio, escriure_csv, capsys
):
    """RF-02: tornar a carregar reemplaça les cançons, no les acumula."""
    _carregar(ruta_bd, escriure_csv(), carpeta_audio, capsys)
    nou_csv = escriure_csv(files=CANCONS_PROVA[:1])

    codi, sortida, _ = _carregar(ruta_bd, nou_csv, carpeta_audio, capsys)

    assert codi == 0
    assert sortida.strip() == "Catàleg carregat: 1 cançons."
    assert _cancons_a_la_bd(ruta_bd) == CANCONS_PROVA[:1]


def test_gs_17_fitxer_d_audio_inexistent(
    ruta_bd, carpeta_audio, escriure_csv, capsys
):
    """GS-17 (RF-03): un fitxer que no existeix a la carpeta d'àudio."""
    cataleg.carregar_cataleg(
        ruta_bd, escriure_csv(files=CANCONS_PROVA[:1]), carpeta_audio
    )
    falta = ("Falta", "X", "Y", 2000, "Rock", 1, "falta.mp3")
    ruta_csv = escriure_csv(files=[falta, CANCONS_PROVA[1]])

    codi, sortida, errors = _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys)

    assert codi == 1
    assert sortida == ""
    assert errors.strip() == "Error: fitxer d'àudio inexistent: falta.mp3 (fila 2)."
    assert _cancons_a_la_bd(ruta_bd) == CANCONS_PROVA[:1]


@pytest.mark.parametrize(
    "fila, camp",
    [
        (("", "Queen", "A", 1975, "Rock", 1, "br.mp3"), "titol"),
        (("T", "Queen", "A", "mil", "Rock", 1, "br.mp3"), "any"),
        (("T", "Queen", "A", 1975, "Rock", 4, "br.mp3"), "dificultat"),
        (("T", "Queen", "A", 1975, "Rock", 0, "br.mp3"), "dificultat"),
        (("T", "Queen", "A", 1975, "Rock", 1, "br.wav"), "fitxer"),
    ],
    ids=["titol-buit", "any-text", "dificultat-4", "dificultat-0", "extensio-wav"],
)
def test_gs_20_fila_del_csv_invalida(
    ruta_bd, carpeta_audio, escriure_csv, capsys, fila, camp
):
    """GS-20 (RF-04): una fila amb un camp invàlid rebutja tota la càrrega."""
    (carpeta_audio / "br.wav").write_bytes(b"x")
    ruta_csv = escriure_csv(files=[CANCONS_PROVA[1], fila])

    codi, _, errors = _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys)

    assert codi == 1
    assert errors.strip() == f"Error: fila 3 invàlida ({camp})."
    assert not ruta_bd.exists()


@pytest.mark.parametrize("fitxer", ["../br.mp3", "sub/br.mp3"])
def test_rf_04_el_fitxer_no_pot_ser_una_ruta(
    ruta_bd, carpeta_audio, escriure_csv, capsys, fitxer
):
    """RF-04: només es permeten noms de fitxer, mai rutes."""
    ruta_csv = escriure_csv(
        files=[("T", "Queen", "A", 1975, "Rock", 1, fitxer)]
    )

    codi, _, errors = _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys)

    assert codi == 1
    assert errors.strip() == "Error: fila 2 invàlida (fitxer)."


def test_rf_04_un_fitxer_repetit_es_rebutja(
    ruta_bd, carpeta_audio, escriure_csv, capsys
):
    """RF-04: dues files no poden apuntar al mateix fitxer d'àudio."""
    ruta_csv = escriure_csv(files=[CANCONS_PROVA[0], CANCONS_PROVA[0]])

    codi, _, errors = _carregar(ruta_bd, ruta_csv, carpeta_audio, capsys)

    assert codi == 1
    assert errors.strip() == "Error: fila 3 invàlida (fitxer)."


def test_csv_inexistent_es_notifica_sense_traça(
    ruta_bd, carpeta_audio, tmp_path, capsys
):
    """RF-02: un CSV que no existeix dóna un error clar i codi 1."""
    codi, _, errors = _carregar(ruta_bd, tmp_path / "no_hi_es.csv", carpeta_audio, capsys)

    assert codi == 1
    assert errors.startswith("Error: no existeix el fitxer")


def test_gs_16_el_comandament_funciona_com_a_programa(
    ruta_bd, carpeta_audio, escriure_csv
):
    """GS-16: `python src/cataleg.py carregar` surt amb codi 0 i el missatge."""
    resultat = subprocess.run(
        [sys.executable, str(ARREL / "src" / "cataleg.py"), "carregar",
         "--bd", str(ruta_bd), "--csv", str(escriure_csv()),
         "--audio", str(carpeta_audio)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
    )

    assert resultat.returncode == 0, resultat.stderr
    assert "Catàleg carregat: 3 cançons." in resultat.stdout
