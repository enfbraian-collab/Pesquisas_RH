
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def variavel_obrigatoria(nome):
    valor = os.getenv(nome)

    if not valor:
        raise RuntimeError(
            f"Variável de ambiente obrigatória: {nome}"
        )

    return valor


CERTIFICADO = (
    BASE_DIR / variavel_obrigatoria("DB_SSLROOTCERT")
).resolve()

if not CERTIFICADO.is_file():
    raise FileNotFoundError(
        f"Certificado SSL não encontrado: {CERTIFICADO}"
    )


AMBIENTE = os.getenv("APP_ENV", "development").strip().lower()
if AMBIENTE not in {"development", "production"}:
    raise RuntimeError("APP_ENV deve ser development ou production")


class Config:

    APP_ENV = AMBIENTE

    SECRET_KEY = variavel_obrigatoria("SECRET_KEY")

    if APP_ENV == "production" and len(SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY deve ter pelo menos 32 caracteres em produção")

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="postgresql+psycopg",
        username=variavel_obrigatoria("DB_USER"),
        password=variavel_obrigatoria("DB_PASSWORD"),
        host=variavel_obrigatoria("DB_HOST"),
        port=int(os.getenv("DB_PORT", 5432)),
        database=variavel_obrigatoria("DB_NAME"),
        query={
            "sslmode": "verify-full",
            "sslrootcert": str(CERTIFICADO),
            "connect_timeout": "10"
        }
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": int(os.getenv("DB_POOL_SIZE", "3")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "2")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT", "15")),
        "hide_parameters": True
    }

    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    if APP_ENV == "production" and DEBUG:
        raise RuntimeError("DEBUG não pode estar ativo em produção")

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = APP_ENV == "production" or not DEBUG

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = APP_ENV == "production" or not DEBUG

    WTF_CSRF_ENABLED = True
