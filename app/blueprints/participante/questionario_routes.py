from flask import (
    request,
    render_template,
    redirect,
    url_for,
    jsonify,
    current_app,
    make_response
)

from sqlalchemy.exc import DBAPIError
import traceback

from app.blueprints.participante import participante_bp as bp
from app.blueprints.participante.routes import COOKIE
from app.services.resposta_service import executar, paginas
from app.repositories import resposta_repository as repo


# ==========================================================
# EXECUÇÃO COM VALIDAÇÃO DA SESSÃO
# ==========================================================

def chamar(op, *args):
    return executar(
        request.cookies.get(COOKIE),
        op,
        *args
    )


# ==========================================================
# TRATAMENTO DE ERROS
# ==========================================================

def erro(exc):

    original = getattr(exc, "orig", None)
    estado = getattr(original, "sqlstate", None)

    # Diagnóstico técnico sem exposição de credenciais
    current_app.logger.error(
        "Falha no questionário 14 | "
        "Rota: %s | "
        "Tipo: %s | "
        "SQLSTATE: %s",
        request.path,
        type(exc).__name__,
        estado
    )

    # Identificar arquivo, função e linha da exceção
    for frame in traceback.extract_tb(exc.__traceback__):

        current_app.logger.error(
            "Arquivo: %s | Linha: %s | Função: %s",
            frame.filename,
            frame.lineno,
            frame.name
        )

    # Diagnóstico PostgreSQL
    if isinstance(exc, DBAPIError):

        diag = getattr(original, "diag", None)

        if diag is not None:

            current_app.logger.error(
                "PostgreSQL | Schema: %s | "
                "Tabela: %s | Coluna: %s | "
                "Constraint: %s",
                getattr(diag, "schema_name", None),
                getattr(diag, "table_name", None),
                getattr(diag, "column_name", None),
                getattr(diag, "constraint_name", None)
            )

    # Sessão inválida ou expirada
    if isinstance(exc, PermissionError) or estado == "28000":

        return jsonify(
            erro=(
                "Sessão encerrada. "
                "Recupere sua pesquisa pelo código."
            )
        ), 401

    # Erros de validação
    if (
        isinstance(exc, (ValueError, TypeError, KeyError))
        or estado in (
            "P0001",
            "22P02",
            "22003",
            "23514",
            "23503",
            "22023"
        )
    ):

        return jsonify(
            erro=(
                "Confira a resposta ou "
                "as perguntas obrigatórias."
            )
        ), 422

    # Erros inesperados
    return jsonify(
        erro=(
            "Não foi possível concluir a operação. "
            "Tente novamente."
        )
    ), 503


# ==========================================================
# CARREGAR QUESTIONÁRIO
# ==========================================================

@bp.get("/questionario")
def questionario14():

    try:

        d = chamar(repo.carregar)

        ps = paginas(d)

        p = max(
            1,
            min(d["pagina"], len(ps))
        )

        pendentes = [
            x for x in d["perguntas"]
            if x["obrigatoria"]
            and x["resposta"] is None
        ]

        return render_template(
            "participante/questionario14.html",
            d=d,
            perguntas=ps[p - 1],
            pagina=p,
            total=len(ps),
            pendentes=pendentes,
            em_revisao=request.args.get("revisao") == "1"
        )

    except Exception as e:

        return erro(e)


# ==========================================================
# SALVAMENTO AUTOMÁTICO
# ==========================================================

@bp.post("/questionario/resposta")
def resposta14():

    try:

        if (
            request.content_length is None
            or request.content_length > 100000
        ):

            return jsonify(
                erro="Requisição inválida."
            ), 413

        d = request.get_json()

        pid = int(d["id"])
        v = d["valor"]

        if pid < 1 or pid > 9223372036854775807:
            raise ValueError()

        return jsonify(
            respondidas=chamar(
                repo.salvar,
                pid,
                v
            )
        )

    except Exception as e:

        return erro(e)


# ==========================================================
# NAVEGAÇÃO ENTRE PÁGINAS
# ==========================================================

@bp.post("/questionario/navegar")
def navegar14():

    try:

        pagina = int(
            request.get_json()["pagina"]
        )

        chamar(
            repo.navegar,
            pagina
        )

        return jsonify(ok=True)

    except Exception as e:

        return erro(e)


# ==========================================================
# REVISÃO DO QUESTIONÁRIO
# ==========================================================

@bp.get("/questionario/revisao")
def revisao14():

    try:

        d = chamar(repo.carregar)

        pendentes = [
            (
                i // d["por_tela"] + 1,
                x
            )
            for i, x in enumerate(d["perguntas"])
            if x["obrigatoria"]
            and x["resposta"] is None
        ]

        return render_template(
            "participante/revisao14.html",
            d=d,
            pendentes=pendentes
        )

    except Exception as e:

        return erro(e)


# ==========================================================
# FINALIZAÇÃO DO QUESTIONÁRIO
# ==========================================================

@bp.post("/questionario/finalizar")
def finalizar14():

    try:

        if request.form.get("confirmar") != "sim":

            return redirect(
                url_for("participante.revisao14")
            )

        d = chamar(repo.carregar)

        chamar(repo.finalizar)

        r = make_response(
            render_template(
                "participante/agradecimento14.html",
                d=d
            )
        )

        r.delete_cookie(
            COOKIE,
            path="/pesquisa"
        )

        return r

    except Exception as e:

        return erro(e)