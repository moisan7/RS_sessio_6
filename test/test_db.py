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


# Esquema de la v1.0, tal com el crearia una versió anterior de l'aplicació.
ESQUEMA_V1 = """
CREATE TABLE canco (
    id INTEGER PRIMARY KEY AUTOINCREMENT, titol TEXT NOT NULL, artista TEXT NOT NULL,
    album TEXT NOT NULL, any INTEGER NOT NULL, genere TEXT NOT NULL,
    dificultat INTEGER NOT NULL CHECK (dificultat BETWEEN 1 AND 3),
    fitxer TEXT NOT NULL UNIQUE);
CREATE TABLE partida (
    id INTEGER PRIMARY KEY AUTOINCREMENT, canco_id INTEGER NOT NULL REFERENCES canco (id),
    estat TEXT NOT NULL DEFAULT 'en_curs', punts INTEGER NOT NULL DEFAULT 0,
    creada TEXT NOT NULL);
CREATE TABLE intent (
    id INTEGER PRIMARY KEY AUTOINCREMENT, partida_id INTEGER NOT NULL REFERENCES partida (id),
    numero INTEGER NOT NULL, tipus TEXT NOT NULL, canco_resposta_id INTEGER REFERENCES canco (id),
    correcte INTEGER NOT NULL DEFAULT 0);
INSERT INTO canco (titol, artista, album, any, genere, dificultat, fitxer) VALUES
    ('Bohemian Rhapsody', 'Queen', 'A Night at the Opera', 1975, 'Rock', 1, 'br.mp3'),
    ('Dancing Queen', 'ABBA', 'Arrival', 1976, 'Pop', 2, 'dq.m4a');
INSERT INTO partida (canco_id, creada) VALUES (1, '2026-01-01T10:00:00');
INSERT INTO intent (partida_id, numero, tipus, canco_resposta_id, correcte)
    VALUES (1, 1, 'resposta', 2, 0);
"""


@pytest.fixture
def bd_v1(ruta_bd):
    """Base de dades creada amb l'esquema de la v1.0, amb 2 cançons i una partida."""
    ruta_bd.parent.mkdir(parents=True)
    connexio = sqlite3.connect(ruta_bd)
    connexio.executescript(ESQUEMA_V1)
    connexio.close()
    return ruta_bd


def _columnes(connexio, taula):
    return {fila["name"] for fila in connexio.execute(f"PRAGMA table_info({taula})")}


def test_gs_37_una_bd_de_la_v1_s_actualitza_sense_perdre_dades(bd_v1):
    """GS-37 (RNF-07): s'afegeixen la taula de pistes i els filtres, i les dades continuen."""
    db.inicialitzar(bd_v1)

    connexio = db.connectar(bd_v1)
    assert {"filtre_genere", "filtre_decada", "filtre_artista", "filtre_dificultat"} <= (
        _columnes(connexio, "partida")
    )
    assert _columnes(connexio, "pista_usada") >= {"partida_id", "tipus"}
    assert connexio.execute("SELECT COUNT(*) FROM canco").fetchone()[0] == 2
    assert connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0] == 1
    assert connexio.execute("SELECT COUNT(*) FROM intent").fetchone()[0] == 1
    connexio.close()


def test_gs_37_la_migracio_es_idempotent(bd_v1):
    """GS-37 (RNF-07): arrencar de nou una base de dades ja migrada no falla."""
    db.inicialitzar(bd_v1)
    db.inicialitzar(bd_v1)

    connexio = db.connectar(bd_v1)
    assert connexio.execute("SELECT COUNT(*) FROM partida").fetchone()[0] == 1
    connexio.close()


def test_gs_37_una_bd_nova_ja_te_l_esquema_de_la_v2(ruta_bd):
    """GS-37 (RNF-07): una base de dades nova no necessita cap migració."""
    db.inicialitzar(ruta_bd)

    connexio = db.connectar(ruta_bd)
    assert "filtre_artista" in _columnes(connexio, "partida")
    connexio.close()


def test_gs_37_les_partides_antigues_no_tenen_filtres(bd_v1):
    """RNF-07: una partida de la v1.0 migrada té tots els filtres nuls."""
    db.inicialitzar(bd_v1)

    connexio = db.connectar(bd_v1)
    fila = connexio.execute("SELECT * FROM partida").fetchone()
    connexio.close()
    assert [fila[c] for c in ("filtre_genere", "filtre_decada", "filtre_artista", "filtre_dificultat")] == [None] * 4


