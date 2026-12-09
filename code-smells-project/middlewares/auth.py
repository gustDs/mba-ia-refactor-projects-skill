import hmac
from functools import wraps

from flask import current_app, request

from models.errors import ForbiddenError


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN")
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido, esperado):
            raise ForbiddenError("Acesso administrativo requerido")
        return fn(*args, **kwargs)
    return wrapper
