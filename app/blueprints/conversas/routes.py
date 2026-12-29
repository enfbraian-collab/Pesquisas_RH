
from flask import (
    jsonify,
    request,
    render_template
)

from sqlalchemy.exc import DBAPIError

from werkzeug.exceptions import (
    HTTPException,
    BadRequest
)

from app.database import db

from app.blueprints.conversas import conversas_bp

from app.utils.decorators import perfis_permitidos

from app.services.conversa_service import (
    ConversaService
)


lider_required = perfis_permitidos("LIDER")


# ==========================================
# TRATAMENTO DE ERROS
# ==========================================

@conversas_bp.errorhandler(HTTPException)
def tratar_erro_http(erro):

    return jsonify({
        "sucesso": False,
        "mensagem": erro.description
    }), erro.code


@conversas_bp.errorhandler(DBAPIError)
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
            "mensagem": "Acesso não autorizado."
        }), 403

    if codigo in {
        "P0001",
        "23514",
        "23505",
        "23503",
        "22023",
        "22P02"
    }:
        return jsonify({
            "sucesso": False,
            "mensagem": (
                "Operação não permitida. "
                "Verifique os dados e a situação do registro."
            )
        }), 400

    return jsonify({
        "sucesso": False,
        "mensagem": "Não foi possível concluir a operação."
    }), 500


def obter_json():

    dados = request.get_json()

    if not isinstance(dados, dict):
        raise BadRequest("Dados inválidos.")

    return dados


# ==========================================
# DASHBOARD DO LIDER - INTERFACE HTML
# ==========================================

@conversas_bp.get("/")
@lider_required
def dashboard():

    dados = ConversaService.dashboard()

    return render_template(
        "conversas/dashboard.html",
        **dados
    )


# ==========================================
# DASHBOARD DO LIDER - API
# ==========================================

@conversas_bp.get("/api/dashboard")
@lider_required
def dashboard_api():

    dados = ConversaService.dashboard()

    return jsonify({
        "sucesso": True,
        "dados": dados
    })


# ==========================================
# INICIAR CONVERSA
# ==========================================

@conversas_bp.post("/api/iniciar")
@lider_required
def iniciar():

    dados = obter_json()

    id_conversa = ConversaService.iniciar_conversa(
        dados.get("id_campanha"),
        dados.get("id_colaborador")
    )

    return jsonify({
        "sucesso": True,
        "id_conversa": id_conversa
    })


# ==========================================
# CARREGAR QUESTIONARIO
# ==========================================

@conversas_bp.get(
    "/api/<int:id_conversa>/questionario"
)
@lider_required
def carregar_questionario(id_conversa):

    dados = ConversaService.carregar_questionario(
        id_conversa
    )

    return jsonify({
        "sucesso": True,
        "dados": dados
    })


# ==========================================
# SALVAR RESPOSTA
# ==========================================

@conversas_bp.post(
    "/api/<int:id_conversa>/respostas"
)
@lider_required
def salvar_resposta(id_conversa):

    dados = obter_json()

    if "valor" not in dados:
        raise BadRequest(
            "Valor da resposta não informado."
        )

    respondidas = ConversaService.salvar_resposta(
        id_conversa,
        dados.get("id_pergunta"),
        dados["valor"]
    )

    return jsonify({
        "sucesso": True,
        "respondidas": respondidas
    })


# ==========================================
# NAVEGACAO ENTRE PAGINAS
# ==========================================

@conversas_bp.post(
    "/api/<int:id_conversa>/navegar"
)
@lider_required
def navegar(id_conversa):

    dados = obter_json()

    pagina = ConversaService.navegar_questionario(
        id_conversa,
        dados.get("pagina")
    )

    return jsonify({
        "sucesso": True,
        "pagina": pagina
    })


# ==========================================
# FINALIZAR CONVERSA
# ==========================================

@conversas_bp.post(
    "/api/<int:id_conversa>/finalizar"
)
@lider_required
def finalizar(id_conversa):

    resultado = ConversaService.finalizar_conversa(
        id_conversa
    )

    return jsonify({
        "sucesso": bool(resultado)
    })


# ==========================================
# HISTORICO DO COLABORADOR
# ==========================================

@conversas_bp.get(
    "/api/colaboradores/<int:id_colaborador>/historico"
)
@lider_required
def historico(id_colaborador):

    dados = ConversaService.historico_colaborador(
        id_colaborador
    )

    return jsonify({
        "sucesso": True,
        "dados": dados
    })


# ==========================================
# ACOMPANHAMENTO DA CONVERSA
# ==========================================

@conversas_bp.post(
    "/api/<int:id_conversa>/acompanhamento"
)
@lider_required
def acompanhamento(id_conversa):

    dados = obter_json()

    if not {
        "sinal_atencao",
        "proxima_conversa"
    }.issubset(dados):

        raise BadRequest(
            "Dados de acompanhamento incompletos."
        )

    resultado = ConversaService.atualizar_acompanhamento(
        id_conversa,
        dados["sinal_atencao"],
        dados["proxima_conversa"]
    )

    return jsonify({
        "sucesso": bool(resultado)
    })


# ==========================================
# CRIAR PLANO DE ACAO
# ==========================================

@conversas_bp.post(
    "/api/<int:id_conversa>/planos"
)
@lider_required
def criar_plano(id_conversa):

    dados = obter_json()

    id_plano = ConversaService.criar_plano_acao(
        id_conversa,
        dados.get("acao"),
        dados.get("responsavel"),
        dados.get("prazo"),
        dados.get("encaminhamento", "NENHUM"),
        dados.get("observacoes")
    )

    return jsonify({
        "sucesso": True,
        "id_plano_acao": id_plano
    }), 201


# ==========================================
# ATUALIZAR STATUS DO PLANO DE ACAO
# ==========================================

@conversas_bp.post(
    "/api/planos/<int:id_plano_acao>/status"
)
@lider_required
def atualizar_plano(id_plano_acao):

    dados = obter_json()

    resultado = ConversaService.atualizar_status_plano(
        id_plano_acao,
        dados.get("status"),
        dados.get("motivo_cancelamento")
    )

    return jsonify({
        "sucesso": bool(resultado)
    })

# ==========================================
# INTERFACE DO QUESTIONARIO
# ==========================================

@conversas_bp.get(
    "/<int:id_conversa>/questionario"
)
@lider_required
def questionario(id_conversa):

    dados = ConversaService.carregar_questionario(
        id_conversa
    )

    return render_template(
        "conversas/questionario.html",
        questionario=dados
    )

# ==========================================
# INTERFACE DE ACOMPANHAMENTO INDIVIDUAL
# ==========================================

@conversas_bp.get(
    "/<int:id_colaborador>/acompanhamento/<int:id_conversa>"
)
@lider_required
def acompanhamento_pagina(id_colaborador, id_conversa):

    from flask import abort

    historico = ConversaService.historico_colaborador(
        id_colaborador
    )

    registro = next(
        (
            item for item in historico
            if int(item["id_conversa"]) == id_conversa
        ),
        None
    )

    if registro is None:
        abort(404)

    if registro["status"] not in {
        "EM_ANDAMENTO",
        "FINALIZADA"
    }:
        abort(403)

    return render_template(
        "conversas/acompanhamento.html",
        registro=registro,
        id_colaborador=id_colaborador
    )