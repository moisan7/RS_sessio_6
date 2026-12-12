"""Rutes HTTP de Song in a Second: API JSON de la partida (RF-05, RF-15, RF-16).

Aquest mòdul només tradueix HTTP; les regles són a `joc.py` i l'SQL a `db.py`.
"""

from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint, current_app, g, jsonify, redirect, render_template, request,
    send_from_directory, url_for,
)

import db
import joc
from models import ErrorJoc

bp = Blueprint("joc", __name__)

TIPUS_MIME = {".mp3": "audio/mpeg", ".m4a": "audio/mp4"}


def connexio():
    """Retorna la connexió a la base de dades de la petició actual."""
    if "connexio" not in g:
        g.connexio = db.connectar(current_app.config["BASE_DADES"])
    return g.connexio


def tancar_connexio(_error=None):
    """Tanca la connexió de la petició en acabar-la."""
    obertes = g.pop("connexio", None)
    if obertes is not None:
        obertes.close()


def partida_o_404(partida_id):
    """Retorna la partida o llança l'error 404 de RF-15."""
    partida = db.obtenir_partida(connexio(), partida_id)
    if partida is None:
        raise ErrorJoc(f"Error: no existeix cap partida amb ID {partida_id}.", 404)
    return partida


def serialitzar_canco(fila):
    """Dades de la cançó que es revelen en acabar la partida (RF-16)."""
    return {
        "titol": fila["titol"],
        "artista": fila["artista"],
        "album": fila["album"],
        "any": fila["any"],
    }


def filtres_de_partida(partida):
    """Filtres amb què es va crear la partida, en el format de `joc.validar_filtres`."""
    return {camp: partida[f"filtre_{camp}"] for camp in joc.CAMPS_FILTRE}


def valors_de_pistes(solucio, tipus_demanats):
    """Pistes ja demanades amb el valor de la cançó solució que revelen (RF-24)."""
    return [{"tipus": tipus, "valor": solucio[tipus]} for tipus in tipus_demanats]


def serialitzar_partida(partida, intents):
    """Estat públic d'una partida (RF-16, RNF-05).

    La cançó solució només s'inclou quan la partida ja no és en curs; abans,
    només es revelen els valors de les pistes que el jugador ha demanat.
    """
    en_curs = partida["estat"] == joc.ESTAT_EN_CURS
    consumits = len(intents)
    solucio = db.obtenir_canco(connexio(), partida["canco_id"])
    tipus_demanats = db.pistes_de_partida(connexio(), partida["id"])
    filtres = filtres_de_partida(partida)
    cos = {
        "id": partida["id"],
        "estat": partida["estat"],
        "punts": partida["punts"],
        "intents_restants": joc.MAX_INTENTS - consumits,
        "durada_actual": joc.durada_fragment(consumits + 1) if en_curs else None,
        "punts_possibles": (
            joc.punts_intent(consumits + 1, len(tipus_demanats)) if en_curs else None
        ),
        "filtres": filtres,
        "fragment_aleatori": bool(partida["fragment_aleatori"]),
        "rewind": bool(partida["rewind"]),
        "desplacament": partida["desplacament"],
        "pistes": valors_de_pistes(solucio, tipus_demanats),
        "pistes_disponibles": (
            joc.pistes_disponibles(tipus_demanats, filtres) if en_curs else []
        ),
        "intents": [
            {
                "numero": intent["numero"],
                "tipus": intent["tipus"],
                "correcte": bool(intent["correcte"]),
                "titol": intent["titol"],
                "artista": intent["artista"],
            }
            for intent in intents
        ],
    }
    if not en_curs:
        cos["canco"] = serialitzar_canco(solucio)
    return cos


