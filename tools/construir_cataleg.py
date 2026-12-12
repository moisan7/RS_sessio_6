"""Genera `data/cataleg.csv` a partir del full del grup i dels àudios (RF-02).

El full del grup (`data/font_cataleg.csv`) porta cançó, artista, àlbum, any, dècada,
gènere i nivell. L'aplicació necessita a més el fitxer d'àudio, que es busca a
`media/cancons/` pel títol. Si el full no porta l'àlbum o l'any d'una cançó, l'àlbum
es llegeix de les etiquetes del fitxer M4A i l'any ve de `data/anys_originals.csv`
(si existeix) o, si no hi és, de l'etiqueta de l'àudio quan cau dins de la dècada.

Ús: python tools/construir_cataleg.py
"""

import csv
import os
import re
import struct
import sys
import unicodedata
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
FONT = ARREL / "data" / "font_cataleg.csv"
ANYS = ARREL / "data" / "anys_originals.csv"
AUDIO = ARREL / "media" / "cancons"
SORTIDA = ARREL / "data" / "cataleg.csv"

CAPCALERA = ("titol", "artista", "album", "any", "genere", "dificultat", "fitxer")
NIVELLS = {"recopilatori": 1, "oient fidel": 2, "b-sides": 3}
SOROLL = {
    "remastered", "mix", "mono", "visualiser", "lyric", "video", "official", "audio",
    "the", "with", "emotions", "1",
}


