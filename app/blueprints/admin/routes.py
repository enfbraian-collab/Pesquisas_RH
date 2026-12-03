
from flask import (
    render_template,
    request,
    abort,
    current_app,
    redirect,
    url_for,
    flash
)

from flask_login import current_user

from app.blueprints.admin import admin_bp

from app.blueprints.auth.forms import LogoutForm

from app.blueprints.admin.forms import (
    CriarUsuarioForm,
    EditarUsuarioForm,
    RedefinirSenhaForm,
    DesbloquearUsuarioForm
)

from app.utils.decorators import (
    root_required,
    gestor_required,
    analista_required
)

from app.services.admin_service import (
    AdminService
)

from app.repositories.admin_repository import (
    AdminRepository
)



# ==========================================
# DASHBOARD ADMINISTRATIVO
# ==========================================

@admin_bp.get("/")
@analista_required
def dashboard():

    filtro = request.args.get(
        "id_campanha", ""
    ).strip()

    id_campanha = None

    if filtro:

        try:

            id_campanha = int(filtro)

            if not 1 <= id_campanha <= 9223372036854775807:

                abort(400)

        except ValueError:

            abort(400)

    try:

        dados = AdminService.carregar_dashboard(
            id_campanha
        )

    except ValueError:

        abort(404)

    except Exception:

        current_app.logger.exception(
            "Erro ao carregar dashboard administrativo."
        )

        abort(503)

    return render_template(

        "admin/dashboard.html",

        logout_form=LogoutForm(),

        indicadores=dados["indicadores"],

        campanhas=dados["campanhas"],

        campanhas_filtro=dados["campanhas_filtro"],

        id_campanha_selecionada=(
            dados["id_campanha_selecionada"]
        )

    )

# ==========================================
# CARREGAR PERFIS NOS FORMULÁRIOS
# ==========================================

def carregar_perfis_formulario(form):

    perfis = AdminRepository.listar_perfis()

    nomes_perfis = {

        "ROOT": "Administrador ROOT",

        "GESTOR_RH": "Gestor de Recursos Humanos",

        "ANALISTA": "Analista de Dados"

    }

    form.id_perfil.choices = [

        (0, "Selecione um perfil")

    ] + [

        (
            perfil["id_perfil"],

            nomes_perfis.get(
                perfil["nome"],
                perfil["nome"]
            )
        )

        for perfil in perfis

    ]


# ==========================================
# LISTAGEM DE USUÁRIOS
# ==========================================

@admin_bp.get("/usuarios")
@root_required
def usuarios():

    pesquisa = request.args.get(
        "pesquisa", ""
    ).strip()

    filtro_perfil = request.args.get(
        "id_perfil", ""
    ).strip()

    situacao = request.args.get(
        "situacao", ""
    ).strip()

    id_perfil = None

    if len(pesquisa) > 255:

        abort(400)

    if filtro_perfil:

        try:

            id_perfil = int(filtro_perfil)

            if not 1 <= id_perfil <= 9223372036854775807:

                abort(400)

        except ValueError:

            abort(400)

    try:

        dados = AdminService.carregar_usuarios(

            pesquisa=pesquisa or None,

            id_perfil=id_perfil,

            situacao=situacao or None

        )

    except ValueError:

        flash(
            "Os filtros informados são inválidos.",
            "warning"
        )

        return redirect(
            url_for("admin.usuarios")
        )

    except Exception:

        current_app.logger.exception(
            "Erro ao carregar usuários."
        )

        abort(503)

    return render_template(

        "admin/usuarios.html",

        logout_form=LogoutForm(),

        desbloquear_form=DesbloquearUsuarioForm(),

        usuarios=dados["usuarios"],

        indicadores=dados["indicadores"],

        perfis=dados["perfis"],

        filtros=dados["filtros"]

    )


# ==========================================
# CADASTRAR NOVO USUÁRIO
# ==========================================

@admin_bp.route(
    "/usuarios/novo",
    methods=["GET", "POST"]
)
@root_required
def criar_usuario():

    form = CriarUsuarioForm()

    carregar_perfis_formulario(form)

    if form.validate_on_submit():

        try:

            AdminService.cadastrar_usuario(

                id_administrador=current_user.id_usuario,

                nome=form.nome.data,

                username=form.username.data,

                email=form.email.data,

                id_perfil=form.id_perfil.data,

                senha=form.senha.data,

                confirmar_senha=form.confirmar_senha.data

            )

            flash(

                "Usuário cadastrado com sucesso. "
                "A alteração da senha será obrigatória "
                "no primeiro acesso.",

                "success"

            )

            return redirect(
                url_for("admin.usuarios")
            )

        except ValueError as erro:

            flash(
                str(erro),
                "warning"
            )

        except Exception:

            current_app.logger.error(
                "Falha ao cadastrar usuário."
            )

            flash(

                "Não foi possível cadastrar o usuário. "
                "Tente novamente.",

                "danger"

            )

    return render_template(

        "admin/usuario_form.html",

        logout_form=LogoutForm(),

        form=form,

        titulo="Cadastrar usuário",

        modo="criar",

        usuario=None

    )


