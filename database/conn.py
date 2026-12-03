import mysql.connector
from flask import g
import os


def get_connection():

    if "db" not in g:

        g.db = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "space_streaming")
        )

    return g.db


def close_connection(exception=None):

    conexao = g.pop("db", None)

    if conexao is not None:
        conexao.close()