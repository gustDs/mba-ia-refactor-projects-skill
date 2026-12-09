from flask import Blueprint

from controllers import task_controller as c

task_bp = Blueprint('tasks', __name__)
task_bp.get('/tasks')(c.list_tasks)
task_bp.get('/tasks/search')(c.search_tasks)
task_bp.get('/tasks/stats')(c.task_stats)
task_bp.get('/tasks/<int:task_id>')(c.get_task)
task_bp.post('/tasks')(c.create_task)
task_bp.put('/tasks/<int:task_id>')(c.update_task)
task_bp.delete('/tasks/<int:task_id>')(c.delete_task)
