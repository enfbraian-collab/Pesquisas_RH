from flask import Blueprint
tokens_bp = Blueprint('tokens', __name__, url_prefix='/admin/tokens')
from app.blueprints.tokens import routes
