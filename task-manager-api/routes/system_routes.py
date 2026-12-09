from flask import Blueprint

from controllers import system_controller as c

system_bp = Blueprint('system', __name__)
system_bp.get('/')(c.index)
system_bp.get('/health')(c.health)
