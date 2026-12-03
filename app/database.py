
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text


db = SQLAlchemy()


def testar_conexao():

    consulta = text("""
        SELECT
            current_database() AS banco,
            current_user AS usuario,
            inet_server_port() AS porta,
            ssl AS conexao_ssl,
            version AS versao_ssl
        FROM pg_stat_ssl
        WHERE pid = pg_backend_pid();
    """)

    with db.engine.connect() as conexao:

        resultado = conexao.execute(
            consulta
        ).mappings().one()

        return dict(resultado)
