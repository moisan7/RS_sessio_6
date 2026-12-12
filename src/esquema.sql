-- Esquema de la base de dades de Song in a Second (SPECIFICATIONS.md, apartat 3.1).
-- Tots els CREATE són idempotents: es poden executar a cada arrencada.

-- Cançons del catàleg (RF-01). `fitxer` és el nom dins de media/cancons/.
CREATE TABLE IF NOT EXISTS canco (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    titol       TEXT    NOT NULL,
    artista     TEXT    NOT NULL,
    album       TEXT    NOT NULL,
    any         INTEGER NOT NULL,
    genere      TEXT    NOT NULL,
    dificultat  INTEGER NOT NULL CHECK (dificultat BETWEEN 1 AND 3),
    fitxer      TEXT    NOT NULL UNIQUE
);

-- Partides: cada partida té una cançó solució i un estat (RF-05).
CREATE TABLE IF NOT EXISTS partida (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    canco_id  INTEGER NOT NULL REFERENCES canco (id),
    estat     TEXT    NOT NULL DEFAULT 'en_curs'
              CHECK (estat IN ('en_curs', 'guanyada', 'perduda')),
    punts     INTEGER NOT NULL DEFAULT 0 CHECK (punts >= 0),
    creada    TEXT    NOT NULL,
    -- Filtres de la partida (v2.0, RF-20); nuls si no s'han aplicat.
    -- Si es canvien, cal reflectir-ho a COLUMNES_AFEGIDES de db.py (migració, RNF-07).
    filtre_genere      TEXT,
    filtre_decada      INTEGER,
    filtre_artista     TEXT,
    filtre_dificultat  INTEGER CHECK (filtre_dificultat BETWEEN 1 AND 3),
    -- Modes de joc (v3.0, RF-29, RF-31): el desplaçament va de 0 (inclòs) a 1 (exclòs).
    fragment_aleatori  INTEGER NOT NULL DEFAULT 0 CHECK (fragment_aleatori IN (0, 1)),
    desplacament       REAL    NOT NULL DEFAULT 0 CHECK (desplacament >= 0 AND desplacament < 1),
    rewind             INTEGER NOT NULL DEFAULT 0 CHECK (rewind IN (0, 1))
);

-- Intents d'una partida: com a màxim 5, numerats a partir d'1.
-- Un salt no té cançó de resposta.
CREATE TABLE IF NOT EXISTS intent (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    partida_id         INTEGER NOT NULL REFERENCES partida (id),
    numero             INTEGER NOT NULL CHECK (numero BETWEEN 1 AND 5),
    tipus              TEXT    NOT NULL CHECK (tipus IN ('resposta', 'salt')),
    canco_resposta_id  INTEGER REFERENCES canco (id),
    correcte           INTEGER NOT NULL DEFAULT 0 CHECK (correcte IN (0, 1)),
    UNIQUE (partida_id, numero),
    CHECK ((tipus = 'resposta') = (canco_resposta_id IS NOT NULL))
);

-- Pistes que el jugador ha demanat en una partida (v2.0, RF-24).
-- Cada tipus es pot demanar una sola vegada per partida.
CREATE TABLE IF NOT EXISTS pista_usada (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    partida_id  INTEGER NOT NULL REFERENCES partida (id),
    tipus       TEXT    NOT NULL CHECK (tipus IN ('any', 'album', 'artista')),
    UNIQUE (partida_id, tipus)
);
