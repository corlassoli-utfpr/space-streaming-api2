import bleach
from flask import jsonify, request, session
from pydantic import BaseModel, Field, ValidationError, field_validator
from werkzeug.security import generate_password_hash, check_password_hash
from models import usuarios
import auth


class UsuarioCadastroSchema(BaseModel):
    # Define os tipos e limites dos dados esperados no cadastro.
    nome: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=100)
    senha: str = Field(min_length=6)

    @field_validator("nome")
    @classmethod
    def sanitizar_nome(cls, value: str) -> str:
        # Remove espaços nas extremidades e elimina tags HTML do nome.
        return bleach.clean(value.strip())

    @field_validator("email")
    @classmethod
    def validar_email(cls, value: str) -> str:
        # Normaliza o e-mail e verifica o formato mínimo exigido.
        email = value.strip()
        if "@" not in email:
            raise ValueError("Informe um e-mail válido")
        return email

def cadastrar():
    # Recupera o corpo JSON sem permitir que o Flask lance exceção por JSON inválido.
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict): # Verifica se os dados são um dicionário
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    try:
        # Valida e sanitiza os dados antes de enviá-los ao banco.
        usuario_validado = UsuarioCadastroSchema(**dados)
    except ValidationError as erro:
        return jsonify({"erro": erro.errors()[0]["msg"]}), 400

    # Extrai os valores já validados do modelo Pydantic.
    nome = usuario_validado.nome
    email = usuario_validado.email
    senha = usuario_validado.senha

    # Impede o cadastro de mais de uma conta com o mesmo e-mail.
    if usuarios.buscar_por_email(email):
        return jsonify({"erro": "E-mail já cadastrado"}), 409

    senha_hash = generate_password_hash(senha) # Gera o hash da senha antes de persistir

    try:
        usuario_id = usuarios.criar(nome, email, senha_hash) # Cria o usuário no banco de dados e recebe seu ID

        return jsonify({
            "mensagem": "Usuário cadastrado com sucesso",
            "id": usuario_id
        }), 201

    except Exception:
        return jsonify({"erro": "Erro ao cadastrar usuário"}), 500

def login():
    # Aceita apenas requisições cujo corpo seja um objeto JSON válido.
    dados = request.get_json(silent=True) # Impede que o Flask lance uma exceção se o JSON de dados for inválido

    if not isinstance(dados, dict):
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    # Obtém as credenciais enviadas pelo cliente.
    email = dados.get("email")
    senha = dados.get("senha")

    # Garante que e-mail e senha sejam strings antes da validação.
    if not all(isinstance(campo, str) for campo in [email, senha]):
        return jsonify({"erro": "Informe e-mail e senha válidos"}), 400

    email = email.strip()

    if not email or not senha:
        return jsonify({"erro": "Informe e-mail e senha"}), 400

    usuario = usuarios.buscar_por_email(email) # Busca o usuário no banco de dados pelo e-mail informado

    # Verifica se o usuário existe e se a senha informada corresponde ao hash armazenado
    if usuario is None or not check_password_hash(usuario["senha_hash"], senha): 
        return jsonify({"erro": "E-mail ou senha incorretos"}), 401

    session.clear() # Limpa a sessão atual para evitar conflitos com sessões anteriores
    session["usuario_id"] = usuario["id"] # Armazena o ID do usuário na sessão para manter o estado de login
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
    session.clear() # Limpa a sessão atual

    return jsonify({
        "mensagem": "Logout realizado com sucesso"
    }), 200

def me():
    if "usuario_id" not in session:
        return jsonify({
            "autenticado": False
        }), 200

    return jsonify({
        "autenticado": True,
        "usuario_id": session["usuario_id"],
        "usuario_nome": session["usuario_nome"]
    }), 200
