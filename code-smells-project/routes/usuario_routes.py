from flask import Blueprint

from controllers import usuario_controller as c

bp = Blueprint("usuarios", __name__)
bp.get("/usuarios")(c.listar_usuarios)
bp.get("/usuarios/<int:usuario_id>")(c.buscar_usuario)
bp.post("/usuarios")(c.criar_usuario)
bp.post("/login")(c.login)
