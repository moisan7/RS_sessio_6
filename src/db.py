"""Accés a la base de dades SQLite3 de Song in a Second.

Aquest és l'únic mòdul que coneix l'esquema i escriu SQL (RF-01, RNF-02).
"""

import sqlite3
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
RUTA_BD = ARREL / "data" / "song.db"
RUTA_ESQUEMA = Path(__file__).resolve().parent / "esquema.sql"

# Columnes que les versions 2.0 i 3.0 afegeixen a `partida`; les bases de dades
# anteriors no les tenen i `migrar` les hi afegeix (RNF-07).
COLUMNES_AFEGIDES = {
    "filtre_genere": "TEXT",
    "filtre_decada": "INTEGER",
    "filtre_artista": "TEXT",
    "filtre_dificultat": "INTEGER CHECK (filtre_dificultat BETWEEN 1 AND 3)",
    "fragment_aleatori": "INTEGER NOT NULL DEFAULT 0 CHECK (fragment_aleatori IN (0, 1))",
    "desplacament": "REAL NOT NULL DEFAULT 0 CHECK (desplacament >= 0 AND desplacament < 1)",
    "rewind": "INTEGER NOT NULL DEFAULT 0 CHECK (rewind IN (0, 1))",
}


def connectar(ruta=RUTA_BD):
    """Obre una connexió a `ruta` amb files accessibles per nom (RF-01).

    Activa les claus foranes, que SQLite no comprova per defecte.
    """
    connexio = sqlite3.connect(ruta)
    connexio.row_factory = sqlite3.Row
    connexio.execute("PRAGMA foreign_keys = ON")
    return connexio


def substituir_cataleg(connexio, cancons):
    """Substitueix totes les cançons per `cancons` en una sola transacció (RF-02).

    Les partides i els intents anteriors s'esborren perquè referencien cançons
    que ja no existeixen. Si falla algun INSERT, no es canvia res.
    """
    with connexio:
        connexio.execute("DELETE FROM pista_usada")
        connexio.execute("DELETE FROM intent")
        connexio.execute("DELETE FROM partida")
        connexio.execute("DELETE FROM canco")
        connexio.executemany(
            "INSERT INTO canco (titol, artista, album, any, genere, dificultat, fitxer) "
            "VALUES (:titol, :artista, :album, :any, :genere, :dificultat, :fitxer)",
            cancons,
        )


def ids_cancons(connexio):
    """Retorna els ID de totes les cançons del catàleg, ordenats (RF-05)."""
    files = connexio.execute("SELECT id FROM canco ORDER BY id").fetchall()
    return [fila["id"] for fila in files]


def obtenir_canco(connexio, canco_id):
    """Retorna la fila de la cançó o None si no existeix (RF-16, RF-17)."""
    return connexio.execute("SELECT * FROM canco WHERE id = ?", (canco_id,)).fetchone()


def titols_i_artistes(connexio):
    """Retorna `id`, `titol` i `artista` de totes les cançons (RF-08)."""
    return connexio.execute("SELECT id, titol, artista FROM canco").fetchall()


def cancons_per_filtrar(connexio):
    """Retorna els camps de cada cançó que els filtres consulten (RF-20)."""
    return connexio.execute(
        "SELECT id, artista, genere, any, dificultat FROM canco ORDER BY id"
    ).fetchall()


def valors_de_filtres(connexio):
    """Retorna els gèneres, anys i artistes del catàleg per construir els filtres (RF-23)."""
    return connexio.execute("SELECT DISTINCT genere, artista, any FROM canco").fetchall()


def crear_partida(connexio, canco_id, creada, filtres=None, modes=None, desplacament=0.0):
    """Crea una partida en curs amb la cançó solució indicada (RF-05, RF-20, RF-29).

    `creada` és la data i hora ISO 8601, `filtres` el diccionari de
    `joc.validar_filtres` i `modes` el de `joc.validar_modes` (tots dos opcionals).
    `desplacament` és l'inici del fragment aleatori (RF-31). Retorna l'ID.
    """
    filtres = filtres or {}
    modes = modes or {}
    with connexio:
        cursor = connexio.execute(
            "INSERT INTO partida (canco_id, creada, filtre_genere, filtre_decada, "
            "filtre_artista, filtre_dificultat, fragment_aleatori, desplacament, rewind) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                canco_id, creada, filtres.get("genere"), filtres.get("decada"),
                filtres.get("artista"), filtres.get("dificultat"),
                int(modes.get("fragment_aleatori", False)), desplacament,
                int(modes.get("rewind", False)),
            ),
        )
    return cursor.lastrowid


def obtenir_partida(connexio, partida_id):
    """Retorna la fila de la partida o None si no existeix (RF-15, RF-16)."""
    return connexio.execute(
        "SELECT * FROM partida WHERE id = ?", (partida_id,)
    ).fetchone()


def intents_de_partida(connexio, partida_id):
    """Retorna els intents d'una partida per ordre, amb la cançó enviada (RF-16).

    Per als salts, `titol` i `artista` són None.
    """
    return connexio.execute(
        "SELECT i.numero, i.tipus, i.correcte, c.titol, c.artista "
        "FROM intent i LEFT JOIN canco c ON c.id = i.canco_resposta_id "
        "WHERE i.partida_id = ? ORDER BY i.numero",
        (partida_id,),
    ).fetchall()


def pistes_de_partida(connexio, partida_id):
    """Retorna els tipus de pista que la partida ja ha demanat, per ordre (RF-24)."""
    files = connexio.execute(
        "SELECT tipus FROM pista_usada WHERE partida_id = ? ORDER BY id", (partida_id,)
    ).fetchall()
    return [fila["tipus"] for fila in files]


def desar_pista(connexio, partida_id, tipus):
    """Registra que la partida ha demanat una pista d'aquest tipus (RF-24)."""
    with connexio:
        connexio.execute(
            "INSERT INTO pista_usada (partida_id, tipus) VALUES (?, ?)", (partida_id, tipus)
        )


def desar_intent(connexio, partida_id, numero, canco_resposta_id, correcte, estat, punts):
    """Registra un intent i actualitza l'estat de la partida en una transacció.

    Un salt s'indica amb `canco_resposta_id` igual a None (RF-09..RF-12).
    """
    tipus = "salt" if canco_resposta_id is None else "resposta"
    with connexio:
        connexio.execute(
            "INSERT INTO intent (partida_id, numero, tipus, canco_resposta_id, correcte) "
            "VALUES (?, ?, ?, ?, ?)",
            (partida_id, numero, tipus, canco_resposta_id, int(correcte)),
        )
        connexio.execute(
            "UPDATE partida SET estat = ?, punts = ? WHERE id = ?",
            (estat, punts, partida_id),
        )


def migrar(connexio):
    """Afegeix a una base de dades antiga les columnes de les versions 2.0 i 3.0 (RNF-07).

    És idempotent i no toca les dades: només crea les columnes que falten.
    """
    existents = {fila["name"] for fila in connexio.execute("PRAGMA table_info(partida)")}
    for columna, definicio in COLUMNES_AFEGIDES.items():
        if columna not in existents:
            connexio.execute(f"ALTER TABLE partida ADD COLUMN {columna} {definicio}")


def inicialitzar(ruta=RUTA_BD):
    """Crea la carpeta i el fitxer de la base de dades si no existeixen (RNF-02).

    Aplica l'esquema i la migració de forma idempotent: les dades existents
    no es toquen (RNF-07).
    """
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    connexio = connectar(ruta)
    try:
        connexio.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))
        migrar(connexio)
        connexio.commit()
    finally:
        connexio.close()
