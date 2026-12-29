
from flask import (
    jsonify,
    render_template,
    request,
    current_app
)

from sqlalchemy.exc import DBAPIError

from werkzeug.exceptions import HTTPException

from app.database import db

from app.utils.decorators import perfis_permitidos

from app.services.conversa_rh_service import (
    ConversaRHService
)

from app.blueprints.conversas_rh import (
    conversas_rh_bp
)


rh_required = perfis_permitidos(
    "ROOT",
    "GESTOR_RH",
    "ANALISTA"
)


# ==========================================
# TRATAMENTO DE ERROS
# ==========================================

@conversas_rh_bp.errorhandler(HTTPException)
def tratar_erro_http(erro):

    return jsonify({
        "sucesso": False,
        "mensagem": erro.description
    }), erro.code


@conversas_rh_bp.errorhandler(DBAPIError)
def tratar_erro_banco(erro):

    db.session.rollback()

    codigo = getattr(
        erro.orig,
        "sqlstate",
        None
    )

    if codigo == "42501":

        return jsonify({
            "sucesso": False,
            "mensagem": "Acesso nÃ£o autorizado."
        }), 403

    if codigo in {
        "P0001",
        "22023",
        "22P02"
    }:

        return jsonify({
            "sucesso": False,
            "mensagem": "NÃ£o foi possÃ­vel processar a solicitaÃ§Ã£o."
        }), 400

    current_app.logger.error(
        "Erro no painel de conversas RH. SQLSTATE: %s",
        codigo
    )

    return jsonify({
        "sucesso": False,
        "mensagem": "Erro interno do sistema."
    }), 500


# ==========================================
# DASHBOARD ADMINISTRATIVO
# ==========================================

@conversas_rh_bp.get("/")
@rh_required
def dashboard():

    id_campanha = request.args.get("campanha")

    dados = ConversaRHService.dashboard(
        id_campanha
    )

    return render_template(
        "conversas_rh/dashboard.html",
        **dados
    )


# ==========================================
# API DE INDICADORES
# ==========================================

@conversas_rh_bp.get("/api/dashboard")
@rh_required
def dashboard_api():

    id_campanha = request.args.get("campanha")

    dados = ConversaRHService.dashboard(
        id_campanha
    )

    return jsonify({
        "sucesso": True,
        **dados
    })

