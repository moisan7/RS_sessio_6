"""Càrrega del catàleg de cançons des de `data/cataleg.csv` (RF-02, RF-03, RF-04).

Ús: python src/cataleg.py carregar
"""

import argparse
import csv
import io
import re
import sys
from pathlib import Path

import db
from models import ErrorCataleg

CAMPS = ("titol", "artista", "album", "any", "genere", "dificultat", "fitxer")
EXTENSIONS_AUDIO = (".mp3", ".m4a")
RUTA_CSV = db.ARREL / "data" / "cataleg.csv"
CARPETA_AUDIO = db.ARREL / "media" / "cancons"


def _fila_invalida(numero, camp):
    return ErrorCataleg(f"Error: fila {numero} invàlida ({camp}).")


def _detectar_separador(text):
    """Retorna `;` si la capçalera en conté més que comes, i `,` en cas contrari."""
    capcalera = text.splitlines()[0] if text else ""
    return ";" if capcalera.count(";") > capcalera.count(",") else ","


def _validar_fila(numero, fila, carpeta_audio, fitxers_vists):
    """Valida una fila del CSV i la retorna com a diccionari (RF-03, RF-04)."""
    valors = {camp: (fila.get(camp) or "").strip() for camp in CAMPS}
    for camp in CAMPS:
        if not valors[camp]:
            raise _fila_invalida(numero, camp)

    if not re.fullmatch(r"[0-9]+", valors["any"]):
        raise _fila_invalida(numero, "any")
    if valors["dificultat"] not in ("1", "2", "3"):
        raise _fila_invalida(numero, "dificultat")

    fitxer = valors["fitxer"]
    es_nom_simple = Path(fitxer).name == fitxer
    if not es_nom_simple or Path(fitxer).suffix.lower() not in EXTENSIONS_AUDIO:
        raise _fila_invalida(numero, "fitxer")
    if fitxer in fitxers_vists:
        raise _fila_invalida(numero, "fitxer")
    if not (Path(carpeta_audio) / fitxer).is_file():
        raise ErrorCataleg(
            f"Error: fitxer d'àudio inexistent: {fitxer} (fila {numero})."
        )

    valors["any"] = int(valors["any"])
    valors["dificultat"] = int(valors["dificultat"])
    return valors


def llegir_cataleg(ruta_csv=RUTA_CSV, carpeta_audio=CARPETA_AUDIO):
    """Llegeix i valida tot el CSV; retorna la llista de cançons (RF-02).

    Llança `ErrorCataleg` a la primera fila invàlida. No toca la base de dades.
    """
    try:
        text = Path(ruta_csv).read_text(encoding="utf-8-sig")
    except FileNotFoundError as error:
        raise ErrorCataleg(f"Error: no existeix el fitxer {ruta_csv}.") from error

    lector = csv.DictReader(
        io.StringIO(text, newline=""), delimiter=_detectar_separador(text)
    )
    cancons = []
    fitxers_vists = set()
    # La fila 1 és la capçalera: la primera cançó és la fila 2.
    for numero, fila in enumerate(lector, start=2):
        canco = _validar_fila(numero, fila, carpeta_audio, fitxers_vists)
        fitxers_vists.add(canco["fitxer"])
        cancons.append(canco)
    return cancons


def carregar_cataleg(ruta_bd=db.RUTA_BD, ruta_csv=RUTA_CSV, carpeta_audio=CARPETA_AUDIO):
    """Substitueix el catàleg de la base de dades pel del CSV (RF-02).

    El CSV es valida sencer abans d'escriure res, de manera que un error
    no modifica la base de dades (RF-03, RF-04). Retorna el nombre de cançons.
    """
    cancons = llegir_cataleg(ruta_csv, carpeta_audio)
    db.inicialitzar(ruta_bd)
    connexio = db.connectar(ruta_bd)
    try:
        db.substituir_cataleg(connexio, cancons)
    finally:
        connexio.close()
    return len(cancons)


def main(arguments=None):
    """Punt d'entrada de la línia de comandes; retorna el codi de sortida."""
    analitzador = argparse.ArgumentParser(description="Gestió del catàleg de cançons.")
    ordres = analitzador.add_subparsers(dest="ordre", required=True)
    carregar = ordres.add_parser("carregar", help="carrega data/cataleg.csv a la BD")
    carregar.add_argument("--csv", default=RUTA_CSV, help="fitxer CSV d'origen")
    carregar.add_argument("--audio", default=CARPETA_AUDIO, help="carpeta dels àudios")
    carregar.add_argument("--bd", default=db.RUTA_BD, help="base de dades de destí")
    opcions = analitzador.parse_args(arguments)

    try:
        total = carregar_cataleg(opcions.bd, opcions.csv, opcions.audio)
    except ErrorCataleg as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Catàleg carregat: {total} cançons.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
