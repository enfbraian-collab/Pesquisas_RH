
from datetime import timedelta

from flask import (
    Flask,
    jsonify,
    redirect,
    url_for,
    request,
    session,
    render_template
)

from flask_login import (
    LoginManager,
    login_required,
    current_user,
    logout_user
)

from flask_wtf.csrf import CSRFProtect

from app.config import Config
from app.database import db, testar_conexao

from app.repositories.usuario_repository import (
    UsuarioRepository
)


login_manager = LoginManager()
csrf = CSRFProtect()


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # ==========================================
    # CONFIGURAÇÕES DE SESSÃO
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
    # REGISTRO DOS BLUEPRINTS
    # ==========================================

    from app.blueprints.auth import auth_bp

    app.register_blueprint(auth_bp)

    # ==========================================
    # CONTROLE GLOBAL DE AUTENTICAÇÃO
    # ==========================================

    @app.before_request
    def verificar_acesso():

        if not current_user.is_authenticated:
            return None

        if not current_user.is_active:

            logout_user()
            session.clear()

            return redirect(
                url_for("auth.login")
            )

        rotas_permitidas = {
            "auth.alterar_senha",
            "auth.logout",
            "static",
            "health"
        }

        if (
            current_user.alterar_senha
            and request.endpoint not in rotas_permitidas
        ):

            return redirect(
                url_for("auth.alterar_senha")
            )

    # ==========================================
    # PÁGINA INICIAL
    # ==========================================

    @app.get("/")
    def index():

        if current_user.is_authenticated:

            return redirect(url_for("painel"))

        return redirect(url_for("auth.login"))

    # ==========================================
    # PAINEL TEMPORÁRIO
    # ==========================================

    @app.get("/painel")
    @login_required
    def painel():

        from app.blueprints.auth.forms import LogoutForm

        return render_template(
            "auth/painel_temporario.html",
            logout_form=LogoutForm()
        )

    # ==========================================
    # MONITORAMENTO DO SISTEMA
    # ==========================================

    @app.get("/health")
    def health():

        try:

            resultado = testar_conexao()

            if not resultado["conexao_ssl"]:

                raise RuntimeError("Conexão sem SSL")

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

    return app
