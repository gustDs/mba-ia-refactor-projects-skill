import logging

from flask import current_app, jsonify

from database.connection import reset_db
from models import relatorio_model
from models.errors import ForbiddenError

log = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": current_app.config["API_VERSION"],
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": relatorio_model.contagens(),
        "versao": current_app.config["API_VERSION"],
        "ambiente": current_app.config["APP_ENV"],
    }), 200


def reset_database():
    reset_db()
    log.warning("Banco de dados resetado via /admin/reset-db")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    raise ForbiddenError("Execução de SQL arbitrário desabilitada")
