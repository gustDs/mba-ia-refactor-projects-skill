import logging

from flask import jsonify, request

from models.task import Task

log = logging.getLogger(__name__)


def list_tasks():
    tasks = Task.list_with_relations()
    return jsonify([task.to_dict(include_overdue=True, include_names=True) for task in tasks]), 200


def get_task(task_id):
    return jsonify(Task.get_or_404(task_id).to_dict(include_overdue=True)), 200


def create_task():
    task = Task.create(request.get_json(silent=True))
    log.info('Task criada: %s', task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = Task.get_or_404(task_id).update(request.get_json(silent=True))
    log.info('Task atualizada: %s', task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    Task.get_or_404(task_id).delete()
    log.info('Task deletada: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = Task.search(
        request.args.get('q', ''),
        request.args.get('status', ''),
        request.args.get('priority', ''),
        request.args.get('user_id', ''),
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    return jsonify(Task.stats()), 200
