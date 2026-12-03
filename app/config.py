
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


class Config:

    SECRET_KEY = variavel_obrigatoria("SECRET_KEY")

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
        "pool_size": 3,
        "max_overflow": 2,
        "pool_timeout": 15
    }

    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = not DEBUG

    WTF_CSRF_ENABLED = True
