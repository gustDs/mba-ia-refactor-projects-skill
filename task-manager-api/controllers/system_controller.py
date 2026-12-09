from datetime import datetime

from flask import current_app


def index():
    return {'message': 'Task Manager API', 'version': current_app.config['API_VERSION']}


def health():
    return {'status': 'ok', 'timestamp': str(datetime.now())}
