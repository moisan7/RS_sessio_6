"""Format del catàleg real `data/cataleg.csv` (RF-02, RF-04), sense necessitar els àudios."""

import csv

import joc
from conftest import ARREL

RUTA = ARREL / "data" / "cataleg.csv"


def _files():
    with open(RUTA, encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def test_el_cataleg_real_te_les_columnes_i_les_cancons_esperades():
    """RF-02: capçalera correcta i un catàleg ampli (almenys 80 cançons)."""
    files = _files()
    assert list(files[0]) == ["titol", "artista", "album", "any", "genere", "dificultat", "fitxer"]
    assert len(files) >= 80


def test_cada_fila_del_cataleg_real_es_valida():
    """RF-04: cap camp buit, any numèric, nivell d'1 a 3 i un fitxer d'àudio per cançó."""
    fitxers = set()
    for fila in _files():
        assert all(valor.strip() for valor in fila.values()), fila
        assert fila["any"].isdigit() and 1950 <= int(fila["any"]) <= 2026, fila
        assert fila["dificultat"] in ("1", "2", "3"), fila
        assert fila["fitxer"].lower().endswith((".mp3", ".m4a")), fila
        assert fila["fitxer"] not in fitxers, fila
        fitxers.add(fila["fitxer"])


def test_el_cataleg_real_te_els_tres_nivells_i_generes_individuals():
    """RF-35: els gèneres compostos es desglossen i els tres nivells hi són."""
    cancons = [
        {"genere": f["genere"], "artista": f["artista"], "any": int(f["any"])}
        for f in _files()
    ]
    opcions = joc.opcions_de_filtres(cancons)
    assert {"Rock", "Funk", "Soul", "Disco", "Acid Jazz"} <= set(opcions["generes"])
    assert not any("/" in genere for genere in opcions["generes"])
    assert {int(f["dificultat"]) for f in _files()} == {1, 2, 3}
