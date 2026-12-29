from flask import Blueprint


conversas_rh_bp = Blueprint(
    "conversas_rh",
    __name__,
    url_prefix="/conversas-rh"
)


from app.blueprints.conversas_rh import routes