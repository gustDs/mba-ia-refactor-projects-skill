from flask import Blueprint

from controllers import report_controller as c

report_bp = Blueprint('reports', __name__)
report_bp.get('/reports/summary')(c.summary_report)
report_bp.get('/reports/user/<int:user_id>')(c.user_report)
