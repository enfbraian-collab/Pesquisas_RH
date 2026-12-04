
import os

from app import create_app
from app.database import testar_conexao


app = create_app()


if __name__ == "__main__":

    if app.config["APP_ENV"] == "production":
        raise SystemExit("Em produção, utilize Gunicorn com run:app.")

    with app.app_context():

        try:

            resultado = testar_conexao()

            if not resultado["conexao_ssl"]:
                raise RuntimeError("Conexão sem SSL")

            print("\n" + "=" * 55)
            print("GPTW - PESQUISA DE CLIMA")
            print("=" * 55)

            print("Banco:", resultado["banco"])
            print("Usuário:", resultado["usuario"])
            print("Porta:", resultado["porta"])
            print("Conexão SSL:", resultado["conexao_ssl"])
            print("Versão SSL:", resultado["versao_ssl"])

            print("\nConexão estabelecida com sucesso!")
            print("=" * 55 + "\n")

        except Exception:

            print("\nERRO NA CONEXÃO COM O POSTGRESQL")
            print("Verifique as configurações e a disponibilidade do banco.")

            raise SystemExit(1)

    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", 5000)),
        debug=app.config["DEBUG"],
        use_reloader=False
    )
