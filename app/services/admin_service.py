

import re

from sqlalchemy.exc import IntegrityError

from app.database import db

from app.repositories.admin_repository import (
    AdminRepository
)

from app.services.auth_service import (
    AuthService
)



class AdminService:

    # ==========================================
    # CÁLCULO DE PERCENTUAL
    # ==========================================

    @staticmethod
    def calcular_percentual(numerador, denominador):

        numerador = numerador or 0
        denominador = denominador or 0

        if denominador <= 0:

            return None

        return round(
            float(numerador / denominador * 100),
            2
        )

    # ==========================================
    # DASHBOARD ADMINISTRATIVO
    # ==========================================

    @classmethod
    def carregar_dashboard(cls, id_campanha=None):

        campanhas_filtro = (
            AdminRepository.listar_campanhas()
        )

        if id_campanha is not None:

            ids_validos = {
                campanha["id_campanha"]
                for campanha in campanhas_filtro
            }

            if id_campanha not in ids_validos:

                raise ValueError(
                    "Campanha não encontrada."
                )

        indicadores = (
            AdminRepository.buscar_indicadores(
                id_campanha
            )
        )

        campanhas = (
            AdminRepository.buscar_campanhas(
                id_campanha
            )
        )

        # ======================================
        # TAXA DE PARTICIPAÇÃO
        # ======================================

        indicadores["taxa_participacao"] = (
            cls.calcular_percentual(
                indicadores["questionarios_finalizados"],
                indicadores["total_elegiveis"]
            )
        )

        # ======================================
        # TAXA DE CONCLUSÃO
        # ======================================

        indicadores["taxa_conclusao"] = (
            cls.calcular_percentual(
                indicadores["questionarios_finalizados"],
                indicadores["questionarios_iniciados"]
            )
        )

        # ======================================
        # PROGRESSO DA PARTICIPAÇÃO
        # ======================================

        indicadores["percentual_tokens"] = (
            cls.calcular_percentual(
                indicadores["tokens_gerados"],
                indicadores["total_elegiveis"]
            )
        )

        indicadores["percentual_iniciados"] = (
            cls.calcular_percentual(
                indicadores["questionarios_iniciados"],
                indicadores["total_elegiveis"]
            )
        )

        # ======================================
        # PARTICIPAÇÃO POR CAMPANHA
        # ======================================

        for campanha in campanhas:

            campanha["taxa_participacao"] = (
                cls.calcular_percentual(
                    campanha["questionarios_finalizados"],
                    campanha["total_elegiveis"]
                )
            )

        return {

            "indicadores": indicadores,

            "campanhas": campanhas,

            "campanhas_filtro": campanhas_filtro,

            "id_campanha_selecionada": id_campanha

        }

    # ==========================================
    # GERENCIAMENTO DE USUÁRIOS
    # ==========================================

    SITUACOES_PERMITIDAS = {
        "ATIVO",
        "INATIVO",
        "BLOQUEADO",
        "PRIMEIRO_ACESSO"
    }

    # ==========================================
    # CARREGAR PÁGINA DE USUÁRIOS
    # ==========================================

    @classmethod
    def carregar_usuarios(
        cls,
        pesquisa=None,
        id_perfil=None,
        situacao=None
    ):

        pesquisa = (
            pesquisa.strip()
            if pesquisa else None
        )

        if situacao:

            if situacao not in cls.SITUACOES_PERMITIDAS:

                raise ValueError(
                    "Situação inválida."
                )

        perfis = AdminRepository.listar_perfis()

        if id_perfil is not None:

            ids_validos = {
                perfil["id_perfil"]
                for perfil in perfis
            }

            if id_perfil not in ids_validos:

                raise ValueError(
                    "Perfil inválido."
                )

        return {

            "usuarios": (
                AdminRepository.listar_usuarios(
                    pesquisa,
                    id_perfil,
                    situacao
                )
            ),

            "indicadores": (
                AdminRepository.indicadores_usuarios()
            ),

            "perfis": perfis,

            "filtros": {

                "pesquisa": pesquisa,

                "id_perfil": id_perfil,

                "situacao": situacao

            }

        }

    # ==========================================
    # VALIDAR ADMINISTRADOR RESPONSÁVEL
    # ==========================================

    @staticmethod
    def validar_administrador(id_administrador):

        administrador = (
            AdminRepository.buscar_usuario(
                id_administrador
            )
        )

        if (

            not administrador

            or not administrador["ativo"]

            or not administrador["perfil_ativo"]

            or administrador["perfil"] != "ROOT"

            or administrador["alterar_senha"]

        ):

            raise ValueError(
                "Operação administrativa não autorizada."
            )

        return administrador

    # ==========================================
    # VALIDAR DADOS CADASTRAIS
    # ==========================================

    @staticmethod
    def validar_dados_usuario(
        nome,
        username,
        email,
        id_perfil
    ):

        nome = (nome or "").strip()

        username = (
            username or ""
        ).strip().lower()

        email = (
            email or ""
        ).strip().lower()

        if not nome or len(nome) > 150:

            raise ValueError(
                "Informe um nome válido."
            )

        if not re.fullmatch(
            r"[a-z0-9._-]{1,100}",
            username
        ):

            raise ValueError(
                "O usuário deve conter apenas letras, "
                "números, pontos, hífens ou sublinhados."
            )

        if (
            len(email) > 255

            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email
            )
        ):

            raise ValueError(
                "Informe um e-mail válido."
            )

        perfis = AdminRepository.listar_perfis()

        perfil = next(

            (
                item
                for item in perfis

                if item["id_perfil"] == id_perfil
            ),

            None

        )

        if not perfil:

            raise ValueError(
                "Selecione um perfil válido e ativo."
            )

        return {

            "nome": nome,

            "username": username,

            "email": email,

            "id_perfil": id_perfil,

            "perfil": perfil["nome"]

        }

    # ==========================================
    # VALIDAR DUPLICIDADE
    # ==========================================

    @staticmethod
    def validar_duplicidade(
        username,
        email,
        id_usuario=None
    ):

        duplicidade = (
            AdminRepository.verificar_duplicidade(
                username,
                email,
                id_usuario
            )
        )

        if duplicidade["username_existente"]:

            raise ValueError(
                "Este nome de usuário já está cadastrado."
            )

        if duplicidade["email_existente"]:

            raise ValueError(
                "Este e-mail já está cadastrado."
            )

    # ==========================================
    # CADASTRAR NOVO USUÁRIO
    # ==========================================

    @classmethod
    def cadastrar_usuario(
        cls,
        id_administrador,
        nome,
        username,
        email,
        id_perfil,
        senha,
        confirmar_senha
    ):

        try:

            if senha != confirmar_senha:

                raise ValueError(
                    "As senhas não coincidem."
                )

            valida, mensagem = (
                AuthService.validar_nova_senha(
                    senha
                )
            )

            if not valida:

                raise ValueError(mensagem)

            senha_hash = AuthService.gerar_hash(
                senha
            )

            AdminRepository.bloquear_alteracoes_administrativas()

            cls.validar_administrador(
                id_administrador
            )

            dados = cls.validar_dados_usuario(

                nome,
                username,
                email,
                id_perfil

            )

            cls.validar_duplicidade(

                dados["username"],
                dados["email"]

            )

            id_usuario = (
                AdminRepository.criar_usuario(

                    nome=dados["nome"],

                    username=dados["username"],

                    email=dados["email"],

                    id_perfil=dados["id_perfil"],

                    senha_hash=senha_hash

                )
            )

            db.session.commit()

            return id_usuario

        except IntegrityError as erro:

            db.session.rollback()

            if getattr(
                erro.orig,
                "sqlstate",
                None
            ) == "23505":

                raise ValueError(
                    "Usuário ou e-mail já cadastrado."
                ) from None

            raise

        except Exception:

            db.session.rollback()

            raise

    # ==========================================
    # EDITAR USUÁRIO
    # ==========================================

    @classmethod
    def editar_usuario(
        cls,
        id_administrador,
        id_usuario,
        nome,
        username,
        email,
        id_perfil,
        ativo
    ):

        try:

            AdminRepository.bloquear_alteracoes_administrativas()

            cls.validar_administrador(
                id_administrador
            )

            usuario = AdminRepository.buscar_usuario(
                id_usuario
            )

            if not usuario:

                raise ValueError(
                    "Usuário não encontrado."
                )

            if not isinstance(ativo, bool):

                raise ValueError(
                    "Situação do usuário inválida."
                )

            dados = cls.validar_dados_usuario(

                nome,
                username,
                email,
                id_perfil

            )

            # ==================================
            # PROTEGER O PRÓPRIO ADMINISTRADOR
            # ==================================

            if id_usuario == id_administrador:

                if not ativo:

                    raise ValueError(
                        "Você não pode desativar "
                        "o próprio usuário."
                    )

                if dados["perfil"] != "ROOT":

                    raise ValueError(
                        "Você não pode alterar "
                        "o próprio perfil ROOT."
                    )

            # ==================================
            # PROTEGER O ÚLTIMO ROOT ATIVO
            # ==================================

            if (
                usuario["perfil"] == "ROOT"

                and usuario["ativo"]

                and usuario["perfil_ativo"]

                and (
                    not ativo

                    or dados["perfil"] != "ROOT"
                )
            ):

                quantidade_roots = (
                    AdminRepository.contar_roots_ativos()
                )

                if quantidade_roots <= 1:

                    raise ValueError(
                        "O sistema deve possuir pelo "
                        "menos um administrador ROOT ativo."
                    )

            # ==================================
            # VERIFICAR DUPLICIDADE
            # ==================================

            cls.validar_duplicidade(

                dados["username"],

                dados["email"],

                id_usuario

            )

            # ==================================
            # ATUALIZAR CADASTRO
            # ==================================

            resultado = (
                AdminRepository.atualizar_usuario(

                    id_usuario=id_usuario,

                    nome=dados["nome"],

                    username=dados["username"],

                    email=dados["email"],

                    id_perfil=dados["id_perfil"],

                    ativo=ativo

                )
            )

            if resultado is None:

                raise ValueError(
                    "Não foi possível localizar o usuário."
                )

            db.session.commit()

            return resultado

        except IntegrityError as erro:

            db.session.rollback()

            if getattr(
                erro.orig,
                "sqlstate",
                None
            ) == "23505":

                raise ValueError(
                    "Usuário ou e-mail já cadastrado."
                ) from None

            raise

        except Exception:

            db.session.rollback()

            raise

    # ==========================================
    # VALIDAR USUÁRIO PARA OPERAÇÃO ADMINISTRATIVA
    # ==========================================

    @staticmethod
    def validar_usuario_credenciais(
        id_administrador,
        id_usuario
    ):

        if id_administrador == id_usuario:

            raise ValueError(
                "Não é permitido realizar esta operação "
                "no próprio usuário."
            )

        registro = (
            AdminRepository.bloquear_registro_usuario(
                id_usuario
            )
        )

        if registro is None:

            raise ValueError(
                "Usuário não encontrado."
            )

        usuario = AdminRepository.buscar_usuario(
            id_usuario
        )

        if not usuario:

            raise ValueError(
                "Usuário não encontrado."
            )

        if not usuario["ativo"]:

            raise ValueError(
                "O usuário está inativo. "
                "Ative o cadastro antes de continuar."
            )

        if not usuario["perfil_ativo"]:

            raise ValueError(
                "O perfil de acesso do usuário está inativo."
            )

        return usuario


    # ==========================================
    # REDEFINIR SENHA DE USUÁRIO
    # ==========================================

    @classmethod
    def redefinir_senha_usuario(
        cls,
        id_administrador,
        id_usuario,
        senha,
        confirmar_senha
    ):

        try:

            # VALIDAR SENHAS

            if senha != confirmar_senha:

                raise ValueError(
                    "As senhas não coincidem."
                )

            valida, mensagem = (
                AuthService.validar_nova_senha(
                    senha
                )
            )

            if not valida:

                raise ValueError(mensagem)


            # GERAR HASH SEGURO

            senha_hash = AuthService.gerar_hash(
                senha
            )


            # BLOQUEAR ALTERAÇÕES CONCORRENTES

            AdminRepository.bloquear_alteracoes_administrativas()


            # VALIDAR ADMINISTRADOR ROOT

            cls.validar_administrador(
                id_administrador
            )


            # VALIDAR USUÁRIO DE DESTINO

            cls.validar_usuario_credenciais(

                id_administrador,

                id_usuario

            )


            # EXECUTAR REDEFINIÇÃO

            resultado = (
                AdminRepository.redefinir_senha_usuario(

                    id_usuario=id_usuario,

                    senha_hash=senha_hash

                )
            )

            if resultado is None:

                raise ValueError(
                    "Não foi possível redefinir a senha."
                )


            # CONFIRMAR TRANSAÇÃO

            db.session.commit()

            return resultado

        except Exception:

            db.session.rollback()

            raise


    # ==========================================
    # DESBLOQUEAR USUÁRIO
    # ==========================================

    @classmethod
    def desbloquear_usuario(
        cls,
        id_administrador,
        id_usuario
    ):

        try:

            # BLOQUEAR ALTERAÇÕES CONCORRENTES

            AdminRepository.bloquear_alteracoes_administrativas()


            # VALIDAR ADMINISTRADOR ROOT

            cls.validar_administrador(
                id_administrador
            )


            # VALIDAR USUÁRIO DE DESTINO

            cls.validar_usuario_credenciais(

                id_administrador,

                id_usuario

            )


            # EXECUTAR DESBLOQUEIO

            resultado = (
                AdminRepository.desbloquear_usuario(
                    id_usuario
                )
            )

            if resultado is None:

                raise ValueError(
                    "O usuário não possui um bloqueio ativo."
                )


            # CONFIRMAR TRANSAÇÃO

            db.session.commit()

            return resultado

        except Exception:

            db.session.rollback()

            raise
