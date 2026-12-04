
from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    session,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from app.blueprints.auth import auth_bp

from app.blueprints.auth.forms import (
    LoginForm,
    AlterarSenhaForm,
    LogoutForm
)

from app.services.auth_service import AuthService


# ==========================================
# LOGIN
# ==========================================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        if current_user.alterar_senha:
            return redirect(
                url_for("auth.alterar_senha")
            )

        return redirect(url_for("painel"))

    form = LoginForm()

    if form.validate_on_submit():

        try:

            usuario, mensagem = AuthService.autenticar(
                form.username.data,
                form.senha.data
            )

            if usuario is None:

                flash(mensagem, "danger")

                return render_template(
                    "auth/login.html",
                    form=form
                )

            session.clear()

            if not login_user(usuario, remember=False):
                session.clear()
                flash("Usuário ou senha inválidos.", "danger")
                return render_template("auth/login.html", form=form)

            session.permanent = True
            session["versao_sessao"] = usuario.versao_sessao

            if usuario.alterar_senha:

                flash(
                    "Por segurança, altere sua senha "
                    "antes de continuar.",
                    "warning"
                )

                return redirect(
                    url_for("auth.alterar_senha")
                )

            return redirect(url_for("painel"))

        except Exception:

            current_app.logger.error(
                "Erro durante a autenticação."
            )

            flash(
                "Não foi possível realizar o acesso. "
                "Tente novamente.",
                "danger"
            )

    return render_template(
        "auth/login.html",
        form=form
    )


# ==========================================
# ALTERAÇÃO DE SENHA
# ==========================================

@auth_bp.route(
    "/alterar-senha",
    methods=["GET", "POST"]
)
@login_required
def alterar_senha():

    form = AlterarSenhaForm()

    if form.validate_on_submit():

        try:

            sucesso, mensagem = AuthService.alterar_senha(
                current_user,
                form.senha_atual.data,
                form.nova_senha.data,
                form.confirmar_senha.data
            )

            if sucesso:

                logout_user()
                session.clear()

                flash(
                    "Senha alterada com sucesso! "
                    "Entre novamente.",
                    "success"
                )

                return redirect(
                    url_for("auth.login")
                )

            flash(mensagem, "danger")

        except Exception:

            current_app.logger.error(
                "Erro durante a alteração de senha."
            )

            flash(
                "Não foi possível alterar a senha.",
                "danger"
            )

    return render_template(
        "auth/alterar_senha.html",
        form=form,
        logout_form=LogoutForm()
    )


# ==========================================
# LOGOUT
# ==========================================

@auth_bp.post("/logout")
@login_required
def logout():

    form = LogoutForm()

    if not form.validate_on_submit():

        flash("Solicitação inválida.", "danger")

        return redirect(url_for("painel"))

    logout_user()

    session.clear()

    flash(
        "Você saiu do sistema com sucesso.",
        "success"
    )

    return redirect(
        url_for("auth.login")
    )
