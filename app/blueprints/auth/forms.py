
from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    PasswordField,
    SubmitField
)

from wtforms.validators import (
    DataRequired,
    Length,
    EqualTo
)


class LoginForm(FlaskForm):

    username = StringField(
        "Usuário",
        validators=[
            DataRequired(
                message="Informe seu usuário."
            ),
            Length(max=100)
        ]
    )

    senha = PasswordField(
        "Senha",
        validators=[
            DataRequired(
                message="Informe sua senha."
            ),
            Length(max=128)
        ]
    )

    submit = SubmitField("Entrar")


class AlterarSenhaForm(FlaskForm):

    senha_atual = PasswordField(
        "Senha atual",
        validators=[
            DataRequired(
                message="Informe sua senha atual."
            ),
            Length(max=128)
        ]
    )

    nova_senha = PasswordField(
        "Nova senha",
        validators=[
            DataRequired(
                message="Informe a nova senha."
            ),
            Length(
                min=7,
                max=128,
                message=(
                    "A senha deve possuir entre "
                    "7 e 128 caracteres."
                )
            )
        ]
    )

    confirmar_senha = PasswordField(
        "Confirmar nova senha",
        validators=[
            DataRequired(
                message="Confirme sua nova senha."
            ),
            Length(max=128),
            EqualTo(
                "nova_senha",
                message="As senhas não coincidem."
            )
        ]
    )

    submit = SubmitField("Alterar senha")


class LogoutForm(FlaskForm):

    submit = SubmitField("Sair")
