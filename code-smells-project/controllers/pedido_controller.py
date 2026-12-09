from flask import current_app, jsonify, request

from models import pedido_model


def _notificacoes():
    return current_app.extensions["notifications"]


def criar_pedido():
    dados = request.get_json(silent=True)
    resultado = pedido_model.criar(dados)
    _notificacoes().pedido_criado(resultado["pedido_id"], dados["usuario_id"])
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(), "sucesso": True}), 200


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar(usuario_id), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = pedido_model.atualizar_status(pedido_id, request.get_json(silent=True))
    _notificacoes().status_pedido_alterado(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
