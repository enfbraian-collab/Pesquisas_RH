
from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    PasswordField,
    SelectField,
    BooleanField,
    SubmitField
)

from wtforms.validators import (
    DataRequired,
    Length,
    EqualTo,
    Regexp
)

from app.services.auth_service import AuthService


# ==========================================
# FORMULÁRIO BASE DE USUÁRIOS
# ==========================================

class UsuarioBaseForm(FlaskForm):

    nome = StringField(

        "Nome completo",

        validators=[

            DataRequired(
                message="Informe o nome completo."
            ),

            Length(
                max=150,
                message="O nome deve ter até 150 caracteres."
            )

        ]

    )

    username = StringField(

        "Nome de usuário",

        validators=[

            DataRequired(
                message="Informe o nome de usuário."
            ),

            Length(
                max=100,
                message="O usuário deve ter até 100 caracteres."
            ),

            Regexp(
                r"^[a-zA-Z0-9._-]+$",
                message=(
                    "Utilize apenas letras, números, "
                    "pontos, hífens ou sublinhados."
                )
            )

        ]

    )

    email = StringField(

        "E-mail",

        validators=[

            DataRequired(
                message="Informe o e-mail."
            ),

            Length(
                max=255,
                message="O e-mail deve ter até 255 caracteres."
            ),

            Regexp(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                message="Informe um e-mail válido."
            )

        ]

    )

    id_perfil = SelectField(

        "Perfil de acesso",

        coerce=int,

        choices=[],

        validators=[

            DataRequired(
                message="Selecione o perfil de acesso."
            )

        ]

    )


# ==========================================
# CADASTRO DE USUÁRIOS
# ==========================================

class CriarUsuarioForm(UsuarioBaseForm):

    senha = PasswordField(

        "Senha temporária",

        validators=[

            DataRequired(
                message="Informe uma senha temporária."
            ),

            Length(

                min=AuthService.TAMANHO_MINIMO_SENHA,

                max=AuthService.TAMANHO_MAXIMO_SENHA,

                message=(
                    "A senha deve possuir entre "
                    f"{AuthService.TAMANHO_MINIMO_SENHA} e "
                    f"{AuthService.TAMANHO_MAXIMO_SENHA} caracteres."
                )

            )

        ]

    )

    confirmar_senha = PasswordField(

        "Confirmar senha temporária",

        validators=[

            DataRequired(
                message="Confirme a senha."
            ),

            EqualTo(
                "senha",
                message="As senhas não coincidem."
            )

        ]

    )

    submit = SubmitField(
        "Cadastrar usuário"
    )


# ==========================================
# EDIÇÃO DE USUÁRIOS
# ==========================================

class EditarUsuarioForm(UsuarioBaseForm):

    ativo = BooleanField(

        "Usuário ativo",

        default=True

    )

    submit = SubmitField(
        "Salvar alterações"
    )

# ==========================================
# REDEFINIÇÃO ADMINISTRATIVA DE SENHA
# ==========================================

class RedefinirSenhaForm(FlaskForm):

    senha = PasswordField(

        "Nova senha temporária",

        validators=[

            DataRequired(
                message="Informe a nova senha."
            ),

            Length(

                min=AuthService.TAMANHO_MINIMO_SENHA,

                max=AuthService.TAMANHO_MAXIMO_SENHA,

                message=(
                    "A senha deve possuir entre "
                    f"{AuthService.TAMANHO_MINIMO_SENHA} e "
                    f"{AuthService.TAMANHO_MAXIMO_SENHA} caracteres."
                )

            )

        ]

    )

    confirmar_senha = PasswordField(

        "Confirmar nova senha",

        validators=[

            DataRequired(
                message="Confirme a nova senha."
            ),

            EqualTo(
                "senha",
                message="As senhas não coincidem."
            )

        ]

    )

    submit = SubmitField(
        "Redefinir senha"
    )


# ==========================================
# DESBLOQUEIO ADMINISTRATIVO
# ==========================================

class DesbloquearUsuarioForm(FlaskForm):

    submit = SubmitField(
        "Desbloquear usuário"
    )
