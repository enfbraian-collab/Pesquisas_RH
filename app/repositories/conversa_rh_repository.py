
from sqlalchemy import text

from app.database import db


class ConversaRHRepository:

    @staticmethod
    def listar_campanhas():

        sql = text("""
            SELECT
                c.id_campanha,
                c.nome,
                c.status,
                c.data_inicio,
                c.data_fim,
                c.ano_referencia
            FROM pesquisa.campanhas c
            INNER JOIN pesquisa.modalidades m
                ON m.id_modalidade = c.id_modalidade
            WHERE m.codigo = 'CONVERSA_INDIVIDUAL'
            ORDER BY
                c.ano_referencia DESC,
                c.id_campanha DESC
        """)

        resultado = db.session.execute(sql)

        return [
            dict(registro)
            for registro in resultado.mappings()
        ]


    @staticmethod
    def dashboard(id_usuario, id_campanha):

        sql = text("""
            SELECT conversas.fn_dashboard_rh(
                CAST(:id_usuario AS BIGINT),
                CAST(:id_campanha AS BIGINT)
            )
        """)

        resultado = db.session.execute(
            sql,
            {
                "id_usuario": id_usuario,
                "id_campanha": id_campanha
            }
        )

        return resultado.scalar_one()

