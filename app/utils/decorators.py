
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


# ==========================================
# PERFIS DO SISTEMA
# ==========================================

ROOT = "ROOT"
GESTOR_RH = "GESTOR_RH"
ANALISTA = "ANALISTA"


# ==========================================
# DECORATOR GENÉRICO DE AUTORIZAÇÃO
# ==========================================

def perfis_permitidos(*perfis):

    def decorator(funcao):

        @wraps(funcao)
        @login_required
        def wrapper(*args, **kwargs):

            if not current_user.is_active:

                abort(403)

            if current_user.alterar_senha:

                abort(403)

            if not current_user.possui_perfil(*perfis):

                abort(403)

            return funcao(*args, **kwargs)

        return wrapper

    return decorator


# ==========================================
# ACESSO EXCLUSIVO ROOT
# ==========================================

def root_required(funcao):

    return perfis_permitidos(
        ROOT
    )(funcao)


# ==========================================
# ACESSO À GESTÃO OPERACIONAL
# ==========================================

def gestor_required(funcao):

    return perfis_permitidos(
        ROOT,
        GESTOR_RH
    )(funcao)


# ==========================================
# ACESSO A INDICADORES
# ==========================================

def analista_required(funcao):

    return perfis_permitidos(
        ROOT,
        GESTOR_RH,
        ANALISTA
    )(funcao)
