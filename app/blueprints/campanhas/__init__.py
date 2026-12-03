from flask import Blueprint

campanhas_bp = Blueprint('campanhas', __name__, url_prefix='/campanhas')

from app.blueprints.campanhas import routes

from app.blueprints.campanhas import questionario_routes

from app.blueprints.campanhas import importacao_routes
from app.blueprints.campanhas import publicacao_routes
