
from datetime import datetime, timezone
from secrets import token_hex

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.database import db
from app.repositories.usuario_repository import (
    UsuarioRepository
)


class AuthService:

    # ==========================================
    # CONFIGURAÇÕES DE SENHA
    # ==========================================

    TAMANHO_MINIMO_SENHA = 7
    TAMANHO_MAXIMO_SENHA = 128

    HASH_AUXILIAR = generate_password_hash(
        token_hex(32),
        method="scrypt"
    )

    @classmethod
    def gerar_hash(cls, senha):

        return generate_password_hash(
            senha,
            method="scrypt"
        )

    @staticmethod
    def verificar_senha(senha_hash, senha):

        return check_password_hash(
            senha_hash,
            senha
        )

    @classmethod
    def validar_nova_senha(cls, senha):

        if len(senha) < cls.TAMANHO_MINIMO_SENHA:

            return (
                False,
                f"A senha deve possuir pelo menos "
                f"{cls.TAMANHO_MINIMO_SENHA} caracteres."
            )

        if len(senha) > cls.TAMANHO_MAXIMO_SENHA:

            return (
                False,
                f"A senha deve possuir no máximo "
                f"{cls.TAMANHO_MAXIMO_SENHA} caracteres."
            )

        return True, None

    @classmethod
    def autenticar(cls, username, senha):

        mensagem_invalida = "Usuário ou senha inválidos."

        if not username or not username.strip() or not senha:
            return None, mensagem_invalida

        if (
            len(username.strip()) > 100
            or len(senha) > cls.TAMANHO_MAXIMO_SENHA
        ):
            return None, mensagem_invalida

        try:

            registro = (
                UsuarioRepository.buscar_por_username(
                    username
                )
            )

            if registro is None:

                cls.verificar_senha(
                    cls.HASH_AUXILIAR,
                    senha
                )

                db.session.rollback()

                return None, mensagem_invalida

            id_usuario = registro["id_usuario"]

            if (
                not registro["ativo"]
                or not registro["perfil_ativo"]
            ):

                cls.verificar_senha(cls.HASH_AUXILIAR, senha)
                db.session.rollback()

                return None, mensagem_invalida

            bloqueado_ate = registro["bloqueado_ate"]

            if bloqueado_ate:

                agora = datetime.now(timezone.utc)

                if bloqueado_ate > agora:

                    cls.verificar_senha(cls.HASH_AUXILIAR, senha)
                    db.session.rollback()

                    return None, mensagem_invalida

                UsuarioRepository.limpar_bloqueio(
                    id_usuario
                )

            senha_valida = cls.verificar_senha(
                registro["senha_hash"],
                senha
            )

            if not senha_valida:

                UsuarioRepository.registrar_falha(
                    id_usuario
                )

                db.session.commit()

                return None, mensagem_invalida

            UsuarioRepository.registrar_sucesso(
                id_usuario
            )

            usuario = UsuarioRepository.buscar_por_id(
                id_usuario
            )

            db.session.commit()

            return usuario, None

        except Exception:

            db.session.rollback()

            raise

    @classmethod
    def alterar_senha(
        cls,
        usuario,
        senha_atual,
        nova_senha,
        confirmar_senha
    ):

        if not isinstance(senha_atual, str) or not 1 <= len(senha_atual) <= cls.TAMANHO_MAXIMO_SENHA:
            return False, "Senha atual inválida."

        if nova_senha != confirmar_senha:

            return False, "As senhas não coincidem."

        valida, mensagem = cls.validar_nova_senha(
            nova_senha
        )

        if not valida:
            return False, mensagem

        if senha_atual == nova_senha:

            return (
                False,
                "A nova senha deve ser diferente da atual."
            )

        try:

            registro = (
                UsuarioRepository.buscar_por_username(
                    usuario.username
                )
            )

            if (
                registro is None
                or registro["id_usuario"] != usuario.id_usuario
                or registro["versao_sessao"] != usuario.versao_sessao
                or not registro["ativo"]
                or not registro["perfil_ativo"]
            ):

                db.session.rollback()

                return False, "Usuário indisponível."

            bloqueado_ate = registro["bloqueado_ate"]

            if bloqueado_ate:

                if bloqueado_ate > datetime.now(timezone.utc):

                    db.session.rollback()

                    return False, "Operação temporariamente indisponível."

                UsuarioRepository.limpar_bloqueio(
                    usuario.id_usuario
                )

            if not cls.verificar_senha(
                registro["senha_hash"],
                senha_atual
            ):

                UsuarioRepository.registrar_falha(
                    usuario.id_usuario
                )

                db.session.commit()

                return False, "Senha atual incorreta."

            novo_hash = cls.gerar_hash(nova_senha)

            UsuarioRepository.atualizar_senha(
                usuario.id_usuario,
                novo_hash
            )

            db.session.commit()

            return True, "Senha alterada com sucesso."

        except Exception:

            db.session.rollback()

            raise
