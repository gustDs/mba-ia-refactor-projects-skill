import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app)
    db.init_app(app)
    register_error_handlers(app)
    register_routes(app)
    with app.app_context():
        db.create_all()
    return app


app = create_app()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    app.run(debug=Settings.DEBUG, host=Settings.HOST, port=Settings.PORT)
