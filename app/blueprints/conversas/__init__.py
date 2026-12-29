from flask import Blueprint


conversas_bp = Blueprint(
    "conversas",
    __name__,
    url_prefix="/conversas"
)


from app.blueprints.conversas import routes