
import json

from sqlalchemy import text

from app.database import db


class ConversaRepository:

    @staticmethod
    def _consultar_valor(sql, parametros):
        resultado = db.session.execute(
            text(sql),
            parametros
        ).scalar_one()

        return resultado

    @staticmethod
    def _executar_alteracao(sql, parametros):
        try:
            resultado = db.session.execute(
                text(sql),
                parametros
            ).scalar_one()

            db.session.commit()

            return resultado

        except Exception:
            db.session.rollback()
            raise

    # ==========================================
    # EQUIPE DO LIDER
    # ==========================================

    @staticmethod
    def listar_equipe(id_usuario):

        resultado = db.session.execute(
            text("""
                SELECT *
                FROM conversas.fn_listar_equipe(
                    :id_usuario
                )
            """),
            {
                "id_usuario": id_usuario
            }
        ).mappings().all()

        return [dict(item) for item in resultado]

    # ==========================================
    # CAMPANHAS DISPONIVEIS
    # ==========================================

    @staticmethod
    def listar_campanhas_ativas():

        resultado = db.session.execute(
            text("""
                SELECT
                    c.id_campanha,
                    c.nome,
                    c.descricao,
                    c.data_inicio,
                    c.data_fim
                FROM pesquisa.campanhas c
                JOIN pesquisa.modalidades m
                    ON m.id_modalidade = c.id_modalidade
                WHERE m.codigo = 'CONVERSA_INDIVIDUAL'
                  AND c.status = 'ATIVA'
                  AND CURRENT_TIMESTAMP BETWEEN
                      c.data_inicio AND c.data_fim
                ORDER BY c.data_inicio DESC
            """)
        ).mappings().all()

        return [dict(item) for item in resultado]

    # ==========================================
    # INICIAR CONVERSA
    # ==========================================

    @classmethod
    def iniciar_conversa(
        cls,
        id_usuario,
        id_campanha,
        id_colaborador
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_iniciar_conversa(
                :id_usuario,
                :id_campanha,
                :id_colaborador
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_campanha": id_campanha,
                "id_colaborador": id_colaborador
            }
        )

    # ==========================================
    # CARREGAR QUESTIONARIO
    # ==========================================

    @classmethod
    def carregar_questionario(
        cls,
        id_usuario,
        id_conversa
    ):

        return cls._consultar_valor(
            """
            SELECT conversas.fn_carregar_questionario(
                :id_usuario,
                :id_conversa
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa
            }
        )

    # ==========================================
    # SALVAR RESPOSTA
    # ==========================================

    @classmethod
    def salvar_resposta(
        cls,
        id_usuario,
        id_conversa,
        id_pergunta,
        valor
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_salvar_resposta(
                :id_usuario,
                :id_conversa,
                :id_pergunta,
                CAST(:valor AS JSONB)
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa,
                "id_pergunta": id_pergunta,
                "valor": json.dumps(
                    valor,
                    ensure_ascii=False
                )
            }
        )

    # ==========================================
    # NAVEGACAO ENTRE PAGINAS
    # ==========================================

    @classmethod
    def navegar_questionario(
        cls,
        id_usuario,
        id_conversa,
        pagina
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_navegar_questionario(
                :id_usuario,
                :id_conversa,
                :pagina
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa,
                "pagina": pagina
            }
        )

    # ==========================================
    # FINALIZAR CONVERSA
    # ==========================================

    @classmethod
    def finalizar_conversa(
        cls,
        id_usuario,
        id_conversa
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_finalizar_conversa(
                :id_usuario,
                :id_conversa
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa
            }
        )

    # ==========================================
    # HISTORICO DO COLABORADOR
    # ==========================================

    @classmethod
    def historico_colaborador(
        cls,
        id_usuario,
        id_colaborador
    ):

        return cls._consultar_valor(
            """
            SELECT conversas.fn_historico_colaborador(
                :id_usuario,
                :id_colaborador
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_colaborador": id_colaborador
            }
        )

    # ==========================================
    # ACOMPANHAMENTO
    # ==========================================

    @classmethod
    def atualizar_acompanhamento(
        cls,
        id_usuario,
        id_conversa,
        sinal_atencao,
        proxima_conversa
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_atualizar_acompanhamento(
                :id_usuario,
                :id_conversa,
                :sinal_atencao,
                CAST(:proxima_conversa AS DATE)
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa,
                "sinal_atencao": sinal_atencao,
                "proxima_conversa": proxima_conversa
            }
        )

    # ==========================================
    # CRIAR PLANO DE ACAO
    # ==========================================

    @classmethod
    def criar_plano_acao(
        cls,
        id_usuario,
        id_conversa,
        acao,
        responsavel,
        prazo,
        encaminhamento="NENHUM",
        observacoes=None
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_criar_plano_acao(
                :id_usuario,
                :id_conversa,
                :acao,
                :responsavel,
                CAST(:prazo AS DATE),
                :encaminhamento,
                :observacoes
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_conversa": id_conversa,
                "acao": acao,
                "responsavel": responsavel,
                "prazo": prazo,
                "encaminhamento": encaminhamento,
                "observacoes": observacoes
            }
        )

    # ==========================================
    # ATUALIZAR STATUS DO PLANO
    # ==========================================

    @classmethod
    def atualizar_status_plano(
        cls,
        id_usuario,
        id_plano_acao,
        status,
        motivo_cancelamento=None
    ):

        return cls._executar_alteracao(
            """
            SELECT conversas.fn_atualizar_status_plano(
                :id_usuario,
                :id_plano_acao,
                :status,
                :motivo_cancelamento
            )
            """,
            {
                "id_usuario": id_usuario,
                "id_plano_acao": id_plano_acao,
                "status": status,
                "motivo_cancelamento": motivo_cancelamento
            }
        )
