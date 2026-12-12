"""Configuració i fixtures compartides pels tests de Song in a Second."""

import sys
from pathlib import Path

import pytest

ARREL = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ARREL / "src"))

CAPCALERA_CSV = "titol,artista,album,any,genere,dificultat,fitxer"

# Cançons de prova: (titol, artista, album, any, genere, dificultat, fitxer).
CANCONS_PROVA = [
    ("Bohemian Rhapsody", "Queen", "A Night at the Opera", 1975, "Rock", 1, "br.mp3"),
    ("Dancing Queen", "ABBA", "Arrival", 1976, "Disco", 1, "dq.m4a"),
    ("Stayin' Alive", "Bee Gees", "Saturday Night Fever", 1977, "Disco", 2, "sa.mp3"),
]


@pytest.fixture
def ruta_bd(tmp_path):
    """Ruta d'una base de dades temporal.

    Així els tests mai modifiquen el `data/song.db` real.
    """
    return tmp_path / "data" / "song.db"


@pytest.fixture
def carpeta_audio(tmp_path):
    """Carpeta temporal amb un fitxer d'àudio fals per a cada cançó de prova."""
    carpeta = tmp_path / "media"
    carpeta.mkdir()
    for canco in CANCONS_PROVA:
        (carpeta / canco[6]).write_bytes(b"audio-de-prova")
    return carpeta


@pytest.fixture
def escriure_csv(tmp_path):
    """Escriu un CSV de catàleg a la carpeta temporal i en retorna la ruta.

    `files` és una llista de tuples; per defecte, les cançons de prova.
    """

    def _escriure(files=None, separador=",", codificacio="utf-8"):
        files = CANCONS_PROVA if files is None else files
        linies = [separador.join(CAPCALERA_CSV.split(","))]
        linies += [separador.join(str(valor) for valor in fila) for fila in files]
        ruta = tmp_path / "cataleg.csv"
        ruta.write_bytes(("\n".join(linies) + "\n").encode(codificacio))
        return ruta

    return _escriure
