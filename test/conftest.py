"""Configuració i fixtures compartides pels tests de Song in a Second."""

import sys
from pathlib import Path

import pytest

ARREL = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ARREL / "src"))


@pytest.fixture
def ruta_bd(tmp_path):
    """Ruta d'una base de dades temporal.

    Així els tests mai modifiquen el `data/song.db` real.
    """
    return tmp_path / "data" / "song.db"
