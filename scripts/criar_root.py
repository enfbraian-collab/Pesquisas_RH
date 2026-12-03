
from getpass import getpass

from sqlalchemy import text

from app import create_app
from app.database import db
from app.services.auth_service import AuthService


def criar_root():

    app = create_app()

    with app.app_context():

        print("\n" + "=" * 55)
        print("GPTW - CADASTRO DO ADMINISTRADOR ROOT")
        print("=" * 55)

        try:

            root_existente = db.session.execute(
                text("""
                    SELECT id_usuario
                    FROM autenticacao.usuarios
                    WHERE id_perfil = 1
                    LIMIT 1
                """)
            ).scalar_one_or_none()

            if root_existente is not None:

                print("\nJá existe um usuário ROOT cadastrado.")
                return

            nome = input("Nome completo: ").strip()

            username = input(
                "Usuário de acesso: "
            ).strip().lower()

            email = input(
                "E-mail corporativo: "
            ).strip().lower()

            senha = getpass("Senha inicial: ")

            confirmar_senha = getpass(
                "Confirme a senha: "
            )

            if not nome or not username or not email:

                print("\nPreencha todos os campos.")
                return

            if senha != confirmar_senha:

                print("\nAs senhas não coincidem.")
                return

            valida, mensagem = (
                AuthService.validar_nova_senha(senha)
            )

            if not valida:

                print(mensagem)
                return

            senha_hash = AuthService.gerar_hash(senha)

            consulta = text("""
                INSERT INTO autenticacao.usuarios (
                    id_perfil,
                    nome,
                    username,
                    email,
                    senha_hash,
                    ativo,
                    alterar_senha
                )
                VALUES (
                    1,
                    :nome,
                    :username,
                    :email,
                    :senha_hash,
                    TRUE,
                    TRUE
                )
                RETURNING id_usuario
            """)

            id_usuario = db.session.execute(
                consulta,
                {
                    "nome": nome,
                    "username": username,
                    "email": email,
                    "senha_hash": senha_hash
                }
            ).scalar_one()

            db.session.commit()

            print("\n" + "=" * 55)
            print("USUÁRIO ROOT CADASTRADO COM SUCESSO!")
            print("=" * 55)

            print("ID:", id_usuario)
            print("Nome:", nome)
            print("Usuário:", username)
            print("E-mail:", email)
            print("Perfil: ROOT")
            print("Situação: Ativo")
            print("Alteração de senha: Obrigatória")

        except Exception as erro:

            db.session.rollback()

            erro_original = getattr(erro, "orig", erro)

            print("\n" + "=" * 55)
            print("ERRO AO CADASTRAR O ROOT")
            print("=" * 55)

            print("Tipo:", type(erro).__name__)

            print(
                "Código SQLSTATE:",
                getattr(erro_original, "sqlstate", "N/A")
            )

            diagnostico = getattr(
                erro_original, "diag", None
            )

            print(
                "Detalhes:",
                getattr(
                    diagnostico,
                    "message_primary",
                    None
                ) or type(erro_original).__name__
            )

            print("=" * 55)


if __name__ == "__main__":

    criar_root()
