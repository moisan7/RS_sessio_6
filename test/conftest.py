"""Configuració i fixtures compartides pels tests de Song in a Second."""

import random
import sys
from pathlib import Path

import pytest

ARREL = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ARREL / "src"))

CAPCALERA_CSV = "titol,artista,album,any,genere,dificultat,fitxer"

# Cançons de prova: (titol, artista, album, any, genere, dificultat, fitxer).
CANCONS_PROVA = [
    ("Bohemian Rhapsody", "Queen", "A Night at the Opera", 1975, "Rock", 1, "br.mp3"),
    ("Dancing Queen", "ABBA", "Arrival", 1976, "Pop", 2, "dq.m4a"),
    ("Stayin' Alive", "Bee Gees", "Saturday Night Fever", 1977, "Disco", 3, "sa.mp3"),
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


@pytest.fixture
def app(ruta_bd, carpeta_audio, escriure_csv):
    """Aplicació Flask amb el catàleg de prova i un generador aleatori fix."""
    import cataleg
    from app import create_app

    cataleg.carregar_cataleg(ruta_bd, escriure_csv(), carpeta_audio)
    return create_app(
        {
            "TESTING": True,
            "BASE_DADES": ruta_bd,
            "CARPETA_AUDIO": carpeta_audio,
            "RNG": random.Random(1),
        }
    )


@pytest.fixture
def client(app):
    """Client HTTP de prova de l'aplicació."""
    return app.test_client()


@pytest.fixture
def nova_partida(app):
    """Crea una partida directament a la BD i en retorna l'ID.

    `intents` és una llista de tuples `(tipus, canco_resposta_id)`; els
    intents es numeren a partir d'1 i són correctes si la resposta és la solució.
    Permet preparar qualsevol estat sense passar per l'API.
    """
    import db

    def _crear(canco_id=3, intents=(), estat="en_curs", punts=0):
        connexio = db.connectar(app.config["BASE_DADES"])
        partida_id = db.crear_partida(connexio, canco_id, "2026-12-12T10:00:00")
        with connexio:
            for numero, (tipus, resposta) in enumerate(intents, start=1):
                connexio.execute(
                    "INSERT INTO intent "
                    "(partida_id, numero, tipus, canco_resposta_id, correcte) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (partida_id, numero, tipus, resposta, int(resposta == canco_id)),
                )
            connexio.execute(
                "UPDATE partida SET estat = ?, punts = ? WHERE id = ?",
                (estat, punts, partida_id),
            )
        connexio.close()
        return partida_id

    return _crear