@bp.post("/api/partides")
def crear_partida():
    """Crea una partida amb una cançó aleatòria, filtrada si cal (RF-05, RF-20..RF-22)."""
    cos_peticio = request.get_json(silent=True)
    filtres = joc.validar_filtres(cos_peticio)
    modes = joc.validar_modes(cos_peticio)
    if not db.ids_cancons(connexio()):
        raise ErrorJoc("Error: el catàleg està buit.", 409)
    candidates = joc.filtrar_cancons(db.cancons_per_filtrar(connexio()), filtres)
    if not candidates:
        raise ErrorJoc("Error: cap cançó coincideix amb els filtres.", 409)
    rng = current_app.config["RNG"]
    canco_id = rng.choice(candidates)["id"]
    desplacament = joc.desplacament_fragment(modes, rng)
    creada = datetime.now().isoformat(timespec="seconds")
    partida_id = db.crear_partida(connexio(), canco_id, creada, filtres, modes, desplacament)
    partida = db.obtenir_partida(connexio(), partida_id)
    cos = serialitzar_partida(partida, [])
    return jsonify({
        camp: cos[camp]
        for camp in ("id", "estat", "intents_restants", "durada_actual", "punts_possibles")
    }), 201


@bp.get("/api/partides/<int:partida_id>")
def consultar_partida(partida_id):
    """Retorna l'estat de la partida, sense la solució si és en curs (RF-16)."""
    partida = partida_o_404(partida_id)
    intents = db.intents_de_partida(connexio(), partida_id)
    return jsonify(serialitzar_partida(partida, intents))


@bp.get("/api/partides/<int:partida_id>/audio")
def audio_partida(partida_id):
    """Serveix l'àudio de la cançó solució sense revelar-ne el nom (RF-06).

    No s'envia cap nom de fitxer ni cap capçalera `Content-Disposition`; el
    reproductor del navegador només talla el fragment de la durada vigent.
    """
    partida = partida_o_404(partida_id)
    solucio = db.obtenir_canco(connexio(), partida["canco_id"])
    extensio = Path(solucio["fitxer"]).suffix.lower()
    resposta = send_from_directory(
        current_app.config["CARPETA_AUDIO"],
        solucio["fitxer"],
        mimetype=TIPUS_MIME[extensio],
    )
    # Flask hi afegeix `Content-Disposition: filename=...`, que delataria la cançó.
    resposta.headers.pop("Content-Disposition", None)
    return resposta


def partida_en_curs(partida_id):
    """Retorna la partida si és en curs; si no, llança 404 o 409 (RF-14, RF-15)."""
    partida = partida_o_404(partida_id)
    if partida["estat"] != joc.ESTAT_EN_CURS:
        raise ErrorJoc("Error: la partida ja ha acabat.", 409)
    return partida


def registrar_intent(partida, resposta_id):
    """Avalua un intent (resposta o salt) i desa el resultat (RF-09..RF-12).

    `resposta_id` és l'ID de la cançó enviada o None si és un salt.
    Retorna el cos JSON comú a les respostes de `intents` i `salts`.
    """
    if resposta_id is not None and db.obtenir_canco(connexio(), resposta_id) is None:
        raise ErrorJoc(f"Error: no existeix cap cançó amb ID {resposta_id}.", 400)

    consumits = len(db.intents_de_partida(connexio(), partida["id"]))
    pistes_usades = len(db.pistes_de_partida(connexio(), partida["id"]))
    resultat = joc.avaluar_intent(
        partida["canco_id"], resposta_id, consumits, pistes_usades
    )
    db.desar_intent(
        connexio(), partida["id"], consumits + 1, resposta_id,
        resultat.correcte, resultat.estat, resultat.punts,
    )

    cos = {
        "estat": resultat.estat,
        "intents_restants": resultat.intents_restants,
        "durada_actual": resultat.durada_actual,
        "punts": resultat.punts,
    }
    if resultat.estat != joc.ESTAT_EN_CURS:
        solucio = db.obtenir_canco(connexio(), partida["canco_id"])
        cos["canco"] = serialitzar_canco(solucio)
    return cos


