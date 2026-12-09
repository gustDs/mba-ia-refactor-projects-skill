import logging

from flask import jsonify, request

from models import produto_model

log = logging.getLogger(__name__)


def listar_produtos():
    return jsonify({"dados": produto_model.listar(), "sucesso": True}), 200


def buscar_produto(produto_id):
    return jsonify({"dados": produto_model.buscar_por_id(produto_id), "sucesso": True}), 200


def buscar_produtos():
    resultados = produto_model.buscar(
        request.args.get("q", ""),
        request.args.get("categoria"),
        request.args.get("preco_min"),
        request.args.get("preco_max"),
    )
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    produto_id = produto_model.criar(request.get_json(silent=True))
    log.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    produto_model.atualizar(produto_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    produto_model.deletar(produto_id)
    log.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
