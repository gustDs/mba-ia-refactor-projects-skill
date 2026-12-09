import logging

from flask import jsonify, request

from models import usuario_model

log = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    return jsonify({"dados": usuario_model.buscar_por_id(usuario_id), "sucesso": True}), 200


def criar_usuario():
    usuario_id = usuario_model.criar(request.get_json(silent=True))
    log.info("Usuário criado com ID %s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    usuario = usuario_model.autenticar(request.get_json(silent=True))
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