@bp.post("/api/partides/<int:partida_id>/intents")
def enviar_intent(partida_id):
    """Rep la cançó que el jugador proposa com a resposta (RF-09, RF-10, RF-17)."""
    partida = partida_en_curs(partida_id)

    cos_peticio = request.get_json(silent=True)
    canco_id = cos_peticio.get("canco_id") if isinstance(cos_peticio, dict) else None
    if isinstance(canco_id, bool) or not isinstance(canco_id, int):
        raise ErrorJoc("Error: cal indicar el canco_id (enter).", 400)

    cos = registrar_intent(partida, canco_id)
    return jsonify({"correcte": cos["estat"] == joc.ESTAT_GUANYADA, **cos})


@bp.post("/api/partides/<int:partida_id>/salts")
def saltar_torn(partida_id):
    """Consumeix un intent sense resposta (RF-11)."""
    return jsonify(registrar_intent(partida_en_curs(partida_id), None))


@bp.post("/api/partides/<int:partida_id>/pistes")
def demanar_pista(partida_id):
    """Revela una dada de la solució a canvi de 100 punts (RF-24, RF-25, RF-26).

    Demanar una pista ja demanada retorna el mateix valor sense cost nou.
    """
    partida = partida_en_curs(partida_id)
    cos_peticio = request.get_json(silent=True)
    tipus = cos_peticio.get("tipus") if isinstance(cos_peticio, dict) else None
    if tipus not in joc.TIPUS_PISTES:
        raise ErrorJoc("Error: tipus de pista invàlid.", 400)

    demanades = db.pistes_de_partida(connexio(), partida_id)
    if tipus not in demanades:
        if tipus not in joc.pistes_disponibles(demanades, filtres_de_partida(partida)):
            raise ErrorJoc(
                "Error: la pista de l'artista no està disponible amb el filtre d'artista.",
                409,
            )
        db.desar_pista(connexio(), partida_id, tipus)
        demanades.append(tipus)

    solucio = db.obtenir_canco(connexio(), partida["canco_id"])
    consumits = len(db.intents_de_partida(connexio(), partida_id))
    return jsonify({
        "tipus": tipus,
        "valor": solucio[tipus],
        "punts_possibles": joc.punts_intent(consumits + 1, len(demanades)),
    })


@bp.get("/api/cancons")
def cercar_cancons():
    """Suggeriments de cançons per títol o artista (RF-08)."""
    text = request.args.get("q", "")
    suggeriments = joc.cercar_cancons(db.titols_i_artistes(connexio()), text)
    return jsonify([
        {"id": canco["id"], "titol": canco["titol"], "artista": canco["artista"]}
        for canco in suggeriments
    ])


@bp.get("/api/filtres")
def llistar_filtres():
    """Filtres que el catàleg permet aplicar en crear una partida (RF-23)."""
    return jsonify(joc.opcions_de_filtres(db.valors_de_filtres(connexio())))


@bp.get("/")
def inici():
    """Pàgina d'inici amb la pantalla de joc, que el navegador mostra en crear la partida (RF-18)."""
    intents = range(1, joc.MAX_INTENTS + 1)
    return render_template(
        "inici.html",
        durades=[joc.durada_fragment(n) for n in intents],
        punts=[joc.punts_intent(n) for n in intents],
        nivells=joc.NIVELLS.items(),
        cost_pista=joc.COST_PISTA,
    )


@bp.get("/resultat/<int:partida_id>")
def resultat(partida_id):
    """Pantalla de resultat d'una partida acabada (RF-19).

    Una partida inexistent porta a l'inici i una partida en curs, de nou al joc.
    """
    partida = db.obtenir_partida(connexio(), partida_id)
    if partida is None:
        return redirect(url_for("joc.inici"))
    if partida["estat"] == joc.ESTAT_EN_CURS:
        return redirect(url_for("joc.inici") + f"#partida={partida_id}")
    return render_template(
        "resultat.html",
        partida=partida,
        canco=db.obtenir_canco(connexio(), partida["canco_id"]),
        intents_fets=len(db.intents_de_partida(connexio(), partida_id)),
        max_intents=joc.MAX_INTENTS,
        pistes_usades=len(db.pistes_de_partida(connexio(), partida_id)),
        cost_pista=joc.COST_PISTA,
    )
