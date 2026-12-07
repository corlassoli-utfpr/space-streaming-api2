import re
import bleach

from flask import jsonify, request, session
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from werkzeug.security import generate_password_hash, check_password_hash

from models import usuarios
import auth


def email_valido(email):
    # Verifica uma estrutura básica de endereço de e-mail.
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email))


class UsuarioCadastroSchema(BaseModel):
    # Rejeita propriedades que não foram definidas neste schema.
    model_config = ConfigDict(extra="forbid")

    # Define os campos obrigatórios e seus limites.
    nome: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=100)
    senha: str = Field(min_length=6, max_length=128)

    @field_validator("nome", mode="before")
    @classmethod
    def sanitizar_nome(cls, value):
        # Remove espaços nas extremidades e tags HTML.
        if isinstance(value, str):
            return bleach.clean(
                value.strip(),
                tags=[],
                attributes={},
                strip=True
            )

        return value

    @field_validator("email", mode="before")
    @classmethod
    def validar_email(cls, value):
        # Normaliza o e-mail e verifica seu formato.
        if isinstance(value, str):
            email = value.strip()

            if not email_valido(email):
                raise ValueError("Informe um e-mail válido")

            return email

        return value


def cadastrar():
    # Recupera o corpo JSON sem gerar exceção para JSON inválido.
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    try:
        # Valida e sanitiza os dados antes de enviá-los ao banco.
        usuario_validado = UsuarioCadastroSchema(**dados)

    except ValidationError as erro:
        return jsonify({"erro": erro.errors()[0]["msg"]}), 400

    # Extrai os valores já validados.
    nome = usuario_validado.nome
    email = usuario_validado.email
    senha = usuario_validado.senha

    # Impede o cadastro de mais de uma conta com o mesmo e-mail.
    if usuarios.buscar_por_email(email):
        return jsonify({"erro": "E-mail já cadastrado"}), 409

    # Gera o hash da senha antes de armazená-la.
    senha_hash = generate_password_hash(senha)

    try:
        usuario_id = usuarios.criar(nome, email, senha_hash)

        return jsonify({
            "mensagem": "Usuário cadastrado com sucesso",
            "id": usuario_id
        }), 201

    except Exception:
        return jsonify({"erro": "Erro ao cadastrar usuário"}), 500


def login():
    # Aceita apenas requisições com um objeto JSON válido.
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    # Rejeita propriedades inesperadas.
    if set(dados.keys()) != {"email", "senha"}:
        return jsonify({"erro": "Informe somente e-mail e senha"}), 400

    email = dados.get("email")
    senha = dados.get("senha")

    # Verifica os tipos recebidos.
    if not isinstance(email, str) or not isinstance(senha, str):
        return jsonify({"erro": "Informe e-mail e senha válidos"}), 400

    email = email.strip()

    # Verifica se os campos foram preenchidos.
    if not email or not senha:
        return jsonify({"erro": "Informe e-mail e senha"}), 400

    if len(email) > 100 or not email_valido(email):
        return jsonify({"erro": "Informe um e-mail válido"}), 400

    if len(senha) > 128:
        return jsonify({"erro": "Senha inválida"}), 400

    # Busca o usuário pelo e-mail informado.
    usuario = usuarios.buscar_por_email(email)

    # Verifica se o usuário existe e se a senha corresponde ao hash.
    if usuario is None or not check_password_hash(usuario["senha_hash"], senha):
        return jsonify({"erro": "E-mail ou senha incorretos"}), 401

    # Limpa a sessão anterior e registra o usuário autenticado.
    session.clear()
    session["usuario_id"] = usuario["id"]
    session["usuario_nome"] = usuario["nome"]

    return jsonify({
        "mensagem": "Login realizado com sucesso",
        "usuario": {
            "id": usuario["id"],
            "nome": usuario["nome"],
            "email": usuario["email"]
        }
    }), 200


def logout():
    # Encerra a sessão atual.
    session.clear()

    return jsonify({
        "mensagem": "Logout realizado com sucesso"
    }), 200


def me():
    # Verifica se existe um usuário autenticado.
    if "usuario_id" not in session:
        return jsonify({
            "autenticado": False
        }), 200

    return jsonify({
        "autenticado": True,
        "usuario_id": session["usuario_id"],
        "usuario_nome": session["usuario_nome"]
    }), 200