def test_una_pista_no_es_pot_repetir_en_una_partida(ruta_bd):
    """RF-24: l'esquema impedeix dues pistes del mateix tipus a la mateixa partida."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    db.crear_partida(connexio, 1, "2026-01-01T10:00:00")
    connexio.execute("INSERT INTO pista_usada (partida_id, tipus) VALUES (1, 'any')")

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute("INSERT INTO pista_usada (partida_id, tipus) VALUES (1, 'any')")
    connexio.close()


def test_el_tipus_de_pista_ha_de_ser_valid(ruta_bd):
    """RF-24, RF-26: l'esquema només accepta `any`, `album` i `artista`."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    db.crear_partida(connexio, 1, "2026-01-01T10:00:00")

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute("INSERT INTO pista_usada (partida_id, tipus) VALUES (1, 'titol')")
    connexio.close()


def test_substituir_el_cataleg_esborra_tambe_les_pistes(ruta_bd):
    """RF-02, RF-24: recarregar el catàleg no queda bloquejat per les pistes antigues."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    db.crear_partida(connexio, 1, "2026-01-01T10:00:00")
    connexio.execute("INSERT INTO pista_usada (partida_id, tipus) VALUES (1, 'any')")
    connexio.commit()

    db.substituir_cataleg(connexio, [])

    assert connexio.execute("SELECT COUNT(*) FROM pista_usada").fetchone()[0] == 0
    connexio.close()


# Esquema de la v2.0: el de la v1.0 amb els filtres i la taula de pistes.
ESQUEMA_V2 = ESQUEMA_V1.replace(
    "creada TEXT NOT NULL);",
    "creada TEXT NOT NULL, filtre_genere TEXT, filtre_decada INTEGER, "
    "filtre_artista TEXT, filtre_dificultat INTEGER);"
    "CREATE TABLE pista_usada (id INTEGER PRIMARY KEY AUTOINCREMENT, "
    "partida_id INTEGER NOT NULL REFERENCES partida (id), tipus TEXT NOT NULL);",
) + "INSERT INTO pista_usada (partida_id, tipus) VALUES (1, 'any');"

COLUMNES_V3 = {"fragment_aleatori", "desplacament", "rewind"}


@pytest.fixture
def bd_v2(ruta_bd):
    """Base de dades creada amb l'esquema de la v2.0, amb una partida i una pista."""
    ruta_bd.parent.mkdir(parents=True)
    connexio = sqlite3.connect(ruta_bd)
    connexio.executescript(ESQUEMA_V2)
    connexio.close()
    return ruta_bd


def test_gs_45_una_bd_de_la_v2_s_actualitza_amb_els_modes_per_defecte(bd_v2):
    """GS-45 (RNF-07): la partida antiga té els tres camps nous amb el valor per defecte."""
    db.inicialitzar(bd_v2)

    connexio = db.connectar(bd_v2)
    assert COLUMNES_V3 <= _columnes(connexio, "partida")
    partida = connexio.execute("SELECT * FROM partida").fetchone()
    assert (partida["fragment_aleatori"], partida["desplacament"], partida["rewind"]) == (0, 0, 0)
    connexio.close()


def test_gs_45_la_migracio_de_la_v2_conserva_partides_i_pistes(bd_v2):
    """GS-45 (RNF-07): la partida, l'intent, la pista i les cançons continuen existint."""
    db.inicialitzar(bd_v2)
    db.inicialitzar(bd_v2)  # idempotent

    connexio = db.connectar(bd_v2)
    for taula, total in (("canco", 2), ("partida", 1), ("intent", 1), ("pista_usada", 1)):
        assert connexio.execute(f"SELECT COUNT(*) FROM {taula}").fetchone()[0] == total
    connexio.close()


def test_gs_45_una_bd_de_la_v1_arriba_fins_a_la_v3_d_un_sol_cop(bd_v1):
    """GS-45 (RNF-07): la migració encadena les columnes de totes les versions."""
    db.inicialitzar(bd_v1)

    connexio = db.connectar(bd_v1)
    assert COLUMNES_V3 | {"filtre_artista"} <= _columnes(connexio, "partida")
    connexio.close()


@pytest.mark.parametrize(
    "columna, valor", [("desplacament", 1), ("desplacament", -0.1), ("rewind", 2), ("fragment_aleatori", 2)]
)
def test_l_esquema_rebutja_valors_de_mode_fora_de_rang(ruta_bd, columna, valor):
    """RF-29, RF-31: el desplaçament és [0, 1) i els modes són 0 o 1."""
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    _inserir_canco(connexio)
    partida_id = db.crear_partida(connexio, 1, "2026-01-01T10:00:00")

    with pytest.raises(sqlite3.IntegrityError):
        connexio.execute(f"UPDATE partida SET {columna} = ? WHERE id = ?", (valor, partida_id))
    connexio.close()
