import os
import secrets


class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)  # aleatória por boot se não definida
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    DATABASE_PATH = os.getenv("DATABASE_PATH", "loja.db")
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")  # None = rotas /admin desabilitadas
    APP_ENV = os.getenv("APP_ENV", "producao")
    API_VERSION = "1.0.0"
