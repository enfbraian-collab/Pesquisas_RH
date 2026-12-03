
from sqlalchemy import text

from app.database import db


class AdminRepository:

    # ==========================================
    # LISTAR CAMPANHAS PARA O FILTRO
    # ==========================================

    @staticmethod
    def listar_campanhas():

        consulta = text("""
            SELECT
                id_campanha,
                campanha,
                ano_referencia,
                status_campanha
            FROM analytics.vw_participacao_campanhas
            ORDER BY
                ano_referencia DESC,
                id_campanha DESC
        """)

        resultado = db.session.execute(
            consulta
        ).mappings().all()

        return [dict(linha) for linha in resultado]

    # ==========================================
    # INDICADORES DO DASHBOARD
    # ==========================================

    @staticmethod
    def buscar_indicadores(id_campanha=None):

        consulta = text("""
            SELECT

                COUNT(*) AS total_campanhas,

                COUNT(*) FILTER (
                    WHERE status_campanha = 'ATIVA'
                    AND data_inicio <= NOW()
                    AND (
                        data_fim IS NULL
                        OR data_fim >= NOW()
                    )
                ) AS campanhas_ativas,

                COALESCE(
                    SUM(total_elegiveis), 0
                ) AS total_elegiveis,

                COALESCE(
                    SUM(tokens_gerados), 0
                ) AS tokens_gerados,

                COALESCE(
                    SUM(tokens_utilizados), 0
                ) AS tokens_utilizados,

                COALESCE(
                    SUM(questionarios_iniciados), 0
                ) AS questionarios_iniciados,

                COALESCE(
                    SUM(questionarios_em_andamento), 0
                ) AS questionarios_em_andamento,

                COALESCE(
                    SUM(questionarios_finalizados), 0
                ) AS questionarios_finalizados

            FROM analytics.vw_participacao_campanhas

            WHERE (
                CAST(:id_campanha AS BIGINT) IS NULL
                OR id_campanha = :id_campanha
            )
        """)

        resultado = db.session.execute(
            consulta,
            {
                "id_campanha": id_campanha
            }
        ).mappings().one()

        return dict(resultado)

    # ==========================================
    # DETALHAMENTO DAS CAMPANHAS
    # ==========================================

    @staticmethod
    def buscar_campanhas(id_campanha=None):

        consulta = text("""
            SELECT
                id_campanha,
                campanha,
                ano_referencia,
                status_campanha,
                data_inicio,
                data_fim,
                total_elegiveis,
                tokens_gerados,
                tokens_utilizados,
                questionarios_iniciados,
                questionarios_em_andamento,
                questionarios_finalizados,
                taxa_adesao,
                taxa_conclusao,
                progresso_medio

            FROM analytics.vw_participacao_campanhas

            WHERE (
                CAST(:id_campanha AS BIGINT) IS NULL
                OR id_campanha = :id_campanha
            )

            ORDER BY
                ano_referencia DESC,
                id_campanha DESC
        """)

        resultado = db.session.execute(
            consulta,
            {
                "id_campanha": id_campanha
            }
        ).mappings().all()

        return [dict(linha) for linha in resultado]


    # ==========================================
    # GERENCIAMENTO DE USUÁRIOS
    # ==========================================

    @staticmethod
    def listar_perfis():

        consulta = text("""
            SELECT
                id_perfil,
                nome,
                descricao
            FROM autenticacao.perfis
            WHERE ativo = TRUE
            AND nome IN (
                'ROOT',
                'GESTOR_RH',
                'ANALISTA'
            )
            ORDER BY id_perfil
        """)

        resultado = db.session.execute(
            consulta
        ).mappings().all()

        return [dict(linha) for linha in resultado]

    # ==========================================
    # LISTAR USUÁRIOS
    # ==========================================

    @staticmethod
    def listar_usuarios(
        pesquisa=None,
        id_perfil=None,
        situacao=None
    ):

        consulta = text("""
            SELECT

                u.id_usuario,
                u.nome,
                u.username,
                u.email,
                u.id_perfil,

                p.nome AS perfil,
                p.ativo AS perfil_ativo,

                u.ativo,
                u.alterar_senha,
                u.tentativas_login,
                u.bloqueado_ate,
                u.ultimo_acesso,
                u.criado_em,
                u.atualizado_em,

                CASE

                    WHEN NOT u.ativo
                    OR NOT p.ativo
                        THEN 'INATIVO'

                    WHEN u.bloqueado_ate > NOW()
                        THEN 'BLOQUEADO'

                    WHEN u.alterar_senha
                        THEN 'PRIMEIRO_ACESSO'

                    ELSE 'ATIVO'

                END AS situacao

            FROM autenticacao.usuarios u

            INNER JOIN autenticacao.perfis p
                ON p.id_perfil = u.id_perfil

            WHERE (
                CAST(:pesquisa AS TEXT) IS NULL

                OR u.nome ILIKE :pesquisa
                OR u.username ILIKE :pesquisa
                OR u.email ILIKE :pesquisa
            )

            AND (
                CAST(:id_perfil AS BIGINT) IS NULL
                OR u.id_perfil = :id_perfil
            )

            AND (
                CAST(:situacao AS TEXT) IS NULL

                OR CASE

                    WHEN NOT u.ativo
                    OR NOT p.ativo
                        THEN 'INATIVO'

                    WHEN u.bloqueado_ate > NOW()
                        THEN 'BLOQUEADO'

                    WHEN u.alterar_senha
                        THEN 'PRIMEIRO_ACESSO'

                    ELSE 'ATIVO'

                END = :situacao
            )

            ORDER BY
                u.ativo DESC,
                u.nome
        """)

        resultado = db.session.execute(

            consulta,

            {
                "pesquisa": (
                    f"%{pesquisa}%"
                    if pesquisa else None
                ),

                "id_perfil": id_perfil,

                "situacao": situacao
            }

        ).mappings().all()

        return [dict(linha) for linha in resultado]

    # ==========================================
    # INDICADORES DE USUÁRIOS
    # ==========================================

    @staticmethod
    def indicadores_usuarios():

        consulta = text("""
            SELECT

                COUNT(*) AS total_usuarios,

                COUNT(*) FILTER (
                    WHERE u.ativo = TRUE
                    AND p.ativo = TRUE
                ) AS usuarios_ativos,

                COUNT(*) FILTER (
                    WHERE u.ativo = FALSE
                    OR p.ativo = FALSE
                ) AS usuarios_inativos,

                COUNT(*) FILTER (
                    WHERE u.ativo = TRUE
                    AND p.ativo = TRUE
                    AND u.bloqueado_ate > NOW()
                ) AS usuarios_bloqueados,

                COUNT(*) FILTER (
                    WHERE u.ativo = TRUE
                    AND p.ativo = TRUE
                    AND u.alterar_senha = TRUE
                ) AS usuarios_primeiro_acesso

            FROM autenticacao.usuarios u

            INNER JOIN autenticacao.perfis p
                ON p.id_perfil = u.id_perfil
        """)

        resultado = db.session.execute(
            consulta
        ).mappings().one()

        return dict(resultado)

    # ==========================================
    # BUSCAR USUÁRIO POR ID
    # ==========================================

    @staticmethod
    def buscar_usuario(id_usuario):

        consulta = text("""
            SELECT

                u.id_usuario,
                u.id_perfil,
                u.nome,
                u.username,
                u.email,
                u.ativo,
                u.alterar_senha,
                u.tentativas_login,
                u.bloqueado_ate,
                u.ultimo_acesso,
                u.criado_em,
                u.atualizado_em,

                p.nome AS perfil,
                p.ativo AS perfil_ativo

            FROM autenticacao.usuarios u

            INNER JOIN autenticacao.perfis p
                ON p.id_perfil = u.id_perfil

            WHERE u.id_usuario = :id_usuario
        """)

        resultado = db.session.execute(

            consulta,

            {
                "id_usuario": id_usuario
            }

        ).mappings().one_or_none()

        return dict(resultado) if resultado else None

    # ==========================================
    # VERIFICAR DUPLICIDADE
    # ==========================================

    @staticmethod
    def verificar_duplicidade(
        username,
        email,
        id_usuario=None
    ):

        consulta = text("""
            SELECT

                EXISTS (
                    SELECT 1
                    FROM autenticacao.usuarios

                    WHERE LOWER(TRIM(username))
                        = LOWER(TRIM(:username))

                    AND (
                        CAST(:id_usuario AS BIGINT)
                            IS NULL

                        OR id_usuario <> :id_usuario
                    )

                ) AS username_existente,

                EXISTS (
                    SELECT 1
                    FROM autenticacao.usuarios

                    WHERE LOWER(TRIM(email))
                        = LOWER(TRIM(:email))

                    AND (
                        CAST(:id_usuario AS BIGINT)
                            IS NULL

                        OR id_usuario <> :id_usuario
                    )

                ) AS email_existente
        """)

        resultado = db.session.execute(

            consulta,

            {
                "username": username,
                "email": email,
                "id_usuario": id_usuario
            }

        ).mappings().one()

        return dict(resultado)

    # ==========================================
    # CADASTRAR USUÁRIO
    # ==========================================

    @staticmethod
    def criar_usuario(
        nome,
        username,
        email,
        id_perfil,
        senha_hash
    ):

        consulta = text("""
            INSERT INTO autenticacao.usuarios (

                nome,
                username,
                email,
                id_perfil,
                senha_hash,
                ativo,
                alterar_senha

            )

            VALUES (

                :nome,
                :username,
                :email,
                :id_perfil,
                :senha_hash,
                TRUE,
                TRUE

            )

            RETURNING id_usuario
        """)

        return db.session.execute(

            consulta,

            {
                "nome": nome,
                "username": username,
                "email": email,
                "id_perfil": id_perfil,
                "senha_hash": senha_hash
            }

        ).scalar_one()

    # ==========================================
    # ATUALIZAR USUÁRIO
    # ==========================================

    @staticmethod
    def atualizar_usuario(
        id_usuario,
        nome,
        username,
        email,
        id_perfil,
        ativo
    ):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET

                nome = :nome,
                username = :username,
                email = :email,
                id_perfil = :id_perfil,
                ativo = :ativo,
                versao_sessao = CASE
                    WHEN id_perfil IS DISTINCT FROM :id_perfil
                      OR ativo IS DISTINCT FROM :ativo
                      OR username IS DISTINCT FROM :username
                    THEN versao_sessao + 1
                    ELSE versao_sessao
                END,
                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario

            RETURNING id_usuario
        """)

        return db.session.execute(

            consulta,

            {
                "id_usuario": id_usuario,
                "nome": nome,
                "username": username,
                "email": email,
                "id_perfil": id_perfil,
                "ativo": ativo
            }

        ).scalar_one_or_none()

    # ==========================================
    # CONTAR ROOTS ATIVOS
    # ==========================================

    @staticmethod
    def contar_roots_ativos():

        consulta = text("""
            SELECT COUNT(*)

            FROM autenticacao.usuarios u

            INNER JOIN autenticacao.perfis p
                ON p.id_perfil = u.id_perfil

            WHERE p.nome = 'ROOT'
            AND p.ativo = TRUE
            AND u.ativo = TRUE
        """)

        return db.session.execute(
            consulta
        ).scalar_one()

    # ==========================================
    # SERIALIZAR ALTERAÇÕES ADMINISTRATIVAS
    # ==========================================

    @staticmethod
    def bloquear_alteracoes_administrativas():

        db.session.execute(
            text("""
                SELECT pg_advisory_xact_lock(
                    1101001
                )
            """)
        )

    # ==========================================
    # REDEFINIR SENHA ADMINISTRATIVAMENTE
    # ==========================================

    @staticmethod
    def redefinir_senha_usuario(
        id_usuario,
        senha_hash
    ):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET

                senha_hash = :senha_hash,

                alterar_senha = TRUE,

                tentativas_login = 0,

                bloqueado_ate = NULL,

                versao_sessao = versao_sessao + 1,

                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario

            AND ativo = TRUE

            RETURNING id_usuario
        """)

        return db.session.execute(

            consulta,

            {
                "id_usuario": id_usuario,
                "senha_hash": senha_hash
            }

        ).scalar_one_or_none()


    # ==========================================
    # DESBLOQUEAR USUÁRIO
    # ==========================================

    @staticmethod
    def desbloquear_usuario(id_usuario):

        consulta = text("""
            UPDATE autenticacao.usuarios

            SET

                tentativas_login = 0,

                bloqueado_ate = NULL,

                atualizado_em = NOW()

            WHERE id_usuario = :id_usuario

            AND ativo = TRUE

            AND bloqueado_ate > NOW()

            RETURNING id_usuario
        """)

        return db.session.execute(

            consulta,

            {
                "id_usuario": id_usuario
            }

        ).scalar_one_or_none()


    # ==========================================
    # BLOQUEAR REGISTRO DURANTE A OPERAÇÃO
    # ==========================================

    @staticmethod
    def bloquear_registro_usuario(id_usuario):

        consulta = text("""
            SELECT id_usuario

            FROM autenticacao.usuarios

            WHERE id_usuario = :id_usuario

            FOR UPDATE
        """)

        return db.session.execute(

            consulta,

            {
                "id_usuario": id_usuario
            }

        ).scalar_one_or_none()
