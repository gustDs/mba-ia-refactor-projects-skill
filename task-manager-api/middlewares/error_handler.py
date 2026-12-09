import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from models.errors import AppError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        db.session.rollback()
        return jsonify({'error': err.message}), err.status

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):  # mantém 404/405/415 padrão do Flask
            return err
        db.session.rollback()
        log.exception('Erro não tratado')
        return jsonify({'error': 'Erro interno'}), 500
