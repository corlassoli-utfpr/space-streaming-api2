import mysql.connector
from flask import g
import os


def get_connection():

    if "db" not in g: # Verifica se a conexão com o banco de dados já foi estabelecida e armazenada no objeto g do Flask

        g.db = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "space_streaming")
        )

    return g.db # Retorna a conexão com o banco de dados, que é armazenada no objeto g do Flask para reutilização em requisições subsequentes


def close_connection(exception=None):

    conexao = g.pop("db", None) # Remove a conexão do objeto g, se existir

    if conexao is not None:
        conexao.close()