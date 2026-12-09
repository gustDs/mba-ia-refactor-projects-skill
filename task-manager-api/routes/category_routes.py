from flask import Blueprint

from controllers import category_controller as c

category_bp = Blueprint('categories', __name__)
category_bp.get('/categories')(c.list_categories)
category_bp.post('/categories')(c.create_category)
category_bp.put('/categories/<int:category_id>')(c.update_category)
category_bp.delete('/categories/<int:category_id>')(c.delete_category)
