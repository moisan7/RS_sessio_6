"""Accés a la base de dades SQLite3 de Song in a Second.

Aquest és l'únic mòdul que coneix l'esquema i escriu SQL (RF-01, RNF-02).
"""

import sqlite3
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
RUTA_BD = ARREL / "data" / "song.db"
RUTA_ESQUEMA = Path(__file__).resolve().parent / "esquema.sql"


def connectar(ruta=RUTA_BD):
    """Obre una connexió a `ruta` amb files accessibles per nom (RF-01).

    Activa les claus foranes, que SQLite no comprova per defecte.
    """
    connexio = sqlite3.connect(ruta)
    connexio.row_factory = sqlite3.Row
    connexio.execute("PRAGMA foreign_keys = ON")
    return connexio


def inicialitzar(ruta=RUTA_BD):
    """Crea la carpeta i el fitxer de la base de dades si no existeixen (RNF-02).

    Aplica l'esquema de forma idempotent: les dades existents no es toquen.
    """
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    connexio = connectar(ruta)
    try:
        connexio.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))
        connexio.commit()
    finally:
        connexio.close()
