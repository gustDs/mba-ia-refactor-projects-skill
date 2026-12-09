import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import AppError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):  # mantém 404/405 padrão do Flask
            return err
        log.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno", "sucesso": False}), 500
