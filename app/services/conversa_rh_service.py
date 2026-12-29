
from flask import abort
from flask_login import current_user

from app.repositories.conversa_rh_repository import (
    ConversaRHRepository
)


class ConversaRHService:

    PERFIS_AUTORIZADOS = {
        "ROOT",
        "GESTOR_RH",
        "ANALISTA"
    }

    PERFIS_GESTAO = {
        "ROOT",
        "GESTOR_RH"
    }

    @classmethod
    def _usuario_autenticado(cls):

        if not current_user.is_authenticated:
            abort(401)

        if not current_user.ativo:
            abort(403)

        if current_user.alterar_senha:
            abort(403)

        if current_user.perfil not in cls.PERFIS_AUTORIZADOS:
            abort(403)

        return int(current_user.id_usuario)

    @classmethod
    def _validar_gestao(cls):

        id_usuario = cls._usuario_autenticado()

        if current_user.perfil not in cls.PERFIS_GESTAO:
            abort(403)

        return id_usuario

    @staticmethod
    def _validar_id(valor):

        if isinstance(valor, bool):
            abort(400, description="Identificador inválido.")

        try:
            identificador = int(str(valor))

        except (TypeError, ValueError):
            abort(400, description="Identificador inválido.")

        if not 0 < identificador <= 9223372036854775807:
            abort(400, description="Identificador inválido.")

        return identificador

    @classmethod
    def dashboard(cls, id_campanha=None):

        id_usuario = cls._usuario_autenticado()

        campanhas = ConversaRHRepository.listar_campanhas()

        pode_gerenciar = (
            current_user.perfil in cls.PERFIS_GESTAO
        )

        if not campanhas:

            return {
                "campanhas": [],
                "campanha_selecionada": None,
                "indicadores": {},
                "pode_gerenciar": pode_gerenciar
            }

        if id_campanha is None:

            campanha_ativa = next(
                (
                    campanha
                    for campanha in campanhas
                    if campanha["status"] == "ATIVA"
                ),
                campanhas[0]
            )

            id_campanha = campanha_ativa["id_campanha"]

        id_campanha = cls._validar_id(id_campanha)

        campanha_selecionada = next(
            (
                campanha
                for campanha in campanhas
                if campanha["id_campanha"] == id_campanha
            ),
            None
        )

        if campanha_selecionada is None:

            abort(
                404,
                description="Campanha não encontrada."
            )

        indicadores = ConversaRHRepository.dashboard(
            id_usuario,
            id_campanha
        )

        return {
            "campanhas": campanhas,
            "campanha_selecionada": campanha_selecionada,
            "indicadores": indicadores,
            "pode_gerenciar": pode_gerenciar
        }
