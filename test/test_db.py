"""Tests de la base de dades SQLite: esquema i inicialització (RF-01, RNF-02)."""

import sqlite3

import pytest

import db

CANCO = ("Bohemian Rhapsody", "Queen", "A Night at the Opera", 1975, "Rock", 1, "br.mp3")


def _inserir_canco(connexio, dificultat=1, fitxer="br.mp3"):
    connexio.execute(
        "INSERT INTO canco (titol, artista, album, any, genere, dificultat, fitxer) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (*CANCO[:5], dificultat, fitxer),
    )


def test_inicialitzar_crea_el_fitxer_i_les_taules(ruta_bd):
    """RNF-02: la base de dades i la seva carpeta es creen si no existeixen."""
    assert not ruta_bd.exists()

    db.inicialitzar(ruta_bd)

    assert ruta_bd.is_file()
    connexio = db.connectar(ruta_bd)
    taules = {
        fila["name"]
        for fila in connexio.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    connexio.close()
    assert {"canco", "partida", "intent"} <= taules


def test_inicialitzar_es_idempotent_i_conserva_les_dades(ruta_bd):
    """RNF-02: tornar a inicialitzar no esborra les cançons ja desades."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    connexio.commit()
    connexio.close()

    db.inicialitzar(ruta_bd)

    connexio = db.connectar(ruta_bd)
    assert connexio.execute("SELECT COUNT(*) FROM canco").fetchone()[0] == 1
    connexio.close()


def test_les_files_s_accedeixen_per_nom(ruta_bd):
    """RF-01: la cançó desada conserva tots els seus camps."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)

    fila = connexio.execute("SELECT * FROM canco").fetchone()
    connexio.close()

    assert fila["titol"] == "Bohemian Rhapsody"
    assert fila["artista"] == "Queen"
    assert fila["any"] == 1975
    assert fila["fitxer"] == "br.mp3"


@pytest.mark.parametrize("dificultat", [0, 4])
def test_dificultat_fora_de_1_a_3_es_rebutja(ruta_bd, dificultat):
    """RF-01: la dificultat només pot valer 1, 2 o 3."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)

    with pytest.raises(sqlite3.IntegrityError):
        _inserir_canco(connexio, dificultat=dificultat)
    connexio.close()


def test_el_fitxer_d_audio_no_es_pot_repetir(ruta_bd):
    """RF-01: dues cançons no poden compartir el mateix fitxer d'àudio."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)

    with pytest.raises(sqlite3.IntegrityError):
        _inserir_canco(connexio)
    connexio.close()


def test_les_claus_foranes_estan_activades(ruta_bd):
    """RF-01: una partida no pot apuntar a una cançó inexistent."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute(
            "INSERT INTO partida (canco_id, creada) VALUES (999, '2026-12-12T10:00:00')"
        )
    connexio.close()


def test_un_salt_no_pot_tenir_resposta_i_una_resposta_la_necessita(ruta_bd):
    """RF-01: coherència entre `tipus` i `canco_resposta_id` d'un intent."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    connexio.execute(
        "INSERT INTO partida (canco_id, creada) VALUES (1, '2026-12-12T10:00:00')"
    )

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute(
            "INSERT INTO intent (partida_id, numero, tipus, canco_resposta_id) "
            "VALUES (1, 1, 'salt', 1)"
        )
    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute(
            "INSERT INTO intent (partida_id, numero, tipus) VALUES (1, 1, 'resposta')"
        )
    connexio.close()


def test_una_partida_no_pot_tenir_dos_intents_amb_el_mateix_numero(ruta_bd):
    """RF-01: el número d'intent és únic dins d'una partida."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    connexio.execute(
        "INSERT INTO partida (canco_id, creada) VALUES (1, '2026-12-12T10:00:00')"
    )
    connexio.execute("INSERT INTO intent (partida_id, numero, tipus) VALUES (1, 1, 'salt')")

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute(
            "INSERT INTO intent (partida_id, numero, tipus) VALUES (1, 1, 'salt')"
        )
    connexio.close()
