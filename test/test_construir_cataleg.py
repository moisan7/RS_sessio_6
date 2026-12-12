"""Tests de l'eina `tools/construir_cataleg.py` (RF-02, RF-03)."""

import csv
import sys

import pytest

from conftest import ARREL

sys.path.insert(0, str(ARREL / "tools"))

import construir_cataleg as eina  # noqa: E402

CAPCALERA_FONT = "Cançó,Artista,Dècada,Gènere,Dificultat\n"


def test_normalitzar_treu_accents_majuscules_i_puntuacio():
    """RF-03: «I’m» i «I'm» es comparen igual."""
    assert eina.normalitzar("I’m Looking, Through You!") == eina.normalitzar("I'm looking through you")


@pytest.mark.parametrize(
    "titol, artista, fitxers, esperat",
    [
        ("Help!", "The Beatles", ["Help! - Remastered 2009 - The Beatles.m4a"], "Help! - Remastered 2009 - The Beatles.m4a"),
        # Es prefereix el M4A i la còpia sense «(1)».
        ("Help!", "The Beatles", ["Help! - Remastered 2009 - The Beatles (1).m4a", "Help!.mp3", "Help! - Remastered 2009 - The Beatles.m4a"], "Help! - Remastered 2009 - The Beatles.m4a"),
        # Nom amb l'artista al davant i «soroll» al final.
        ("If I Needed Someone", "The Beatles", ["The Beatles -  If I Needed Someone - 2026 Mix (Visualiser).mp3"], "The Beatles -  If I Needed Someone - 2026 Mix (Visualiser).mp3"),
        # Una altra versió d'un altre artista no compta.
        ("We Can Work It Out", "Stevie Wonder", ["We Can Work It Out - Remastered 2009 - The Beatles.m4a", "We Can Work It Out - Stevie Wonder.m4a"], "We Can Work It Out - Stevie Wonder.m4a"),
        # «Girl» no ha de coincidir amb «Cosmic Girl».
        ("Girl", "The Beatles", ["Cosmic Girl - Remastered 2013 - Jamiroquai.m4a"], None),
    ],
)
def test_triar_fitxer_associa_cada_canco_amb_el_seu_audio(titol, artista, fitxers, esperat):
    """RF-02: la cançó del full es relaciona amb el fitxer d'àudio correcte."""
    assert eina.triar_fitxer(titol, artista, fitxers) == esperat


@pytest.mark.parametrize(
    "decada, esperat", [("60s", 1960), ("90s", 1990), ("2000s", 2000), ("2010s", 2010)]
)
def test_decada_a_any(decada, esperat):
    """RF-02: les dècades del full es converteixen en l'any d'inici."""
    assert eina.decada_a_any(decada) == esperat


def test_l_any_de_la_taula_mana_sobre_l_etiqueta():
    """RF-02: la taula d'anys originals té prioritat sobre l'etiqueta."""
    anys = {(eina.normalitzar("Hey Jude"), eina.normalitzar("The Beatles")): 1968}
    assert eina.any_de("Hey Jude", "The Beatles", "60s", "2015", anys) == 1968


def test_l_etiqueta_nomes_val_si_cau_dins_de_la_decada():
    """RF-02: una reedició (any fora de la dècada) no es pren com a any de la cançó."""
    assert eina.any_de("X", "Y", "60s", "1963", {}) == 1963
    assert eina.any_de("X", "Y", "60s", "2009", {}) is None
    assert eina.any_de("X", "Y", "60s", "", {}) is None


def test_netejar_album_treu_les_reedicions():
    """RF-02: «(Remastered 2009)» no forma part de l'àlbum."""
    assert eina.netejar_album("Help! (Remastered 2009)") == "Help!"
    assert eina.netejar_album("Past Masters (Vols. 1 & 2 / Remastered)") == "Past Masters (Vols. 1 & 2 / Remastered)"


def test_construir_genera_les_files_del_catalog_i_avisa_dels_problemes(tmp_path):
    """RF-02, RF-03: nivells, gèneres i fitxers; els problemes surten com a avisos."""
    audio = tmp_path / "audio"
    audio.mkdir()
    (audio / "Hey Jude - The Beatles.mp3").write_bytes(b"x")
    (audio / "Star - Earth, Wind & Fire.mp3").write_bytes(b"x")
    (audio / "Sense Any - Algú.mp3").write_bytes(b"x")
    font = tmp_path / "font.csv"
    font.write_text(
        CAPCALERA_FONT
        + "Hey Jude,The Beatles,60s,Rock,Recopilatori\n"
        + '"Star","Earth, Wind & Fire",70s,Funk / Soul / Disco,B-Sides\n'
        + "Sense Audio,The Beatles,60s,Rock,Oient fidel\n"
        + "Sense Any,Algú,60s,Rock,Oient fidel\n",
        encoding="utf-8-sig",
    )
    anys = {
        (eina.normalitzar("Hey Jude"), eina.normalitzar("The Beatles")): 1968,
        (eina.normalitzar("Star"), eina.normalitzar("Earth, Wind & Fire")): 1979,
    }

    files, avisos = eina.construir(font, audio, anys)

    assert files == [
        ("Hey Jude", "The Beatles", "Single", 1968, "Rock", 1, "Hey Jude - The Beatles.mp3"),
        ("Star", "Earth, Wind & Fire", "Single", 1979, "Funk / Soul / Disco", 3, "Star - Earth, Wind & Fire.mp3"),
    ]
    assert avisos == ["sense àudio: Sense Audio (The Beatles)", "sense any: Sense Any (Algú)"]


def test_l_album_i_l_any_del_full_manen_sobre_les_etiquetes_i_la_taula(tmp_path):
    """RF-02: si el full porta `Àlbum` i `Any`, s'usen tal qual; la resta, amb alternativa."""
    audio = tmp_path / "audio"
    audio.mkdir()
    (audio / "Hey Jude - The Beatles.mp3").write_bytes(b"x")
    (audio / "Star - Earth, Wind & Fire.mp3").write_bytes(b"x")
    font = tmp_path / "font.csv"
    font.write_text(
        "Cançó,Artista,Àlbum,Any,Dècada,Gènere,Dificultat\n"
        "Hey Jude,The Beatles,Hey Jude (single),1968,60s,Rock,Recopilatori\n"
        "Star,\"Earth, Wind & Fire\",,,70s,Funk,Oient fidel\n",
        encoding="utf-8-sig",
    )
    anys = {(eina.normalitzar("Star"), eina.normalitzar("Earth, Wind & Fire")): 1979}

    files, avisos = eina.construir(font, audio, anys)

    assert files[0][2:4] == ("Hey Jude (single)", 1968)
    assert files[1][2:4] == ("Single", 1979)
    assert avisos == []