def normalitzar(text):
    """Minúscules, sense accents ni puntuació (apòstrofs inclosos)."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _atoms(fitxer, inici, final):
    posicio = inici
    while posicio + 8 <= final:
        fitxer.seek(posicio)
        mida, tipus = struct.unpack(">I4s", fitxer.read(8))
        if mida == 1:
            mida = struct.unpack(">Q", fitxer.read(8))[0]
        if mida < 8:
            return
        yield tipus, posicio, posicio + mida
        posicio += mida


def _baixar(fitxer, inici, final, ruta, salt=0):
    """Segueix `ruta` (llista de tipus d'àtom) i retorna el rang de l'últim."""
    for tipus, s, e in _atoms(fitxer, inici, final):
        if tipus == ruta[0]:
            inici_fill = s + 8 + (4 if tipus == b"meta" else 0)
            if len(ruta) == 1:
                return inici_fill, e
            trobat = _baixar(fitxer, inici_fill, e, ruta[1:])
            if trobat:
                return trobat
    return None


def etiquetes_m4a(ruta):
    """Diccionari d'etiquetes iTunes d'un M4A (`©alb`, `©day`...); buit si no en té."""
    etiquetes = {}
    try:
        with open(ruta, "rb") as fitxer:
            rang = _baixar(fitxer, 0, os.path.getsize(ruta), [b"moov", b"udta", b"meta", b"ilst"])
            if not rang:
                return etiquetes
            for tipus, s, e in _atoms(fitxer, *rang):
                for subtipus, s2, e2 in _atoms(fitxer, s + 8, e):
                    if subtipus == b"data":
                        fitxer.seek(s2 + 16)
                        valor = fitxer.read(e2 - s2 - 16).decode("utf-8", "replace")
                        etiquetes[tipus.decode("latin1")] = valor
    except (OSError, struct.error):
        return {}
    return etiquetes


def netejar_album(album):
    """Treu «(Remastered 2009)» i similars del final del títol d'un àlbum."""
    return re.sub(r"\s*\((?:Deluxe|Remastered)[^)]*\)\s*$", "", album).strip()


def _resta_del_nom(fitxer, artista):
    """Nom del fitxer sense extensió, artista ni paraules de «soroll», normalitzat."""
    nom = normalitzar(os.path.splitext(fitxer)[0])
    return nom.replace(normalitzar(artista), " ").strip()


def triar_fitxer(titol, artista, fitxers):
    """Fitxer d'àudio que correspon a la cançó, o `None` si no n'hi ha cap.

    Un fitxer coincideix si, un cop tret l'artista, comença pel títol i la resta
    només són paraules de soroll («Remastered 2009», «2026 Mix»...). Si en
    coincideixen diversos es prefereix el M4A «Remastered 2009» sense còpia «(1)».
    """
    clau = normalitzar(titol)
    candidats = []
    for fitxer in fitxers:
        resta = _resta_del_nom(fitxer, artista)
        if not (resta == clau or resta.startswith(clau + " ") or resta.endswith(" " + clau)):
            continue
        sobrant = resta.replace(clau, " ", 1).split()
        if all(paraula in SOROLL or re.fullmatch(r"(19|20)[0-9]{2}", paraula) for paraula in sobrant):
            candidats.append(fitxer)
    if not candidats:
        return None
    return sorted(
        candidats,
        key=lambda f: ("(1)" in f, not f.lower().endswith(".m4a"), "2009" not in f, f),
    )[0]


def decada_a_any(decada):
    """`60s` → 1960, `2000s` → 2000."""
    inici = int(decada.rstrip("s"))
    return inici + 1900 if inici < 100 else inici


def any_de(titol, artista, decada, any_etiqueta, anys_originals):
    """Any de la cançó i, si no es pot saber de manera fiable, `None`.

    Mana la taula d'anys originals; si no, l'etiqueta de l'àudio, però només
    quan cau dins de la dècada del full (les reedicions solen dir l'any de la reedició).
    """
    clau = (normalitzar(titol), normalitzar(artista))
    if clau in anys_originals:
        return anys_originals[clau]
    if any_etiqueta and any_etiqueta.isdigit():
        inici = decada_a_any(decada)
        if inici <= int(any_etiqueta) < inici + 10:
            return int(any_etiqueta)
    return None


def llegir_anys(ruta=ANYS):
    anys = {}
    if ruta.is_file():
        with open(ruta, encoding="utf-8", newline="") as fitxer:
            for fila in csv.DictReader(fitxer):
                anys[(normalitzar(fila["titol"]), normalitzar(fila["artista"]))] = int(fila["any"])
    return anys


def construir(font=FONT, audio=AUDIO, anys=None):
    """Retorna `(files, avisos)`: les files del catàleg i els problemes trobats."""
    anys = llegir_anys() if anys is None else anys
    fitxers = sorted(f for f in os.listdir(audio) if f.lower().endswith((".m4a", ".mp3")))
    files, avisos = [], []
    with open(font, encoding="utf-8-sig", newline="") as origen:
        for fila in csv.DictReader(origen):
            titol, artista = fila["Cançó"].strip(), fila["Artista"].strip()
            fitxer = triar_fitxer(titol, artista, fitxers)
            if fitxer is None:
                avisos.append(f"sense àudio: {titol} ({artista})")
                continue
            etiquetes = etiquetes_m4a(audio / fitxer) if fitxer.lower().endswith(".m4a") else {}
            any_full = (fila.get("Any") or "").strip()
            any_cancio = (
                int(any_full)
                if any_full.isdigit()
                else any_de(
                    titol, artista, fila["Dècada"], etiquetes.get("\xa9day", "")[:4], anys
                )
            )
            if any_cancio is None:
                avisos.append(f"sense any: {titol} ({artista})")
                continue
            nivell = NIVELLS[fila["Dificultat"].strip().lower()]
            album = (fila.get("Àlbum") or "").strip() or (
                netejar_album(etiquetes.get("\xa9alb", "")) or "Single"
            )
            files.append((titol, artista, album, any_cancio, fila["Gènere"].strip(), nivell, fitxer))
    return files, avisos


def main():
    files, avisos = construir(audio=AUDIO)
    with open(SORTIDA, "w", encoding="utf-8", newline="") as sortida:
        escriptor = csv.writer(sortida)
        escriptor.writerow(CAPCALERA)
        escriptor.writerows(files)
    print(f"{len(files)} cançons escrites a {SORTIDA}")
    for avis in avisos:
        print("AVÍS", avis, file=sys.stderr)
    return 1 if avisos else 0


if __name__ == "__main__":
    sys.exit(main())
