import bleach
from flask import jsonify, request, session
from pydantic import BaseModel, Field, ValidationError, field_validator
from models import videos
from models import lancamentos


class VideoSchema(BaseModel):
    # Define os campos obrigatórios e os limites dos dados de um vídeo.
    titulo: str = Field(min_length=3, max_length=200)
    youtube_id: str = Field(min_length=5, max_length=50)
    url: str = Field(min_length=10, max_length=255)
    thumbnail: str | None = Field(default=None, max_length=255)
    duracao: str = Field(min_length=3, max_length=20)
    lancamento_id: int = Field(gt=0)

    @field_validator("titulo", "youtube_id", "url", "duracao")
    @classmethod
    def sanitizar_texto(cls, value: str) -> str:
        # Remove espaços e elimina possíveis tags HTML dos campos textuais.
        return bleach.clean(value.strip())

    @field_validator("thumbnail")
    @classmethod
    def sanitizar_thumbnail(cls, value: str | None) -> str | None:
        # Converte a thumbnail vazia em None e remove conteúdo HTML.
        if value is None:
            return None
        texto = bleach.clean(value.strip())
        return texto if texto else None

def buscar(busca, pagina): # Chama a função do model e retorna o resultado em json
    # Consulta os vídeos no model aplicando busca e paginação.
    resultado = videos.buscar(busca, pagina)

    return jsonify(resultado)

def criar():
    # Recupera o JSON enviado sem gerar exceção para conteúdo inválido.
    dados = request.get_json(silent=True) # Evita que o request.json retorne erro caso não seja enviado um json válido

    if not isinstance(dados, dict): # Verifica se os dados recebidos são um dicionário
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    try:
        # Valida e sanitiza todas as propriedades antes da criação.
        video_validado = VideoSchema(**dados)
    except ValidationError as erro:
        return jsonify({"erro": erro.errors()[0]["msg"]}), 400

    # Extrai os dados validados para passar ao model.
    titulo = video_validado.titulo
    youtube_id = video_validado.youtube_id
    url = video_validado.url
    thumbnail = video_validado.thumbnail
    duracao = video_validado.duracao
    lancamento_id = video_validado.lancamento_id

    # Só permite vincular o vídeo a um lançamento existente.
    lancamento = lancamentos.buscar_por_id(lancamento_id)

    if lancamento is None:
        return jsonify({"erro": "Lançamento não encontrado"}), 404

    usuario_id = session.get("usuario_id") # Obtém o ID do usuário autenticado na sessão

    try: # Tenta criar o vídeo chamando a função do model e retorna o resultado em json
        video_id = videos.criar(
            titulo,
            youtube_id,
            url,
            thumbnail,
            duracao,
            lancamento_id,
            usuario_id
        )

        return jsonify({
            "mensagem": "Vídeo cadastrado com sucesso",
            "id": video_id
        }), 201

    except Exception:
        return jsonify({"erro": "Erro ao cadastrar vídeo"}), 500