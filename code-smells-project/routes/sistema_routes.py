from flask import Blueprint

from controllers import sistema_controller as c
from middlewares.auth import require_admin

bp = Blueprint("sistema", __name__)
bp.get("/")(c.index)
bp.get("/health")(c.health_check)
bp.post("/admin/reset-db")(require_admin(c.reset_database))
bp.post("/admin/query")(c.executar_query)
