from flask import Blueprint
participante_bp = Blueprint('participante', __name__, url_prefix='/pesquisa')
from app.blueprints.participante import routes
from app.blueprints.participante import questionario_routes
