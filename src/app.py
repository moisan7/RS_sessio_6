"""Aplicació Flask de Song in a Second: fàbrica `create_app` i punt d'entrada.

Ús: python src/app.py   (URL: http://127.0.0.1:5000)
"""

import random

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import cataleg
import db
import rutes
from models import ErrorJoc


def _resposta_error(missatge, codi):
    """Cos JSON uniforme dels errors de l'API (RNF-03)."""
    return jsonify({"error": missatge}), codi


def create_app(config=None):
    """Crea l'aplicació Flask.

    `config` permet substituir la base de dades, la carpeta d'àudio i el
    generador aleatori (`RNG`), de manera que els tests siguin deterministes.
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config.update(
        BASE_DADES=db.RUTA_BD,
        CARPETA_AUDIO=cataleg.CARPETA_AUDIO,
        RNG=random.Random(),
    )
    if config:
        app.config.update(config)

    db.inicialitzar(app.config["BASE_DADES"])
    app.register_blueprint(rutes.bp)
    app.teardown_appcontext(rutes.tancar_connexio)

    @app.errorhandler(ErrorJoc)
    def _error_joc(error):
        return _resposta_error(error.missatge, error.codi)

    @app.errorhandler(HTTPException)
    def _error_http(error):
        if request.path.startswith("/api/"):
            return _resposta_error(error.description, error.code)
        return error

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
