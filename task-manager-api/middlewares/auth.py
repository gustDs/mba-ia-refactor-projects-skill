import hmac
from functools import wraps

from flask import current_app, request

from models.errors import ForbiddenError


def has_admin_token():
    expected = current_app.config.get('ADMIN_TOKEN')
    received = request.headers.get('X-Admin-Token', '')
    return bool(expected) and hmac.compare_digest(received, expected)


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not has_admin_token():
            raise ForbiddenError('Acesso administrativo requerido')
        return fn(*args, **kwargs)
    return wrapper
