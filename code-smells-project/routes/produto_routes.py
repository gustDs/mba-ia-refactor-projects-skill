from flask import Blueprint

from controllers import produto_controller as c

bp = Blueprint("produtos", __name__)
bp.get("/produtos")(c.listar_produtos)
bp.get("/produtos/busca")(c.buscar_produtos)
bp.get("/produtos/<int:produto_id>")(c.buscar_produto)
bp.post("/produtos")(c.criar_produto)
bp.put("/produtos/<int:produto_id>")(c.atualizar_produto)
bp.delete("/produtos/<int:produto_id>")(c.deletar_produto)
