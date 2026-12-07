import re
import bleach

from urllib.parse import urlsplit
from flask import jsonify, request, session
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from models import videos
from models import lancamentos


class VideoSchema(BaseModel):
    # Rejeita propriedades que não foram definidas neste schema.
    model_config = ConfigDict(extra="forbid")

    # Define os campos obrigatórios e seus limites.
    titulo: str = Field(min_length=3, max_length=200)
    youtube_id: str = Field(min_length=11, max_length=11)
    url: str = Field(min_length=10, max_length=255)
    thumbnail: str | None = Field(default=None, max_length=255)
    duracao: str = Field(min_length=3, max_length=20)
    lancamento_id: int = Field(gt=0)

    @field_validator("titulo", "duracao", mode="before")
    @classmethod
    def sanitizar_texto(cls, value):
        # Remove espaços nas extremidades e tags HTML.
        if isinstance(value, str):
            return bleach.clean(
                value.strip(),
                tags=[],
                attributes={},
                strip=True
            )

        return value

    @field_validator("youtube_id", mode="before")
    @classmethod
    def validar_youtube_id(cls, value):
        # O ID de um vídeo do YouTube possui exatamente 11 caracteres.
        if isinstance(value, str):
            value = value.strip()

            if not re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
                raise ValueError("ID do YouTube inválido")

        return value

    @field_validator("url")
    @classmethod
    def validar_url(cls, value, info):
        # Aceita somente links HTTPS de domínios conhecidos do YouTube.
        try:
            partes = urlsplit(value)
        except ValueError:
            raise ValueError("URL do YouTube inválida")

        dominios_permitidos = {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "youtu.be",
            "youtube-nocookie.com",
            "www.youtube-nocookie.com"
        }

        if partes.scheme != "https" or partes.hostname not in dominios_permitidos:
            raise ValueError("Informe uma URL HTTPS válida do YouTube")

        # Confere se o ID encontrado na URL é o mesmo informado no cadastro.
        encontrado = re.search(
            r"(?:youtu\.be/|[?&]v=|embed/|shorts/)([A-Za-z0-9_-]{11})(?:[?&/#]|$)",
            value
        )

        youtube_id = info.data.get("youtube_id")

        if not encontrado or encontrado.group(1) != youtube_id:
            raise ValueError("A URL não corresponde ao ID do vídeo")

        return value.strip()

    @field_validator("thumbnail", mode="before")
    @classmethod
    def sanitizar_thumbnail(cls, value):
        # Permite que a thumbnail seja opcional.
        if value is None:
            return None

        if isinstance(value, str):
            texto = bleach.clean(
                value.strip(),
                tags=[],
                attributes={},
                strip=True
            )

            return texto if texto else None

        return value


def buscar(busca, pagina):
    # Consulta os vídeos no model aplicando busca e paginação.
    resultado = videos.buscar(busca, pagina)

    return jsonify(resultado)


def criar():
    # Recupera o JSON enviado sem gerar exceção para conteúdo inválido.
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    try:
        # Valida os dados antes de realizar a criação.
        video_validado = VideoSchema(**dados)

    except ValidationError as erro:
        return jsonify({"erro": erro.errors()[0]["msg"]}), 400

    # Extrai os dados validados.
    titulo = video_validado.titulo
    youtube_id = video_validado.youtube_id
    url = video_validado.url
    thumbnail = video_validado.thumbnail
    duracao = video_validado.duracao
    lancamento_id = video_validado.lancamento_id

    # Verifica se o lançamento informado existe.
    lancamento = lancamentos.buscar_por_id(lancamento_id)

    if lancamento is None:
        return jsonify({"erro": "Lançamento não encontrado"}), 404

    usuario_id = session.get("usuario_id")

    try:
        # Cria o vídeo e associa ao usuário autenticado.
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
