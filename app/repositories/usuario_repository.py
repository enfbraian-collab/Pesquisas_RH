
from sqlalchemy import text

from app.database import db
from app.models.usuario import Usuario


class UsuarioRepository:

    SELECT_USUARIO = """
        SELECT
            u.id_usuario,
            u.id_perfil,
            u.nome,
            u.username,
            u.email,
            u.senha_hash,
            u.ativo,
            u.alterar_senha,
            u.versao_sessao,
            u.tentativas_login,
            u.bloqueado_ate,
            u.ultimo_acesso,
            p.nome AS perfil,
            p.ativo AS perfil_ativo

        FROM autenticacao.usuarios u

        INNER JOIN autenticacao.perfis p
            ON p.id_perfil = u.id_perfil
    """

    @staticmethod
    def converter_usuario(registro):

        if registro is None:
            return None

        return Usuario(
            id_usuario=registro["id_usuario"],
            id_perfil=registro["id_perfil"],
            nome=registro["nome"],
            username=registro["username"],
            versao_sessao=registro["versao_sessao"],
            email=registro["email"],
            perfil=registro["perfil"],
            ativo=(
                registro["ativo"]
                and registro["perfil_ativo"]
            ),
            alterar_senha=registro["alterar_senha"],
            ultimo_acesso=registro["ultimo_acesso"]
        )

    @classmethod
    def buscar_por_id(cls, id_usuario):

        consulta = text(
            cls.SELECT_USUARIO + """
            WHERE u.id_usuario = :id_usuario
            """
        )

        registro = db.session.execute(
            consulta,
            {"id_usuario": id_usuario}
        ).mappings().one_or_none()

        return cls.converter_usuario(registro)

    @classmethod
    def buscar_por_username(cls, username):

        consulta = text(
            cls.SELECT_USUARIO + """
            WHERE LOWER(TRIM(u.username)) = LOWER(:username)
            FOR UPDATE OF u
            """
        )

        return db.session.execute(
            consulta,
            {"username": username.strip()}
        ).mappings().one_or_none()

    @staticmethod
    def registrar_falha(id_usuario):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET
                tentativas_login = tentativas_login + 1,

                bloqueado_ate = CASE
                    WHEN tentativas_login + 1 >= 5
                    THEN NOW() + INTERVAL '15 minutes'
                    ELSE NULL
                END,

                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario
        """)

        db.session.execute(
            consulta,
            {"id_usuario": id_usuario}
        )

    @staticmethod
    def limpar_bloqueio(id_usuario):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET
                tentativas_login = 0,
                bloqueado_ate = NULL,
                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario
        """)

        db.session.execute(
            consulta,
            {"id_usuario": id_usuario}
        )

    @staticmethod
    def registrar_sucesso(id_usuario):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET
                tentativas_login = 0,
                bloqueado_ate = NULL,
                ultimo_acesso = NOW(),
                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario
        """)

        db.session.execute(
            consulta,
            {"id_usuario": id_usuario}
        )

    @staticmethod
    def atualizar_senha(id_usuario, senha_hash):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET
                senha_hash = :senha_hash,
                alterar_senha = FALSE,
                tentativas_login = 0,
                versao_sessao = versao_sessao + 1,
                bloqueado_ate = NULL,
                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario
        """)

        db.session.execute(
            consulta,
            {
                "id_usuario": id_usuario,
                "senha_hash": senha_hash
            }
        )
