from flask import Blueprint

from controllers import pedido_controller as c

bp = Blueprint("pedidos", __name__)
bp.post("/pedidos")(c.criar_pedido)
bp.get("/pedidos")(c.listar_todos_pedidos)
bp.get("/pedidos/usuario/<int:usuario_id>")(c.listar_pedidos_usuario)
bp.put("/pedidos/<int:pedido_id>/status")(c.atualizar_status_pedido)
