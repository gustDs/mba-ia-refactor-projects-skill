from flask import Blueprint

from controllers import relatorio_controller as c

bp = Blueprint("relatorios", __name__)
bp.get("/relatorios/vendas")(c.relatorio_vendas)
