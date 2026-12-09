from flask import Blueprint

from controllers import user_controller as c
from middlewares.auth import require_admin

user_bp = Blueprint('users', __name__)
user_bp.get('/users')(c.list_users)
user_bp.get('/users/<int:user_id>')(c.get_user)
user_bp.post('/users')(c.create_user)
user_bp.put('/users/<int:user_id>')(c.update_user)
user_bp.delete('/users/<int:user_id>')(require_admin(c.delete_user))
user_bp.get('/users/<int:user_id>/tasks')(c.get_user_tasks)
user_bp.post('/login')(c.login)
