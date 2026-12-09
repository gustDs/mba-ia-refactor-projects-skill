import logging
import secrets

from flask import jsonify, request

from middlewares.auth import has_admin_token
from models.task import Task, USER_TASK_FIELDS
from models.user import User

log = logging.getLogger(__name__)


def list_users():
    return jsonify(User.list_with_task_counts()), 200


def get_user(user_id):
    user = User.get_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in Task.list_by_user(user_id)]
    return jsonify(data), 200


def create_user():
    user = User.create(request.get_json(silent=True), allow_privileged_role=has_admin_token())
    log.info('Usuário criado: %s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = User.get_or_404(user_id).update(request.get_json(silent=True), allow_privileged_role=has_admin_token())
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    User.get_or_404(user_id).delete()
    log.info('Usuário deletado: %s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    User.get_or_404(user_id)
    tasks = Task.list_by_user(user_id)
    return jsonify([task.to_dict(include_overdue=True, fields=USER_TASK_FIELDS) for task in tasks]), 200


def login():
    user = User.authenticate(request.get_json(silent=True))
    # ponytail: token opaco e não verificado por outras rotas; trocar por JWT/sessão quando houver auth real.
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': secrets.token_urlsafe(32),
    }), 200
