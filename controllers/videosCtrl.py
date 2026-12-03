from flask import jsonify, request, session
from models import videos
from models import lancamentos

def buscar(busca, pagina): # Chama a função do model e retorna o resultado em json
    resultado = videos.buscar(busca, pagina)

    return jsonify(resultado)

def criar():
    dados = request.get_json(silent=True) # Evita que o request.json retorne erro caso não seja enviado um json válido

    if not isinstance(dados, dict): # Verifica se os dados recebidos são um dicionário
        return jsonify({"erro": "Dados inválidos ou não informados"}), 400

    titulo = dados.get("titulo")
    youtube_id = dados.get("youtube_id")
    url = dados.get("url")
    thumbnail = dados.get("thumbnail")
    duracao = dados.get("duracao")
    lancamento_id = dados.get("lancamento_id")

    campos_texto = [titulo, youtube_id, url, duracao]

    # Verifica se os campos obrigatórios são textos
    if not all(isinstance(campo, str) for campo in campos_texto):
        return jsonify({"erro": "Os campos devem ser textos"}), 400

    # A thumbnail é opcional, mas precisa ser texto quando informada
    if thumbnail is not None and not isinstance(thumbnail, str):
        return jsonify({"erro": "A thumbnail deve ser um texto"}), 400

    titulo = titulo.strip()
    youtube_id = youtube_id.strip()
    url = url.strip()
    duracao = duracao.strip()

    # Remove espaços da thumbnail, caso tenha sido informada
    thumbnail = thumbnail.strip() if thumbnail else None

    if not all([titulo, youtube_id, url, duracao]):
        return jsonify({"erro": "Preencha todos os campos obrigatórios"}), 400

    if len(titulo) < 3 or len(titulo) > 200:
        return jsonify({"erro": "O título deve ter entre 3 e 200 caracteres"}), 400

    if len(youtube_id) < 5 or len(youtube_id) > 50:
        return jsonify({"erro": "O YouTube ID deve ter entre 5 e 50 caracteres"}), 400

    if len(url) < 10 or len(url) > 255:
        return jsonify({"erro": "A URL deve ter entre 10 e 255 caracteres"}), 400

    if thumbnail is not None and len(thumbnail) > 255:
        return jsonify({"erro": "A thumbnail deve ter no máximo 255 caracteres"}), 400

    if len(duracao) < 3 or len(duracao) > 20:
        return jsonify({"erro": "A duração deve ter entre 3 e 20 caracteres"}), 400

    if type(lancamento_id) is not int or lancamento_id <= 0:
        return jsonify({"erro": "ID do lançamento inválido"}), 400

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