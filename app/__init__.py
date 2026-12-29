
from datetime import timedelta

from flask import (
    Flask,
    jsonify,
    redirect,
    url_for,
    request,
    session,
    flash
)

from flask_login import (
    LoginManager,
    login_required,
    current_user,
    logout_user
)

from flask_wtf.csrf import CSRFProtect

from app.config import Config

from app.database import (
    db,
    testar_conexao
)

from app.repositories.usuario_repository import (
    UsuarioRepository
)


login_manager = LoginManager()

csrf = CSRFProtect()


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # ==========================================
    # CONFIGURAÇÃO DAS SESSÕES
    # ==========================================

    app.config["PERMANENT_SESSION_LIFETIME"] = (
        timedelta(minutes=30)
    )

    app.config["SESSION_REFRESH_EACH_REQUEST"] = True

    # ==========================================
    # INICIALIZAÇÃO DAS EXTENSÕES
    # ==========================================

    db.init_app(app)

    login_manager.init_app(app)

    csrf.init_app(app)

    # ==========================================
    # CONFIGURAÇÃO DA AUTENTICAÇÃO
    # ==========================================

    login_manager.login_view = "auth.login"

    login_manager.login_message = (
        "Realize o login para acessar o sistema."
    )

    login_manager.login_message_category = "warning"

    login_manager.session_protection = "strong"

    # ==========================================
    # CARREGAMENTO DO USUÁRIO
    # ==========================================

    @login_manager.user_loader
    def carregar_usuario(id_usuario):

        try:

            id_usuario = int(id_usuario)

        except (ValueError, TypeError):

            return None

        usuario = UsuarioRepository.buscar_por_id(
            id_usuario
        )

        if usuario is None or not usuario.is_active:

            return None

        return usuario

    # ==========================================
    # IMPORTAÇÃO DOS BLUEPRINTS
    # ==========================================

    from app.blueprints.auth import auth_bp

    from app.blueprints.admin import admin_bp

    from app.blueprints.campanhas import campanhas_bp

    from app.blueprints.tokens import tokens_bp

    from app.blueprints.participante import participante_bp

    from app.blueprints.indicadores import indicadores_bp

    from app.blueprints.conversas import conversas_bp

    from app.blueprints.conversas_rh import conversas_rh_bp

    # ==========================================
    # REGISTRO DOS BLUEPRINTS
    # ==========================================

    app.register_blueprint(auth_bp)

    app.register_blueprint(admin_bp)

    app.register_blueprint(campanhas_bp)

    app.register_blueprint(tokens_bp)

    app.register_blueprint(participante_bp)

    app.register_blueprint(indicadores_bp)

    app.register_blueprint(conversas_bp)

    app.register_blueprint(conversas_rh_bp)

    # ==========================================
    # VALIDAÇÃO DE ACESSO E SESSÃO
    # ==========================================

    @app.before_request
    def verificar_acesso():

        rotas_permitidas = {

            "auth.alterar_senha",

            "auth.logout",

            "static",

            "health"

        }

        # IGNORAR ARQUIVOS ESTÁTICOS E HEALTH CHECK

        if request.endpoint in {"static", "health"}:

            return None

        # LIMPAR SESSÃO DE USUÁRIO NÃO MAIS VÁLIDO

        if not current_user.is_authenticated:

            if "_user_id" in session:

                logout_user()

                session.clear()

                flash(

                    "Sua sessão foi encerrada. "
                    "Realize o login novamente.",

                    "warning"

                )

                return redirect(
                    url_for("auth.login")
                )

            return None

        # VALIDAR SITUAÇÃO DO USUÁRIO

        if not current_user.is_active:

            logout_user()

            session.clear()

            flash(

                "Seu acesso está inativo.",

                "warning"

            )

            return redirect(
                url_for("auth.login")
            )

        # VALIDAR VERSÃO DA SESSÃO

        versao_sessao_atual = session.get(
            "versao_sessao"
        )

        versao_sessao_banco = (
            current_user.versao_sessao
        )

        if versao_sessao_atual != versao_sessao_banco:

            logout_user()

            session.clear()

            flash(

                "Sua sessão foi encerrada por uma "
                "atualização de segurança. "
                "Realize o login novamente.",

                "warning"

            )

            return redirect(
                url_for("auth.login")
            )

        # ALTERAÇÃO OBRIGATÓRIA DE SENHA

        if (

            current_user.alterar_senha

            and request.endpoint not in rotas_permitidas

        ):

            return redirect(
                url_for("auth.alterar_senha")
            )

        return None

    # ==========================================
    # ROTA INICIAL
    # ==========================================

    @app.get("/")
    def index():

        if current_user.is_authenticated:

            return redirect(
                url_for("painel")
            )

        return redirect(
            url_for("auth.login")
        )

    # ==========================================
    # PAINEL - DIRECIONAMENTO POR PERFIL
    # ==========================================

    @app.route("/painel")
    @login_required
    def painel():

        # LÍDER - MÓDULO CONVERSA INDIVIDUAL

        if current_user.perfil == "LIDER":

            return redirect(
                url_for("conversas.dashboard")
            )

        # DEMAIS PERFIS - PAINEL ADMINISTRATIVO

        return redirect(
            url_for("admin.dashboard")
        )

    # ==========================================
    # HEALTH CHECK
    # ==========================================

    @app.get("/health")
    def health():

        try:

            resultado = testar_conexao()

            if not resultado["conexao_ssl"]:

                raise RuntimeError(
                    "Conexão sem SSL"
                )

            return jsonify({

                "sistema": "Online",

                "banco_de_dados": "Conectado"

            }), 200

        except Exception:

            app.logger.exception(
                "Falha na conexão com o banco."
            )

            return jsonify({

                "sistema": "Online",

                "banco_de_dados": "Indisponível"

            }), 503

    # ==========================================
    # CABEÇALHOS DE SEGURANÇA
    # ==========================================

    @app.after_request
    def cabecalhos_seguranca(response):

        response.headers["X-Content-Type-Options"] = "nosniff"

        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = "same-origin"

        if request.endpoint != "static":

            response.headers["Cache-Control"] = "no-store"

        if app.config["APP_ENV"] == "production":

            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000"
            )

        return response

    return app