# ==========================================
# EDITAR USUÁRIO
# ==========================================

@admin_bp.route(
    "/usuarios/<int:id_usuario>/editar",
    methods=["GET", "POST"]
)
@root_required
def editar_usuario(id_usuario):

    if not 1 <= id_usuario <= 9223372036854775807:

        abort(404)

    usuario = AdminRepository.buscar_usuario(
        id_usuario
    )

    if usuario is None:

        abort(404)

    form = EditarUsuarioForm()

    carregar_perfis_formulario(form)

    if request.method == "GET":

        form.nome.data = usuario["nome"]

        form.username.data = usuario["username"]

        form.email.data = usuario["email"]

        form.id_perfil.data = usuario["id_perfil"]

        form.ativo.data = usuario["ativo"]

    if form.validate_on_submit():

        try:

            AdminService.editar_usuario(

                id_administrador=current_user.id_usuario,

                id_usuario=id_usuario,

                nome=form.nome.data,

                username=form.username.data,

                email=form.email.data,

                id_perfil=form.id_perfil.data,

                ativo=form.ativo.data

            )

            flash(

                "Usuário atualizado com sucesso.",

                "success"

            )

            return redirect(
                url_for("admin.usuarios")
            )

        except ValueError as erro:

            flash(
                str(erro),
                "warning"
            )

        except Exception:

            current_app.logger.error(
                "Falha ao atualizar usuário."
            )

            flash(

                "Não foi possível atualizar o usuário. "
                "Tente novamente.",

                "danger"

            )

    return render_template(

        "admin/usuario_form.html",

        logout_form=LogoutForm(),

        form=form,

        titulo="Editar usuário",

        modo="editar",

        usuario=usuario

    )

# ==========================================
# REDEFINIR SENHA DE USUÁRIO
# ==========================================

@admin_bp.route(
    "/usuarios/<int:id_usuario>/redefinir-senha",
    methods=["GET", "POST"]
)
@root_required
def redefinir_senha_usuario(id_usuario):

    if not 1 <= id_usuario <= 9223372036854775807:

        abort(404)

    usuario = AdminRepository.buscar_usuario(
        id_usuario
    )

    if usuario is None:

        abort(404)


    # IMPEDIR REDEFINIÇÃO DA PRÓPRIA SENHA

    if id_usuario == current_user.id_usuario:

        flash(

            "Para alterar sua própria senha, "
            "utilize a funcionalidade de alteração de senha.",

            "warning"

        )

        return redirect(
            url_for("admin.usuarios")
        )


    # VALIDAR SITUAÇÃO DO USUÁRIO

    if not usuario["ativo"] or not usuario["perfil_ativo"]:

        flash(

            "Não é possível redefinir a senha "
            "de um usuário ou perfil inativo.",

            "warning"

        )

        return redirect(
            url_for("admin.usuarios")
        )


    # CARREGAR FORMULÁRIO

    form = RedefinirSenhaForm()


    # PROCESSAR REDEFINIÇÃO

    if form.validate_on_submit():

        try:

            AdminService.redefinir_senha_usuario(

                id_administrador=current_user.id_usuario,

                id_usuario=id_usuario,

                senha=form.senha.data,

                confirmar_senha=form.confirmar_senha.data

            )

            flash(

                "Senha redefinida com sucesso. "
                "O usuário deverá alterá-la "
                "no próximo acesso.",

                "success"

            )

            return redirect(
                url_for("admin.usuarios")
            )

        except ValueError as erro:

            flash(
                str(erro),
                "warning"
            )

        except Exception:

            current_app.logger.error(

                "Falha na redefinição administrativa "
                "de senha. Administrador ID: %s. "
                "Usuário ID: %s.",

                current_user.id_usuario,

                id_usuario

            )

            flash(

                "Não foi possível redefinir a senha. "
                "Tente novamente.",

                "danger"

            )


    return render_template(

        "admin/redefinir_senha.html",

        logout_form=LogoutForm(),

        form=form,

        usuario=usuario,

        titulo="Redefinir senha"

    )


# ==========================================
# DESBLOQUEAR USUÁRIO
# ==========================================

@admin_bp.post(
    "/usuarios/<int:id_usuario>/desbloquear"
)
@root_required
def desbloquear_usuario(id_usuario):

    if not 1 <= id_usuario <= 9223372036854775807:

        abort(404)

    form = DesbloquearUsuarioForm()

    if not form.validate_on_submit():

        abort(400)

    try:

        AdminService.desbloquear_usuario(

            id_administrador=current_user.id_usuario,

            id_usuario=id_usuario

        )

        flash(

            "Usuário desbloqueado com sucesso. "
            "O acesso foi restabelecido.",

            "success"

        )

    except ValueError as erro:

        flash(
            str(erro),
            "warning"
        )

    except Exception:

        current_app.logger.error(

            "Falha no desbloqueio administrativo. "
            "Administrador ID: %s. Usuário ID: %s.",

            current_user.id_usuario,

            id_usuario

        )

        flash(

            "Não foi possível desbloquear o usuário. "
            "Tente novamente.",

            "danger"

        )

    return redirect(
        url_for("admin.usuarios")
    )
