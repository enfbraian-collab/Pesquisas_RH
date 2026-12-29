
from datetime import date

from flask_login import current_user
from werkzeug.exceptions import Forbidden, BadRequest

from app.repositories.conversa_repository import (
    ConversaRepository
)


class ConversaService:

    SINAIS_ATENCAO = {
        "BAIXO",
        "MODERADO",
        "ALTO"
    }

    RESPONSAVEIS = {
        "LIDER",
        "COLABORADOR",
        "LIDER_E_COLABORADOR",
        "RH",
        "MEDICINA_TRABALHO",
        "GERENCIA"
    }

    ENCAMINHAMENTOS = {
        "NENHUM",
        "RH",
        "MEDICINA_TRABALHO_SESMT",
        "GERENCIA"
    }

    STATUS_PLANO = {
        "NAO_INICIADA",
        "EM_ANDAMENTO",
        "CONCLUIDA",
        "CANCELADA"
    }

    # ==========================================
    # VALIDACOES INTERNAS
    # ==========================================

    @staticmethod
    def _usuario_autenticado():

        if not current_user.is_authenticated:
            raise Forbidden("Usuario nao autenticado.")

        if not current_user.is_active:
            raise Forbidden("Usuario inativo.")

        if current_user.alterar_senha:
            raise Forbidden("Alteracao de senha obrigatoria.")

        if current_user.perfil != "LIDER":
            raise Forbidden("Perfil sem acesso a esta operacao.")

        return int(current_user.id_usuario)

    @staticmethod
    def _validar_id(valor, campo):

        if isinstance(valor, bool):
            raise BadRequest(f"{campo} invalido.")

        if not isinstance(valor, (int, str)):
            raise BadRequest(f"{campo} invalido.")

        try:
            valor = int(valor)
        except (TypeError, ValueError):
            raise BadRequest(f"{campo} invalido.")

        if valor <= 0 or valor > 9223372036854775807:
            raise BadRequest(f"{campo} invalido.")

        return valor

    @staticmethod
    def _validar_data(valor, obrigatoria=False):

        if valor is None or valor == "":
            if obrigatoria:
                raise BadRequest("Data obrigatoria.")
            return None

        if type(valor) is date:
            return valor

        try:
            return date.fromisoformat(str(valor))
        except (TypeError, ValueError):
            raise BadRequest("Data invalida.")

    @staticmethod
    def _validar_texto(valor, limite=4000, obrigatorio=False):

        if valor is None:
            if obrigatorio:
                raise BadRequest("Preenchimento obrigatorio.")
            return None

        if not isinstance(valor, str):
            raise BadRequest("Texto invalido.")

        valor = valor.strip()

        if obrigatorio and not valor:
            raise BadRequest("Preenchimento obrigatorio.")

        if len(valor) > limite:
            raise BadRequest(
                f"Texto excede o limite de {limite} caracteres."
            )

        return valor or None

    @staticmethod
    def _validar_opcao(valor, opcoes, campo):

        if not isinstance(valor, str) or valor not in opcoes:
            raise BadRequest(f"{campo} invalido.")

        return valor

    # ==========================================
    # DASHBOARD DO LIDER
    # ==========================================

    @classmethod
    def dashboard(cls):

        id_usuario = cls._usuario_autenticado()

        equipe = ConversaRepository.listar_equipe(
            id_usuario
        )

        campanhas = ConversaRepository.listar_campanhas_ativas()

        total = len(equipe)

        colaboradores_atendidos = sum(
            1 for item in equipe
            if item["conversas_finalizadas"] > 0
        )

        indicadores = {
            "total_colaboradores": total,

            "colaboradores_atendidos": colaboradores_atendidos,

            "colaboradores_pendentes":
                total - colaboradores_atendidos,

            "conversas_finalizadas": sum(
                item["conversas_finalizadas"]
                for item in equipe
            ),

            "conversas_em_andamento": sum(
                1 for item in equipe
                if item["id_conversa_aberta"] is not None
            ),

            "planos_pendentes": sum(
                item["planos_pendentes"]
                for item in equipe
            ),

            "planos_atrasados": sum(
                item["planos_atrasados"]
                for item in equipe
            ),

            "sinal_atencao_alto": sum(
                1 for item in equipe
                if item["sinal_atencao"] == "ALTO"
            ),

            "percentual_cobertura_historica": round(
                colaboradores_atendidos / total * 100, 1
            ) if total else 0
        }

        return {
            "equipe": equipe,
            "campanhas": campanhas,
            "indicadores": indicadores
        }

    # ==========================================
    # INICIAR CONVERSA
    # ==========================================

    @classmethod
    def iniciar_conversa(
        cls,
        id_campanha,
        id_colaborador
    ):

        return ConversaRepository.iniciar_conversa(
            cls._usuario_autenticado(),
            cls._validar_id(id_campanha, "Campanha"),
            cls._validar_id(id_colaborador, "Colaborador")
        )

    # ==========================================
    # CARREGAR QUESTIONARIO
    # ==========================================

    @classmethod
    def carregar_questionario(cls, id_conversa):

        return ConversaRepository.carregar_questionario(
            cls._usuario_autenticado(),
            cls._validar_id(id_conversa, "Conversa")
        )

    # ==========================================
    # SALVAR RESPOSTA
    # ==========================================

    @classmethod
    def salvar_resposta(
        cls,
        id_conversa,
        id_pergunta,
        valor
    ):

        id_usuario = cls._usuario_autenticado()

        id_conversa = cls._validar_id(
            id_conversa, "Conversa"
        )

        id_pergunta = cls._validar_id(
            id_pergunta, "Pergunta"
        )

        if isinstance(valor, str):
            if len(valor) > 4000:
                raise BadRequest("Resposta muito extensa.")

        elif isinstance(valor, list):

            if len(valor) > 100:
                raise BadRequest("Excesso de alternativas.")

            valor = [
                str(cls._validar_id(item, "Alternativa"))
                for item in valor
            ]

        elif valor is not None:

            if isinstance(valor, bool):
                raise BadRequest("Resposta invalida.")

            if not isinstance(valor, (int, float)):
                raise BadRequest("Resposta invalida.")

        return ConversaRepository.salvar_resposta(
            id_usuario,
            id_conversa,
            id_pergunta,
            valor
        )

    # ==========================================
    # NAVEGACAO
    # ==========================================

    @classmethod
    def navegar_questionario(cls, id_conversa, pagina):

        pagina = cls._validar_id(pagina, "Pagina")

        if pagina > 2147483647:
            raise BadRequest("Pagina invalida.")

        return ConversaRepository.navegar_questionario(
            cls._usuario_autenticado(),
            cls._validar_id(id_conversa, "Conversa"),
            pagina
        )

    # ==========================================
    # FINALIZAR CONVERSA
    # ==========================================

    @classmethod
    def finalizar_conversa(cls, id_conversa):

        return ConversaRepository.finalizar_conversa(
            cls._usuario_autenticado(),
            cls._validar_id(id_conversa, "Conversa")
        )

    # ==========================================
    # HISTORICO
    # ==========================================

    @classmethod
    def historico_colaborador(cls, id_colaborador):

        return ConversaRepository.historico_colaborador(
            cls._usuario_autenticado(),
            cls._validar_id(id_colaborador, "Colaborador")
        )

    # ==========================================
    # ACOMPANHAMENTO
    # ==========================================

    @classmethod
    def atualizar_acompanhamento(
        cls,
        id_conversa,
        sinal_atencao=None,
        proxima_conversa=None
    ):

        id_usuario = cls._usuario_autenticado()

        if sinal_atencao is not None:

            sinal_atencao = cls._validar_opcao(
                sinal_atencao,
                cls.SINAIS_ATENCAO,
                "Sinal de atencao"
            )

        proxima_conversa = cls._validar_data(
            proxima_conversa
        )

        return ConversaRepository.atualizar_acompanhamento(
            id_usuario,
            cls._validar_id(id_conversa, "Conversa"),
            sinal_atencao,
            proxima_conversa
        )

    # ==========================================
    # PLANO DE ACAO
    # ==========================================

    @classmethod
    def criar_plano_acao(
        cls,
        id_conversa,
        acao,
        responsavel,
        prazo,
        encaminhamento="NENHUM",
        observacoes=None
    ):

        id_usuario = cls._usuario_autenticado()

        acao = cls._validar_texto(
            acao,
            obrigatorio=True
        )

        responsavel = cls._validar_opcao(
            responsavel,
            cls.RESPONSAVEIS,
            "Responsavel"
        )

        encaminhamento = cls._validar_opcao(
            encaminhamento,
            cls.ENCAMINHAMENTOS,
            "Encaminhamento"
        )

        prazo = cls._validar_data(
            prazo,
            obrigatoria=True
        )

        observacoes = cls._validar_texto(observacoes)

        return ConversaRepository.criar_plano_acao(
            id_usuario,
            cls._validar_id(id_conversa, "Conversa"),
            acao,
            responsavel,
            prazo,
            encaminhamento,
            observacoes
        )

    # ==========================================
    # STATUS DO PLANO DE ACAO
    # ==========================================

    @classmethod
    def atualizar_status_plano(
        cls,
        id_plano_acao,
        status,
        motivo_cancelamento=None
    ):

        id_usuario = cls._usuario_autenticado()

        status = cls._validar_opcao(
            status,
            cls.STATUS_PLANO,
            "Status"
        )

        motivo_cancelamento = cls._validar_texto(
            motivo_cancelamento,
            obrigatorio=status == "CANCELADA"
        )

        return ConversaRepository.atualizar_status_plano(
            id_usuario,
            cls._validar_id(id_plano_acao, "Plano de acao"),
            status,
            motivo_cancelamento
        )
