import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database import connection
from middlewares.error_handler import register_error_handlers
from routes import register_routes
from services.notification_service import NotificationService


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app)
    connection.init_app(app)
    app.extensions["notifications"] = NotificationService()
    register_error_handlers(app)
    register_routes(app)
    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app.logger.info("Servidor iniciado em http://%s:%s", Settings.HOST, Settings.PORT)
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
