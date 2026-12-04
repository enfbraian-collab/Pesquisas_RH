import json

from sqlalchemy import text
from app.database import db


def carregar(h):

    sql = text("""
        SELECT participacao.fn_carregar_questionario_14(
            CAST(:h AS TEXT)
        )
    """)

    return db.session.execute(
        sql,
        {"h": h}
    ).scalar_one()


def salvar(h, pid, valor):

    sql = text("""
        SELECT participacao.fn_salvar_resposta_14(
            CAST(:h AS TEXT),
            CAST(:pid AS BIGINT),
            CAST(:v AS JSONB)
        )
    """)

    return db.session.execute(
        sql,
        {
            "h": h,
            "pid": pid,
            "v": json.dumps(valor, ensure_ascii=False)
        }
    ).scalar_one()


def navegar(h, pagina):

    sql = text("""
        SELECT participacao.fn_navegar_questionario_14(
            CAST(:h AS TEXT),
            CAST(:p AS INTEGER)
        )
    """)

    return db.session.execute(
        sql,
        {
            "h": h,
            "p": pagina
        }
    ).scalar_one()


def finalizar(h):

    sql = text("""
        SELECT participacao.fn_finalizar_questionario_14(
            CAST(:h AS TEXT)
        )
    """)

    return db.session.execute(
        sql,
        {"h": h}
    ).scalar_one()